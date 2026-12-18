# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

**Falcon Generator** (Faulkner Reliability Labs, GitHub org `faulkner-re`): a Jekyll-compatible static site
generator in Python, replacing the owner's Jekyll and Hugo setups. The companion repo `faulkner-re/Falcon-SSM`
manages the Caddy web server and will call this tool to build sites, so keep the CLI's exit codes and output stable.

The roadmap lives in GitHub issues. The package is `falcon_generator/` and is not named `falcon`, because that name
collides with the Falcon web framework on PyPI. The CLI command is `falcon`.

## Commands

```sh
pip install -e ".[dev]"     # into a .venv
falcon build --source DIR    # or python3 app.py build; see --help for overrides
pytest                      # all tests; single test: pytest tests/test_cli.py::test_build_writes_latest_log
ruff check . && ruff format --check .
```

## Decisions

- **Jekyll content compatibility first**: `_posts/YYYY-MM-DD-slug.md`, `_layouts/`, `_includes/`, `_data/`, YAML front
  matter, Jekyll permalink styles. Hugo comes later.
- Output goes to `_site/`. Site config is `falcon.toml` (stdlib `tomllib`). See `falcon.example.toml`.
  `falcon_generator/config.py` validates it: `[site]` keeps unknown keys for templates, `[build]` rejects them.
  Don't log custom `[site]` values, which may be private.
- Packaging is plain pip, not uv.
- Templates: **Jinja2** (decided in issue #4; Liquid is not supported, and the owner converts templates by hand). Keep
  Jekyll's structure (`layout:` chaining, `_includes/`, `site`/`page`/`content`) with autoescape on.
- Generated and starter HTML: accessible (WCAG 2.2 AA, semantic landmarks), vanilla HTML5 + CSS3 first, with minimal
  JavaScript used only for progressive enhancement. No front-end frameworks or CDNs.
- Front matter: YAML `---` (only `yaml.safe_load`) or TOML `+++`.
- Logging: use the `falcon` logger (`falcon_generator/logging_setup.py`). Each run overwrites `latest.log`
  with a DEBUG log, and stderr gets WARNING and above (INFO with `--verbose`).
- Approved dependencies: Jinja2, markdown-it-py, PyYAML, Pygments, watchfiles. Ask before adding others. Add each
  one to `pyproject.toml` only when the feature that needs it lands.

## Conventions (from `.github/copilot-instructions.md`)

- Prefer simplicity, maintainability, security, readability, stability. Never use single-character variable names.
- Avoid global state; favor composition over inheritance; document public APIs; write tests.
- **Comment out unused code instead of deleting it.**
- Use async only where it materially helps I/O concurrency.
- Naming: `snake_case` variables/functions, `PascalCase` classes, `_leading_underscore` for private, `UPPER_SNAKE_CASE` constants.
- Security: no hardcoded secrets (use env vars), validate input, autoescape templates, never write outside the
  destination dir, avoid `shell=True`, log security-relevant events.

`.github/agents/caveman-mode.agent.md` is a Copilot custom agent for terse replies; it is not a project rule.
