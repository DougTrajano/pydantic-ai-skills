# Examples

This folder contains runnable examples demonstrating how to use `pydantic-ai-skills` in different scenarios. Most scripts spin up a Pydantic AI agent as a web server using [uvicorn](https://uvicorn.dev/) on `http://127.0.0.1:7932`.

## Contents

| File | Description |
|------|-------------|
| `basic_usage.py` | Minimal setup: one skill library exposed through `SkillsCapability`. |
| `advanced_usage.py` | Multiple skills directories, DuckDuckGo search tool, `httpx` URL fetcher, and a filesystem sandbox. |
| `git_registry_usage.py` | Loads skills from a remote Git repository using `GitSkillsRegistry` (clones the public Anthropic skills repo) and reports the commit it landed on. |
| `programatic_skills.py` | Defines a skill entirely in Python using the `resource` / `script` decorators — HR Analytics Agent backed by a HuggingFace dataset. |
| `debug_local_logging.py` | Development-focused example that runs file-based skill scripts in-process for breakpoint debugging and writes a local execution log file. |
| `sandbox_opensandbox.py` | Agent whose skill scripts run in an [OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) container, via a custom `SkillScriptExecutor` wired in through `SkillsCapability`. Needs `pip install -e ".[examples,opensandbox]"` and a reachable OpenSandbox server. |
| `sandbox_floo.py` | Agent whose skill scripts run in a [Floo](https://getfloo.com) micro-VM sandbox, via a custom `SkillScriptExecutor` wired in through `SkillsCapability`. Needs `pip install -e ".[examples,floo]"` and a `FLOO_API_KEY`. |
| `sandbox_localsandbox.py` | Agent whose skill scripts run in a [LocalSandbox](https://github.com/coplane/localsandbox) virtual filesystem (just-bash + Pyodide, no container runtime), via a custom `SkillScriptExecutor` wired in through `SkillsCapability`. Needs `pip install -e ".[examples,localsandbox]"`. |

The sandbox examples use executors that ship with the package (`pydantic_ai_skills.sandboxes`), so they stay as short as the other examples — only the `script_executor=` argument differs from `basic_usage.py`.

Use the bundled `data-analysis` skill to exercise them. It profiles and aggregates a 96-row sales dataset — group revenue by region, sum units by category, filter by channel — using only the standard library, so it does real work with no network and no third-party packages. Every script produces byte-identical output on the host and in a sandbox, exit codes included, which is the property that makes swapping executors safe.

The other scripted skill, `arxiv-search`, needs the `arxiv` package plus network access, so it runs under OpenSandbox or Floo only if the image provides them.

### Bundled skills

| Path | Skills |
|------|--------|
| `skills/` | `web-research`, `arxiv-search`, `pydanticai-docs`, `data-analysis` |
| `anthropic-skills/` | Anthropic's official skill collection (algorithmic-art, canvas-design, docx, pdf, pptx, slack-gif-creator, webapp-testing, and more) |

Each of these is a **library**: its immediate children are the skill packages. Pass the library, not
a package, and note that nesting is not searched — `skills/research/arxiv-search/` would not be
found under `skills/`.

## Prerequisites

### Python version

Python **3.10** or higher is required.

### Dependency group

Install the `examples` optional dependency group from the project root:

```bash
pip install -e ".[examples]"
# or with uv
uv sync --extra examples
```

See [`pyproject.toml`](../pyproject.toml) for the full up-to-date list of packages included in this group.

## Environment variables

Create an `examples/.env` file (or export the variables in your shell) before running any example.

### Required

| Variable | Description |
|----------|-------------|
| `PYDANTIC_AI_GATEWAY_API_KEY` | API key for the [Pydantic AI Gateway](https://ai.pydantic.dev/), which proxies the `gateway/openai:*` model strings used by all examples. |

### Optional

| Variable | Description |
|----------|-------------|
| `LOGFIRE_TOKEN` | [Logfire](https://logfire.pydantic.dev/) write token for tracing and observability. If omitted, traces are printed to the console but **not** sent to logfire.dev (a credential warning may appear). Set `LOGFIRE_SEND_TO_LOGFIRE=false` to suppress the warning entirely. |

### Example `.env` file

```dotenv
# Pydantic AI Gateway (required)
PYDANTIC_AI_GATEWAY_API_KEY="your-gateway-api-key"

# Logfire observability (optional)
LOGFIRE_TOKEN="your-logfire-token"
```

## Running an example

```bash
# from the repo root
python -m examples.basic_usage
```

The agent will be available at `http://127.0.0.1:7932`.
