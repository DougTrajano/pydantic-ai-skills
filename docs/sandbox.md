# Sandboxing

By default, file-based skill scripts run as local subprocesses via `LocalSkillScriptExecutor` — with the same user, filesystem, network and environment as your agent process. That is fine for skills you wrote and reviewed. It is not fine for skills pulled from a Git or S3 registry, or for any script whose contents you have not read.

Sandboxing swaps the execution backend without changing anything about how skills are authored or discovered.

## The extension point

Everything plugs in through the [`SkillScriptExecutor`][pydantic_ai_skills.SkillScriptExecutor] protocol. Note that this is about `run_skill_script` only: reading a skill's resources is plain file I/O on the host and is not routed through an executor. Set `scripts=False` on the capability if you want no script execution at all.

```python
from typing import Any

from pydantic_ai_skills import SkillScript


class MySandboxExecutor:
    async def run(
        self,
        script: SkillScript,
        args: dict[str, Any] | None = None,
        ctx: Any | None = None,
    ) -> Any:
        ...
```

The protocol is structural — no base class to import, no registration step. Pass an instance as `script_executor`:

```python
from pydantic_ai_skills import SkillsCapability

capability = SkillsCapability("./skills", script_executor=MySandboxExecutor())
```

One executor covers every skill the capability exposes, wherever it came from — a local directory, a
Git clone, an S3 bucket. That matters most for registries, which are the least-trusted source of
skills you have:

```python
from pydantic_ai_skills import GitSkillsRegistry, SkillsCapability

capability = SkillsCapability(
    registries=[GitSkillsRegistry("https://github.com/example/skills.git")],
    script_executor=MySandboxExecutor(),
)
```

Without it, scripts from a cloned repo or a synced bucket run as local subprocesses on your host.

