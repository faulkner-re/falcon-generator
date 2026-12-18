# Falcon Generator

A Jekyll-compatible static site generator written in Python, by **Faulkner Reliability Labs**.

Falcon Generator is the build half of the Falcon toolchain. Its companion,
[Falcon-SSM](https://github.com/faulkner-re/Falcon-SSM), manages the Caddy web server and the
sites it hosts. The goal is a stable, flexible replacement for Jekyll and Hugo.

> **Status:** early development. See the [issues](https://github.com/faulkner-re/falcon-generator/issues) for the roadmap.

## Goals

- **Jekyll content compatibility first:** existing Jekyll content (`_posts/`, `_drafts/`, `_data/`,
  collections, YAML front matter, permalink styles) builds unchanged.
- **Jinja2 templates:** layouts and includes keep Jekyll's structure (`layout:` chaining,
  `_includes/`, `site` / `page` / `content`) but use Jinja2 instead of Liquid.
- **Accessible, vanilla front end:** semantic HTML5 and CSS3 first (WCAG 2.2 AA), with minimal
  JavaScript used only for progressive enhancement.
- Stable output: deterministic builds written to `_site/`.
- Simple configuration in `falcon.toml`.
- Secure by default: templates autoescape, YAML is loaded with `safe_load` only.

## Site layout

```txt
falcon.toml
_posts/
  2026-12-18-example-post.md
_layouts/
  default.html
_includes/
_data/
assets/
_site/          <- generated output (git-ignored)
latest.log      <- log of the most recent run (git-ignored)
```

## Usage

Requires Python 3.12+.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
falcon build            # or: python3 app.py build
pytest
ruff check .
```

Each run overwrites `latest.log` with a full DEBUG log; warnings and errors also go to the terminal
(`--verbose` shows progress too).

## Configuration

Copy `falcon.example.toml` to `falcon.toml`. TOML is read with Python's built-in `tomllib`.

## Planned stack

Jinja2 (templates), markdown-it-py (CommonMark), PyYAML (front matter), Pygments (highlighting),
watchfiles (dev server). Dependencies are added as each feature lands.

## License

Copyright 2026 Matt Faulkner. Licensed under the [Apache License 2.0](LICENSE).

You may use, modify and sell this software. If you redistribute it or a modified version, keep the
copyright notices and include the credit in [NOTICE](NOTICE), as the license requires.
