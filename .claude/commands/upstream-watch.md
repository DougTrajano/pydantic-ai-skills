---
description: Review pydantic-ai releases (which now include pydantic-ai-harness) published since the last watch entry, and record a verdict in .github/upstream-watch.md
allowed-tools: Bash, Read, Grep, Glob, Edit, Write, WebFetch
---

# Upstream watch

One upstream repository, [`pydantic/pydantic-ai`](https://github.com/pydantic/pydantic-ai),
can break this package without any change here. It holds two things we depend on:

- **pydantic-ai** (`pydantic_ai_slim/`) — the framework this package wraps. It imports
  several of its **private** symbols, which no deprecation policy protects.
- **pydantic-ai-harness** (`src/pydantic_ai_harness/`) — a **required runtime dependency**.
  [`SkillsCapability`](../../pydantic_ai_skills/capability.py) is built directly on its
  public `Skills` class. The standalone `pydantic/pydantic-ai-harness` repository is
  **archived**; harness is developed, tagged and released from `pydantic/pydantic-ai` and
  still ships to PyPI as `pydantic-ai-harness`. Do not query the archived repo — its
  releases stop at `v0.36.0`. Harness reached **1.0** at `pydantic-ai` `v2.84.0`
  (2026-12-22, PRs #18583/#19653) and now follows
  [Pydantic AI's version policy](https://ai.pydantic.dev/version-policy/): no intentional
  breaking change in a minor release, and a deprecated name keeps working with a
  `HarnessDeprecationWarning` until the next harness *major*. Before 1.0, `0.x` signalled
  API stability rather than maturity and could break between minors with only a
  deprecation warning "where practical" — keep that distinction in mind when reading an
  entry in `.github/upstream-watch.md` dated before 2026-12-26.

This routine is the standing review that catches both. It produces one entry in
`.github/upstream-watch.md` and, when action is needed, the issue or PR that fixes it.

Run it weekly, or on demand before a release.

## 1. Establish the lower bound

Read the **top entry** of `.github/upstream-watch.md`. Its "checked through" tag is the
lower bound for this run — you are reviewing everything published *after* it. Note today's
date for the new entry heading.

## 2. Collect the releases

Harness and pydantic-ai release together, but the version mapping changed at harness 1.0.
Before `pydantic-ai` `v2.84.0`, a `pydantic-ai` release `v2.N.P` shipped `pydantic-ai-harness`
`0.N.P` (the harness minor and patch followed pydantic-ai's directly). From `v2.84.0` on,
harness (and Pax) use `1.N.P`, where `N = <pydantic-ai minor> - 84`: harness `1.0.0` shipped
with `v2.84.0`, so harness `1.1.0` will ship with `v2.85.0`, and so on
(`src/pydantic_ai_harness/pyproject.toml`'s `format-jinja` comment spells out the offset).
Either way, the `pydantic-ai` release notes are the single changelog for both. Harness PRs
carry the `pkg:harness` label; core PRs carry `pkg:core`.

A plain `gh release` or `gh pr` subcommand uses GitHub's GraphQL API, which some
environments running this routine (including Claude Code Remote sessions) refuse; prefer
the REST equivalents, which work everywhere `gh` does:

```bash
gh api repos/pydantic/pydantic-ai/releases --paginate -q '.[] | [.tag_name, .published_at, .prerelease] | @tsv'
gh api repos/pydantic/pydantic-ai/releases/tags/<tag>
```

If `gh api` itself is refused for an unattached public repository, `add_repo` (read access)
plus `WebFetch` against `https://github.com/pydantic/pydantic-ai/releases` and
`.../releases/tag/<tag>` works as a fallback — `WebFetch` paraphrases rather than quoting a
long release body verbatim, so for the Compatibility Notes section ask it to quote short
excerpts with PR numbers rather than the whole section at once.

Everything newer than the lower bound is in scope. Skip the `v1.x` backport line
(`pyproject.toml` declares `pydantic-ai-slim>=2.38`, so v1 is not a supported
configuration) and the `clai2-bleeding` pre-release (its notes say "Not a release").
The changelog excludes `docs`, `chore` and `pkg:clai2` PRs, so a harness-only chore will not
appear in the notes — diff the source (below) rather than trusting the notes for that.

Then check `main`, not only the tagged releases, so a change that is merged but unreleased
is known before it lands:

```bash
git clone --depth 1 https://github.com/pydantic/pydantic-ai /tmp/upstream/pydantic-ai
git -C /tmp/upstream/pydantic-ai log -1 --format='%h %cd'
```

Record the `main` commit you reviewed in the entry. For a tag-to-tag or tag-to-`main`
comparison, fetch the earlier tag with `git fetch --depth 1 origin tag <tag>` and `diff -rq`
the paths named in section 3.

Read each release body. When a note is ambiguous about what a PR actually touched, open the
PR's file list rather than guessing — that is what turns a scary-sounding release note into
a confident "no action".

## 3. Assess impact against what this package actually uses

Two narrow surfaces. Check each release against them specifically.

### 3a. pydantic-ai private imports

Under `pydantic_ai_slim/pydantic_ai/` on `main`.

The real risk — no deprecation policy protects these:

- `pydantic_ai._function_schema` → `FunctionSchema`, `function_schema`, used in
  [types.py](../../pydantic_ai_skills/types.py)
- `pydantic_ai._griffe` → `doc_descriptions`, called in
  [types.py](../../pydantic_ai_skills/types.py) as
  `doc_descriptions(f, sig, docstring_format='auto')` — verify the *signature and return
  shape*, not just that the module still exists
- `pydantic_ai._utils` → `is_async_callable`, `run_in_executor`, used in
  [local.py](../../pydantic_ai_skills/local.py)
- `pydantic_ai.tools.GenerateToolJsonSchema` (public, but tracked alongside them)

[tests/test_pydantic_ai_compat.py](../../tests/test_pydantic_ai_compat.py) is the tripwire
for these. If a symbol moved, that test is what must be updated — keep it in sync with what
the code actually imports.

One annotation is **not** covered by that tripwire and cannot be:
[types.py](../../pydantic_ai_skills/types.py) annotates four decorators as
`_function_schema.DocstringFormat`, which does not exist at runtime — `DocstringFormat` is
public (`pydantic_ai.tools`) and `_function_schema` only re-exports it under
`if TYPE_CHECKING`. The annotation resolves for mypy and never evaluates at runtime because
`types.py` uses `from __future__ import annotations`. So an upstream release that drops that
`TYPE_CHECKING` import would break `mypy` here while every test still passes. Check it by
running `mypy`, not by running `pytest`. (Pre-dates v2; noted here because release notes
will never mention a `TYPE_CHECKING` import.)

Also relevant on the pydantic-ai side:

- **`AbstractCapability`** — the base class behind `SkillsCapability`, which overrides
  `apply` and `visit_and_replace` to expose one deferred leaf per skill, and `get_toolset`
  to contribute the bundled-file tools. The invariants those overrides rely on are recorded
  in [AGENTS.md](../../AGENTS.md); a change to how a container's contributions are collected
  reaches them.
- **`AbstractToolset` and `RunContext`** — every tool in
  [_toolset.py](../../pydantic_ai_skills/_toolset.py) takes `ctx: RunContext[Any]` first,
  and the `require_loaded` gate reads `ctx.active_capability_ids`.

### 3a½. Inherit harness's behavior, except where it breaks this package's code

This package deliberately does not pin its own defaults for options harness owns (e.g.
`Skills.__init__`'s `missing_directories`, `duplicate_names`). When a release changes one
of those defaults, the question is never "should we restore the old behavior" — it's
"does the new default break something `pydantic_ai_skills` actually relies on." If it
doesn't (the package still functions correctly, only the diagnostics or a test's own
assumption changed), update the test to match the new reality and record the change in
the log; do not add a pinning option to `capability.py` just to preserve how things used
to work. Only override a harness default when the new one would make this package's own
code behave incorrectly, not merely differently — e.g. silently violating an invariant
`AGENTS.md` or a test actually depends on, not just a docs example that reads differently
than before.

### 3b. The harness `Skills` surface

Source: `src/pydantic_ai_harness/pydantic_ai_harness/skills/` on `main`
(`_capability.py`, `_loader.py`, `__init__.py`, `README.md`). Diff that directory between
the lower-bound tag and `main` first; an empty diff settles the harness side.

`SkillsCapability` constructs `pydantic_ai_harness.Skills` and re-emits the leaves it
produces (at construction before harness 0.52, from `for_run` since). What it depends on,
all of it public:

- `Skills.__init__` — `directories` positionally, `include` / `exclude` keyword-only
- `Skills.apply()` yields `pydantic_ai.capabilities.Capability` leaves, each with an `id`
  equal to the skill's **directory name**, a `get_instructions()` returning a `list[str]`,
  and **no toolset** of its own
- harness discovers only the **immediate children** of a library, validates that a
  `SKILL.md`'s frontmatter `name` matches its directory, and rejects a library that is
  itself a skill package

[tests/test_harness_compat.py](../../tests/test_harness_compat.py) pins every one of these.
**Running the suite against a new harness release is the fastest way to check it** — that
file is designed to fail loudly rather than let a change surface as odd runtime behaviour.

Two harness changes would **silently change behaviour rather than fail a test**, so read
release notes for them specifically:

- **harness starts loading bundled files or resolving `${SKILL_DIR}`.** Today it
  deliberately does neither, which is the gap this package fills. If that changes,
  `read_skill_resource` / `run_skill_script` and the placeholder substitution in
  `capability.py` would overlap or conflict with harness's own, and `SkillsCapability`
  would need to stop adding them.
- **harness changes how it derives a skill's name from a directory.**
  [packages.py](../../pydantic_ai_skills/packages.py)'s `index_libraries` and
  [_parsing.py](../../pydantic_ai_skills/_parsing.py)'s `validate_skill_name` both mirror
  that rule. If they desynchronize, the bundled-file tools stop finding packages for skills
  that are on the model's catalog — the model sees a skill it cannot read the files of.

### 3c. Version floor and Python support

Since harness `0.51`, harness pins `pydantic-ai-slim` to the **exact** release it was built
with (`pydantic-ai-slim==<same version>` in
`src/pydantic_ai_harness/pyproject.toml`), rather than declaring a range. So a floor is a
*co-released pair*, never an independent harness version plus an independent slim version.
Any change to this package's floor must move `pydantic-ai-harness`, `pydantic-ai-slim` in
[pyproject.toml](../../pyproject.toml) *and* the `floor` pin in the `deps` matrix axis of
[ci.yml](../../.github/workflows/ci.yml) together.

Also check `requires-python` in both `pydantic_ai_slim/pyproject.toml` and
`src/pydantic_ai_harness/pyproject.toml` on `main`. Both are `>=3.11` today; this package
still declares 3.10, which resolves to older releases automatically via `Requires-Python`.
Flag it if a change makes that resolution fail or silently pick a very old release.

Not in scope, and worth stating explicitly in the verdict so the next run doesn't re-triage
it: model providers, the local dev web chat UI (`Agent.to_web()`, `clai web`), `web_fetch`,
MCP client support, and durable-execution engines (Temporal, DBOS, Prefect). Other harness
features this package does not touch — compaction, spend limits, `Shell`, `FileSystem`,
`CodeMode` — are also out of scope, but say so per release rather than dismissing harness
wholesale: only the `Skills` surface above is load-bearing here.

## 4. Verify empirically when anything looks close

Do not settle a real question by reading release notes alone. Test the latest PyPI release
and, when `main` has unreleased changes under section 3's paths, `main` itself:

```bash
uv pip install --system --upgrade "pydantic-ai-harness[skills]" pydantic-ai-slim && pytest
# unreleased main (both are in the one monorepo checkout):
uv pip install --system -e /tmp/upstream/pydantic-ai/pydantic_ai_slim -e /tmp/upstream/pydantic-ai/src/pydantic_ai_harness && pytest
```

**Test the declared floor in a clean virtualenv, not by downgrading in place.** Repeated
`--ignore-installed` installs leave a mixed tree that reports one version while running
another, which silently invalidates the result:

```bash
python -m venv /tmp/floor && /tmp/floor/bin/pip install -e ".[test,git,s3]" \
  "pydantic-ai-harness[skills]==0.28.1" "pydantic-ai-slim==2.38.0"
/tmp/floor/bin/python -m pytest
```

This is not a formality. During the v2 work the floor was set to `pydantic-ai-slim` 2.37
because that was harness 0.28's own floor — but `AbstractCapability.visit_and_replace`,
which `SkillsCapability` overrides, only exists from 2.38. Nothing caught it until the
suite was actually run at the declared floor in a clean environment. **Adopting a floor
because a dependency declares it is a guess; running the suite against it is the check.**

Note also that CI's lint job runs `mypy` through pre-commit, in an environment where
*neither* pydantic-ai nor harness is installed — so it type-checks against `Any` and
catches different errors than a local `mypy` does. Reproduce it with
`pre-commit run --all-files` rather than a bare `mypy` when a lint failure looks puzzling.

## 5. Record the entry

Prepend a new `## YYYY-MM-DD` section to `.github/upstream-watch.md`, above the previous
top entry, following the existing format exactly:

- **pydantic/pydantic-ai**: checked through `<tag>` (published `<date>`), reviewed `<range>`,
  and the `main` commit reviewed (`<sha>`, `<date>`)
- **pydantic-ai-harness**: the PyPI version checked through (`0.N.P` matching `pydantic-ai`
  `v2.N.P` for a release before `v2.84.0`; `1.N.P` matching `v2.(84+N).P` from `v2.84.0` on —
  see section 2), and the `skills/` diff result
- **Verdict**: what you concluded and *why*, naming the specific releases, PR numbers, and
  symbols you checked.

Write the verdict so a future reader can tell whether you actually verified something or
merely assumed it. A vague "no breaking changes" entry is worse than useless — it looks like
coverage while providing none. Always close by confirming the status of both the
private-symbol surface and the harness `Skills` surface, on the release and on `main`.

The log is append-only. **Do not edit past entries** — entries before 2026-09 conclude that
harness is out of scope because this package did not depend on it, and entries before
2026-10-16 collect harness releases from the now-archived `pydantic/pydantic-ai-harness`
repo. Both were true when written. Leave them as the record of what was known at the time.

## 6. Open the PR

Branch, commit the log entry, and open a PR. If the review found real impact, file the issue
or include the fix, and reference it from the verdict.

**Do not skip the entry when the verdict is "no action".** The log's value is the unbroken
chain of lower bounds; a missing week silently widens the next run's range.
