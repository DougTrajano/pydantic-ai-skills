"""Run skill scripts inside a Floo sandbox.

[Floo](https://getfloo.com) runs each script in an isolated micro-VM sandbox:
the skill's files live in a workspace that needs no machine, and a machine
attaches only while a command runs. That gives container-grade isolation with
a full CPython environment, without running or reaching a sandbox server
yourself.

Requires the ``floo`` extra and a Floo API key:

```bash
pip install "pydantic-ai-skills[floo]"
export FLOO_API_KEY=<your-api-key>
```
"""

from __future__ import annotations

import os
import time
from datetime import timedelta
from functools import partial
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

import anyio

from pydantic_ai_skills.local import LocalSkillScriptExecutor
from pydantic_ai_skills.sandboxes._staging import _stage_snapshot, skill_root_for
from pydantic_ai_skills.sandboxes.opensandbox import _SANDBOX_INTERPRETERS, _shebang_command
from pydantic_ai_skills.types import SkillScript

if TYPE_CHECKING:
    from floo_sandbox import Sandbox

__all__ = ['FlooSandboxScriptExecutor']

_DEFAULT_WORKDIR = '/workspace/skills'


def _require_floo_sandbox() -> Any:
    """Import the floo-sandbox SDK, or explain which extra installs it."""
    try:
        import floo_sandbox
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            'FlooSandboxScriptExecutor requires the "floo-sandbox" package. '
            'Install it with: pip install "pydantic-ai-skills[floo]"'
        ) from exc

    return floo_sandbox