!!! note "In v1 the executor lived on each source"
    `GitSkillsRegistry(..., script_executor=...)` and `SkillsDirectory(..., script_executor=...)` are
    gone. Setting it once on the capability means a source added later cannot quietly default back to
    host execution. See [Migrating from v1](migration-v2.md#script-executors).

## Three bundled implementations

All three ship with the package and are exported from `pydantic_ai_skills`. The provider SDKs are imported lazily — exactly like `GitSkillsRegistry` and `S3SkillsRegistry` — so importing them never requires an extra to be installed; you only need the extra when you actually run a script.

Runnable agent examples live in [`examples/`](https://github.com/DougTrajano/pydantic-ai-skills/tree/main/examples):

```bash
python -m examples.sandbox_localsandbox
```

Ask the running agent something like *"which region had the highest revenue?"* — the bundled `data-analysis` skill answers it by executing a real aggregation script inside the sandbox, with byte-identical output to running it on the host.

All three stage the **whole skill folder** into the sandbox — `SKILL.md`, `resources/`, `scripts/` and anything else — and run the script with its own directory as the working directory, so sibling modules, `../resources/data.json` and bundled data files resolve exactly as they do locally. All three return output in the same format as local execution, so switching backends does not change what the model sees.

Symlinks that resolve outside the skill folder are skipped with a warning during staging. Indexing already rejects them, but staging re-walks the folder, and following such a link would copy an arbitrary host file *into* the sandbox where the script could read it back out.

### OpenSandbox — container isolation

[OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) runs each script in a container. Strong isolation, and a full CPython environment with real third-party packages.

```bash
pip install "pydantic-ai-skills[opensandbox]"
```

It talks to a server, so configure an endpoint first:

```bash
osb config set connection.domain localhost:8080
osb config set connection.protocol http
osb config set connection.api_key <your-api-key>
```

```python
from pydantic_ai_skills import OpenSandboxScriptExecutor, SkillsCapability

executor = OpenSandboxScriptExecutor(
    image="opensandbox/code-interpreter:v1.1.0",
    timeout=30,
)
capability = SkillsCapability("./skills", script_executor=executor)
```

### Floo — micro-VM sandbox, no server to run

[Floo](https://getfloo.com) runs each script in an isolated micro-VM sandbox. The skill's files live in a workspace that needs no machine; a machine attaches only while a command runs, so you get a full CPython environment without running or reaching a sandbox server yourself.

```bash
pip install "pydantic-ai-skills[floo]"
export FLOO_API_KEY=<your-api-key>
```

```python
from pydantic_ai_skills import FlooSandboxScriptExecutor, SkillsCapability

executor = FlooSandboxScriptExecutor(
    timeout=30,
)
capability = SkillsCapability("./skills", script_executor=executor)
```

By default the sandbox uses Floo's Debian slim image with CPython; pass `image="python:3.12-slim"` (any registry tag) to run on a different image, and `app_name=` to group sandboxes under a different Floo app. The API key comes from `FLOO_API_KEY` (or `api_key=`).

### LocalSandbox — no container runtime

[LocalSandbox](https://github.com/coplane/localsandbox) combines just-bash and Pyodide over a SQLite-backed virtual filesystem. Nothing touches the host filesystem and no container runtime is needed, which makes it a good fit for local development and CI.

```bash
pip install "pydantic-ai-skills[localsandbox]"
```

!!! note "Python 3.12 or newer"
    `localsandbox` requires Python 3.12, while this package supports 3.10. The
    extra carries a marker so it stays resolvable on 3.10 and 3.11 — it simply
    installs nothing there, and `LocalSandboxScriptExecutor` raises an
    `ImportError` saying so. `OpenSandboxScriptExecutor` has no such limit.

```python
from pydantic_ai_skills import LocalSandboxScriptExecutor, SkillsCapability

capability = SkillsCapability("./skills", script_executor=LocalSandboxScriptExecutor())
```

There is **no CPython binary on `PATH`** inside LocalSandbox, so the executor takes two paths:

| Script type | Backend | Notes |
|---|---|---|
| `.sh`, `.bash`, `.zsh` | just-bash | Normal `--flag value` argv. |
| `.py` | Pyodide | Pyodide has no `sys.argv`; the executor injects one and runs the staged file with `runpy.run_path(..., run_name='__main__')`, so `argparse` and `if __name__ == '__main__'` work as written. `sys.exit(N)` is captured and reported as the exit code. |

Anything else raises a `ValueError` before a sandbox is provisioned.

Limitations to weigh: Pyodide ships a subset of the ecosystem, so scripts importing packages without Pyodide wheels will fail (`preload_packages=` helps for those that have them); subprocesses, sockets and host filesystem access are unavailable by design; and `abash` accepts no per-command timeout or environment — use `preset=` to choose a resource-limit profile.

## Lifecycle

All three executors create a **fresh sandbox per script run** and tear it down afterwards, so one skill invocation cannot observe another's state. Sandbox startup is not free, so all three accept `reuse_sandbox=True` to keep a single sandbox warm across runs:

```python
executor = OpenSandboxScriptExecutor(reuse_sandbox=True)
...
await executor.aclose()  # LocalSandboxScriptExecutor exposes close()
```

This is a real trade-off, not a tuning knob: with reuse, files written by one script are visible to the next. Prefer the default when scripts come from a registry or are otherwise untrusted.

## Writing your own provider

The protocol is deliberately small, so adding a backend is mostly plumbing:

1. Derive the skill root and stage it — call `skill_root_for` from `pydantic_ai_skills.sandboxes`. Indexing records the folder it found the skill in on `FileBasedSkillScript.skill_root`, and that is the authoritative answer. Do not infer it: `Path(script.uri).parent` is the `scripts/` directory for the usual layout; the nearest `SKILL.md` ancestor picks the wrong folder when a skill nests another skill; and walking up by `script.name` depth walks too far when an in-tree symlink changes the depth, staging sibling skills.
2. Skip symlinks that resolve outside the skill root, and anything resolving into version-control metadata such as `.git` — a clone URL can carry a token. Reuse `iter_stageable_files`, which handles both.
3. Build the command. Reuse `LocalSkillScriptExecutor._build_args` for the `--flag value` marshalling rather than reimplementing the bool/list/`None` rules.
4. Execute with the script's own directory as the working directory, so relative paths behave as they do locally, and collect stdout, stderr and the exit code.
5. Format with `LocalSkillScriptExecutor._format_output(stdout_chunks, stderr_chunks, exit_code)` so the returned string matches local execution.

Follow the optional-dependency pattern used by the bundled examples: import the SDK lazily inside a helper and raise an `ImportError` naming the extra that provides it.

## See also

- [Security](security.md) — the broader threat model, including path traversal, timeouts and tool access control.
- [Advanced](advanced.md#custom-script-executors) — custom executors for non-sandbox use cases such as remote execution and in-process debugging.
