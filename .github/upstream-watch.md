# Upstream Watch Log

Tracks the last `pydantic-ai` / `pydantic-ai-harness` releases reviewed by the weekly
upstream-watch routine. Newest entry first. The top entry's tags are the lower bound
for the next run.

> **Scope changed in v2.** Entries dated before 2026-09 conclude that `pydantic-ai-harness`
> releases are "tracked but out of scope" because this package did not depend on it. That
> was true when those entries were written. It is not true now: v2 made
> `pydantic-ai-harness[skills]` a required runtime dependency, and `SkillsCapability` is
> built on its public `Skills` class. Harness releases are reviewed as a first-class
> dependency from 2026-09 onwards — see `.claude/commands/upstream-watch.md` for the
> surface to check. Past entries are left as the record of what was known at the time.

## 2027-01-02

- **pydantic/pydantic-ai**: checked through `v2.85.0` (published 2026-12-28, commit
  `56cf3e8`, confirmed via `git fetch --depth 1 origin tag v2.85.0` against an anonymous
  clone — `gh api repos/pydantic/pydantic-ai/releases` is refused for this unattached
  repository in this Claude Code Remote session ("GitHub access to this repository is not
  enabled for this session"), so releases were read with `WebFetch` on the GitHub releases
  list and tag pages, and the monorepo itself with a plain `git clone`/`git fetch --depth 1
  origin tag <tag>` after `add_repo` confirmed anonymous git reads are already available for
  this public repo). Reviewed `v2.84.0`–`v2.85.0` (one release: `v2.85.0`, 2026-12-28,
  contributors DouweM/mpfaffenberger/dsfaccini/adtyavrdhn). No `v1.x` backport and no new
  pre-release tag since the prior entry's `v2.84.0`/`CLAI2 bleeding` (unchanged; still "Not a
  release"). Also checked `main` at commit `5370351` (2027-01-02), 50 commits past `v2.85.0`
  — none of their titles name anything this routine tracks (OpenAI/Bedrock/XAI/Google model
  edge cases, DBOS/Pax/CDPBrowser test flakiness, tracing, docs); confirmed by diffing, not
  just titles — see below.
- **pydantic-ai-harness**: PyPI `1.1.0`, shipped alongside `v2.85.0` (confirmed by `pip show`
  in the latest-release test environment below; matches the documented
  `1.{{ [minor - 84, 0] | max }}.{{ patch }}` formula for minor `85`, re-read directly from
  `src/pydantic_ai_harness/pyproject.toml` on `main` — unchanged since the 2026-12-26 entry).
  `skills/` diff `v2.84.0`→`v2.85.0` is **not** empty — 5 files, read in full (`README.md`,
  `__init__.py`, `_capability.py`, `_loader.py`, `_parts.py`) — see verdict. `skills/` diff
  `v2.85.0`→`main` is **empty** (`git diff v2.85.0 5370351 -- .../skills/` produced no output),
  so nothing on `main` past the tag needed separate review for harness.
- **Verdict**: No action needed in `pydantic_ai_skills/`. `v2.85.0` shipped three real
  changes to the harness `Skills` module this routine tracks, all read in full and confirmed
  mechanically unreachable from this package's construction path, plus routine private-symbol
  churn elsewhere in `pydantic-ai` that doesn't touch what this package imports.

  **The three `skills/` changes, read in full, none of which reach this package**:
  1. `Skills._runs: WeakValueDictionary[str, Skills]` (keyed by run ID, the mechanism the
     2026-12-26 entry's unreleased-`main` note already flagged as in flight) is replaced by a
     `CapabilityState[_RunSkills]` (`_run_skills`, `tool_access='copy'`) plus a new
     `Skills.before_run` hook that writes `self._origin._run_skills(ctx).lowered_names` (PR
     `#19929`, "Move `Skills` run-keyed lowered skill names onto `CapabilityState`" — listed
     under Compatibility Notes because a Prefect flow run below `'operator'` authority,
     in-flight across the upgrade, replays its tasks rather than resuming them; Prefect is out
     of scope for this package per `.claude/commands/upstream-watch.md` section 3c). This is
     entirely internal to how `Skills` tracks its own run state — `SkillsCapability` never
     subclasses `Skills`, never reads `_runs`/`_run_skills`/`_origin`, and passes no
     `tool_access` anywhere; `grep -rn '_runs\|_run_skills\|CapabilityState\|before_run'
     pydantic_ai_skills/ tests/` finds nothing. `AbstractCapability.before_run` itself is not
     new — `git show v2.84.0:.../capabilities/abstract.py | grep -n 'def before_run'` shows it
     already existed with its current signature and a no-op default body before this release,
     so `SkillsCapability` not overriding it is unchanged behavior, not newly-required
     behavior. `CapabilityState` is a new `pydantic_ai.capabilities` export this package
     doesn't construct.
  2. `skill_source` (previously private-by-convention, reached only via
     `pydantic_ai_harness.skills._loader`, which `AGENTS.md`'s own invariant forbids importing
     from) is now exported from `pydantic_ai_harness.skills.__init__` (PR `#20167`, "Expose
     `skill_source` in `pydantic_ai_harness.skills`, and use it for Pax skill commands"). This
     is a new *capability*, not a behavior change: this package never called the private path
     and isn't forced to call the new public one. `skill_source`'s own body, read directly on
     both tags, is unchanged (`workspace.resolve`/`AuthorityWorkspace(workspace,
     authority={directory: 'operator'})`, same as the 2026-11-28 entry's `_skill_authority`
     description) — only its docstring gained two paragraphs and an `Args:` block describing
     the new public use case (a host framing a sent skill's file at the right authority for a
     `/command`), which doesn't apply to `SkillsCapability`'s own construction path
     (`workspace=LocalWorkspaceBackend(Path.cwd())`, confirmed unchanged by re-reading
     `capability.py` directly).
  3. `SkillPart` gained `compaction_survival=CompactionSurvival(keep_latest_by=('skill',))`
     (PR `#19417`, "Keep a user-authority skill loaded with `load_skill` across compaction"),
     so a compaction keeps the latest copy of each `'user'`-authority skill's instructions
     instead of dropping them. Gated on `_offers_untrusted` / skills below `'operator'`
     authority, which — as every entry back to 2026-11-28 has confirmed by reading
     `skill_source()`'s/`AuthorityWorkspace`'s wrapping logic directly — this package's skills
     never reach, since `_build_harness_skills` always passes an explicit
     `workspace=LocalWorkspaceBackend(Path.cwd())` that forces `'operator'` authority on every
     library path it builds. Re-confirmed this week: `grep -rn
     'path_authority\|AuthorityWorkspace\|authority=' pydantic_ai_skills/ tests/ docs/` still
     finds nothing.

     Unrelated internal cleanup in the same diff, confirmed by reading the hunks rather than
     assuming from the diffstat: `_contained()` (a private helper in `_capability.py`) is
     renamed/moved to `_workspace.py` as `resolve_contained()`, and the
     `isinstance(innermost_backend(workspace), (SupportsRealpath, SupportsCommands))` symlink
     check is factored into a `resolves_symlinks()` helper reused in both `_capability.py` and
     `_loader.py` — same logic, not a behavior change, and neither `_contained`/
     `resolve_contained` nor `innermost_backend`/`resolves_symlinks` is a name this package
     imports (`grep -rn 'innermost_backend\|resolves_symlinks\|_contained\|resolve_contained'
     pydantic_ai_skills/ tests/` finds nothing — this package does its own, separate
     path-traversal/symlink checks in `local.py`/`sandboxes/`, untouched by this diff).

  **`AbstractCapability`/`CombinedCapability`/`AbstractToolset`/`RunContext`** (the four
  `_toolset.py`/`capability.py` invariants): `def apply`, `def visit_and_replace`, and
  `def get_toolset` have **zero matches** in the `v2.84.0`→`v2.85.0` diffs of
  `capabilities/abstract.py` (112 lines changed) and `capabilities/combined.py` (300 lines
  changed), confirmed by `grep`ping the diff hunks directly for those three `def` lines, not
  the surrounding prose — all the diff's volume is the new, unrelated `_configure_network`/
  `Network`-routing and `CapabilityState` machinery. `active_capability_ids` —
  `_toolset.py`'s `require_loaded` gate — has zero matches in `_run_context.py`'s 44-line
  diff (a new `network: Network` field, additive, default-factory, irrelevant to skills).
  `toolsets/abstract.py`'s 12-line diff adds two new private methods
  (`_needs_listing_for`, `_lists_without_user_functions`) with safe concrete defaults
  (`True`/`False`), neither abstract, so neither `SkillFilesToolset` nor
  `CapabilityOwnedToolset` is forced to implement them. The unreleased `v2.85.0`→`main` diff
  in these same four files (17/12/0/7 lines) is exclusively the same `_configure_network`/
  `Network` work settling further (a new `_has_configure_network` property and
  `RunContext.network` field) — same zero-match result for all four tracked names, re-checked
  directly.

  **Private-symbol surface** (`tests/test_pydantic_ai_compat.py`'s tripwire, all re-checked on
  `v2.85.0` and on `main`): `_griffe.py`'s `doc_descriptions` — `def` line and body — has
  **zero diff** `v2.84.0`→`v2.85.0` (confirmed by reading the function directly, not just the
  72-line diffstat, which is entirely internal docstring-style-detection regex refactoring
  under `_google_headers`/`_sphinx_field_line`, unrelated to the four-argument public
  signature this package's `types.py` calls and feature-detects via
  `get_signature(doc_descriptions).parameters`); the unreleased `v2.85.0`→`main` diff (16
  lines) is the same regex work continuing, still outside `doc_descriptions` itself.
  `_function_schema.py`'s 100-line diff (`v2.84.0`→`v2.85.0`) is internal
  (`validate_python`/`validate_json`/computed-field handling); `function_schema()`'s own `def`
  line is unchanged and this package's four call sites (`types.py`) pass only
  `schema_generator`, `takes_ctx`, `docstring_format`, `require_parameter_descriptions`, all
  keywords, none of which moved — re-confirmed by `grep`ping every call site directly.
  `FunctionSchema.description`/`.takes_ctx`/`.call()` are untouched; the unreleased
  `v2.85.0`→`main` diff only reorders a `validate_python` call relative to its `except` block
  (a traceback-chaining fix, `#19575`) and touches neither member this package reads.
  `_utils.py`'s 64-line diff (`v2.84.0`→`v2.85.0`) and 2-line diff (`v2.85.0`→`main`) both have
  **zero matches** for `is_async_callable`/`run_in_executor`, this package's only two imports
  from the module (`local.py`), re-confirmed directly. `tools.py` gained 52 new lines
  (`v2.84.0`→`v2.85.0`, unrelated Agent-spec/schema additions) and has zero diff on `main`;
  `DocstringFormat` (public, re-exported under `TYPE_CHECKING` from `_function_schema`, which
  `types.py`'s four decorator annotations rely on) is present and unchanged on both, confirmed
  by reading the `TypeAlias` line and the `TYPE_CHECKING` re-export directly rather than
  trusting the diffstat. `GenerateToolJsonSchema` has zero diff in this window.

  **Version floor and Python support**: `requires-python` is unchanged (`>=3.11`) in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main`;
  this package's declared `>=3.10` still resolves correctly. Harness's
  `pydantic-ai-slim=={{ major }}.{{ minor }}.{{ patch }}` exact-pin template in
  `src/pydantic_ai_harness/pyproject.toml` is unchanged. No reason to move the floor.

  **Verified empirically, both ends, in clean environments**: a fresh venv
  (`/tmp/latest_env`), `pip install -e ".[test,git,s3,dev]"`, resolved
  `pydantic-ai-harness==1.1.0` / `pydantic-ai-slim==2.85.0` (confirmed by `pip show`) —
  `pytest`: **359 passed**; `pre-commit run --all-files` (ruff, ruff-format, mypy — the exact
  CI lint job, installed fresh via `pip install pre-commit` since it wasn't already present in
  this session, run with neither `pydantic-ai` nor harness importable, per CI) — **all 18
  hooks passed**, mypy included, so the `TYPE_CHECKING`-only `_function_schema.DocstringFormat`
  annotation this file's own section 3a flags is confirmed still clean too. A second, separate
  clean venv (`/tmp/floor_env`) at the declared floor (`pip install -e ".[test,git,s3]"
  "pydantic-ai-harness[skills]==0.28.1" "pydantic-ai-slim==2.38.0"`, installed fresh, not
  downgraded in place, confirmed by `pip show` to actually be at `0.28.1`/`2.38.0`): **357
  passed, 2 skipped** — identical to every prior entry back to 2026-10-16. Both ends pass; the
  floor does not need to move and no code change is required.

  Both tracked surfaces — the private-symbol imports and the harness `Skills` surface — are
  confirmed intact on the release (`v2.85.0`) and on unreleased `main` (`5370351`).

## 2026-12-26

- **pydantic/pydantic-ai**: checked through `v2.84.0` (published 2026-12-22, confirmed via
  `git fetch --depth 1 origin tag v2.84.0`). Reviewed `v2.82.0`–`v2.84.0` (two releases:
  `v2.83.0` 2026-12-19, `v2.84.0` 2026-12-22). No `v1.x` backport or new pre-release tag
  appeared since the prior entry's `v1.107.12`/`clai2-bleeding`. Also checked `main` at
  commit `4d81a9c` (2026-12-26), one commit past `v2.84.0` — "Narrow `SqlitePeerNetwork`
  symlink wording to the database path and parent directory" (`#19765`), confirmed unrelated
  to anything this routine tracks: it only touches `Peers`' symlink-wording docs, not
  `_function_schema`/`_griffe`/`_utils`/`capabilities`/`toolsets`/`_run_context`/`skills/`.
  `gh release`/`gh pr` (GraphQL) are refused in this Claude Code Remote session, so releases
  were read with `gh api repos/pydantic/pydantic-ai/releases --paginate` and
  `WebFetch` on the GitHub releases pages (the monorepo itself was read via a plain
  `git clone` after `add_repo`, since anonymous git reads of a public repo don't need
  attachment) — see the skill-file fix below.
- **pydantic-ai-harness**: **harness shipped 1.0.0 this week**, at `pydantic-ai` `v2.84.0`
  (confirmed by `pip index versions pydantic-ai-harness` and `pip show` in the latest-release
  test environment below). This is a real version-scheme break, not just a number: harness's
  own `pyproject.toml` (`src/pydantic_ai_harness/pyproject.toml`, read directly on `main`)
  now computes its version as `1.{{ [minor - 84, 0] | max }}.{{ patch }}` — i.e. harness
  (and Pax) `1.N.P` ships with `pydantic-ai` `v2.(84+N).P` from here on, replacing the old
  direct `0.N.P` ↔ `v2.N.P` mapping. Two release-notes PRs did the cutover: `#18583`
  ("Remove every `pydantic-ai-harness` 0.x deprecation shim for Harness 1.0") and `#19653`
  ("Remove the remaining `pydantic-ai-harness` deprecated argument aliases and the 0.83 peers
  API for Harness 1.0"). Read `src/pydantic_ai_harness/README.md`'s diff directly (not
  inferred from the PR titles): from 1.0 the Harness "follows semantic versioning and the
  rules of Pydantic AI's version policy: no intentional breaking changes in minor releases,
  no public class, function, or parameter is removed or renamed without a deprecation
  warning first, and deprecated functionality is only removed in a Harness major release" —
  a real stability upgrade from the 0.x text it replaces ("breaking changes ship with
  deprecation warnings *where practical*"). `skills/` diff `v2.82.0`→`v2.84.0` is **not**
  empty — 5 files, 321 insertions / 72 deletions (`README.md`, `__init__.py` (no diff at this
  pair), `_capability.py`, `_loader.py`, `_parts.py`), read in full, plus a further
  `v2.84.0`→`main` diff (69/37 across the same files) that is unreleased — see verdict. The
  repo-wide `git grep DeprecationWarning` count under `src/pydantic_ai_harness/` dropped from
  60+ files at `v2.82.0` to 7 at `v2.84.0`/`main`, confirming the 0.x shim removal was broad
  (sandboxes, spend limits, memory, GitHub/MCP integrations, Pax plugins, Peers) — none of it
  under `skills/`.
- **Verdict**: No action needed in `pydantic_ai_skills/`, but harness's jump to 1.0.0 is a
  real breaking-version event, so it was verified empirically rather than assumed safe, and
  three small documentation fixes are included (see below) because the old "harness is on
  0.x" framing is now actively wrong and the version-mapping formula it embeds is needed for
  every future run.

  **Why `pydantic_ai_skills` itself is unaffected, verified mechanically**: this package's
  *only* harness import is `from pydantic_ai_harness import Skills` (`capability.py:30`,
  confirmed by `grep -n "^from pydantic_ai_harness\|^import pydantic_ai_harness" -r
  pydantic_ai_skills/ tests/`) — the one public, top-level symbol, never anything under
  `pydantic_ai_harness.skills._loader` or any other private path a 0.x-shim removal could
  reach. `Skills.__init__`'s full signature was read directly on `v2.84.0`
  (`git show v2.84.0:.../skills/_capability.py`): `directories` positional,
  `include`/`exclude` keyword-only, `missing_directories: MissingDirectories = 'skip'`,
  `duplicate_names: DuplicateNames = 'error'`, `unknown_names: UnknownNames = 'error'` — every
  name and default this package's own `capability.py:_build_harness_skills` and
  `_HARNESS_DISCOVERS_PER_RUN`/`workspace=` detection rely on, byte-for-byte unchanged from
  the 2026-12-19 entry's reading. The `_Skill` leaf shape (`id`, `description`,
  `get_instructions()`) is unchanged; the only addition is a private `_id_is_content()`
  method, inert for a capability this package re-emits rather than subclasses.
  `AbstractCapability.apply`/`visit_and_replace`/`get_toolset` and
  `CombinedCapability.get_toolset` — the exact methods `SkillsCapability.apply`/`for_run`/
  `visit_and_replace`/`get_toolset` override or rely on, per this file's own invariants —
  have **zero diff** in `pydantic_ai_slim/pydantic_ai/capabilities/abstract.py` and
  `combined.py` between `v2.82.0` and `v2.84.0` for those four `def` lines specifically
  (`git diff v2.82.0 v2.84.0 -- .../abstract.py | grep 'def apply\|def visit_and_replace\|def
  get_toolset'` — no output), despite those two files individually carrying 667 and 1284
  changed lines elsewhere (new hooks like `before_run`/`before_model_request`,
  `CapabilityState`, none of which `SkillsCapability` opts into). `grep -rn
  'path_authority\|AuthorityWorkspace' pydantic_ai_skills/ tests/ docs/` again finds nothing,
  so the `skills/` module's `AuthorityWorkspace(authority='operator', path_authority=...)` →
  `skill_source()`/`WorkspaceSource`-based rewrite (the bulk of the `_capability.py` diff —
  new `'user'`-authority skill listing via `before_model_request`, and
  `'operator'`-wins-name-clash settlement) is internal to harness and never constructed by
  this package. Every skill this package indexes is still read through an explicit
  `workspace=LocalWorkspaceBackend(Path.cwd())` this package always passes, which `README.md`
  confirms still forces `'operator'` authority on every library path — so neither the new
  `'user'`-listing machinery nor the new name-clash-by-authority rule is ever reached by this
  package's own skills, exactly as every entry back to 2026-11-28 already established for the
  predecessor mechanism. The unreleased `v2.84.0`→`main` diff (confined to `_capability.py`'s
  internal run-tracking, swapping a `WeakValueDictionary` for `CapabilityState`, and
  `_read_text`'s symlink-resolution helpers being renamed/moved to `_workspace.py`) touches no
  name or default this package calls either.

  **Private-symbol surface** (`tests/test_pydantic_ai_compat.py`'s tripwire, all four
  re-checked on `v2.84.0`): `_griffe.py` has **zero diff** `v2.82.0`→`v2.84.0` —
  `doc_descriptions` untouched again (its current runtime signature,
  `(func, *, docstring_format, has_return_annotation)`, predates this window; the
  `_DOC_DESCRIPTIONS_TAKES_RETURN_ANNOTATION` branch in `types.py` already matches it).
  `_function_schema.py` (184 lines changed) added only new, unrelated methods
  (`without_rejected_computed_fields`, `validate_python`, `validate_json`); `function_schema`'s
  own `def` line and the four call sites in `types.py` are unaffected. `_utils.py` (55 lines)
  only touched `cancel_and_drain`'s new keyword; `grep`ping its diff for
  `is_async_callable`/`run_in_executor`, this package's only two imports
  ([local.py](../pydantic_ai_skills/local.py)), finds zero matches. `tools.py` (23 lines)
  added a new `ToolDefinition.description_authority` field with a safe `'operator'` default —
  additive, not touching `GenerateToolJsonSchema`.

  **Verified empirically, both ends**: a clean venv (`/tmp/latest_env`) with
  `pip install -e ".[test,git,s3,dev]"` resolved `pydantic-ai-harness==1.0.0` /
  `pydantic-ai-slim==2.84.0` (confirmed by `pip show`) — `pytest`: **359 passed**;
  `pre-commit run --all-files` (ruff + ruff-format + mypy, the exact CI lint job, which runs
  with neither package installed): **all hooks passed**. (A bare `mypy` run against this same
  venv, not what CI runs, does flag `types.py:702-710`'s dead `_DOC_DESCRIPTIONS_TAKES_SIG`
  branch against the now-installed signature — expected per this file's own section 3a note on
  that `TYPE_CHECKING`-only annotation and CI's `Any`-typed lint environment; not a regression,
  and `pre-commit` — what CI actually runs — is clean.) A second clean venv at the declared
  floor (`pip install -e ".[test,git,s3]" "pydantic-ai-harness[skills]==0.28.1"
  "pydantic-ai-slim==2.38.0"`, installed fresh rather than downgraded in place): **357 passed,
  2 skipped** (the usual S3/git-extras skips). Both ends pass: the floor does not need to move
  and no code change is required.

  **Documentation fix included** (small, surgical, motivated directly by this week's finding —
  not a code change, so no test update needed): `AGENTS.md`/`CLAUDE.md`, `docs/contributing.md`
  and `.claude/commands/upstream-watch.md` each stated flatly that "harness is on 0.x" and
  could break between minors; that is no longer true as of this release and would mislead a
  future run or contributor. `.claude/commands/upstream-watch.md` additionally hardcoded the
  now-superseded `0.N.P` ↔ `v2.N.P` version mapping (needed verbatim for every future entry's
  "the PyPI version checked through" line) and used `gh release list`/`gh release view`, which
  this session's `gh` refuses (GitHub GraphQL is disabled for Claude Code Remote sessions) —
  both are replaced with the `1.N.P` ↔ `v2.(84+N).P` formula and `gh api
  repos/.../releases`/`releases/tags/<tag>` (REST), with a `WebFetch` fallback for an
  unattached public repo, which is what this run actually used.

  Both surfaces — the private-symbol imports and the harness `Skills` surface — are confirmed
  intact on the release (`v2.84.0`) and on unreleased `main` (`4d81a9c`).

## 2026-12-19

- **pydantic/pydantic-ai**: checked through `v2.82.0` (tagged 2026-12-16, commit confirmed via
  `git fetch --depth 1 origin tag v2.82.0`). Reviewed `v2.81.0`–`v2.82.0` (one release in this
  window). No `v1.x` backport or new pre-release tag appeared since the prior entry's
  `v1.107.12`/`clai2-bleeding`. Also checked `main` at commit `8a81d0c`
  (2026-12-19), one commit past `v2.82.0` — `#18704` ("Scope `resolve_model_settings` to a
  run's own steps, reset model-chosen `force_download` in output values, and fix Pax
  launch-folder dotenv loading"), confirmed unrelated to anything this routine tracks by its
  own file list (`resolve_model_settings`, output-value `force_download`, and Pax's `.env`
  loading — none of `_function_schema`/`_griffe`/`_utils`/`capabilities`/`toolsets`/
  `_run_context`/`skills/` appear in its diff).
- **pydantic-ai-harness**: checked through PyPI `0.82.0` (shipped alongside `pydantic-ai`
  `v2.82.0`, confirmed by `pip show` in the latest-release test environment below). `skills/`
  diff `v2.81.0`→`v2.82.0` is **not** empty this week — 5 files, 321 insertions / 70
  deletions (`README.md`, `_capability.py`, `_loader.py`, a new `_parts.py`, `_toolset.py`),
  read in full rather than skimmed — see verdict. One further commit lands this same change
  on `main` past `v2.82.0` (confirmed by `git diff v2.82.0 main -- src/pydantic_ai_harness/.../skills/`
  showing a slightly larger diff, 603/137, against the prior entry's `v2.81.0`
  checked-through point — the extra lines are the same feature settling further, not a second
  one), so nothing on `main` past the tag needed separate review.
- **Verdict**: No action needed. Harness shipped a substantial new feature in `v2.82.0` —
  "skills from the user's files" — but it is gated entirely behind workspace authority levels
  and a `Coder`-only discovery flag that this package's own usage never reaches, confirmed by
  reading the mechanism directly (not assumed from the size of the diff) and by running the
  full suite at both ends of the supported range.

  **The new feature, read in full**: `Skills` now lists a skill at `'user'` [authority]
  (such as one in a repository the operator doesn't control) in the conversation itself,
  not only via the existing `list_skills`/`load_skill` tools for below-`'operator'` skills.
  A new `before_model_request` hook on `Skills` enqueues a `SkillListingPart` (a new
  `DataCapabilityPart` subclass, in the new `skills/_parts.py` module) for each `'user'`-level
  skill once per conversation, and `load_skill`'s own handler (`_toolset.py`) now enqueues a
  matching `SkillPart` with the skill's instructions right after the tool result, both framed
  as data attributed to the user's file rather than the operator's instructions or a tool
  result. `_loader.py` gained a parallel, unrelated addition: a `DiscoveryBudget` type and
  `confine_to_working_dir`/`budget` fields on the private `_SkillSource`, used only by a new
  `Skills._bundled()` classmethod (confined-and-limited discovery for `Coder`'s own bundled
  skills, not something `Skills.__init__` — the only constructor this package calls — can
  reach). `README.md`'s diff documents both: the renamed `authority` mapping parameter on
  `AuthorityWorkspace` (replacing `path_authority`) and the new "Skills from the user's files"
  section.

  **Why this package is unaffected, verified mechanically, not asserted**: `grep -rn
  'path_authority\|AuthorityWorkspace' pydantic_ai_skills/ tests/ docs/` finds nothing — this
  package never constructs an `AuthorityWorkspace` itself, so the parameter rename doesn't
  reach it. The decisive fact is `AGENTS.md`'s own documented invariant, re-confirmed by
  reading `capability.py` directly: `SkillsCapability._build_harness_skills` always passes an
  explicit `workspace=LocalWorkspaceBackend(Path.cwd())` to every `Skills(...)` it builds, never
  `None`. Harness's `skill_source()` (the renamed, now-`WorkspaceSource`-returning successor to
  the old `_skill_authority()`) wraps that per-skill directory as `AuthorityWorkspace(workspace,
  authority={directory: 'operator'})` before computing authority — an explicit map entry for the
  skill's own directory, unconditionally forcing `'operator'`, exactly like the old
  `authority='operator', path_authority={directory: 'operator'}` call it replaces. So every skill
  this package indexes is always at `'operator'` authority, exactly as every prior entry back to
  2026-11-28 already established, and both new code paths — the `'user'`-authority listing
  machinery and `Coder`'s `confine_to_working_dir`/`budget` bundled-discovery limits — are gated
  behind conditions (`authority != 'operator'`, `is_bundled_default()`) this package's own
  construction path never satisfies. `Skills.__init__`'s public signature is unchanged
  (`directories` positional, `include`/`exclude` keyword-only, same parameter names and
  defaults, including `missing_directories='skip'`/`duplicate_names='error'` from the
  2026-11-28 entry); confirmed by reading both overloads and the implementation directly on
  `main`. The `_Skill` leaf shape (`id`, `description`, `get_instructions()`) is unchanged; the
  one addition, a private `_id_is_content()` method, is inert for a capability this package
  re-emits rather than subclasses. `UntrustedSkills` gained a `user_sources` field with a safe
  `{}` default, reached only through the `list_skills`/`load_skill` toolset this package's
  always-`'operator'` skills never trigger (`_offers_untrusted` stays `False`).

  **Private-symbol surface** (`tests/test_pydantic_ai_compat.py`'s tripwire): `_griffe.py` has
  **zero diff** `v2.81.0`→`main` — `doc_descriptions` untouched again. `_function_schema.py`
  changed substantially (new `secret_bytes_modes`/`computed_parameter_serializers` fields and a
  `deepcopy`/`Mapping` import, part of the `Json`/secret-parameter round-trip work), but
  `function_schema()`'s own signature gained only one new keyword with a safe default
  (`resets_file_url_force_download: bool = True`) — confirmed by reading the `def` line
  directly — and every one of this package's four call sites in
  [types.py](../pydantic_ai_skills/types.py) passes only `schema_generator`, `takes_ctx`,
  `docstring_format`, `require_parameter_descriptions`, all as keywords, none of which moved.
  `FunctionSchema.description`/`.takes_ctx`/`.call()` — the three members this package actually
  reads — are byte-for-byte unchanged (confirmed by reading each definition directly, not
  inferred from the diff hunk). `_utils.py`'s diff (184 lines) adds `strip_markdown_fences`'s
  new `allow_partial` keyword, `json_nesting_exceeds`, `is_youtube_url`, `_comparable_http_host`,
  `_on_any_host`, and `redact_url` — all new or additively-changed functions; `grep`ping the
  diff for `is_async_callable`/`run_in_executor`, this package's only two imports from the
  module ([local.py](../pydantic_ai_skills/local.py)), finds **zero matches**, both untouched.
  `tools.py`'s diff only touches `GenerateToolJsonSchema.enum_schema`'s internals (an alias
  docstring comment and unrelated branches); the class itself, and the `if TYPE_CHECKING: from
  .tools import DocstringFormat` re-export [types.py](../pydantic_ai_skills/types.py)'s
  `TYPE_CHECKING`-only annotation relies on, are both still present, confirmed by reading them
  directly rather than relying on `pytest` alone.

  **`AbstractCapability`/`AbstractToolset`/`RunContext`**: `capabilities/abstract.py` has a
  766-line diff and `_run_context.py` an 821-line diff in this window — both driven by a large,
  unrelated durable-execution/Pax rework (new `DurableTraits`, replay-patch machinery,
  `_can_wrap_model`/`_can_wrap_toolset`/`_gate_wording`/`_needs_replay_patch` and friends).
  Confirmed by `grep`ping both diffs directly for the exact method names, not the surrounding
  prose: `def apply`, `def visit_and_replace`, and `def get_toolset` have **zero matches** —
  the three hooks [capability.py](../pydantic_ai_skills/capability.py)'s `SkillsCapability`
  overrides are untouched. `active_capability_ids` — the one `RunContext` member
  [_toolset.py](../pydantic_ai_skills/_toolset.py)'s `require_loaded` gate reads — also has
  **zero matches** in the `_run_context.py` diff, confirmed directly. `toolsets/abstract.py`'s
  36-line diff adds two new `ClassVar[bool]` fields (`_telemetry_internal`, `_executes_tools`)
  with safe defaults that neither `SkillFilesToolset` nor `CapabilityOwnedToolset` sets or
  needs to — `grep`ping the diff for `def `/`class ` definitions outside those two additions
  finds nothing else.

  **Version floor and Python support**: `requires-python` is unchanged (`>=3.11`) in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main`;
  this package's declared `>=3.10` still resolves correctly. No reason to move the floor.

  **Empirically verified, not just read**: `pip install -e ".[test,git,s3,dev]"` picked up
  `pydantic-ai-slim==2.82.0` / `pydantic-ai-harness==0.82.0` (latest); `pytest` — 359 passed;
  `pre-commit run --all-files` (ruff, ruff-format, mypy) — all green. Separately, in a clean
  venv at the declared floor (`pydantic-ai-harness[skills]==0.28.1`,
  `pydantic-ai-slim==2.38.0`, installed fresh rather than downgraded in place): `pytest` — 357
  passed, 2 skipped, identical to every prior entry back to 2026-10-16.

  Nothing in `v2.82.0` reaches this package's own behavior: the one new feature with real
  surface area in the `skills/` module this routine tracks (`'user'`-authority listings) is
  mechanically unreachable from `SkillsCapability`'s always-`'operator'`, always-explicit-
  `workspace=` construction path, confirmed by reading `skill_source()`'s wrapping logic
  directly rather than assuming the authority model held. No issue filed; nothing to act on.

## 2026-12-12

- **pydantic/pydantic-ai**: checked through `v2.81.0` (tagged 2026-12-11, commit `11efbf6`).
  Reviewed `v2.80.0`–`v2.81.0` (two releases). `v1.107.12`, the `v1.x` backport tagged the same
  day as `v2.80.0`, was skipped per this routine's scope (`pyproject.toml` declares
  `pydantic-ai-slim>=2.38`, not a `v1.x` configuration); no `clai2-bleeding` or other
  pre-release tag was re-cut in this window. Also checked `main` at commit `59aacf8`
  (2026-12-12), one commit past `v2.81.0` (`#17608`, redacting a header value in a connection-
  error message — unrelated to anything this package touches).
- **pydantic-ai-harness**: checked through PyPI `0.81.0` (shipped alongside `pydantic-ai`
  `v2.81.0`, confirmed by `pip show` in the latest-release test environment below). `skills/`
  diff `v2.79.0`→`main`: **1 file changed, `README.md` only** (`git diff --stat`) — adds a link
  to a new "Why the workspace is a separate capability" doc page and a "Telemetry" section
  documenting `Skills`' `ArtifactScanner` spans and start-of-run `UserWarning`, both prose for
  already-existing behavior. `_capability.py`, `_loader.py`, `_toolset.py`, and `__init__.py`
  are **byte-for-byte unchanged** `v2.79.0`→`main`, confirmed directly by `git diff --stat`
  listing only the one README path. This settles the harness side on its own: nothing in
  `Skills.__init__`, `Skills.apply()`/`for_run()`, or the leaf shape changed.
- **Verdict**: No action needed. Both `v2.80.0` and `v2.81.0` are large releases (security
  advisories, Pax/CLI work, new model providers, durable-execution and realtime features), but
  none of it reaches this package's surface — checked by diffing the actual source for every
  path this routine's §3 names between `v2.79.0` and `main` (a superset of both tagged
  releases), not by trusting the release notes' summaries alone.

  **Private-symbol surface** (`tests/test_pydantic_ai_compat.py`'s tripwire): `_griffe.py` has
  **zero diff** `v2.79.0`→`main` — `doc_descriptions` untouched again. `_function_schema.py`
  also has **zero diff** — `function_schema()`'s signature and `FunctionSchema`'s fields this
  package reads (`.description`, `.takes_ctx`, `.call()`) are unaffected. `_utils.py` gained
  `is_youtube_url`/`_comparable_http_host`/`_on_any_host` (refactoring `is_provider_file_url`
  to share host-comparison logic, part of `v2.80.0`'s GHSA-hhg5 fix for client-submitted
  provider-storage file URLs) plus `dataclass_setstate`, `user_cache_dir`, `atomic_write_bytes`
  (new, unrelated helpers) — confirmed by `grep`ping the full diff for `is_async_callable` and
  `run_in_executor`, this package's only two imports from the module ([local.py](../pydantic_ai_skills/local.py)):
  **zero matches**, both untouched. `tools.py`'s `GenerateToolJsonSchema.enum_schema` gained a
  new branch for enums that mix in the new `UseAsRubric` (unreleased — confirmed absent from
  both `v2.80.0` and `v2.81.0` via `git show <tag>:... | grep -c UseAsRubric`, present only on
  `main`), but it only fires `if issubclass(enum_cls, UseAsRubric)`; `grep -rn UseAsRubric
  pydantic_ai_skills/ tests/` finds nothing, so this package's own `schema_generator` usage
  (`GenerateToolJsonSchema` passed as a plain default in [types.py](../pydantic_ai_skills/types.py), never
  subclassed) never reaches that branch. `ToolAnnotations` gained a new `model_facing: bool |
  None = None` field — additive with a safe default; this package's tools don't set
  `annotations=` on anything it registers.

  **`AbstractCapability`/`AbstractToolset`/`RunContext`**: confirmed by `grep`ping the diffs
  directly for the exact method names, not by reading the surrounding prose — `def apply`,
  `def visit_and_replace`, `def get_toolset`, and `def combine` have **zero matches** in the
  `capabilities/abstract.py`/`toolsets/abstract.py` diff `v2.79.0`→`main`; the three hooks
  [capability.py](../pydantic_ai_skills/capability.py)'s `SkillsCapability` overrides, and the `combine()` path
  `_resolve_duplicates` calls on an id collision, are all untouched. `toolsets/abstract.py`
  itself has zero diff. `capabilities/abstract.py`'s real changes are a new `telemetry_namespace`
  ClassVar + `__init_subclass__` validator (no-op unless a subclass sets it in its own
  `__dict__`; `SkillsCapability` doesn't), a new `process_history` lifecycle hook with its own
  `_before_model_request_step` dispatcher (additive, default no-op, and
  `SkillsCapability` doesn't override it), compaction-scoping helpers
  (`_handles_compaction_for`/`_serves_compaction_for`/`_held_capabilities`, for
  `RunContext.request_compaction`'s new `capability=`/`fallback=` parameters —
  `SkillsCapability` doesn't override `compact_history` either), and `_no_more_trusted` (lowers
  a merged duplicate's authority to the least-trusted of what it merged — only reachable when
  two capabilities share an `id` and `combine()`, which `SkillsCapability` doesn't override, is
  called). `_run_context.py`'s 234-line diff (`attributed_to`, `_dispatched_capability`,
  `user_id`, `instrumentation`, `durability`, `swap_current_run_context`, `_model_call_args`)
  is new, additive `RunContext` surface for telemetry, durability adapters, and
  realtime-refresh edge cases — `grep`ping the diff for `active_capability_ids`, the one
  member [_toolset.py](../pydantic_ai_skills/_toolset.py)'s `require_loaded` gate reads, finds **zero matches**;
  confirmed unchanged by reading its definition directly, still at line 799. Most of this
  `_run_context.py`/`tools.py` diff (`attributed_to`, `UseAsRubric`, `user_id`,
  `_dispatched_capability`) is unreleased as of `v2.81.0` — confirmed by diffing `v2.81.0`→`main`
  separately and checking each new symbol against both tags directly — so it was reviewed now
  rather than left for next week.

  **Security advisories in `v2.80.0`, checked by name against this package's imports**: the
  four advisories (`PlaywrightBrowser`/`CDPBrowser` internal-network reach, MCP App tool
  arguments leaking to chat frontends, `CodeMode`/deferred-tool-result files reaching
  local-network URLs or provider storage, and client-submitted provider-storage file URLs) are
  all in capabilities and tools this package doesn't wrap — confirmed by `grep -rn
  'PlaywrightBrowser\|CDPBrowser\|CodeMode\|MCP App'  pydantic_ai_skills/`: zero matches. The
  fourth (GHSA-hhg5, the `is_provider_file_url`/`is_youtube_url` refactor above) is the only one
  that touched a file this package imports from (`_utils.py`), and even that only adds new,
  unrelated exported functions alongside the two this package actually uses.

  **Version floor and Python support**: `requires-python` is unchanged (`>=3.11`) in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main`; this
  package's declared `>=3.10` still resolves correctly. `src/pydantic_ai_harness/pyproject.toml`'s
  only dependency-table change in this window caps `absurd-sdk` tighter (`<1` → `<0.6`), unrelated
  to `pydantic-ai-slim`. No reason to move the floor.

  **Empirically verified, not just read**: `pip install -e ".[test,git,s3,dev]"` picked up
  `pydantic-ai-slim==2.81.0` / `pydantic-ai-harness==0.81.0` (latest); `pytest` — 359 passed;
  `pre-commit run --all-files` (ruff, ruff-format, mypy) — all green. Separately, in a clean
  venv at the declared floor (`pydantic-ai-harness[skills]==0.28.1`,
  `pydantic-ai-slim==2.38.0`, installed fresh rather than downgraded in place): `pytest` — 357
  passed, 2 skipped, identical to every prior entry back to 2026-10-16.

  Nothing in `v2.80.0`/`v2.81.0` touches the Agent Skills surface beyond the harness `skills/`
  README prose above — the bulk of both releases is Pax/CLI, new model providers and
  durable-execution/realtime work, none of which this package depends on or could use (out of
  scope per this routine's own list). No issue filed; nothing to act on.

## 2026-12-05

- **pydantic/pydantic-ai**: checked through `v2.79.0` (tagged 2026-12-04). Reviewed
  `v2.77.0`–`v2.79.0` (two releases: `v2.78.0`, `v2.79.0`). Also checked `main` at commit
  `5741db0` (2026-12-04), which is two commits ahead of the `v2.79.0` tag (`2f7048f`); the
  diff below is taken against `main`, a superset of both tagged releases.
- **pydantic-ai-harness**: checked through PyPI `0.79.0` (shipped alongside `pydantic-ai`
  `v2.79.0`, confirmed by `pip show` in the latest-release test environment below).
  `skills/` diff `v2.77.0`→`main`: 3 files changed (`README.md`, `_capability.py`,
  `_loader.py`); `_toolset.py` and `__init__.py` unchanged. Read in full, not skimmed —
  see verdict.
- **Verdict**: No action needed. Diffed the actual source (not just release notes) for
  every path this routine's §3 names, between `v2.77.0` and `main`:

  **Private-symbol surface** (`tests/test_pydantic_ai_compat.py`'s tripwire):
  `pydantic_ai/_griffe.py` has zero diff in this window — `doc_descriptions` is untouched.
  `pydantic_ai/_function_schema.py` changed substantially (PR adding secret-aware
  `dump_json_parameters`/`_dump_json_argument`, for `SecretStr`/`SecretBytes`/`Secret[T]`
  tool arguments reaching durable execution — release-noted under "Model errors" for
  `v2.78.0`/`v2.79.0`'s durable-execution work), but `function_schema()`'s signature and
  `FunctionSchema`'s existing fields are unchanged; the new fields
  (`secret_parameter_serializers`, `secret_kwargs_serializer`, `secret_moving_parameters`,
  `secret_moving_kwargs`) all have defaults, and this package only calls
  `function_schema(f, schema_generator=..., takes_ctx=..., docstring_format=...,
  require_parameter_descriptions=False)` ([types.py](../pydantic_ai_skills/types.py)) and
  reads `.description`/`.takes_ctx`/`.call()` off the result — none of that touches the
  new secret-handling path. `pydantic_ai/_utils.py` gained new helpers (`acquire_shielded`,
  `override_now_utc`, `secret_value`, a `globalns` kwarg on `get_function_type_hints`, an
  escaping change to `format_inlined_text_file`) but `is_async_callable` and
  `run_in_executor` — the only two symbols [local.py](../pydantic_ai_skills/local.py)
  imports from it — are both untouched by the diff. `pydantic_ai.tools.GenerateToolJsonSchema`
  is unaffected; the only diff near it in `tools.py` is a docstring addition for `Tool.__init__`'s
  new `annotations` parameter.

  **`AbstractCapability`/`AbstractToolset`/`RunContext`**: `pydantic_ai/toolsets/abstract.py`
  has zero diff in this window. `capabilities/abstract.py` gained a new
  `durable_unsupported_reason()` hook (replacing the old `_durable_unsupported_reason`
  ClassVar), `reject_durable_unsupported()`/`durable_container_spec()` module functions, and
  an `_has_after_model_request` property — all part of the durable-execution work in
  `v2.78.0`/`v2.79.0`'s "Compatibility notes"; none of it touches `apply()`,
  `visit_and_replace()`, or `get_toolset()`, the three methods
  [capability.py](../pydantic_ai_skills/capability.py)'s `SkillsCapability` overrides, and
  `SkillsCapability` doesn't read `_durable_unsupported_reason` (confirmed:
  `grep -n durable pydantic_ai_skills/capability.py` matches nothing), so the ClassVar's
  removal is a non-event here. `_run_context.py` gained `ctx.in_flight`, durable-unit event
  recording, and call-ordering for enqueued messages — all additive and specific to durable
  execution and realtime; `active_capability_ids` (what `_toolset.py`'s `require_loaded`
  reads) is untouched.

  **Harness `Skills` surface**: the only code change in `skills/` this window is
  `_capability.py`'s `_normalize_collection` (the `include`/`exclude` validator) now calling
  a newly-exported `normalize_skill_name` instead of inlining NFKC normalization, and
  `_loader.py` renaming its own private `_normalize_name` to that exported name — behavior-
  preserving, and neither symbol is one this package imports (it doesn't import from
  `_loader` at all, per the standing invariant). `Skills.__init__`'s overloads are
  byte-for-byte unchanged from `v2.77.0`: `directories` positional, `include`/`exclude`
  keyword-only, same defaults. This settles the "capability constructors in harness are now
  keyword-only except for their subject" line in the `v2.79.0` release notes for our
  purposes — `Skills` already matched that shape before this window, so there was nothing
  for it to change here. The `README.md` diff is wording/doc-only (clarifying the
  `list_skills`/`load_skill`/`read_skill_file` prose and a Mermaid style class), not a
  behavior change. `_toolset.py` and `__init__.py` have zero diff. Harness still does not
  load bundled files or resolve `${SKILL_DIR}` itself (no new code touching that), and still
  derives a skill's name from its directory the same way `packages.py`/`_parsing.py` mirror.

  **Version floor**: `requires-python` is unchanged (`>=3.11`) in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main`;
  this package's declared `>=3.10` still resolves correctly. No reason to move the floor.

  **Empirically verified, not just read**: `pip install -e ".[test,git,s3,dev]"` picked up
  `pydantic-ai-slim==2.79.0` / `pydantic-ai-harness==0.79.0` (latest); `pytest` — 359 passed;
  `pre-commit run --all-files` (ruff, ruff-format, mypy) — all green. Separately, in a clean
  venv at the declared floor (`pydantic-ai-harness[skills]==0.28.1`,
  `pydantic-ai-slim==2.38.0`): `pytest` — 357 passed, 2 skipped (the floor-gated skips the
  suite already has), 0 failed.

  Nothing in `v2.78.0`/`v2.79.0` touches the Agent Skills surface itself beyond the harness
  `skills/` diff above — the bulk of both releases is durable-execution (Hatchet backend,
  Lambda/Absurd/pgtask durable waits, `ctx.in_flight`), Pax/CLI, and model-provider work,
  none of which this package depends on or could use (out of scope per this routine's own
  list). No issue filed; nothing to act on.

## 2026-11-28

- **pydantic/pydantic-ai**: checked through `v2.77.0` (tagged 2026-11-27). Reviewed
  `v2.71.0`–`v2.77.0`. No `v2.72.0` tag exists on the repo (confirmed with `git ls-remote
  --tags`: the tag list jumps from `v2.71.0` straight to `v2.73.0`); not investigated
  further since nothing in this package's surface depends on it, and no `v1.x` backport
  landed in this window other than `v1.107.11`, which was skipped per this routine's scope.
  Also checked `main` at commit `e0e2ff9` (2026-11-28).
- **pydantic-ai-harness**: checked through PyPI `0.77.0` (shipped alongside `pydantic-ai`
  `v2.77.0`, confirmed by `pip show` in the latest test environment below). `skills/` diff
  `v2.71.0`→`main`: 4 files changed (`README.md`, `_capability.py`, `_loader.py`, new
  `_toolset.py`), read in full rather than skimmed — see verdict.
- **Verdict**: One behavior change worth recording, inherited rather than overridden, plus
  a policy clarification added to the routine itself — harness `v2.77.0` flipped
  `Skills.__init__`'s `missing_directories` default from `'error'` to `'skip'` (PR #10524,
  release notes: "Skill libraries and skills that are missing or unreadable are now
  skipped by default instead of failing the run... To keep the old failure behavior, pass
  `missing_directories='error'`"). Confirmed by diffing
  `src/pydantic_ai_harness/pydantic_ai_harness/skills/_capability.py` between `v2.76.0` and
  `v2.77.0` directly: every overload's default changed from `'error'` to `'skip'`, landing
  in the single commit in that range touching the file (`435f94c`, whose own commit message
  is unrelated — a monorepo squash artifact, not a mislabeled change; the diff itself is
  unambiguous).

  **Behavior change, inherited rather than pinned**: `SkillsCapability._build_harness_skills`
  constructs harness's `Skills(...)` without passing `missing_directories`, so it inherits
  whichever default the installed harness has. With the default now `'skip'`, a library
  path that does not exist, is not a directory, or is itself a skill package is skipped
  with a warning instead of failing the run. The initial pass at this entry pinned
  `missing_directories='error'` explicitly to preserve the old fail-fast behavior — on
  reflection, that was the wrong call: this package's stated policy is to inherit harness's
  behavior except where it actually breaks this package's own code, and a quieter failure
  mode for a misconfigured library path is harness's call to make, not something to
  override pre-emptively just because a test or a docs example assumed the old default.
  Reverted that pin; `tests/test_harness_compat.py::test_a_library_that_is_itself_a_skill_is_rejected`
  (previously hardcoded to expect `ValueError`) now asserts on whichever behavior is
  actually installed, via a new `HARNESS_SKIPS_MISSING_DIRECTORIES_BY_DEFAULT` flag in
  `tests/_harness.py` (reads `Skills.__init__`'s `missing_directories` parameter default
  directly, the same feature-detection style `_HARNESS_DISCOVERS_PER_RUN` already uses).
  Reproduced both ways: `pytest` against `pydantic-ai-harness==0.76.0` (one minor release
  before the flip, installed in its own clean venv) still takes the `pytest.raises` branch;
  the floor (`0.28.1`, which predates the `missing_directories` parameter entirely) also
  takes it, since a version without the parameter behaves as `'error'` unconditionally;
  `0.77.0` takes the `pytest.warns` branch. Added a new section
  to `.claude/commands/upstream-watch.md` ("Inherit harness's behavior, except where it
  breaks this package's code") spelling out this policy for future runs, so the next
  default-value change doesn't get re-litigated the same way.

  **New feature checked and ruled out, not acted on**: the same `skills/` diff adds
  "skills from files you didn't write" (PR #11837/#11839, landed `v2.75.0`): a `SKILL.md`
  below `'operator'` [authority](https://ai.pydantic.dev/workspaces/#workspace-authority)
  is now kept out of the model's instructions-based catalog entirely and offered instead
  through new `list_skills`/`load_skill` tools, so a skill a build pipeline didn't write
  can't impersonate the operator's own instructions. This sounded like it could silently
  change how `SkillsCapability`'s leaves reach the model — checked rather than assumed, by
  reading `Workspace.authority` (`pydantic_ai/workspaces/workspace.py`): a workspace's
  authority is `'operator'` unless wrapped in `AuthorityWorkspace`, and
  `_build_harness_skills` always constructs a bare `LocalWorkspaceBackend(Path.cwd())`
  (never wrapped), which `capability.py`'s own comment already documents as deliberately
  pointed at the local filesystem rather than at the run's actual workspace. So every skill
  this package discovers is always at `'operator'` authority, and the new untrusted-skill
  path is never reached — `_Skill.__init__` (the per-skill leaf `_harness_leaves` rebuilds)
  is otherwise unchanged in shape (`id`, `description`, `defer_loading`, `instructions`),
  confirmed by reading the diff directly rather than the PR title alone. Worth a future
  look only if this package ever lets a caller pass their own workspace instead of a fixed
  `LocalWorkspaceBackend`; no action now.

  **Everything else reviewed, no action**: `v2.77.0`'s other "Harness" bullet
  (`pydantic_ai_harness.temporal`/`.dbos`/`.prefect` import paths, `#14981`) and
  `ConversationStore` backend/rename work (`#10473`) are durable-execution and
  conversation-store surfaces this package doesn't touch (`grep` for `ConversationStore`,
  `temporal`, `dbos`, `prefect` in `pydantic_ai_skills/`: no matches). `v2.73.0`–`v2.76.0`
  carry no `Skills`/`Harness`-headed release-note items at all; the closest candidates in
  each were read and ruled out: `Agent.override`'s new `capabilities` parameter and
  `_override_root_capability` tuple shape (`v2.73.0`, `#12551`) is a private `Agent`-level
  context variable `SkillsCapability` doesn't read; `ComputerUse`/`CDPBrowser` (`v2.74.0`)
  and `RunContext.submit_output()`/`AnnounceWorkingDirectory` (`v2.75.0`) are unrelated
  capabilities and a new `RunContext` method this package doesn't call; `ToolUIVisibility`
  (`v2.76.0`, `#14645`) is a per-tool UI-adapter flag this package's tools don't set.

  **Private-symbol surface (`_function_schema`, `_griffe`, `_utils`,
  `GenerateToolJsonSchema`) — checked directly against `main`, not release notes**:
  `_griffe.py` has zero diff `v2.71.0`→`main` (`doc_descriptions`, fixed by the 2026-11-21
  entry, is untouched again). `_utils.py`'s `is_async_callable`/`run_in_executor` are
  untouched; its other changes (`get_function_type_hints` gaining an `include_keys`
  keyword, `enum_member_docstrings` returning `None` instead of `{}` when a class's source
  can't be read, from a notebook-cell fallback added in `v2.74.0`-area work) are both
  backward-compatible and neither symbol is one this package imports.
  `_function_schema.py`'s `function_schema()` keeps the exact signature this package calls
  with (`function, schema_generator, *, tool_name=None, takes_ctx=None,
  docstring_format='auto', require_parameter_descriptions=False, attribute_docstrings=True`,
  confirmed by reading the `def` line directly) — its diff is additive (`FunctionSchema`
  gained `json_parameter_serializers`/`json_kwargs_serializer`/`dump_json_parameters` for a
  `Json`-parameter feature this package's call sites don't use). `GenerateToolJsonSchema`
  (`pydantic_ai.tools`) still exists under the same import path; its only behavior change
  (`enum_schema` now warns and returns the plain schema, via a new
  `EnumDocstringsUnavailableWarning`, when an enum's source can't be read for
  `UseEnumMemberDocstrings`) is internal to a class this package passes as a default
  `schema_generator` without subclassing or calling its methods directly (confirmed by
  `grep`: `GenerateToolJsonSchema` appears in `types.py` only as the `gen = schema_generator
  or GenerateToolJsonSchema` default). `types.py`'s `TYPE_CHECKING`-only
  `_function_schema.DocstringFormat` re-export is still present in `tools.py` on `main`.
  `AbstractCapability.apply`/`visit_and_replace`/`get_toolset`,
  `AbstractToolset.get_toolset`/`for_run`, and `RunContext.active_capability_ids` all have
  zero diff `v2.71.0`→`main` (confirmed by `git diff` on
  `capabilities/abstract.py`/`toolsets/abstract.py`/`_run_context.py` and grepping each for
  the specific method names — no matches outside what's listed here).

  **Version floor**: no bump. `requires-python` is still `>=3.11` on both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main`
  (unchanged from the 2026-11-21 entry's check), and harness's own `pydantic-ai-slim` pin
  tracks its co-release as before.

  **Verified empirically**: `pytest` passes at latest (`pydantic-ai-harness[skills]==0.77.0`,
  `pydantic-ai-slim==2.77.0`: 359 passed in a clean venv) and at the declared floor
  (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`, installed fresh in a
  separate clean venv rather than downgraded in place: 357 passed, 2 skipped, matching the
  floor baseline the 2026-10-16 entry first recorded, minus the one test this entry's
  revert removed). `pre-commit run --all-files` (ruff, ruff-format, mypy) passes clean.

## 2026-11-21

- **pydantic/pydantic-ai**: checked through `v2.71.0` (tagged 2026-11-19). Reviewed
  `v2.69.0`–`v2.71.0` (no `v1.x` backport release appeared in this window; the
  `clai2-bleeding` pre-release tag was not re-checked, consistent with prior entries
  treating it as "Not a release"). Also checked `main` at commit `dee24df` (2026-11-20).
- **pydantic-ai-harness**: checked through PyPI `0.71.0` (shipped alongside `pydantic-ai`
  `v2.71.0`, confirmed by `pip show` in both test environments below).
- **Verdict**: One real, confirmed break, fixed with a small, surgical change —
  `doc_descriptions` gained a new required keyword-only parameter, `has_return_annotation`,
  in `v2.70.0` (harness 0.70.0), breaking the `@skill` decorator's docstring-description
  extraction. A second finding, a change to `Skills.for_run()`'s behavior when nothing is
  selected, landed in the same release but needed only a test update, not a source change.
  Everything else reviewed across `v2.69.0`–`v2.71.0` and `main` is either unrelated to this
  package's surface or purely additive with a safe default.

  **Confirmed break, fixed**: `pydantic_ai._griffe.doc_descriptions`'s signature changed
  from `(func, *, docstring_format)` to `(func, *, docstring_format, has_return_annotation:
  bool)` between `v2.69.0` and `v2.70.0` — confirmed by reading `_griffe.py` at both tags
  directly (zero diff `v2.68.0`→`v2.69.0`; the 169-line diff lands entirely in `v2.70.0`, as
  part of a larger rewrite of how Google-style Returns/Warnings sections are rendered into
  the main description — read in full, unrelated to anything else this package touches).
  `has_return_annotation` has no default, so `pydantic_ai_skills/types.py`'s call inside the
  `@skill` decorator (`doc_descriptions(f, docstring_format='auto')`, the "no `sig`
  parameter" branch of the `_DOC_DESCRIPTIONS_TAKES_SIG` feature-detection added for the
  2026-11-06 break) raised `TypeError: doc_descriptions() missing 1 required keyword-only
  argument: 'has_return_annotation'`. Reproduced directly: `pytest` against
  `pydantic-ai-slim==2.71.0` failed 5 tests (`test_skill_decorator_derives_name_and_
  description`, `test_skill_decorator_accepts_an_explicit_name`,
  `test_skill_decorator_attaches_resources_and_scripts`,
  `test_a_decorated_skill_reaches_the_capability` in `tests/test_programmatic_skills.py`,
  plus `test_for_run_returns_skills_itself_when_nothing_is_selected` in
  `tests/test_harness_compat.py`, the second finding below). Fixed with a second
  feature-detection flag, `_DOC_DESCRIPTIONS_TAKES_RETURN_ANNOTATION`, computing
  `has_return_annotation` the same way `_function_schema.function_schema` does at its own
  call site — `'return' in get_type_hints(original_func, include_extras=True)` — read
  directly from `_function_schema.py`'s `v2.71.0` source rather than guessed. The floor
  (`pydantic-ai-slim==2.38.0`) takes neither new parameter, so the pre-existing
  `_DOC_DESCRIPTIONS_TAKES_SIG` branch (oldest shape) and the plain two-argument call
  (the 2.65–2.69 shape) are both still reachable and still pass there (see Verified
  empirically below).

  **Non-actionable finding, checked by diffing source, not release notes**:
  `pydantic_ai_harness.skills._capability.Skills.for_run()` stopped returning `self`
  unchanged when nothing is selected (`v2.68.0`: `return CombinedCapability(offered) if
  offered else self`) and now always returns `CombinedCapability(offered)`, even when empty
  (`v2.70.0`, part of the same PR that added `read_files=True`/`read_skill_file`, #13678).
  `tests/test_harness_compat.py::test_for_run_returns_skills_itself_when_nothing_is_selected`
  pinned the old identity and failed. Verified by direct repro (`python -c`, not just reading
  the diff) that the practical effect is unchanged: both `self` (old) and
  `CombinedCapability([])` (new) yield zero leaves from `.apply()`, which is the only thing
  `SkillsCapability._harness_leaves` reads — `self` is a bare `AbstractCapability` whose
  un-overridden `apply()` visits itself, filtered out by `_harness_leaves`'s
  `isinstance(leaf, Skills)` check; `CombinedCapability([])` has no `defer_loading` set, so
  its `apply()` visits nothing at all. No source change needed. The test was renamed to
  `test_for_run_returns_no_leaves_when_nothing_is_selected`; it now asserts
  `harness_leaves(library, include=[]) == []`, reusing `tests/_harness.py`'s existing
  `harness_leaves` helper (which already filters out a bare `Skills` leaf the same way
  `_harness_leaves` does), rather than asserting on the raw, harness-version-dependent
  `for_run()`/`apply()` shape directly. The first version of this fix asserted on the raw
  shape with a local `leaves_of()` helper that does *not* filter `Skills` leaves, which is
  correct against latest (`harness==0.71.0`, where `for_run` returns an empty
  `CombinedCapability`) but wrong against CI's `Test (Python 3.10, deps latest)` job, which
  resolves `pydantic-ai-harness==0.54.0` / `pydantic-ai-slim==2.54.0` (the newest release
  pair that still supports Python 3.10, since 2.55+ requires Python >=3.11) — pre-0.70
  harness, where `for_run` still returns `self` directly and `leaves_of(self)` is `[self]`,
  not `[]`. CI caught this; reproduced locally in a clean venv pinned to that exact pair
  before fixing it, see Verified empirically below.

  **The larger #13678 feature, checked for overlap with this package's own file tools**:
  `Skills(read_files=True)` is new in `v2.70.0` and gives the model a `read_skill_file` tool
  plus `${SKILL_DIR}`/`${CLAUDE_SKILL_DIR}` substitution in the body — exactly the kind of
  change this routine's instructions flag as needing care, since it's the gap this package
  fills. Confirmed non-conflicting: `SkillsCapability._build_harness_skills` never passes
  `read_files=True` to `Skills(...)` (grepped every `Skills(` call site in `capability.py`,
  zero matches for `read_files`), so no `read_skill_file` tool is added by harness today. The
  placeholder substitution is also confirmed inert for this package's own usage: harness's
  new substitution reads `source.workspace is None` to decide `in_run_workspace` (and
  therefore whether to substitute), and `_build_harness_skills` always passes
  `workspace=LocalWorkspaceBackend(Path.cwd())` when `_HARNESS_DISCOVERS_PER_RUN` (harness
  >= 0.52, true for every harness release new enough to carry this feature) — so
  `source.workspace is not None` always, `in_run_workspace` is always `False`, and harness
  leaves `${SKILL_DIR}`/`${CLAUDE_SKILL_DIR}` untouched exactly as before, for this package.
  `tests/test_harness_compat.py::test_skill_dir_placeholders_are_left_in_place` still passes
  unchanged, confirming this empirically rather than just by reading the branch. Harness's
  `read_skill_file` is strictly narrower than this package's own `read_skill_resource`/
  `run_skill_script` (text files only, no scripts, no registries, no custom executors) and is
  opt-in, so adopting it would not be a net improvement; no action taken, noted here so a
  future run doesn't re-triage the same PR.

  **Harness `skills/` surface otherwise**: `skills/README.md` also documents the new
  (optional, non-default) `when_to_use` frontmatter field, appended to the catalog
  description — `grep -rn when_to_use pydantic_ai_skills/ tests/ docs/` finds nothing in this
  package, since neither `_parsing.py` nor `packages.py` parses or validates frontmatter
  fields beyond `name`; harness owns this entirely. `skills/_capability.py` and
  `skills/_loader.py` have zero diff between `v2.70.0` (where #13678 landed) and `v2.71.0`,
  and zero diff again `v2.71.0`→`main` (confirmed by `git diff --stat`) — the feature is
  fully settled in a tagged release, not still moving on `main`.

  **Other private-symbol surface, checked by diffing source directly, not release notes**:
  - `_function_schema.py`: the `function_schema()` call site that now passes
    `has_return_annotation='return' in type_hints` to `doc_descriptions` is the only use of
    the new parameter; `function_schema()`'s own signature (`function, schema_generator, *,
    tool_name, takes_ctx, docstring_format, require_parameter_descriptions`) is unchanged
    across `v2.69.0`–`v2.71.0`, matching every call site in `types.py`.
  - `_utils.py`: `v2.68.0`→`v2.71.0` touches `get_function_type_hints` (new `include_keys`
    parameter, additive with a default), `_mapped_json_subschemas` (renamed/moved to
    `_json_schema_keywords.iter_subschemas`), and adds `has_yaml_structured_suffix` —
    `grep`ping the full diff for `is_async_callable`/`run_in_executor`, this package's only
    two imports from this module, finds zero matches; both still exist at `main` (confirmed
    by reading their definitions directly).
  - `_griffe.py`: see the confirmed break above; nothing further.
  - `capabilities/abstract.py`: 117-line diff `v2.68.0`→`v2.71.0`, entirely in #13812's fix
    ("the active-capability set is no longer rebuilt for every deferred capability on every
    hook") — an internal performance fix to how `active_capability_ids` is cached, not to its
    public shape; `_toolset.py`'s `require_loaded` gate still reads
    `ctx.active_capability_ids` as a plain collection, confirmed unaffected by the full suite
    passing.
  - `toolsets/abstract.py`: zero diff, `v2.68.0` through `main`.
  - `_run_context.py`: 95-line diff `v2.68.0`→`v2.71.0` (the `RunContext.dequeue()`/
    `set_enqueue_priority()` addition already noted in the 2026-11-14 entry, plus a docstring
    wording update); one further one-line change on `main` (a `# noqa: TID251` comment on an
    unrelated `asyncio.Event` list). `active_capability_ids` does not appear in either diff.
  - `tools.py`: 37-line diff, re-exporting a couple of new names (`DeferredToolKind` already
    noted in a prior entry); `GenerateToolJsonSchema` itself has no diff anywhere in this
    range.

  **Version floor and Python support**: `requires-python` is still `>=3.11` in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main` —
  unchanged from every prior entry. No floor-related concern; no floor bump needed.

  **Verified empirically**: `pytest` — before the fix, 354 passed / 5 failed at latest
  (`pydantic-ai-harness==0.71.0`, `pydantic-ai-slim==2.71.0`, via the session's normal `pip
  install -e ".[test,git,s3,dev]"`), confirming the break; after the fix, 359 passed at
  latest, 357 passed + 2 skipped at the declared floor (`pydantic-ai-harness[skills]==
  0.28.1`, `pydantic-ai-slim==2.38.0`, installed fresh into a clean `venv` per this routine's
  own warning against downgrading in place) — identical pass counts to every prior entry
  back to 2026-10-16, confirming nothing regressed at either end of the supported range —
  and 359 passed at `pydantic-ai-harness==0.54.0`/`pydantic-ai-slim==2.54.0` in a third clean
  `venv`, matching exactly what CI's `Test (Python 3.10, deps latest)` job resolves, which is
  what caught the first version of the `test_harness_compat.py` fix being wrong for that
  older harness shape (see the finding above). `pre-commit run --all-files` (ruff,
  ruff-format, mypy) is clean at latest. Both tripwire tests
  (`tests/test_pydantic_ai_compat.py`, `tests/test_harness_compat.py`) pass after the fix —
  `test_pydantic_ai_compat.py` needed no change, since it only checks importability and every
  symbol it pins still imports; `test_harness_compat.py` needed the rename/assertion update
  described above, corrected once after CI caught the first attempt.

## 2026-11-14

- **pydantic/pydantic-ai**: checked through `v2.68.0` (published 2026-11-12). Reviewed
  `v2.67.0`–`v2.68.0` (no `v1.x` backport release appeared in this window; the
  `clai2-bleeding` pre-release tag was re-checked and its notes still say "Sdists rebuilt
  from `main` for `/update` on the CLAI `bleeding` channel. Not a release."). Also checked
  `main` at commit `fb64b41` (2026-11-13) — one day past `v2.68.0`.
- **pydantic-ai-harness**: checked through PyPI `0.68.0` (shipped alongside `pydantic-ai`
  `v2.68.0`, confirmed by `pip show` in both test environments below).
- **Verdict**: No action needed. Everything reviewed across `v2.67.0`–`v2.68.0` and `main`
  is either purely additive with a safe default, an internal refactor with no behavioral
  change, or outside this package's surface.

  **Harness `skills/` surface**: `skills/_capability.py` has **zero diff** between
  `v2.66.0` (last week's checked-through tag) and `v2.68.0`, and zero diff again between
  `v2.68.0` and `main` — confirmed by `git diff --stat`, not inferred from release notes.
  `Skills.__init__`'s parameters are therefore unchanged. `skills/_loader.py` has a 44-line
  diff between `v2.66.0` and `v2.68.0`: this is the exact pure refactor the 2026-11-06 entry
  already found on `main` as an unreleased diff (extracting `_skip_non_library()`/
  `_read_skill()` helper functions out of `_libraries()`/`load_skill_libraries()`) — now
  landed in a tagged release, confirmed byte-for-byte identical in behavior by reading the
  diff directly (same branches, same `SkippedSkill`/`ValueError` construction, just moved
  into named helpers). `skills/README.md` changed twice: `v2.66.0`→`v2.68.0` adds a "Ship
  skills with your application" section documenting the existing per-library `workspace=`
  pattern (`LocalWorkspaceBackend` rooted at the application's own files, no code change —
  `_capability.py`'s zero diff confirms this is new prose for old behavior) plus a pointer to
  harness's own Markdown-file/database-backed capability docs for non-`SKILL.md` instruction
  sources; `v2.68.0`→`main` only swaps a static SVG diagram for an equivalent Mermaid
  flowchart. Neither is a behavior change `SkillsCapability` needs to track.

  **Private-symbol surface, checked by diffing source directly, not release notes**:
  - `_griffe.py`: the only change between `v2.66.0` and `v2.68.0` extracts a `_parser_options()`
    helper out of `doc_descriptions()`'s body (same `GoogleOptions`/`NumpyOptions`/
    `SphinxOptions` construction, now in a `match` statement) — confirmed by reading the full
    diff. `doc_descriptions`'s signature, `(func, *, docstring_format)`, and its
    `TYPE_CHECKING`-gated `DocstringFormat` re-export, are both still present on `v2.68.0`,
    confirmed by reading the file directly — this is the shape last week's fix
    (`_DOC_DESCRIPTIONS_TAKES_SIG` feature detection in `types.py`) already handles. Zero diff
    between `v2.68.0` and `main`.
  - `_utils.py`: `v2.66.0`→`v2.68.0`'s 227-line diff adds `_TemporalGroupsContext`,
    `_mapped_json_subschemas`, and `_rename_shared_defs_with_renamed_refs` — all new
    functions/classes, confirmed by `grep`ping the diff for `^[+-]def \|^[+-]class `. Neither
    `is_async_callable` nor `run_in_executor` appears anywhere in the diff (confirmed by
    `grep`ping their names directly in the diff output, not just their definitions) — this
    package's only two imports from this module are untouched. `main` adds one further
    function, `host_derived_id()` (shared by `MCPToolset`/`MCP` for deriving an id from a
    URL's hostname) — also unrelated.
  - `_function_schema.py`: `v2.66.0`→`v2.68.0` adds `FunctionSchema.revalidate()` (a new
    method for re-validating already-validated args after a serialization round-trip) and
    refactors `function_schema()`'s parameter-processing loop into `_FunctionSchemaContext`/
    `_add_parameter()`/`_add_field()` helpers — confirmed by reading the diff in full:
    `function_schema()`'s own signature (`function, schema_generator, *, tool_name,
    takes_ctx, docstring_format, require_parameter_descriptions`) is unchanged, matching all
    four call sites in `types.py` exactly (verified by reading each call site, which only
    passes `schema_generator`/`takes_ctx`/`docstring_format`/`require_parameter_descriptions`
    as keywords). `main` carries this further: `single_field_name` moves from a computed
    `@property` to a stored field on `FunctionSchema` (populated by a 4-tuple-returning
    `_build_schema()`, up from 3), and `revalidate`/`_Revalidated` support it. Both are
    unreleased-as-of-`main` and private helpers this package never touches — confirmed by
    `grep -rn 'single_field_name\|single_arg_name\|_build_schema\|FunctionSchema('
    pydantic_ai_skills/ tests/`, zero matches. The four `FunctionSchema` attributes this
    package actually reads (`.description`, `.takes_ctx`, and `.call()` via
    `SkillResource`/`SkillScript`'s `function_schema.call(args, ctx)`) are untouched in every
    diff read above.
  - `tools.py`: one-line addition, re-exporting `DeferredToolKind` from `_deferred` (unrelated
    deferred-tool-kind feature). `GenerateToolJsonSchema` itself has no diff anywhere in this
    range.
  - `capabilities/abstract.py`: `v2.66.0`→`v2.68.0` adds `_durable_operations_need_id:
    ClassVar[bool] = True` (default preserves existing behavior; `SkillsCapability` doesn't
    set it). `v2.68.0`→`main` adds a private `_get_default_run_id_for_inputs()` hook with a
    safe default implementation that just calls the existing `get_default_run_id()` —
    `SkillsCapability` overrides neither, confirmed by the same `grep` the 2026-11-06 entry
    already ran for the sibling `_default_run_id`/`_default_conversation_id` hooks.
  - `toolsets/abstract.py`: zero diff, `v2.66.0` through `main`.
  - `_run_context.py`: `v2.66.0`→`v2.68.0`'s 79-line diff adds `RunContext.dequeue()` and
    `RunContext.set_enqueue_priority()` (the `#12345` feature from `v2.67.0`'s release notes)
    plus a docstring wording update to `load_capability()`'s error message — `grep`ping the
    diff for `active_capability_ids`, the one `RunContext` member `_toolset.py`'s
    `require_loaded` gate reads, finds zero matches; confirmed unchanged. Zero diff
    `v2.68.0`→`main`.

  **Harness release-note items checked by name and found unrelated**: `v2.68.0`'s
  Compatibility Notes list several harness renames (`num_results`→`max_results`,
  `max_duration_secs`→`max_duration_seconds` in `#13075`; `CapabilityEvent` field renames in
  `#13068`/`#13065`; the new `RefineOutput` capability in `#13120`) and `v2.67.0` adds
  `KeenableSearch` and a `ConversationStore`-backed `conversation_store` feature — `grep -rn
  'num_results\|max_duration_secs\|CapabilityEvent\|RefineOutput\|ConversationStore\|
  KeenableSearch' pydantic_ai_skills/ tests/ docs/` finds nothing; none of these are capabilities
  or fields this package wraps or reads. `v2.67.0`'s `RepoContext` changes (#11691, #11699)
  are the `AGENTS.md`/`CLAUDE.md` instruction-file capability, the same unrelated capability
  the 2026-11-06 entry's `#12044` finding already distinguished from `skills/`.

  **Version floor and Python support**: `requires-python` is still `>=3.11` in both
  `pydantic_ai_slim/pyproject.toml` and `src/pydantic_ai_harness/pyproject.toml` on `main` —
  unchanged from every prior entry. No floor-related concern; no floor bump needed.

  **Verified empirically**: `pytest` — 359 passed at latest (`pydantic-ai-harness==0.68.0`,
  `pydantic-ai-slim==2.68.0`, resolved by the session's normal `pip install
  -e ".[test,git,s3,dev]"`) and 357 passed + 2 skipped at the declared floor
  (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`, installed fresh into a
  clean `venv` per this routine's own warning against downgrading in place) — identical pass
  counts to every prior entry back to 2026-10-16, confirming nothing regressed at either end
  of the supported range. `pre-commit run --all-files` (ruff, ruff-format, mypy) is clean at
  latest — covering the one risk (the `TYPE_CHECKING`-only `DocstringFormat` re-export)
  `pytest` alone can't catch. Both tripwire tests (`tests/test_pydantic_ai_compat.py`,
  `tests/test_harness_compat.py`) pass unchanged — neither needed updating, since nothing
  they pin moved. No floor bump needed; no source change needed.

## 2026-11-06

- **pydantic/pydantic-ai**: checked through `v2.66.0` (published 2026-11-04). Reviewed
  `v2.64.0`–`v2.66.0` (`v1.107.10`, the `v1.x` backport release in this window, was
  skipped — not a supported configuration per `pyproject.toml`'s `pydantic-ai-slim>=2.38`
  floor; the `clai2-bleeding` pre-release tag still says "Not a release"). Also checked
  `main` at commit `c833840` (2026-11-06).
- **pydantic-ai-harness**: checked through PyPI `0.66.0` (shipped alongside `pydantic-ai`
  `v2.66.0`, confirmed by `pip show` in both test environments below). Harness's
  `skills/_capability.py` and `skills/_loader.py` changed again in this range (114 and 22
  lines respectively, between `v2.63.0` and `v2.66.0`) — see the non-actionable findings
  below for what changed. `skills/README.md` also changed (35 lines, docs only).
- **Verdict**: One real, confirmed break in this package's own code, fixed with a small,
  surgical change — `doc_descriptions`'s signature lost a positional parameter this
  package passed. Everything else reviewed across `v2.64.0`–`v2.66.0` and `main` is either
  unrelated to this package's surface or purely additive with a safe default.

  **The break**: `pydantic-ai` `v2.65.0`'s Bug Fixes list `#10035` ("Reads tool parameter
  descriptions from `Keyword Args` and `Other Parameters` docstring sections") and
  `#12126` ("Keeps `*args` and `**kwargs` docstring descriptions on tool parameters").
  Verified by diffing the actual source rather than the title alone: `git diff v2.63.0
  v2.66.0 -- pydantic_ai_slim/pydantic_ai/_griffe.py` shows `doc_descriptions` dropped its
  second positional parameter, `sig: Signature` (the `cast(GriffeObject, sig)`/`parent=`
  workaround it existed for, linked to a griffe issue in a now-removed comment, is gone
  too). The change happened between `v2.64.0` and `v2.65.0`, confirmed by `git show
  <tag>:pydantic_ai_slim/pydantic_ai/_griffe.py | grep 'sig: Signature'` across all four
  tags: present in `v2.63.0`/`v2.64.0`, absent from `v2.65.0`/`v2.66.0`. New signature:
  `doc_descriptions(func, *, docstring_format)`.

  This package's own `types.py` calls this private symbol directly (the one case AGENTS.md
  and this routine's own notes call out — `_function_schema.function_schema()`'s *internal*
  call to `doc_descriptions` was updated by the same pydantic-ai release that changed it, so
  only *our* direct call site breaks): `@skill`'s decorator, used when no explicit
  `description` is given, called `doc_descriptions(f, get_signature(f),
  docstring_format='auto')`. Reproduced empirically, not just read off the diff: with the
  fix reverted (`git stash`) and `pydantic-ai-slim==2.66.0`/`pydantic-ai-harness==0.66.0`
  installed, `@skill` on any function without an explicit `description` raised `TypeError:
  doc_descriptions() takes 1 positional argument but 2 positional arguments (and 1
  keyword-only argument) were given` — caught by the existing
  `tests/test_programmatic_skills.py::test_skill_decorator_derives_name_and_description`
  test, which already exercises exactly this path (no new test needed; the regression
  coverage already existed, it just hadn't been run against `>=2.65` before now).

  **The fix**: `pydantic_ai_skills/types.py` now detects which shape is installed with
  `_DOC_DESCRIPTIONS_TAKES_SIG = 'sig' in get_signature(doc_descriptions).parameters` at
  import time, the same `inspect.signature(...).parameters` feature-detection pattern
  `capability.py`'s `_HARNESS_DISCOVERS_PER_RUN` already uses, and branches at the one call
  site — calling with `get_signature(f)` positionally when the installed pydantic-ai still
  takes it, and without it otherwise. This keeps the declared floor
  (`pydantic-ai-slim>=2.38`) working rather than raising it, per this routine's own
  preference for feature detection over a floor bump. `tests/test_pydantic_ai_compat.py`
  did not need updating: it only pins that `doc_descriptions` *imports*, which stayed true
  throughout — the break was in the call shape, not the import, so that tripwire correctly
  did not fire here; the real tripwire was the existing behavioral test above.

  **Everything else reviewed and found not actionable:**

  - **Harness's `scanner=` feature kept evolving, still invisible to this package.** The
    2026-10-30 entry already found `Skills(scanner: ArtifactScanner | None = None)` shipped
    in harness `0.63.0` and is not called by `SkillsCapability`. Between `v2.63.0` and
    `v2.66.0` it gained a `Skills.from_spec()` classmethod (for agent-spec construction,
    which this package doesn't call), an OpenTelemetry `record_flagged()` tracing hook when
    a skill is flagged, and a reordering of the scan-vs-duplicate-name logic in `_load()` so
    a flagged skill's name can't be silently reclaimed by an unscanned duplicate — all
    internal to harness's own `_load()`, none of it changing `Skills.__init__`'s existing
    parameters or `Skills.apply()`'s/`for_run()`'s leaf shape. `grep -rn
    'ArtifactScanner\|SkippedSkill\|SkipReason'` across `pydantic_ai_skills/` and `tests/`
    still finds nothing, confirming `SkillsCapability._build_harness_skills` still
    constructs `Skills(...)` without a `scanner=` keyword. On `main`, `skills/_loader.py`
    has a further 44-line diff past `v2.66.0`, but it is a pure internal refactor
    (extracting `_skip_non_library()`/`_read_skill()` helper functions out of
    `_libraries()`/`load_skill_libraries()` with identical behavior) — confirmed by reading
    the diff directly, not inferred. The design question the 2026-10-30 entry raised
    (whether to expose `scanner=` here, and that it wouldn't cover the bundled
    `references/`/`scripts/` files this package serves) is unchanged and still left for a
    human to decide, not this routine.

  - **A namesake, not a collision**: `pydantic-ai` `v2.66.0` adds `#11841` ("Add
    `OpenSandbox` for self-hosted agent workspaces") — `pydantic_ai_harness.OpenSandbox`
    and `OpenSandboxBackend`, a Docker/Kubernetes-hosted sandbox workspace provider for
    harness's `Coder`/`Shell`/`FileSystem` capabilities
    (`src/pydantic_ai_harness/pydantic_ai_harness/opensandbox_sandbox/`), confirmed via the
    PR page rather than the title alone. This package already has its own
    `OpenSandboxScriptExecutor` in
    [pydantic_ai_skills/sandboxes/opensandbox.py](../pydantic_ai_skills/sandboxes/opensandbox.py),
    which wraps the unrelated third-party `opensandbox` PyPI package
    (opensandbox-group/OpenSandbox) to run skill scripts in a container — same project name,
    different package, different author, no code relationship (this package doesn't import
    anything from `pydantic_ai_harness.opensandbox_sandbox`). Same category as the
    `prefixed`/`renamed` naming collision the 2026-10-16 entry noted between this package's
    registry-composition wrappers and pydantic-ai's toolset methods of the same name — worth
    recording so a future run doesn't mistake one for the other, no action needed.

  - **`AbstractCapability`/`AbstractToolset`/`RunContext` changes are all elsewhere.**
    `capabilities/abstract.py`'s 124-line diff (`v2.63.0`→`v2.66.0`) and `_run_context.py`'s
    63-line diff are entirely the new `ModelFallback` capability
    (`#9348`/`#11679`/`#11330`/`#12039`, a per-attempt `prepare_model_request` hook and
    `RetryModelRequest`) and `RunContext.load_capability()` (`#10090`, loading a deferred
    capability from code instead of only via the model's `load_capability` tool) plus an
    internal `_dispatched_tool_name` field supporting it. Confirmed by `grep`ping the diff
    for `def apply\|def visit_and_replace\|def get_toolset` directly: zero matches — the
    three hooks `SkillsCapability` overrides, and the AGENTS.md invariants built on them,
    are untouched. `_run_context.py`'s `active_capability_ids` property — the only
    `RunContext` member `_toolset.py`'s `require_loaded` gate reads — has zero diff,
    confirmed directly rather than assumed from the `loaded_capability_ids` docstring
    wording change nearby. `toolsets/abstract.py`'s only change removes a private
    `_appends_instructions_by_default` property (realtime/deferred-capability instruction
    bookkeeping); `grep` confirms nothing in `pydantic_ai_skills/` overrides or calls it.
    `RunContext.load_capability()` is a genuine new capability this package *could* use to
    load a skill from code instead of waiting for the model to call `load_capability` — but
    that's new surface, not a fix, so it's left for a human to consider rather than bundled
    here, same as the `scanner=` and `missing_directories`/`duplicate_names` findings in
    prior entries.

  - **`RepoContext`'s symlink fix is a different capability.** `v2.66.0`'s `#12044`
    ("`RepoContext` no longer follows symlinks out of the working directory") sounded close
    to this package's own path-traversal/symlink conventions on title alone, so it was read
    via the PR's file list rather than assumed: it touches only
    `src/pydantic_ai_harness/pydantic_ai_harness/repo_context/` (the `AGENTS.md`/`CLAUDE.md`
    instruction-file capability), unrelated to `skills/` or to anything this package indexes
    or stages. No action, and no regression risk to this package's own symlink checks in
    `registries/`/`sandboxes/_staging.py`, which are independent code.

  - **The ten security advisories in `v2.66.0` don't reach this package's surface.**
    Checked each by name against what this package imports: the `web_fetch`/private-key
    redaction/secret-exfiltration/DNS-allowlist/MCP-credential fixes are in capabilities and
    tools this package doesn't wrap (confirmed by `grep`: no match for `web_fetch`,
    `redact`, or `MCP` anywhere in `pydantic_ai_skills/`). The two schema-related ones —
    "Exponential tool-schema expansion for models requiring inlined schemas" and
    "Exponential `$ref` resolution in decision models" — sounded closest to
    `_function_schema.function_schema()`/`GenerateToolJsonSchema`, which this package calls
    directly, so they were checked against the diff rather than dismissed on description
    alone: `_function_schema.py`'s only change in the whole `v2.63.0`–`v2.66.0` range is the
    one-line `doc_descriptions` call site above (confirmed by the full diff shown earlier),
    and `tools.py`'s only change is a docstring example rewrite
    (`turn_on_strict_if_openai`→`turn_on_strict_if_supported`, unrelated to
    `GenerateToolJsonSchema`'s own definition). Both ReDoS fixes are in provider-specific
    schema transformers and decision-model `$ref` handling this package's own schema
    generation path doesn't go through.

  - **Checked `main`'s unreleased private-symbol diff, not just the tagged releases.**
    `_function_schema.py` (186 lines) and `_utils.py` (227 lines) both have substantial
    unreleased diffs past `v2.66.0`. Rather than treat that as a finding, the actual public
    shapes this package depends on were read directly from `main`'s source: `function_schema(function,
    schema_generator, *, tool_name=None, takes_ctx=None, docstring_format='auto',
    require_parameter_descriptions=False)` and `class FunctionSchema` both still exist with
    the same names, and `function_schema`'s keyword parameters still match this package's
    four call sites in `types.py` exactly (`schema_generator`, `takes_ctx`,
    `docstring_format`, `require_parameter_descriptions`, all as keywords — confirmed by
    reading each call site). `is_async_callable`/`run_in_executor` keep their existing
    signatures in `_utils.py` on `main` too (`run_in_executor`'s internal body changed to
    relay exceptions through an outcome tuple rather than letting the worker thread raise
    directly, but its call signature — `func, *args, **kwargs` — is unchanged, and this
    package only calls it that way). `doc_descriptions` on `main` already matches the fixed
    `v2.65.0`+ shape this entry's fix now handles. Harness's `skills/_loader.py` diff on
    `main` is the pure refactor noted above. **This diff was read, not executed**: this
    session's sandbox denied installing editable packages from the cloned `pydantic-ai`
    checkout (a restriction on installing code from an untrusted clone, not specific to this
    task), so `main` was verified by reading its source directly rather than by running
    `pytest` against it — a future run with that restriction lifted should still run the
    suite against `main` per this routine's own guidance.

  **Verified empirically**: `pytest` — 359 passed at latest (`pydantic-ai-harness==0.66.0`,
  `pydantic-ai-slim==2.66.0`, resolved by the session's normal `pip install
  -e ".[test,git,s3,dev]"`) and 357 passed + 2 skipped at the declared floor
  (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`, installed fresh into a
  clean `venv` per this routine's own warning against downgrading in place) — identical pass
  counts to every prior entry back to 2026-10-16, confirming the fix restores parity rather
  than changing behavior at either end of the supported range, and confirming (by reverting
  the fix locally and re-running, see above) that the fix is what makes latest pass rather
  than something else. `pre-commit run --all-files` (ruff, ruff-format, mypy) is clean at
  latest. `tests/test_pydantic_ai_compat.py` and `tests/test_harness_compat.py` both pass
  unchanged. No floor bump needed.

## 2026-10-30

- **pydantic/pydantic-ai**: checked through `v2.63.0` (published 2026-10-27). Reviewed
  `v2.61.0`–`v2.63.0` (no `v1.x` backport or pre-release tags appeared in this range).
  Also checked `main` at commit `fb04437` (2026-10-30), i.e. the day's unreleased tip —
  nothing under `pydantic_ai_slim/pydantic_ai/_function_schema.py`, `_griffe.py`,
  `_utils.py`, or `src/pydantic_ai_harness/pydantic_ai_harness/skills/` differs between
  `v2.63.0` and `main`, so `main` carries nothing beyond what `v2.63.0` already ships on
  the surfaces this routine tracks.
- **pydantic-ai-harness**: checked through PyPI `0.63.0` (shipped alongside `pydantic-ai`
  `v2.63.0`, confirmed by `pip show` in both test environments below). Harness's
  `skills/_capability.py` and `skills/_loader.py` **did change** in this range (see
  below); `skills/_loader.py`'s diff is 7 lines (a new `SkipReason` literal and a new
  `SkippedSkill.scan` field), `_capability.py`'s is ~110 lines (a new `scanner=` feature).
  `gh api repos/pydantic/pydantic-ai-harness/releases` was not queried — per the
  2026-10-16 entry's finding, that repo only returns the frozen pre-archive history.
- **Verdict**: No code change needed in `pydantic_ai_skills/`. One new upstream feature
  is worth a human's attention for a *future* PR, documented below rather than
  implemented now; everything else across `v2.61.0`–`v2.63.0` is either unrelated to this
  package's surface or purely additive with a safe default.

  **The one finding worth a closer look**: harness `Skills.__init__` gained a new
  keyword-only `scanner: ArtifactScanner | None = None` parameter (added in the same
  harness release as `pydantic-ai` `v2.63.0`; confirmed by diffing
  `skills/_capability.py` between `v2.60.0` and `main` directly, not from a changelog
  entry — the harness `skills/README.md` diff documents it under a new "Scan skills
  before loading them" section). When set, `Skills` runs each skill's description and
  body through `pydantic_ai_harness.artifact_scanning.ArtifactScanner` before offering it
  to the model, and a flagged skill is left out of the catalog with a `UserWarning` and a
  `SkippedSkill(reason='flagged', scan=...)` entry — never raises. This is purely
  additive and backward compatible: the default is `None` (unscanned, today's behavior),
  the new `SkippedSkill.scan` field defaults to `None`, and the new `'flagged'`
  `SkipReason` literal is additive to the existing `Literal` type. Confirmed
  `SkillsCapability._build_harness_skills` constructs `Skills(...)` without a `scanner=`
  keyword and without touching `SkippedSkill`/`SkipReason` at all (`grep -rn
  'SkippedSkill\|SkipReason' pydantic_ai_skills/ tests/` finds nothing) — the new
  parameter and fields are invisible to this package as it stands, and `pytest` below
  confirms nothing broke.

  **Why this isn't implemented now rather than just noted**: this package's own
  `docs/security.md` is built around exactly the threat `scanner=` targets — content
  pulled from a Git or S3 registry that is not the caller's own code. Threading a
  `scanner` parameter through `SkillsCapability.__init__` to `Skills(...)` (with
  `inspect.signature` feature-detection the same way `_HARNESS_DISCOVERS_PER_RUN` already
  gates the `workspace=` parameter, since the floor harness `0.28.1` predates this
  feature) would be a small, mechanically obvious patch. But *where* to scan is a design
  question this routine shouldn't decide on its own: harness's `scanner=` only covers
  `SKILL.md` description/body text read through `Skills` itself — it does not reach the
  bundled `references/`/`scripts/` files this package indexes and serves through
  `read_skill_resource`/`run_skill_script`, which are exactly the files a malicious
  registry entry would most want executed. Exposing `scanner=` here without covering that
  gap could read as "scanning is handled," when the larger attack surface this package
  adds on top of harness would stay unscanned. That's a product decision for a human,
  not a mechanical compatibility fix — flagging it here rather than opening a PR for it.

  **Everything else reviewed and found not actionable** (title- and PR-page-level review
  across all three releases' Compatibility Notes, Features, and Bug Fixes sections; none
  of the following touches `AbstractCapability.apply`/`visit_and_replace`/`get_toolset`,
  `AbstractToolset`, `RunContext.active_capability_ids`, or the private-symbol surface
  this package imports):

  - `v2.63.0` `#10321` ("A deferred `CombinedCapability` loads as one capability") sounds
    closest to home — `CombinedCapability` is the class `AGENTS.md`'s `get_toolset()`
    invariant names. Read the PR in full: it adds opt-in grouping behavior to
    `CombinedCapability(..., defer_loading=True)` specifically — a container whose
    *members* stay hidden until the model loads the *group's own* `id`. Confirmed
    `SkillsCapability` does not subclass `CombinedCapability` at all (it subclasses
    `AbstractCapability` directly and implements its own `apply`/`visit_and_replace`/
    `get_toolset`, per `pydantic_ai_skills/capability.py`), and does not set
    `defer_loading=True` on itself as a container — only on each individual skill leaf,
    which was already true before this PR and is a different mechanism (each skill is
    its own always-visible, individually-deferred capability, not a member of a group
    whose tools stay hidden together). `_default_run_id`/`_default_conversation_id`/
    `_run_clock`/`_run_start_time` were also renamed to public
    `get_default_run_id`/`get_default_conversation_id`/`get_run_clock`/
    `get_run_start_time` in the same `abstract.py` diff (unrelated durable-execution
    hooks); `grep` confirms `pydantic_ai_skills/` overrides none of them.
  - `v2.63.0` `#11641` ("Harness `LLMReminder` defaults to `interval=10`") and the rest of
    harness's own changes in this range are in `_capability.py`'s `scanner=` addition
    (above) and `_loader.py`'s matching `SkippedSkill.scan` field — no other harness
    `skills/` behavior changed. `Skills.__init__`'s existing parameters
    (`directories`, `include`, `exclude`, `missing_directories`, `duplicate_names`,
    `unknown_names`, `workspace`) are unchanged; it also gained a `from_spec` classmethod
    for agent-spec construction, which this package does not call.
  - `v2.62.0`'s batch-API, durable-execution, and compaction features (`#10672`, `#7329`,
    `#11422`, `#11432`, `#10893`) and `v2.61.0`'s citation/guardrail/sandbox work are all
    in areas this routine's scope notes already exclude (model providers, durable
    engines, `Shell`/sandboxes beyond what harness's `Skills` itself uses, realtime).
  - The private-symbol surface is unchanged: `diff`ing `_function_schema.py` and
    `_griffe.py` between `v2.60.0` and `main` (`fb04437`) is empty for both, and the
    `_utils.py` diff touches neither `is_async_callable` nor `run_in_executor`'s bodies
    (confirmed by `git diff` scoped to those files, not a changelog search).
  - `requires-python` is still `>=3.11` in both `pydantic_ai_slim/pyproject.toml` and
    `src/pydantic_ai_harness/pyproject.toml` on `main` — unchanged from last week, no
    floor-related Python-version concern.

  **Verified empirically**: `pytest` — 359 passed at latest (`pydantic-ai-harness==0.63.0`,
  `pydantic-ai-slim==2.63.0`, resolved by the session's normal
  `pip install -e ".[test,git,s3,dev]"`) and 357 passed + 2 skipped at the declared floor
  (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`, installed fresh into
  a clean `venv` per this routine's own warning against downgrading in place) — identical
  pass counts to the 2026-10-23 entry, so nothing regressed either end of the supported
  range. `pre-commit run --all-files` (ruff, ruff-format, mypy) is clean at latest. Both
  tripwire tests (`tests/test_pydantic_ai_compat.py`, `tests/test_harness_compat.py`)
  pass unchanged. No floor bump needed.

## 2026-10-23

- **pydantic/pydantic-ai**: checked through `v2.60.0` (published 2026-10-22). Reviewed
  `v2.58.0`–`v2.60.0` (the `v1.107.8`/`v1.107.9` backport releases and the `CLAI2 bleeding`
  pre-release were not reviewed — the `v1.x` line is out of scope now that
  `pyproject.toml` requires `pydantic-ai-slim>=2.38`, and the pre-release's own notes
  still say "Not a release").
- **pydantic/pydantic-ai-harness**: checked through PyPI `0.60.0` (shipped alongside
  `pydantic-ai` `v2.60.0`, confirmed by `pip show` in both test venvs below). Per the
  2026-10-16 entry's finding, harness releases and commits now live inside
  `pydantic/pydantic-ai` itself, so this run collected and reviewed both repos' changes
  from the `pydantic-ai` v2.58.0–v2.60.0 release notes alone; `gh api
  repos/pydantic/pydantic-ai-harness/releases` was not queried again (it only returns the
  frozen pre-archive history, as noted last week).
- **Verdict**: One real behavior change, fixed with a small, surgical test update — no
  change to `pydantic_ai_skills/` itself was needed.

  **The finding**: `v2.60.0`'s Compatibility Notes list `#8094` ("Deprecate
  `RetryPromptPart` in favor of `ToolReturnPart` outcomes and `RetryFeedbackPart`").
  Verified empirically, not from the title alone — the PR's own page is inconsistent about
  which design shipped, so I drove a `FunctionModel` agent with `SkillsCapability` through
  the exact scenario `tests/test_capability.py::test_reading_files_before_loading_the_skill_is_refused`
  exercises (calling `read_skill_resource` before `load_capability`) and inspected the
  resulting message history directly: the `ModelRetry` `_toolset.py`'s `require_loaded`
  gate raises is no longer recorded as a `RetryPromptPart` (`part_kind='retry-prompt'`);
  it is now a `ToolReturnPart` with `outcome='retried'` and `retry=RetryInfo(cause=
  'model_retry', attempt=1, max_retries=1)`, `part_kind='tool-return'`. This broke that one
  test, which filtered messages for `part_kind == 'retry-prompt'` and therefore saw no
  retries at all under `pydantic-ai-slim==2.60.0`/`pydantic-ai-harness==0.60.0` (confirmed:
  `pytest` failed with exactly this test, 358 passed + 1 failed, before the fix).

  **Scope of the fix, and why nothing in `pydantic_ai_skills/` itself changed**: the
  package never imports or constructs `RetryPromptPart` — `grep -rn 'RetryPromptPart\|
  retry-prompt'` across `pydantic_ai_skills/`, `tests/`, and `docs/` turned up exactly one
  hit, the now-broken assertion. `_toolset.py`'s `require_loaded` gate raises a plain
  `pydantic_ai.ModelRetry`, which is pydantic-ai's own exception type and is untouched by
  this change — only how pydantic-ai *records* the resulting message in history changed.
  Fixed `tests/test_capability.py` to accept either `part_kind` (`'retry-prompt'` or
  `'tool-return'`) so the same test passes unchanged at both ends of the supported range:
  `RetryPromptPart` is only deprecated, not removed, so the floor (`pydantic-ai-slim==2.38.0`)
  still produces it. `tests/test_skill_files.py`'s direct `pytest.raises(ModelRetry, ...)`
  assertions on the gate are unaffected either way, since they catch the raised exception
  itself rather than inspecting recorded history.

  **Also reviewed and found not actionable**: `v2.58.0`'s `#10506` ("Let harness `Skills`
  ignore `include`/`exclude` names no library has with `unknown_names='skip'`") is the one
  other PR across all three releases whose title matches the harness `Skills` surface.
  Read via the PR page directly: it adds a `Skills(..., unknown_names: Literal['error',
  'skip'] = 'error')` keyword and a matching `Skills.unknown_names` attribute; the default
  stays `'error'`, so a caller that doesn't pass it — `SkillsCapability._build_harness_skills`
  among them — keeps the exact pre-PR behavior. Purely additive, same category as the
  `missing_directories`/`duplicate_names` options the 2026-10-16 entry flagged for a future
  PR rather than acting on; not bundled here for the same reason (new surface, not a fix).
  No other PR title across `v2.58.0`–`v2.60.0` matched `Skills`, `SkillDefinition`,
  `SkillCatalog`, `_function_schema`, `_griffe`, `_utils`, `AbstractCapability`,
  `AbstractToolset`, `GenerateToolJsonSchema`, or `DocstringFormat` (checked by keyword
  search over every PR title in the Compatibility Notes/Breaking Changes, Features, and
  Bug Fixes sections of all three releases, not just a skim).

  Three PRs matched `RunContext`/`capabilities`/`harness`/`toolset` loosely enough to read
  in full rather than dismiss on title: `#10909` ("Keep the ids of instructions a wrapper
  toolset passes on from the toolsets it wraps") only changes `AbstractToolset`'s internal
  instruction-relay bookkeeping for `WrapperToolset`/`CombinedToolset` — confirmed by
  diffing `toolsets/abstract.py` between `v2.57.0` and `v2.60.0` directly, and confirmed
  `SkillFilesToolset` doesn't reach that path (`grep` for `get_instructions`,
  `WrapperToolset`, `CombinedToolset`, `.prefixed(`, `.renamed(` in `_toolset.py` and
  `capability.py` finds nothing — `capability.py`'s one `get_instructions()` call is on a
  harness `Capability` leaf, a different class hierarchy entirely). `#10904` ("Give several
  built-in capabilities stable default IDs") only adds explicit `id` class attributes to
  five named built-in harness capabilities (`AskUser`, `ConversationSearch`, `Macroscope`,
  `PlaywrightBrowser`, `PydanticAIDocs`) plus `ManagedPrompt`'s derived-id pattern — none of
  which `SkillsCapability` is or subclasses; confirmed by diffing `capabilities/abstract.py`
  that the only base-class additions are `_derived_id_source()` (default `None`,
  `SkillsCapability` doesn't override it) and two new `_run_clock`/`_run_start_time` hooks
  (also defaulted `None`), neither touching `apply()`, `visit_and_replace()`, or
  `get_toolset()`. `#10673` ("Add `ToolDefinition.unless_tool_kind` and
  `RunContext.tool_name_for_kind`") is purely additive new attributes/methods on
  `RunContext`/`ToolDefinition`; `_toolset.py`'s only `RunContext` read,
  `ctx.active_capability_ids`, is unaffected (confirmed unchanged by diffing
  `_run_context.py` between `v2.57.0` and `v2.60.0` — same field, same semantics, only line
  numbers shifted for unrelated additions).

  **The private-symbol surface is unchanged**: diffed `_function_schema.py` and
  `_griffe.py` directly between `v2.57.0` and `v2.60.0` — both byte-for-byte identical
  (confirmed by `diff`, not just a changelog search). `_utils.py` changed elsewhere in the
  file, but `is_async_callable` and `run_in_executor`'s own definitions are identical
  (confirmed by diffing just those function bodies). The `if TYPE_CHECKING: from .tools
  import DocstringFormat` re-export `types.py` relies on is still present — confirmed
  indirectly by `pre-commit run --all-files`'s `mypy` pass staying clean at latest (same
  check this routine's own notes call out as the one `pytest` can't catch).

  **Verified empirically**: `pytest` passes identically — 359 passed at latest
  (`pydantic-ai-harness[skills]==0.60.0`, `pydantic-ai-slim==2.60.0`, installed via the
  session's normal `pip install -e ".[test,git,s3,dev]"`, which resolved to latest) and 357
  passed + 2 skipped at the declared floor (`pydantic-ai-harness[skills]==0.28.1`,
  `pydantic-ai-slim==2.38.0`), the latter installed fresh into a clean `venv` per this
  routine's own warning against downgrading in place. `pre-commit run --all-files` (ruff,
  ruff-format, mypy) is clean at latest. No floor bump needed — nothing in `v2.58.0`–
  `v2.60.0` raises pydantic-ai's or harness's own floor past what `pyproject.toml` already
  declares. Both tripwire tests (`tests/test_pydantic_ai_compat.py`,
  `tests/test_harness_compat.py`) pass unchanged — neither needed updating, since nothing
  they pin moved; only the one test described above, which pins message-history shape
  rather than an import, needed the fix.

## 2026-10-16

- **pydantic/pydantic-ai**: checked through `v2.57.0` (published 2026-10-15). Reviewed
  `v2.55.0`–`v2.57.0` (the `clai2-bleeding` pre-release tag was not re-checked this run; its
  own notes still say "Not a release," unchanged from the 2026-10-09 entry).
- **pydantic/pydantic-ai-harness**: checked through PyPI `0.57.0` (published 2026-10-16).
  Reviewed `0.55.0`→`0.57.0`. **Process change, not just a scope note**: the
  `pydantic/pydantic-ai-harness` GitHub repository was archived by its owner on 2026-10-15.
  Its own README now says development "is actively developed and released, now from the
  Pydantic AI repository" — the package's source lives at `src/pydantic_ai_harness` in
  `pydantic/pydantic-ai`, tagged in that repo's own releases under the `pkg:harness` label,
  and still ships to PyPI as `pydantic-ai-harness`. Confirmed directly (not inferred from the
  README alone): `0.56.0`'s only harness-relevant PR (`#9802`) and `0.57.0`'s (`#10378`) are
  both listed in `pydantic/pydantic-ai`'s own `v2.56.0`/`v2.57.0` release notes, and harness's
  minor version now tracks `pydantic-ai`'s own (`0.56.0` alongside `v2.56.0`, `0.57.0`
  alongside `v2.57.0`). **Future runs should collect both repos' releases from
  `pydantic/pydantic-ai` alone** — `gh api repos/pydantic/pydantic-ai-harness/releases` will
  only ever return the frozen history up to `v0.36.0`.
- **Verdict**: One real, confirmed, low-risk behavior change, fixed by a documentation
  correction (no source change needed) — this package's own claim that harness ignores
  certain `SKILL.md` frontmatter fields became false for two of them.

  **The finding**: `pydantic-ai` `v2.57.0`'s Compatibility Notes list `#10378`
  ("`Skills` now honor `disable-model-invocation` and `user-invocable`, and skip stray skill
  library paths"). Read in full via the PR page rather than the title alone: `SkillDefinition`
  gains `.model_invocable`/`.user_invocable` properties (the attributes themselves shipped two
  days earlier, in `0.56.0`'s `#9802`, but inert until `0.57.0`), and harness's
  `Skills.for_run()` now does `offered = [_Skill(skill) for skill in catalog.skills if
  skill.model_invocable]` — a skill marked `disable-model-invocation: true` is excluded from
  the leaves offered to the model entirely, where before it was offered like any other skill
  (`user-invocable: false` only affects `clai2`'s own `/command` registration, which this
  package has nothing to do with). This directly contradicts a claim repeated in three of this
  package's own docs — `docs/security.md`'s "Frontmatter restrictions are inert," and the same
  wording in `docs/creating-skills.md` and `docs/advanced.md` — all of which listed
  `disable-model-invocation` alongside `allowed-tools`/`model`/`hooks` as fields harness
  "accepts... but does not implement."

  **Verified empirically, not just read off the PR**: confirmed `model_invocable` and the
  filtering line are absent from `0.56.0`'s `pydantic_ai_harness/skills/_capability.py`
  (installed fresh into a clean venv) and present in `0.57.0`'s — the behavior starts exactly
  at `0.57.0`. Built two `SKILL.md` fixtures (one plain, one with
  `disable-model-invocation: true`) under one library and drove `SkillsCapability` through
  `for_run()` with `pydantic-ai-harness==0.57.0`/`pydantic-ai-slim==2.57.0`: the plain skill's
  leaf is offered, the `disable-model-invocation` skill's is not, and no warning is raised for
  it (unlike `allowed-tools`/`model`, which still warn — confirmed with a third fixture
  declaring both, which produced `Ignoring unsupported Agent Skill behavioral frontmatter
  fields: ...: allowed-tools, model` and nothing about `disable-model-invocation`). This needed
  **no change to `SkillsCapability`'s own code**: `_harness_leaves` already handles "fewer
  leaves than libraries" by design (it drops any leaf that is still the undecomposed `Skills`
  instance, the case where `for_run` returns `self` because `offered` is empty), and a skill
  excluded this way simply never gets a capability id, so `require_loaded`'s gate on the
  bundled-file tools is never reached for it either. `allowed-tools`, `model`, and `hooks`
  remain genuinely inert and still warn, confirmed by the same probe — only the "inert" framing
  needed correcting, not the set of fields.

  **Fix**: updated the three doc sites (`docs/security.md`, `docs/creating-skills.md`,
  `docs/advanced.md`) to carve out `disable-model-invocation: true` as the one field harness
  does honor (`pydantic-ai-harness>=0.57`, cited since the behavior is version-gated), while
  keeping `allowed-tools`/`model`/`hooks` described as inert. No test changes: this package's
  own test suite never asserted on `disable-model-invocation` behavior (it belongs to harness,
  not to this package, per AGENTS.md's division of labour), so there was nothing stale to fix
  there.

  **Everything else checked and found not to reach this package.** The private symbols this
  package imports (`pydantic_ai._function_schema.{FunctionSchema,function_schema}`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.{is_async_callable,
  run_in_executor}`) were diffed directly between `v2.54.0` and `v2.57.0` in local clones, not
  assumed from release notes: `_griffe.py` has zero diff. `_function_schema.py`'s only change
  moves `Self` from a `typing_extensions` import to a `typing` import — zero behavioral change,
  and the `if TYPE_CHECKING: from .tools import DocstringFormat` block this package's own
  `types.py` relies on (the one risk `pytest` can't catch, per this routine's own notes) is
  still there, confirmed by `pre-commit run --all-files`'s mypy pass staying clean at latest.
  `_utils.py` changed (dropped the Python 3.10 `exceptiongroup` shim and an unused
  `is_async_generator_already_running` helper, swapped `timezone.utc` for `datetime.UTC`,
  extended `_update_mapped_json_schema_refs` to more JSON Schema keywords) but
  `is_async_callable`/`run_in_executor` don't appear in the diff at all — byte-for-byte
  unchanged, confirmed by `grep`ping their `def` lines in both clones. `toolsets/abstract.py`'s
  only change is the same `Self` import move. `capabilities/abstract.py` gained one new
  private no-op hook, `_default_conversation_id`, alongside the existing `_default_run_id` —
  both part of the durable `run_id`/`conversation_id` stability work (`v2.55.0` `#9701`), with
  safe `None` defaults that `SkillsCapability` (which overrides neither) inherits unchanged.
  `_run_context.py`'s diff is `active_capability_ids`/`capability_active` untouched; the only
  line `_toolset.py`'s `require_loaded` gate reads is unaffected. `v2.57.0`'s `#10280`
  ("`available_tool_names` and `active_capability_ids` preserved on run context copies in
  Temporal activities and Render child tasks") looked close enough on title alone to read the
  PR directly: its own description says "New public surface: None" and scopes the fix to
  `durable_exec/_toolset.py`'s Temporal/Render snapshot-copying internals — this package does
  no durable execution, so the copy sites it touches are never reached here. `#10219` ("A
  tool's `prepare` gets its own retry count under `.prefixed()`, `.renamed()`, and
  `PrefixTools`") doesn't reach `SkillFilesToolset` either: confirmed by grep, nothing in
  `pydantic_ai_skills/_toolset.py` or `capability.py` calls `AbstractToolset.prefixed()` or
  `.renamed()` (the `prefixed`/`renamed` modules under `pydantic_ai_skills/registries/` are
  this package's own *registry* composition wrappers, an unrelated concept with the same
  name). `v2.55.0`'s Python 3.11+ requirement (`#9526`) needs no floor change here: a Python
  3.10 install resolves to `pydantic-ai-slim<=2.54.0` automatically via `Requires-Python`
  metadata rather than failing, and this package's own floor (`pydantic-ai-slim>=2.38`) still
  supports Python 3.10 as declared. The remaining `v2.55.0`–`v2.57.0` items (`OpenAIDecisionsModel`,
  `Conversation`, prompt-cache diagnostics and the new `Caching` capability, Postgres message/media
  backends, realtime/Azure Voice Live work, `LogfireMCP` tool renaming, `MetaProvider`,
  `ApprovalReviewer`, MCP Apps forwarding, `PGTaskDurability`, Render Workflows, `SmolSandbox`,
  Python 3.15 support) touch model providers, caching, durable-execution engines, and MCP
  surfaces this package doesn't use (confirmed by grep: no match for `Caching`, `Conversation`,
  `ApprovalReviewer`, or `MCPApps` anywhere in `pydantic_ai_skills/`).

  **Worth flagging for a future PR, not acted on now** (per this routine's own conservatism —
  a feature addition, not a fix): `0.56.0`'s `#9802` also added `Skills.__init__` keyword
  options `missing_directories` (`'error'`/`'skip'`) and `duplicate_names` (`'error'`/
  `'keep_first'`), plus `Skills.load(workspace)` returning a `SkillCatalog` with a typed
  `skipped: tuple[SkippedSkill, ...]` (changed from strings to a frozen dataclass in `0.57.0`'s
  same PR — this package reads neither `.skipped` nor `SkillCatalog` itself, confirmed by grep,
  so the type change doesn't reach it). `SkillsCapability._build_harness_skills` constructs
  `Skills(...)` without passing either new option, so both keep harness's `'error'` default —
  identical to pre-`0.56.0` behavior, which is why the full suite is unaffected either way.
  Exposing them as `SkillsCapability.__init__` pass-throughs would be a legitimate small
  enhancement (lets a caller tolerate a missing library directory or a duplicate name across
  composed registries instead of raising) but is new surface, not a correctness fix, so it's
  left for a future PR rather than bundled here.

  **Verified empirically**: `pytest` passes identically — 359 passed at latest
  (`pydantic-ai-harness[skills]==0.57.0`, `pydantic-ai-slim==2.57.0`) and 357 passed + 2 skipped
  at the declared floor (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`),
  both installed fresh into clean virtualenvs per this routine's own warning against
  downgrading in place. `pre-commit run --all-files` (ruff, ruff-format, mypy) is clean at
  latest. No floor bump needed. Both tripwire tests
  (`tests/test_pydantic_ai_compat.py`, `tests/test_harness_compat.py`) pass unchanged — neither
  needed updating, since nothing they pin moved.

## 2026-10-09

- **pydantic/pydantic-ai**: checked through `v2.54.0` (published 2026-10-02). Reviewed
  `v2.54.0` only (the `clai2-bleeding` tag, published 2026-10-06, was skipped: its own release
  notes say "Sdists rebuilt from `main` for `/update` on the CLAI `bleeding` channel. Not a
  release.").
- **pydantic/pydantic-ai-harness**: checked through PyPI `0.54.0` (published 2026-10-03; no
  GitHub release or tag exists past `v0.36.0` — confirmed by re-checking the repo's `/tags`
  page, the same gap noted in the 2026-10-02 entry). Reviewed `0.53.0`→`0.54.0` (sdist diff
  only, no tag or release notes exist to read; downloaded both via `pip download --no-deps
  --no-binary :all:`).
- **Verdict**: No action needed. On the `pydantic-ai` side, `v2.54.0`'s Compatibility Notes
  (`#9560` JSON-schema draft-7 `items`/`prefixItems` handling, `#9477` `ImageGeneration` under
  `FallbackModel`, `#9391` rejecting a second durable engine, `#9580` Temporal model-error
  types, `#9434` `BackgroundTools` exception handling, `#9424` dropping the `SubAgents`
  `agent_folders` warning) and its feature/bug-fix list (`clai2` UI work, realtime-model
  reconnects, `CodeMode`, provider-specific fixes, `BubblewrapWorkspace` SSH hardening) touch
  model providers, `clai2`, durable-execution engines, and other capabilities this package
  doesn't use (confirmed by grep: no match for `BackgroundTools`, `SubAgents`, `CodeMode`, or
  `agent_folders` anywhere in `pydantic_ai_skills/`). Two items looked close enough to read by
  diff rather than title alone, in two depth-1 tag clones (`v2.53.0`, this log's prior
  checked-through tag, vs `v2.54.0`): `#7053` ("`wrap_*` hooks now enclose full stage
  lifecycles") only rewrites docstrings across `capabilities/abstract.py`'s `before_*`/
  `after_*`/`on_*_error`/`wrap_*` hook pairs to document behavior that was already true, and
  adds two new internal `ClassVar`/property members (`_one_per_agent`, `_cancellation_error_types`)
  with safe no-op defaults that `SkillsCapability` (which overrides none of these hooks per
  AGENTS.md — only `apply`, `visit_and_replace`, `get_toolset`, `get_instructions`,
  `get_description`) doesn't touch; its only behavioral diff, a one-line `keep_mirroring()`
  call added to `CombinedCapability.before_model_request`'s dispatch loop in
  `capabilities/combined.py`, is internal to a hook `SkillsCapability` doesn't implement.
  `#9397` ("Loads a capability once when `load_capability` is called twice in one response")
  changes `toolsets/_deferred_capability_loader.py`, the implementation behind pydantic-ai's
  own `load_capability` tool — which, per AGENTS.md, "is Pydantic AI's own `load_capability`,
  not something this package registers" — to reject a second parallel `load_capability` call
  for the same capability in one response instead of double-loading it; purely a correctness
  fix to a mechanism this package's `defer_loading=True` skill leaves already rely on
  unmodified, with no change to `AbstractCapability`'s or `RunContext`'s public surface
  (`_run_context.py`'s only diff in this window is docstring wording around
  `messages`/`model_request_parameters`, confirmed field-for-field unchanged).
  `toolsets/abstract.py` has zero diff. The private symbols this package imports
  (`pydantic_ai._function_schema.{FunctionSchema,function_schema}`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.{is_async_callable,run_in_executor}`)
  and `tools.py` are all byte-for-byte identical between `v2.53.0` and `v2.54.0` (`diff -rq`
  in the two clones). On the `pydantic-ai-harness` side, `0.54.0`'s sdist is a broad release
  touching many other capabilities (a hosted-MCP `read_only=True` empty-toolset warning
  mirroring `pydantic-ai`'s own `#9387`, plus `absurd`/`aws_lambda`/`background_tools`/
  `compaction`/`conversation_search`/`code_mode` changes and a new `_web_search.py` module),
  but `diff -rq` of `pydantic_ai_harness/skills/` between the `0.53.0` and `0.54.0` sdists is
  byte-for-byte identical, and `pyproject.toml` is unchanged (no floor move) — confirming the
  `Skills` surface this package depends on is untouched. Verified empirically: `pytest` passes
  359 at latest (`pydantic-ai-harness[skills]==0.54.0`, `pydantic-ai-slim==2.54.0`) and 357
  passed + 2 skipped at the declared floor (`pydantic-ai-harness[skills]==0.28.1`,
  `pydantic-ai-slim==2.38.0`), both installed fresh into clean virtualenvs. `pre-commit run
  --all-files` (ruff, ruff-format, mypy) is clean at latest. No floor bump needed.

## 2026-10-02

- **pydantic/pydantic-ai**: checked through `v2.53.0` (published 2026-10-01). Reviewed
  `v2.51.0`–`v2.53.0` (`v1.107.7`, a maintenance release in this window backporting the same
  `web_fetch` HTML-parsing security fix as `v2.52.0`, was skipped: the v1 line is not a
  supported configuration per `pyproject.toml`'s `pydantic-ai-slim>=2.38` floor).
- **pydantic/pydantic-ai-harness**: checked through PyPI `0.53.0` (no GitHub release exists
  for `0.53.0` or `0.52.0` — both 404 on the releases page; the git tag history stops at
  `v0.36.0`, published 2026-09-25, and PyPI jumps straight from `0.36.0` to `0.52.0`).
  Reviewed `v0.36.0` (tag) and `0.52.0`/`0.53.0` (sdist diff only, no tag/release notes).
- **Verdict**: One real, confirmed break, filed as
  [#90](https://github.com/dougtrajano/pydantic-ai-skills/issues/90) and **fixed in
  [#92](https://github.com/dougtrajano/pydantic-ai-skills/pull/92)**, which adapted
  `SkillsCapability` to harness's per-run `Skills` (see *Outcome* below). The dependency cap
  this run first proposed as a stopgap
  ([#91](https://github.com/dougtrajano/pydantic-ai-skills/pull/91)) was closed unmerged.

  **The break**: `pydantic-ai-harness` rewrote `Skills` between `0.36.0` and `0.52.0` to
  discover skill libraries asynchronously from the run's `Workspace` (pydantic-ai's new
  Workspaces API — see below) instead of synchronously scanning the filesystem at
  construction. Confirmed by `diff -rq` of `pydantic_ai_harness/skills/` between a `0.36.0`
  git checkout and the `0.52.0`/`0.53.0` sdists (downloaded via `pip download --no-deps
  --no-binary :all:` since no tag exists to clone): `_capability.py` and `_loader.py` are
  both rewritten. `Skills.__init__` no longer calls `load_skill_libraries` — it just records
  a `_SkillSource`. `Skills.apply()` is no longer overridden, so it falls back to
  `AbstractCapability.apply()` and visits `self` (one leaf, `id='skills'`,
  `defer_loading=False`) instead of yielding one leaf per skill. The real per-skill
  decomposition moved into a new async `Skills.for_run(ctx)` hook that reads `ctx.workspace`
  (or an explicit `workspace=` backend) and returns `CombinedCapability([_Skill(skill) for
  skill in skills])` for that run; a run with no workspace anywhere raises `UserError`.
  `capability.py`'s `SkillsCapability.__init__` is synchronous and calls
  `self._skills.apply(harness_leaves.append)` expecting the old immediate per-skill leaves
  — with harness ≥0.52 it silently gets the single opaque `Skills` leaf instead. Reproduced
  empirically, not just read off the diff: upgrading harness past `0.36.0` (floor pair still
  at `0.28.1`/`2.38.0`, confirmed unaffected) turns 351 passed into **58 failed** across
  `tests/test_harness_compat.py` and `tests/test_capability.py`, identically at both `0.52.0`
  and `0.53.0` (the two are byte-identical in `skills/`). This also falsifies a documented
  invariant — both `capability.py`'s own docstring ("Discovery is a snapshot taken during
  construction, matching harness's own semantics") and AGENTS.md's "Discovery mirrors
  harness exactly" — for any harness ≥0.52.

  **Outcome**: the stopgap first proposed by this run, capping `pydantic-ai-harness[skills]`
  at `<0.52` in `pyproject.toml` and in CI's `latest` leg (#91), was closed without merging once
  the real fix landed in #92. That fix keeps construction-time behaviour for harness `<0.52`.
  From 0.52 it hands harness a `LocalWorkspaceBackend` over the indexed libraries, so a run
  needs no workspace of its own, and decomposes the per-skill leaves in `SkillsCapability.for_run`.
  `tests/test_harness_compat.py` now pins both shapes; it reads the catalog through
  `tests/_harness.py`. It was verified against harness `0.28.1` (floor), `0.36.0` and `0.54.0`.
  Two behaviour changes from 0.52 are documented in `docs/concepts.md`. An invalid `SKILL.md`
  is skipped with a warning at run start instead of raising at construction. Windows is
  unsupported, because pydantic-ai's `LocalWorkspaceBackend` is POSIX-only. The package's OS
  classifiers now match `pydantic-ai-slim`'s.

  **Private-symbol surface** (`pydantic_ai._function_schema.{FunctionSchema,function_schema}`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.{is_async_callable,run_in_executor}`):
  confirmed unchanged between `v2.50.0` and `v2.53.0` by diffing the actual source
  (`git diff v2.50.0 v2.53.0 -- pydantic_ai_slim/pydantic_ai/_function_schema.py
  pydantic_ai_slim/pydantic_ai/_griffe.py pydantic_ai_slim/pydantic_ai/_utils.py` in a local
  clone). `_function_schema.py` has zero diff. `_griffe.py` changed (36 lines) but only
  internally — swapped a manual `logging.root.setLevel` hack for griffe's own
  `warnings=False` option and added `NumpyOptions`/`SphinxOptions` branches alongside the
  existing `GoogleOptions` one; `doc_descriptions`'s signature
  (`func, sig, *, docstring_format`) and return shape are byte-for-byte unchanged, confirmed
  by reading the function definition directly, not inferred from the diff hunk. `_utils.py`
  changed (9 lines) but only in `gather()` (a `len(coros) == 1` fast path, #8774 — this
  package never calls `gather`) and `is_text_like_media_type()` (gained a TOML case,
  unrelated); `is_async_callable`/`run_in_executor` don't appear in the diff at all. Also
  checked `AbstractCapability`/`CombinedCapability`/`RunContext` directly since `#8775`
  ("Reduce `RunContext` copying overhead in capability hooks") and the new Workspaces API
  (`#6492`/`#8866`-`#8869`, the bulk of `v2.52.0`) both sounded close: `capabilities/abstract.py`
  gained `get_workspace`/`_prepare_workspace`/`_default_run_id`/`_has_get_workspace`, all with
  safe no-op defaults (`None`/pass-through) that `SkillsCapability` (which overrides none of
  them) inherits unchanged; `capabilities/combined.py`'s only behavior change is
  `_replace_capability_context` using `copy()` instead of `dataclasses.replace()` for a plain
  `RunContext` — internal to capability-hook dispatch, not something `SkillsCapability` calls
  itself, and confirmed via the PR's own file list (`#8775` touches only that one function)
  rather than assumed. `RunContext` gained a new `workspace: Workspace` field
  (`_run_context.py`) with a default factory — purely additive; `_toolset.py`'s tools only
  read `ctx.active_capability_ids`, untouched. The remaining `v2.51.0`–`v2.53.0` changes
  (OpenAI/Gemini realtime models, `ConcurrencyLimitedModel`/`web_fetch` security fixes,
  `clai2` plugins, `ToolCallJudge`, managed subagents, `SystemOneModel`, sandbox backends)
  touch model providers, the `clai2` CLI, and durable-execution/sandbox internals this
  package doesn't use.

  **Harness's `Skills` surface beyond the break above**: `v0.36.0` itself (hosted MCP tools
  for Grain/DayAI/PostHog/Pylon, a `pydantic-monty>=1` bump, `Coder` self-delegation) has zero
  diff in `pydantic_ai_harness/skills/` against `v0.35.0` — confirmed by `diff -rq`. Harness's
  own `pydantic-ai-slim` floor is unchanged at `>=2.44.0` in both `0.36.0` and `0.52.0`'s
  `pyproject.toml` (only new optional extras — `grain`/`day-ai`/`posthog`/`pylon` — and a
  `pydantic-monty`/`websockets` bump were added), so no change to the "harness sets this
  package's floor" conclusion from 2026-09-25: our floor test's `pydantic-ai-harness==0.28.1`
  pin is below and unaffected either way, so the floor pair still resolves and passes.

  **Verified empirically** (before the fix): `pytest` passed (351) at the declared floor
  (`pydantic-ai-harness[skills]==0.28.1`, `pydantic-ai-slim==2.38.0`) and with harness `0.36.0`
  plus `pydantic-ai-slim` `2.53.0`. It failed 58 tests with harness `0.52.0`/`0.53.0`, which is
  the break above. After #92 the suite passes on all three harness lines.

## 2026-09-25

- **pydantic/pydantic-ai**: checked through `v2.50.0` (published 2026-09-24). Reviewed
  `v2.46.0`–`v2.50.0` (the `v1.107.6` maintenance release in this window was skipped:
  `pyproject.toml` floors `pydantic-ai-slim>=2.38`, so the v1 line is not a supported
  configuration).
- **pydantic/pydantic-ai-harness**: checked through `v0.35.0` (published 2026-09-24).
  Reviewed `v0.32.0`–`v0.35.0`.
- **Verdict**: No action needed. On the `pydantic-ai` side, every release in this window is
  `TypeSafeModel`/`DecisionModel`/Jev routing work, realtime-session fixes, model-provider
  additions (Claude Opus 5.5, GPT-6 sol/luna/astra), instrumentation, and durable-execution
  internals — none of it touches `Skills`, capability registration, or tool dispatch as this
  package uses them (confirmed by grep: no match for `TypeSafeModel`, `DecisionModel`,
  `RealtimeSession`, or `Jev` anywhere in `pydantic_ai_skills/`). Two changes looked close
  enough to verify by PR diff rather than title alone: `v2.46.0`'s "Dispatch tool calls with
  the live `ToolDefinition` in `CombinedToolset` and `FunctionToolset`" (#8082) changes
  `call_tool`'s internal behavior (reads `tool.tool_def.timeout` instead of a cached
  `tool.timeout`) but not `AbstractToolset`'s or `RunContext`'s signatures, and this package
  neither subclasses `CombinedToolset`/`FunctionToolset` nor reads `tool_def`/`timeout` off a
  toolset's tool objects (confirmed by grep: only `self.timeout` on this package's own
  `LocalSkillScriptExecutor`/`OpenSandbox`, unrelated); `v2.50.0`'s "Add
  `RunContext.in_durable_context`" (#8723) is a new read-only property, purely additive, and
  `_toolset.py`'s tools don't read it. On the `pydantic-ai-harness` side, `v0.32.0`–`v0.35.0`
  add Deep Agents/Coder/FileSystem/Shell/ACP/hosted-MCP/CodeMode-speculation features and spend-
  store/compaction work — all outside the `Skills` capability. Verified directly rather than
  inferred from release notes: `git diff v0.31.0..v0.35.0 -- pydantic_ai_harness/skills/` in a
  fresh clone of the harness repo shows **zero changes** to the module `SkillsCapability`
  depends on. The one item worth recording even though it needs no action: `v0.32.0`/`v0.33.0`
  (#893, #953) raised harness's *own* `pydantic-ai-slim` floor from `>=2.40.0` to `>=2.44.0`
  (confirmed by diffing harness's `pyproject.toml` between those tags). Per AGENTS.md §"Harness
  sets this package's floor," that only obligates a bump here if it makes our declared floor
  pair unsatisfiable — it doesn't: our floor test pins the already-released, immutable
  `pydantic-ai-harness==0.28.1` / `pydantic-ai-slim==2.38.0` pair, which harness's latest floor
  change cannot retroactively alter. Confirmed empirically, not just by reading diffs: the full
  test suite (351 tests) passes in a clean venv at the declared floor
  (`pydantic-ai-harness==0.28.1`, `pydantic-ai-slim==2.38.0`) and in a clean venv at latest
  (`pydantic-ai-harness==0.35.0`, `pydantic-ai-slim==2.50.0`, both resolved by
  `pip install -e ".[test,git,s3,dev]"` with no pins). `pre-commit run --all-files` (ruff,
  ruff-format, mypy) is also clean at latest, including the `TYPE_CHECKING`-only
  `_function_schema.DocstringFormat` annotation in `types.py` that `pytest` alone can't catch.
  The private-symbol surface (`pydantic_ai._function_schema.{FunctionSchema,function_schema}`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.{is_async_callable,run_in_executor}`)
  and the harness `Skills` surface (`Skills.__init__`, `apply()`'s per-skill leaves, immediate-
  children discovery, name/directory validation) are both unchanged and both green.

## 2026-09-18

- **pydantic/pydantic-ai**: checked through `v2.45.0` (published 2026-09-17). Reviewed
  `v2.43.0`–`v2.45.0`.
- **pydantic/pydantic-ai-harness**: checked through `v0.31.0` (published 2026-09-11).
  Reviewed `v0.31.0`.
- **Verdict**: No action needed. `v2.43.0` (#7447 `clai` first-run banner, #8235 `OpenAIChatModel`
  text-part boundary fix, #8257 Temporal MCP tool opt-out keyed on operation kind) touches the
  `clai` CLI, one model provider, and Temporal — none of it in `SkillsToolset`/`SkillsCapability`,
  tool registration, or the private symbols this package imports. `v2.44.0`'s four security
  fixes (GHSA-vmxc-h2x2-jmf3 IPv6 zone-identifier blocklist bypass, GHSA-fpf4-vwcp-v4hp `web_fetch`
  superlinear-time DoS, GHSA-22h6-qm39-v87j domain-list normalization, GHSA-4x9p-g9wm-8q7f
  instrumentation content leakage) are all in the `web_fetch` tool and instrumentation content
  redaction, neither of which this package wraps or uses (confirmed by grep: no match for
  `web_fetch` or `InstrumentationSettings` anywhere in `pydantic_ai_skills/`). Its bug fix
  "Fixed capability `prepare_tools` execution" (#8071) looked directly relevant to
  `AbstractCapability` on its title alone, so was read in full via the PR's file list and the
  actual `_run_context.py`/`capabilities/combined.py` diff (`pip install`'d at both the floor
  and latest into separate clean virtualenvs and diffed directly rather than guessed from the
  release note): it adds a new private `RunContext._dispatch_active_capability_ids` property
  that widens `active_capability_ids` with anchored dispatch-time evidence, and re-points
  `is_tool_available` and `CombinedCapability._capability_active` at it so a capability's
  `prepare_tools` reliably re-runs when a history processor injects a capability load mid-step.
  The existing public `active_capability_ids` property this package's own gate reads
  (`_toolset.py`'s `require_loaded` check, `skill_name not in ctx.active_capability_ids`) is
  byte-for-byte unchanged — confirmed by diff, not by the PR summary alone — and
  `SkillsCapability` neither overrides `prepare_tools` nor injects capability loads via a
  history processor, so this fix doesn't reach it. `capabilities/abstract.py`'s diff in this
  window is otherwise all `@durable_operation`/combine-merge-cache internals
  (`_DurableOperationBindings` removed in favor of a different binding mechanism,
  `_combination_roots`/`_CapabilityOccurrence` added for the ongoing collection-merge work
  tracked in the 2026-09-11 entry) — `AbstractCapability.id`'s default stays `None`
  (`capabilities/abstract.py:225`, unchanged) and `apply`/`visit_and_replace`/`get_toolset`/
  `get_instructions`/`get_description` are untouched, so `SkillsCapability` (which sets no
  default `id`, doesn't use `@durable_operation`, and isn't a `CombinedCapability`) is outside
  what either change touches. `toolsets/abstract.py` gained one new method,
  `get_tool_for_tool_def`, with a working default implementation for durable-execution
  toolset rebuilding — purely additive, and `SkillsToolset` doesn't override it. `v2.45.0`
  (#8455 `DynamicToolset` resolved once per durable run, #8463 one MCP session per durable run,
  #8466 `MCPSamplingModel` tool history, #8461 dropped legacy `httpx` import in `pydantic_ai.mcp`,
  #8456 per-run usage reporting, #8392/#7825 Bedrock model fixes, #8450 `TypeSafeModel`) is
  durable execution (Temporal/DBOS/Prefect), MCP, and model-provider work this package doesn't
  touch (confirmed by grep: no match for `DynamicToolset`, `prepare_tools`, or `durable_exec`
  in `pydantic_ai_skills/`). The private symbols this package imports
  (`pydantic_ai._function_schema.FunctionSchema`/`function_schema`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.is_async_callable`/
  `run_in_executor`) are confirmed unchanged: `_function_schema.py` and `_griffe.py` have zero
  diff between the floor (`pydantic-ai-slim==2.38.0`) and latest (`2.45.0`) installs, and
  `_utils.py` only gained two unrelated new helpers (`validate_uploaded_file_provider`,
  `estimate_string_tokens`) with the two functions this package calls byte-for-byte unchanged.
  `pydantic-ai-harness` `v0.31.0` (#746 `CodeMode` eager streamed execution, #842
  `SummarizingCompaction.tool_return_max_chars`, #841 dropped `SpendStore` removal date, #833
  `Planning` cache-breakpoint anchoring, #847 `FileSystem` content-hash agreement, #849 ACP
  approval-required tool call correction, #848 `SnapshotHistorySource` dedup, #851 harness's own
  floor bump to released `pydantic-ai` 2.40.0, #855 `SubAgents` delegation events, #854/#858 docs)
  are entirely harness-internal — none mention Agent Skills, `SKILL.md`, or skill discovery, and
  `diff -rq` of harness's own `pydantic_ai_harness/skills/` directory between `v0.28.1` (this
  log's declared floor) and `v0.31.0` (latest) shows `__init__.py`, `_capability.py`, and
  `_loader.py` byte-for-byte identical — only `README.md` changed, gaining a `pip install`
  alongside the existing `uv` line (matches #858), confirming the `Skills` surface this package
  depends on (`Skills.__init__`, `.apply()`, leaf `id`/`get_instructions()`, discovery/naming
  rules) is untouched across the whole reviewed window, not just since the last checked-through
  tag. Harness's own floor bump to `pydantic-ai` 2.40.0 (#851) is below this package's own
  `pydantic-ai-slim>=2.38` floor's already-verified compatibility, so no floor change is needed
  here. Verified empirically: `pytest` passes identically (351 passed) against both
  `pydantic-ai-slim==2.45.0` + `pydantic-ai-harness==0.31.0` (latest) and
  `pydantic-ai-slim==2.38.0` + `pydantic-ai-harness[skills]==0.28.1` (the declared floor,
  installed fresh into a clean virtualenv). `pre-commit run --all-files` (ruff, ruff-format,
  mypy) is clean. No floor bump needed.

## 2026-09-11

- **pydantic/pydantic-ai**: checked through `v2.42.0` (published 2026-09-08). Reviewed
  `v2.40.0`–`v2.42.0`.
- **pydantic/pydantic-ai-harness**: checked through `v0.30.0` (published 2026-09-08).
  Reviewed `v0.29.1`–`v0.30.0`.
- **Verdict**: No action needed. Three `v2.40.0` fixes looked directly relevant to
  `SkillsCapability` on their titles alone (every skill leaf sets `defer_loading=True` and an
  explicit `id`), so each was read in full and, where a title alone wasn't conclusive,
  verified against a byte-for-byte diff of the actual source between `v2.39.0` (this log's
  prior checked-through tag) and `v2.42.0`, downloaded via `pip download --no-deps
  --no-binary :all:` rather than guessed from the release note: `#7879` ("Fixed
  `defer_loading` reveal synthesis issue with parallel batch tool results") only touches
  `_synthesize_tool_availability_delta_messages()` in `pydantic_ai/models/__init__.py` — a
  message-reordering correctness fix for models that interleave tool results and
  availability deltas in one parallel batch. It's a pure bug fix (previously-broken ordering
  is now correct) with no change to `AbstractCapability`, `RunContext`, or any API this
  package calls, so it can only improve behavior for our `defer_loading=True` leaves, not
  break it. `#8099` ("Capability cache state and collection merge handling") and its
  `capabilities/abstract.py`/`_merge.py`/`hooks.py`/`mcp.py`/`native_or_local.py` diff is
  scoped to the *duplicate-id merge* path (`_reject_class_crossing_id` and friends): it
  converts several hand-rolled `__dict__` caches to `cached_property` so a merge can
  correctly drop and recompute them, and only activates when two capabilities collide on one
  `id` across agent/run layers. `SkillsCapability.id` defaults to `None` (only set when a
  caller explicitly passes `id=`), so — as the 2026-09-04 entry already established for the
  sibling `#7248`/`#8047` combine machinery — this path is never triggered for it in normal
  use; confirmed by reading the diff itself rather than assuming, since this is exactly the
  kind of change that would silently reach us if the assumption were wrong. `#8119`
  ("Synthetic capability registry keys", landed in `v2.42.0`) only changes the *unnamed*
  handle format (`thing_2` → `<thing:4f3a9c>`) for capabilities with no `id` at all;
  `SkillsCapability`'s skill leaves always carry an explicit `id` (the skill's directory
  name, required so `load_capability` and this package's own `read_skill_resource`/
  `run_skill_script` can address them), so they're never assigned a synthetic handle and this
  change doesn't reach them — confirmed by the `_run_context.py` diff, whose only change is a
  docstring clarifying that "a capability that needs a stable name across runs (any
  `defer_loading=True` one) is already required to have one," which describes exactly what
  this package already does. The private symbols this package imports
  (`pydantic_ai._function_schema.FunctionSchema`/`function_schema`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.is_async_callable`/
  `run_in_executor`) are confirmed unchanged: `_function_schema.py` and `_griffe.py` have
  zero diff between `v2.39.0` and `v2.42.0`, and `_utils.py` only gained two unrelated new
  helpers (`validate_uploaded_file_provider`, `estimate_string_tokens`) with the two
  functions this package calls byte-for-byte unchanged. `toolsets/abstract.py` also has zero
  diff in this window. `v2.42.0`'s Compatibility Notes item `#8081` ("Reject invalid
  `DeferredToolResults.approvals` values") tightens `approvals` to `StrictBool |
  DeferredToolApprovalResult` and rejects values like `'yes'`/`None` that were previously
  silently coerced — this package never constructs `DeferredToolResults` (confirmed by grep:
  no match for `DeferredToolResults` or `approval` anywhere in `pydantic_ai_skills/`), so it
  cannot be affected. The remaining `v2.40.0`–`v2.42.0` items (realtime session barge-in/
  `RealtimeSession.enqueue()`/`@agent.on_event`, `openai-codex`/`GitHubCopilotProvider`
  providers, `ImageGenerator` direct image-generation API, Anthropic/Bedrock/Gemini
  provider-specific fixes, code-mode `$ref` resolution, `ToolReturnContent` validation) touch
  realtime sessions, model providers, and code-mode — none of it in `SkillsToolset`/
  `SkillsCapability`, tool registration, or the bundled-file tools. `pydantic-ai-harness`
  `v0.29.1`–`v0.30.0` (`MCPToolsetClient` re-export, internal `Agent` naming for Logfire
  attribution, teardown protection in `guardrails`/`MontyExecutor`, `TrajectoryJudge`,
  deprecating `on_spend`/`on_usage`/`on_fire`/`PlanEventEmitter` toward `@on_event`,
  `FileSystem` traversal events, an OpenTelemetry-emission requirement for capabilities,
  You.com attribution headers, GitHub agentic workflow hosting, truncation-marker counting)
  are all harness-internal — none mention Agent Skills, `SKILL.md`, or skill discovery, and
  `diff -rq` of harness's own `pydantic_ai_harness/skills/` directory between `v0.29.0` (this
  log's prior checked-through tag) and `v0.30.0` is byte-for-byte identical, confirming the
  `Skills` surface this package depends on (`Skills.__init__`, `.apply()`, leaf `id`/
  `get_instructions()`, discovery/naming rules) is untouched. Verified empirically: `pytest`
  passes identically (351 passed) against both `pydantic-ai-slim==2.42.0` +
  `pydantic-ai-harness==0.30.0` (latest) and `pydantic-ai-slim==2.38.0` +
  `pydantic-ai-harness[skills]==0.28.1` (the declared floor, installed fresh into a clean
  virtualenv per the routine's own warning against downgrading in place). `pre-commit run
  --all-files` (ruff, ruff-format, mypy) is clean. No floor bump needed.

## 2026-09-04

- **pydantic/pydantic-ai**: checked through `v2.39.0` (published 2026-09-04). Reviewed
  `v2.36.0`–`v2.39.0`.
- **pydantic/pydantic-ai-harness**: checked through `v0.29.0` (published 2026-09-03).
  Reviewed `v0.28.0`–`v0.29.0`.
- **Verdict**: One real, low-risk break found and fixed — this package's own test suite, not
  its runtime code. `v2.38.0`'s `toolsets/function.py` and `toolsets/wrapper.py` changes
  (part of the new instruction-attribution machinery added across `v2.36.0`–`v2.39.0`:
  `capabilities/_merge.py`, `_on_event.py`, `abstract.py`'s `_collect_instruction_contributions`,
  and `toolsets/abstract.py`'s parallel `_collect_instruction_contributions`/`_instruction_children`)
  changed `WrapperToolset.get_instructions()` from `return await self.wrapped.get_instructions(ctx)`
  (a bare passthrough of whatever the wrapped toolset returned) to
  `flatten_instruction_contributions(...) or None`, which now returns
  `list[InstructionPart]` instead of the wrapped toolset's raw `str`. `SkillsToolset.get_instructions()`
  itself is unaffected (it isn't a `WrapperToolset` and its own return type — `str | None` — is
  unchanged), but its composition helpers `.filtered()`, `.prefixed()`, `.prepared()`, `.renamed()`,
  and `.approval_required()` all build `WrapperToolset` subclasses, and their `get_instructions()`
  now returns a `list[InstructionPart]` rather than a plain string — still fully within the
  `str | InstructionPart | Sequence[str | InstructionPart] | None` contract `AbstractToolset.get_instructions`
  always declared, but two of this package's own tests
  (`test_composition_wrappers_delegate_get_instructions`, `test_chained_composition_delegates_get_instructions`
  in `tests/test_toolset.py`) asserted `'text' in prompt`, which broke once `prompt` became a list.
  Fixed by adding a small `_instructions_text()` helper in `tests/test_toolset.py` that flattens
  any of the three shapes to a string before the substring assertions; no source change was needed
  since this is purely a pydantic-ai-side return-shape change within an already-declared contract.
  Verified empirically: reproduced the failure on `pydantic-ai-slim==2.39.0` (7 failures — the 6
  instruction-assertion tests plus the pre-existing `test_discover_skills_os_error_handling`
  `chmod(0o000)`-as-root artifact), confirmed the fix brings it back to the single pre-existing
  failure, and confirmed `pytest` passes identically (550 passed, same 1 pre-existing failure) on
  both `pydantic-ai-slim==2.39.0` (latest) and `pydantic-ai-slim==1.105.0` (the declared floor) —
  the test helper works unchanged against the floor's plain-`str` return too. `pre-commit run
  --all-files` (ruff, ruff-format, mypy) is clean.

  Everything else in this window was checked and found not to reach this package. The private
  symbols this package imports — `pydantic_ai._function_schema.FunctionSchema`/`function_schema`
  (`v2.36.0`–`v2.39.0` renamed several *other* private helpers in that module, `_is_call_ctx`→
  `is_call_ctx`, `_extract_return_schema_type`→`extract_return_schema_type`, `_takes_ctx`→
  `takes_ctx`, none of which this package imports; `function_schema()`'s signature and
  `FunctionSchema`'s fields are byte-for-byte unchanged), `pydantic_ai._griffe.doc_descriptions`
  (`_griffe.py` has zero diff across the whole window), and `pydantic_ai._utils.is_async_callable`/
  `run_in_executor` (`_utils.py` only gained two unrelated new helpers, `own_annotations`/
  `declares_dataclass_fields`, for Python 3.14 lazy-annotation support; the two functions this
  package calls are byte-for-byte unchanged) — are all confirmed unchanged in signature and
  behavior. `v2.38.0`'s Compatibility Notes item `#7248` ("Give one-off capabilities a default `id`
  and a `combine` rule for repeats") and `v2.39.0`'s `#8047` ("Restore capability composition
  invariants") both looked directly relevant to `SkillsCapability` on their titles alone, so were
  read in full: `#7248` only gives *specific built-in* capabilities (`ImageGeneration`,
  `WebSearch`, `Thinking`, etc.) a non-`None` default `id` so two of the same built-in collapse
  into one; `AbstractCapability.id`'s own default stays `None`
  (`capabilities/abstract.py:270`), `SkillsCapability` doesn't set a default `id` either, so the
  new `combine()`/dedup machinery is simply never triggered for it (confirmed by grep across
  `capabilities/*.py` for `id: str | None = '...'` — `SkillsCapability` isn't among them). `#8047`'s
  fix is scoped to `WrapperCapability` (transparent capability wrappers like `prefix_tools()` that
  retain their wrapped capability's `id` across agent/run layers) — `SkillsCapability` is a
  standalone dataclass extending `AbstractCapability` directly, not a `WrapperCapability`, and
  doesn't retain another capability's `id`, so it's outside what that PR touches. `v2.38.0`'s
  `#6258` (typed `CustomEvent`/`CapabilityEvent`s dispatched via `@on_event`) is a new capability
  hook this package could in principle use for event-driven behavior, but nothing in
  `SkillsToolset`/`SkillsCapability` currently emits or needs to subscribe to run events, so no
  action. The remaining `v2.36.0`–`v2.39.0` items (`@durable_operation` and Temporal/DBOS/Prefect
  durable-execution support, `RealtimeSession`/voice changes, AG-UI event and `CancellationToken`
  handling, new model providers — GLM-5.3, Gemini 3.8, Claude Fable 5.1/Mythos 5.1, `gpt-6-astra`,
  `VLLMProvider` — span/instrumentation and pruned-span-query fixes, Bedrock/DeepSeek/XAI/Google/
  Azure/Together provider-specific fixes) touch model providers, durable-execution engines, and
  telemetry this package doesn't use. `pydantic-ai-harness` `v0.28.0`–`v0.29.0` (durable/replay-safe
  `SummarizingCompaction`, `StepPersistence`, `SpendLimits`, journaled capability reads,
  `AWSLambdaDurability`, instruction-part spacing between capabilities) are entirely
  harness-internal — this package has no dependency on `pydantic-ai-harness`, so these are tracked
  but out of scope as usual.

## 2026-08-28

- **pydantic/pydantic-ai**: checked through `v2.35.3` (published 2026-08-28). Reviewed
  `v2.34.0`–`v2.35.3`.
- **pydantic/pydantic-ai-harness**: checked through `v0.27.0` (published 2026-08-27).
  Reviewed `v0.25.0`–`v0.27.0`.
- **Verdict**: No action needed. Confirmed by diffing `v2.33.0...v2.35.3` in a local clone
  (`git diff --stat` against `pydantic_ai/_function_schema.py`, `_griffe.py`, `_utils.py`,
  `toolsets/abstract.py`, `toolsets/function.py`, `capabilities/`, `tools.py`): the three
  private symbols this package imports (`pydantic_ai._function_schema.FunctionSchema`/
  `function_schema`, `pydantic_ai._griffe.doc_descriptions`,
  `pydantic_ai._utils.is_async_callable`/`run_in_executor`) have zero diff across the whole
  window — untouched. `v2.35.0` (#7454, "deprecate `RunContext.capability_loaded`/
  `available_capability_ids` in favor of `capability_active`/`active_capability_ids`") does
  rename fields on `RunContext` and ripples through `CombinedCapability`'s internal
  `_ctx_for_available_cap`→`_ctx_for_active_cap` plumbing, but `SkillsCapability` never reads
  either old or new name (confirmed by grep: it only implements `get_toolset`,
  `get_instructions`, and `get_description`, none of the `before_run`/`after_run`/
  `prepare_tools`/etc. hooks `CombinedCapability` threads `capability_active` through), so the
  rename is fully transparent here. `v2.35.0` (#7759, "tool descriptions explicitly set to
  empty now remain empty rather than defaulting to the docstring") changed
  `Tool.__init__`'s `description = description or self.function_schema.description` to
  `description if description is not None else ...` in `tools.py` — the four tools this
  package registers (`list_skills`, `load_skill`, `read_skill_resource`, `run_skill_script`)
  are all added via the bare `@self.tool` decorator with no explicit `description=` argument,
  so this only changes behavior for callers that pass `description=''`, which this package
  never does. `v2.34.0`'s `#7679` ("Add a LangChain migration skill") only adds a `SKILL.md`
  under pydantic-ai's own `.claude/`-style repo tooling for an internal migration guide — not
  a change to any Agent Skills *support* in the library itself, and doesn't overlap with this
  package's skill discovery. The remaining `v2.34.0`–`v2.35.3` items (GLM-5.3/Heroku model
  support, `TestModel` JSON Schema edge cases, `VercelAIAdapter`/`VercelProvider`/`CohereModel`
  fixes, Bedrock guardrail traces and structured-output routing, Temporal cancellation and
  metric export changes, `dbos` extra dependency capping) touch model providers, evaluation
  helpers, and Temporal/durable-execution integrations this package doesn't use. `#6937`
  ("honor agent tool retry budget for `load_capability`") only affects the agent's own
  built-in `load_capability` tool implementation, which `SkillsCapability` doesn't override.
  `pydantic-ai-harness` `v0.25.0`–`v0.27.0` (compaction/spend-store internals, `Shell` spawn
  failure handling, release-gate tooling, doc snippet checks) are entirely harness-internal —
  this package has no dependency on `pydantic-ai-harness`, so these are tracked but out of
  scope as usual; none mention Agent Skills, `SKILL.md`, or skill discovery. Verified
  empirically: `pytest` passes identically against both `pydantic-ai-slim==2.35.3` (latest)
  and `pydantic-ai-slim==1.105.0` (the declared floor) — 550 passed, 1 pre-existing failure
  (`test_discover_skills_os_error_handling`, the same `chmod(0o000)`-as-root artifact noted in
  prior entries, unrelated to pydantic-ai and identical on both versions). `pre-commit run
  --all-files` (ruff, ruff-format, mypy) is clean. The private symbols this package imports
  are unchanged in both signature and behavior for this package's usage.

## 2026-08-21

- **pydantic/pydantic-ai**: checked through `v2.33.0` (published 2026-08-20). Reviewed
  `v2.32.0`–`v2.33.0`.
- **pydantic/pydantic-ai-harness**: checked through `v0.24.0` (published 2026-08-19).
  Reviewed `v0.23.0`–`v0.24.0`.
- **Verdict**: No action needed. `v2.32.0`–`v2.33.0` migrate pydantic-ai's own HTTP layer
  (including the Anthropic provider) from `httpx` to `httpx2` (#7351, #7657) — this package
  declares `httpx>=0.28.0` only under the `examples` extra and never imports it, so the
  migration doesn't reach it. The remaining feature/bugfix items (model-name suggestions,
  xAI/OpenRouter provider changes, instrumentation v6, `RunContext.cancel()` fixes,
  `FunctionModel` callable handling, Bedrock/DeepSeek/Temporal provider fixes) touch model
  providers, span instrumentation, and `pydantic_evals`/Temporal integrations this package
  doesn't use. Confirmed by diffing `v2.31.1...v2.33.0` in a local clone
  (`git diff --stat` against `_function_schema.py`, `_griffe.py`, `_utils.py`,
  `capabilities/capability.py`, `toolsets/abstract.py`, `toolsets/function.py`): only
  `_utils.py`, `capabilities/hooks.py`, and `toolsets/function.py` changed, all from a single
  PR (#7557, "Run sync hooks in thread pool and enforce timeout for blocking sync tools").
  That PR adds an `abandon_threads_on_cancel()` context manager and wires it into
  `run_in_executor()` and `FunctionToolset`'s per-tool timeout handling; `run_in_executor()`
  and `is_async_callable()` keep the exact signatures this package calls in
  `pydantic_ai_skills/local.py`, the new behavior only activates inside that context manager
  (which `SkillsToolset`/`local.py` never enter), and `SkillsToolset` (a `FunctionToolset`
  subclass) doesn't override the touched timeout-handling method — so the change is fully
  transparent here. `#7571` (tool-result message ordering for Bedrock) and `#7572` (unknown-tool
  retry message filtering) were checked directly against their file lists and confirmed to
  touch only `_agent_graph.py`/`messages.py`/`tool_manager.py` internals, not
  `AbstractCapability`, `AbstractToolset`, `RunContext`, or `defer_loading` semantics.
  `pydantic-ai-harness` `v0.23.0` (`ManagedPrompt` baggage/`FallbackCompaction`) and `v0.24.0`
  (serializer presets, `FileSystem` path/failure handling, `PlaywrightBrowser` and
  `YouSearch`/`YouResearch` capabilities) are entirely harness-internal — this package has no
  dependency on `pydantic-ai-harness`, so these are tracked but out of scope as usual.
  Verified empirically: `pytest` passes identically against both `pydantic-ai-slim==2.33.0`
  (latest) and `pydantic-ai-slim==1.105.0` (the declared floor) — 550 passed, 1 pre-existing
  failure (`test_discover_skills_os_error_handling`, a `chmod(0o000)` permission simulation
  that has no effect when tests run as root in this environment; unrelated to pydantic-ai and
  identical on both versions). `pre-commit run --all-files` (ruff, ruff-format, mypy) is clean.
  The private symbols this package imports
  (`pydantic_ai._function_schema.FunctionSchema`/`function_schema`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.is_async_callable`/
  `run_in_executor`) are unchanged in signature and behavior for this package's usage.

## 2026-08-18

- **pydantic/pydantic-ai**: checked through `v2.31.1` (published 2026-08-18). Reviewed
  `v2.31.0`–`v2.31.1`.
- **pydantic/pydantic-ai-harness**: checked through `v0.22.0` (published 2026-08-18).
  Reviewed `v0.21.0`–`v0.22.0`.
- **Verdict**: No action needed. `v2.31.0` (#7292 `UIEventStream`/`AGUIEventStream`,
  #7018 `FallbackModel` span attribution, #7464 Temporal sandbox passthrough) and `v2.31.1`
  (#7374 Bedrock structured-output denylist, #7469 Gemini `thinking_level` fallback) only
  touch AG-UI event streaming, span/telemetry attribution, Temporal workflow sandboxing, and
  model-provider-specific request shaping — none of it is in `SkillsToolset`/`SkillsCapability`,
  tool registration, or `RunContext`. `pydantic-ai-harness` `v0.21.0` (#591, #626, #627) is
  docs/marketing only, and `v0.22.0` (#364 protected-pattern read-only walkers, #439
  `PromptInjectionDefender`, #593 `CodeMode`/`run_code` shell-tool folding, #639 doc model-name
  updates) is entirely harness-internal (`CodeMode`, walkers, prompt-injection defense) —
  this package has no dependency on `pydantic-ai-harness`, so these are tracked but out of
  scope as usual. The private symbols this package imports
  (`pydantic_ai._function_schema.FunctionSchema`/`function_schema`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.is_async_callable`/
  `run_in_executor`) are unchanged in this window; no PR touched `_function_schema.py`,
  `_griffe.py`, or `_utils.py`.

## 2026-08-14

- **pydantic/pydantic-ai**: checked through `v2.30.0` (published 2026-08-13). Reviewed
  `v2.27.0`–`v2.30.0`, plus the `v1` backport line `v1.107.2`–`v1.107.5`.
- **pydantic/pydantic-ai-harness**: checked through `v0.20.0` (published 2026-08-13).
  Reviewed `v0.18.1` and `v0.20.0`.
- **Verdict**: No action needed. `v1.107.2`/`v2.27.1`/`v1.107.4`/`v2.28.0`/`v1.107.5`/`v2.30.0`
  are security fixes to the local dev web chat UI (`Agent.to_web()`, `clai web`) and the
  `web_fetch` tool's download size — this package doesn't wrap either. `v2.29.0`'s FastMCP
  4 / MCP SDK v2 support in `MCPToolset` and new model providers (Snowflake, Crusoe, Azure
  AI Voice Live) aren't used here. `v2.29.0`'s "include parameter descriptions in rendered
  tool signatures" (#6487) only touches `function_signature.py` and `tools.py`, confirmed by
  reading the PR's file list directly — `_griffe.py` and `doc_descriptions()`'s signature and
  return shape are untouched, so `pydantic_ai_skills/toolset.py`'s
  `doc_descriptions(f, sig, docstring_format='auto')` call keeps working as-is. `v2.30.0`'s
  deferred-tool availability gate (#7271, #7442 — a fail-closed load→reveal→call ordering
  enforced via `ModelRetry`) is explicitly documented upstream as non-breaking for
  `AbstractCapability`/`AbstractToolset` implementers; `SkillsCapability` just forwards
  `defer_loading`/`id` to the base class and implements no deferral logic of its own, so
  nothing here depends on the old ordering. The private symbols this package imports
  (`pydantic_ai._function_schema`, `pydantic_ai._griffe.doc_descriptions`,
  `pydantic_ai._utils.is_async_callable` / `run_in_executor`) are unchanged.
  `pydantic-ai-harness` releases (realtime speech support, compaction estimator tweaks) are
  irrelevant — this package has no dependency on `pydantic-ai-harness`. See the corresponding
  PR for full triage notes.

## 2026-08-07

- **pydantic/pydantic-ai**: checked through `v2.26.0` (published 2026-08-06). Reviewed
  `v2.23.0`–`v2.26.0`.
- **pydantic/pydantic-ai-harness**: checked through `v0.18.0` (published 2026-08-05).
  Reviewed `v0.17.0`–`v0.18.0`.
- **Verdict**: No action needed. The two `AbstractCapability` bug fixes in `v2.23.0`
  (capability container rebinding via `dataclasses.replace`, and `wrap_run_event_stream`
  / node hooks now firing under `agent.iter()`) don't touch anything `SkillsCapability`
  does — it's a plain dataclass (no custom `__init__` to break rebinding) and implements
  none of the node/event-stream hooks. `v2.26.0`'s new tool-deferral machinery
  (`ToolAvailabilityDeltaPart`, native per-provider deferral channels) is transparent to
  us: `SkillsCapability` already used the existing `defer_loading`/`id` fields, and their
  semantics are unchanged. `RunContext.cancel()` and `AgentRun.cancel()` are additive.
  The private symbols this package imports (`pydantic_ai._function_schema`,
  `pydantic_ai._griffe.doc_descriptions`, `pydantic_ai._utils.is_async_callable` /
  `run_in_executor`) are unchanged. `pydantic-ai-harness` releases (browser-use agent
  delegation, spend limits) are irrelevant — this package has no dependency on
  `pydantic-ai-harness`. See the corresponding PR for full triage notes.

## 2026-08-01

- **pydantic/pydantic-ai**: checked through `v2.22.0` (published 2026-08-01T02:27:00Z)
- **pydantic/pydantic-ai-harness**: checked through `v0.15.0` (published 2026-08-01)
- **Verdict**: No action needed. Nothing in this window changes the private symbols this
  package imports (`pydantic_ai._function_schema`, `pydantic_ai._griffe`, `pydantic_ai._utils`)
  or the public `AbstractToolset` / `AbstractCapability` / `RunContext` / tool-registration
  surface this package depends on. See the corresponding PR for full triage notes.
