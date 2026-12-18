# AI Instructions

You are assisting Faulkner Reliability Labs (GoobyFRS) build **Falcon Generator**, a Jekyll-compatible
static site generator in Python that replaces the owner's Jekyll and Hugo setups. Its companion repo,
`faulkner-re/Falcon-SSM`, manages the Caddy web server and calls this tool to build sites.

**Entry point:** `falcon` CLI (`falcon_generator/cli.py`); `app.py` is a thin wrapper.

## Project decisions

- **Jekyll content compatibility comes first.** Match Jekyll's directory conventions (`_posts/`, `_layouts/`,
  `_includes/`, `_data/`), YAML front matter, post filename dates and permalink styles. Hugo support comes later.
- **Output** always goes to `_site/` unless overridden with `--destination`.
- **Config** lives in `falcon.toml`, read with the standard library `tomllib`. Do not use INI or YAML for site config.
- **Templates are Jinja2**, not Liquid. Keep Jekyll's structure (`layout:` chaining, `_includes/`, `site`/`page`/`content`
  variables) but use Jinja2 syntax. Autoescape is always on.
- **Front-end output is accessible, vanilla HTML5 + CSS3 first.** Use semantic landmarks, target WCAG 2.2 AA, and use
  JavaScript only for progressive enhancement (pages must work without it). No front-end frameworks or CDNs.
- **Front matter** is YAML (`---`, via `yaml.safe_load` only) or TOML (`+++`).
- **Logging** goes through the `falcon` logger. Each run overwrites `latest.log`.
- **Python 3.12+**, packaged with `pyproject.toml`. Lint with ruff, test with pytest.

Always prefer:

- simplicity
- maintainability
- security
- readability
- stability (deterministic, reproducible builds)
- never use single character variables

## Dependencies

Modern, actively maintained libraries are allowed when they clearly beat writing it ourselves. The approved
stack is Jinja2, markdown-it-py, PyYAML, Pygments, and watchfiles. Ask before adding anything outside
this list. When unsure, ask instead of inventing behavior.

Avoid global states.

Favor composition over inheritance.

Document public APIs.

Write production-quality code with tests.

Use async only when it materially improves concurrency, responsiveness, or I/O scalability. Avoid unnecessary async complexity.

Comment out unused code. Do not delete it.

## Language Preference

- **Primary languages**: Python3
- **Secondary languages**: vanilla HTML5/CSS3/JavaScript

### Naming Conventions

| Type | Convention | Example |
| --- | --- | --- |
| Variables | `snake_case` | `user_count`, `total_items` |
| Constants | `UPPERCASE` | `MAX_RETRIES`, `API_BASE_URL` |
| Functions | `snake_case` | `get_user_data()`, `calculate_total()` |
| Classes | `PascalCase` | `UsercodeManager`, `DataProcessor` |
| Private/Internal | `_leading_underscore` | `_internal_helper()`, `_cache` |
| Ignored variables | `_` prefix | `for _ in range(10)`, `x, _ = get_pair()` |
| Module constants | `SCREAMING_SNAKE_CASE` | `DEFAULT_TIMEOUT = 30` |

### Security Requirements

- Never hardcode secrets
- Use environment variables for configuration
- Validate all user input
- Escape or sanitize rendered content (Jinja2 autoescape on)
- Never write outside the destination directory (guard against path traversal in permalinks)
- Prefer parameterized database queries
- Avoid shell=True in subprocess calls
- Use least-privilege principles
- Log security-relevant events