class FlooSandboxScriptExecutor:
    """Execute file-based skill scripts inside a Floo sandbox.

    Attributes:
        timeout: Per-script execution timeout in seconds.
    """

    def __init__(
        self,
        image: str | None = None,
        *,
        timeout: int = 30,
        workdir: str = '/workspace/skills',
        env_vars: dict[str, str] | None = None,
        reuse_sandbox: bool = False,
        sandbox_timeout: timedelta = timedelta(minutes=10),
        app_name: str = 'pydantic-ai-skills',
        api_key: str | None = None,
    ) -> None:
        """Initialize the Floo executor.

        Args:
            image: Registry image tag for each sandbox, passed to
                ``Image.from_registry``. Defaults to Floo's Debian slim image
                with CPython (``Image.debian_slim()``).
            timeout: Per-script execution timeout in seconds.
            workdir: Directory inside the sandbox that the skill folder is staged into.
                Deliberately not under ``/tmp``: that is world-writable, so another
                process in the sandbox could tamper with a staged script between
                upload and execution. The directory is created if missing.
            env_vars: Environment variables exported to the script process.
            reuse_sandbox: Keep a single sandbox alive across runs instead of
                creating and terminating one per run. Faster, but runs share state.
            sandbox_timeout: Lifetime of the sandbox itself, passed to ``Sandbox.create``.
            app_name: Floo app the sandboxes are created under; created if missing.
            api_key: Floo API key. Defaults to the ``FLOO_API_KEY`` environment
                variable (``FLOO_KEY`` is accepted as a fallback), which is how
                the floo-sandbox SDK reads it.
        """
        self.timeout = timeout
        self._image = image
        self._workdir = workdir.rstrip('/') or _DEFAULT_WORKDIR
        self._env_vars = dict(env_vars or {})
        self._reuse_sandbox = reuse_sandbox
        self._sandbox_timeout = sandbox_timeout
        self._app_name = app_name
        self._api_key = api_key
        self._sandbox: Sandbox | None = None
        self._sandbox_deadline: float = 0.0
        self._staged_paths: set[str] = set()
        self._staged_dirs: set[str] = set()
        self._staged_root: Path | None = None
        self._staged_fingerprint: str | None = None
        # Serializes runs that share one sandbox; see run().
        self._reuse_lock = anyio.Lock()
        # Reused for its host-independent argument marshalling and output formatting.
        self._formatter = LocalSkillScriptExecutor()

    def _apply_api_key(self) -> None:
        """Hand the API key to the SDK, which reads it from the environment."""
        if self._api_key:
            os.environ['FLOO_API_KEY'] = self._api_key
        elif not os.environ.get('FLOO_API_KEY') and os.environ.get('FLOO_KEY'):
            os.environ['FLOO_API_KEY'] = os.environ['FLOO_KEY']

    async def _get_sandbox(self) -> Sandbox:
        """Return the sandbox to run in, creating one when needed.

        A reused sandbox is replaced once its server-side lifetime is close to
        expiring. ``Sandbox.create`` fixes that lifetime, so holding the handle
        past it would send every later run to an expired sandbox. The deadline
        leaves one script timeout of headroom so a run started now can finish.
        """
        if self._reuse_sandbox and self._sandbox is not None:
            if time.monotonic() < self._sandbox_deadline:
                return self._sandbox
            # aclose() also clears the staging record: the replacement starts empty.
            await self.aclose()

        floo_sandbox = _require_floo_sandbox()
        self._apply_api_key()
        app = await floo_sandbox.App.lookup.aio(self._app_name, create_if_missing=True)
        image = floo_sandbox.Image.from_registry(self._image) if self._image else floo_sandbox.Image.debian_slim()
        sandbox: Sandbox = await floo_sandbox.Sandbox.create.aio(
            app=app,
            image=image,
            env=self._env_vars or None,
            timeout=int(self._sandbox_timeout.total_seconds()),
        )
        if self._reuse_sandbox:
            self._sandbox = sandbox
            self._sandbox_deadline = time.monotonic() + self._sandbox_timeout.total_seconds() - self.timeout
        return sandbox

    async def _stage_skill_folder(self, sandbox: Sandbox, skill_root: Path) -> None:
        """Upload the skill folder into the sandbox workdir.

        A reused sandbox keeps whatever earlier runs wrote, so restaging has to
        remove files that no longer exist in the source skill. Without that, a
        resource deleted or renamed between runs stays readable and the script
        goes on using stale data. When nothing changed, staging is skipped.
        """
        entries, source_dirs, fingerprint = _stage_snapshot(skill_root)
        # Keyed on the root as well: two skills can share relative paths and
        # contents, and fingerprint alone would then run skill B against skill A's
        # staged files.
        if self._reuse_sandbox and (skill_root, fingerprint) == (self._staged_root, self._staged_fingerprint):
            return

        paths = {f'{self._workdir}/{entry.relative}' for entry in entries}
        # Every ancestor, not just the immediate parent: creating resources/a/b also
        # leaves resources/a behind, and an untracked ancestor would survive pruning
        # and block a later skill that needs a file at that path.
        # Every source directory, so a skill's empty scratch/ exists too.
        directories = {self._workdir} | {f'{self._workdir}/{name}' for name in source_dirs}
        for entry in entries:
            parent = PurePosixPath(entry.relative).parent
            while parent != PurePosixPath('.'):
                directories.add(f'{self._workdir}/{parent}')
                parent = parent.parent

        for stale_file in sorted(self._staged_paths - paths):
            await sandbox.filesystem.remove.aio(stale_file)

        # Directories too: a path that was a directory in the previous skill and is
        # a file in this one would otherwise block the write. Deepest first so
        # children go before their parents.
        stale_dirs = sorted(self._staged_dirs - directories, key=lambda path: path.count('/'), reverse=True)
        for stale_dir in stale_dirs:
            await sandbox.filesystem.remove.aio(stale_dir, recursive=True)

        for directory in sorted(directories):
            await sandbox.filesystem.make_directory.aio(directory)

        for entry in entries:
            await sandbox.filesystem.write_bytes.aio(entry.data, f'{self._workdir}/{entry.relative}')

        # write_bytes carries no mode, so restore the execute bit the source had;
        # a shebang script with no known suffix is executed by path.
        executable = [f'{self._workdir}/{entry.relative}' for entry in entries if entry.executable]
        if executable:
            process = await anyio.to_thread.run_sync(partial(sandbox.exec, 'chmod', '+x', *executable))
            await process.wait.aio()

        if self._reuse_sandbox:
            self._staged_paths = paths
            self._staged_dirs = directories
            self._staged_root = skill_root
            self._staged_fingerprint = fingerprint

    def _build_command(
        self, script_path: Path, remote_path: str, suffix: str, args: dict[str, Any] | None
    ) -> list[str]:
        """Build the argv executed inside the sandbox.

        A shebang wins over the suffix fallback, matching
        [`LocalSkillScriptExecutor`][pydantic_ai_skills.LocalSkillScriptExecutor];
        otherwise a ``#!/bin/bash`` script using bash-only syntax would run under
        ``sh`` here but bash locally. The command runs without a shell, so no
        quoting is needed between here and the sandbox.
        """
        interpreter = _shebang_command(script_path) or _SANDBOX_INTERPRETERS.get(suffix)
        cmd = [*interpreter, remote_path] if interpreter else [remote_path]

        if args:
            # Reuse the built-in bool/list/None marshalling rules.
            self._formatter._build_args(cmd, args)

        return cmd

    async def run(
        self,
        script: SkillScript,
        args: dict[str, Any] | None = None,
        ctx: Any | None = None,
    ) -> Any:
        """Run a skill script inside a Floo sandbox.

        Args:
            script: The script to run; ``script.uri`` must point at a local file.
            args: Named arguments, marshalled with the same rules as
                [`LocalSkillScriptExecutor`][pydantic_ai_skills.LocalSkillScriptExecutor].
            ctx: Unused; accepted for protocol compatibility.

        Returns:
            Combined stdout and stderr, formatted like local execution.

        Raises:
            ValueError: If the script has no URI configured.
            TimeoutError: If execution exceeds the configured timeout.
        """
        del ctx  # Required by the SkillScriptExecutor protocol; unused by this backend.

        if script.uri is None:
            raise ValueError(f"Script '{script.name}' has no URI for sandbox execution")

        script_path = Path(script.uri).resolve()
        skill_root = skill_root_for(script)
        remote_path = f'{self._workdir}/{script_path.relative_to(skill_root).as_posix()}'
        # cwd is the script's own directory, matching LocalSkillScriptExecutor.
        working_directory = str(PurePosixPath(remote_path).parent)
        command = self._build_command(script_path, remote_path, script_path.suffix.lower(), args)

        if not self._reuse_sandbox:
            return await self._execute(script, skill_root, command, working_directory)

        # One sandbox serving concurrent runs has to serialize them: two first
        # runs would otherwise each create a sandbox and leak one, and both
        # would stage over each other's files in the shared workdir.
        async with self._reuse_lock:
            return await self._execute(script, skill_root, command, working_directory)

    async def _execute(self, script: SkillScript, skill_root: Path, command: list[str], working_directory: str) -> Any:
        """Provision a sandbox, stage the skill, run the command, and format the output."""
        sandbox = await self._get_sandbox()
        try:
            await self._stage_skill_folder(sandbox, skill_root)
            # exec is the SDK's one synchronous entry point; keep it off the event loop.
            process = await anyio.to_thread.run_sync(
                partial(
                    sandbox.exec,
                    *command,
                    workdir=working_directory,
                    env=self._env_vars or None,
                    timeout=self.timeout,
                )
            )
            stdout, stderr, exit_code = await self._collect(process)
        finally:
            if not self._reuse_sandbox:
                # Shielded: a cancelled scope would cancel this await too, leaking
                # the sandbox until its server-side lifetime expires.
                with anyio.CancelScope(shield=True):
                    await sandbox.terminate.aio()

        if exit_code == -1:
            # The SDK reports -1 for a command that outlived its timeout, as Modal does.
            raise TimeoutError(f"Script '{script.name}' timed out after {self.timeout} seconds")
        return self._formatter._format_output([stdout.encode()], [stderr.encode()], exit_code)

    @staticmethod
    async def _collect(process: Any) -> tuple[str, str, int]:
        """Drain both streams and wait for the exit code, concurrently."""
        output: dict[str, Any] = {}

        async def read_stdout() -> None:
            output['stdout'] = await process.stdout.read.aio()

        async def read_stderr() -> None:
            output['stderr'] = await process.stderr.read.aio()

        async def wait() -> None:
            output['exit_code'] = await process.wait.aio()

        async with anyio.create_task_group() as task_group:
            task_group.start_soon(read_stdout)
            task_group.start_soon(read_stderr)
            task_group.start_soon(wait)

        return output['stdout'], output['stderr'], output['exit_code']

    async def aclose(self) -> None:
        """Terminate the reused sandbox, if one is alive."""
        if self._sandbox is not None:
            await self._sandbox.terminate.aio()
            self._sandbox = None
            self._sandbox_deadline = 0.0
            self._staged_paths = set()
            self._staged_dirs = set()
            self._staged_root = None
            self._staged_fingerprint = None
