"""Load and validate the ``falcon.toml`` site configuration.

Key names follow Jekyll's ``_config.yml``. They are grouped into two tables:
``[site]`` describes the site and accepts custom keys for templates, while
``[build]`` controls the generator and rejects keys it does not know.
"""

import difflib
import logging
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from falcon_generator import DEFAULT_CONFIG_FILE, DEFAULT_LOG_FILE, DEFAULT_OUTPUT_DIR
from falcon_generator.logging_setup import LOGGER_NAME

DEFAULT_ENVIRONMENT = "development"
ENVIRONMENT_VARIABLES = ("FALCON_ENV", "JEKYLL_ENV")
PERMALINK_STYLES = ("date", "pretty", "ordinal", "weekdate", "none")

# Always excluded. A site's own ``exclude`` list adds to these, as in Jekyll 4.
ALWAYS_EXCLUDED = (
    DEFAULT_CONFIG_FILE,
    DEFAULT_LOG_FILE,
    "Gemfile",
    "Gemfile.lock",
    "node_modules",
    "vendor/bundle",
    "vendor/cache",
    "vendor/gems",
    "vendor/ruby",
)

_TYPE_NAMES = {str: "a string", bool: "true or false", tuple: "a list of strings"}
_logger = logging.getLogger(LOGGER_NAME)


class ConfigError(Exception):
    """The site configuration is unusable. ``problems`` holds one message per fault."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class SiteSettings:
    """The ``[site]`` table. Keys Falcon does not know are kept in ``custom``."""

    title: str = ""
    description: str = ""
    url: str = ""
    baseurl: str = ""
    custom: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BuildSettings:
    """The ``[build]`` table."""

    destination: str = DEFAULT_OUTPUT_DIR
    permalink: str = "date"
    timezone: str = "UTC"
    exclude: tuple[str, ...] = ()
    include: tuple[str, ...] = (".htaccess",)
    keep_files: tuple[str, ...] = (".git", ".svn")
    future: bool = False
    show_drafts: bool = False


@dataclass(frozen=True)
class ConfigOverrides:
    """Command-line values that win over ``falcon.toml``. ``None`` means not given."""

    destination: Path | None = None
    baseurl: str | None = None
    future: bool | None = None
    show_drafts: bool | None = None


@dataclass(frozen=True)
class FalconConfig:
    """The resolved configuration for one run."""

    source_dir: Path
    destination_dir: Path
    environment: str
    site: SiteSettings
    build: BuildSettings


_SITE_DEFAULTS = {
    item.name: getattr(SiteSettings(), item.name)
    for item in fields(SiteSettings)
    if item.name != "custom"
}
_BUILD_DEFAULTS = {item.name: getattr(BuildSettings(), item.name) for item in fields(BuildSettings)}


def load_config(
    source_dir: Path,
    environment_variables: Mapping[str, str],
    config_path: Path | None = None,
    overrides: ConfigOverrides | None = None,
) -> FalconConfig:
    """Load, validate and resolve the configuration for ``source_dir``.

    Args:
        source_dir: Root of the site being built.
        environment_variables: Usually ``os.environ``. Supplies ``FALCON_ENV`` or ``JEKYLL_ENV``.
        config_path: Config file to read. Defaults to ``falcon.toml`` in ``source_dir``,
            which may be absent; a file named explicitly must exist.
        overrides: Command-line values that replace the file's values.

    Raises:
        ConfigError: If the file cannot be read or any value is invalid.
    """
    overrides = overrides or ConfigOverrides()
    source_dir = source_dir.resolve()
    document = _read_document(source_dir, config_path)
    problems: list[str] = []

    _check_tables(document, problems)
    site = _parse_site(document.get("site", {}), problems)
    build = _parse_build(document.get("build", {}), problems)

    if overrides.baseurl is not None:
        site = replace(site, baseurl=overrides.baseurl)
    if overrides.future is not None:
        build = replace(build, future=overrides.future)
    if overrides.show_drafts is not None:
        build = replace(build, show_drafts=overrides.show_drafts)

    site = _normalize_site(site, problems)
    _check_build(build, problems)
    destination_dir = _resolve_destination(source_dir, build, overrides, problems)
    if problems:
        raise ConfigError(problems)

    build = replace(build, exclude=tuple(dict.fromkeys((*ALWAYS_EXCLUDED, *build.exclude))))
    config = FalconConfig(
        source_dir=source_dir,
        destination_dir=destination_dir,
        environment=_select_environment(environment_variables),
        site=site,
        build=build,
    )
    _log_config(config)
    return config


def _read_document(source_dir: Path, config_path: Path | None) -> dict[str, Any]:
    path = config_path or source_dir / DEFAULT_CONFIG_FILE
    try:
        with path.open("rb") as config_file:
            document = tomllib.load(config_file)
    except FileNotFoundError as error:
        if config_path is None:
            _logger.info("No %s in %s; using defaults", DEFAULT_CONFIG_FILE, source_dir)
            return {}
        raise ConfigError([f"Config file does not exist: {path}"]) from error
    except OSError as error:
        raise ConfigError([f"Cannot read {path}: {error.strerror}"]) from error
    except UnicodeDecodeError as error:
        raise ConfigError([f"{path} is not valid UTF-8"]) from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError([f"{path} is not valid TOML: {error}"]) from error
    _logger.info("Loaded config from %s", path)
    return document


def _check_tables(document: dict[str, Any], problems: list[str]) -> None:
    for name, value in document.items():
        if name in ("site", "build"):
            if not isinstance(value, dict):
                problems.append(f"{name} must be a table, written as [{name}]")
        elif name in _BUILD_DEFAULTS:
            problems.append(f"{name} must be inside the [build] table")
        elif isinstance(value, dict):
            problems.append(f"Unknown table [{name}]; custom values go under [site]")
        else:
            problems.append(f"{name} must be inside the [site] table")


def _parse_site(table: Any, problems: list[str]) -> SiteSettings:
    if not isinstance(table, dict):
        return SiteSettings()
    custom = {name: value for name, value in table.items() if name not in _SITE_DEFAULTS}
    for name in custom:
        if name in _BUILD_DEFAULTS:
            problems.append(f"site.{name} belongs in the [build] table")
    return SiteSettings(**_typed_values("site", table, _SITE_DEFAULTS, problems), custom=custom)


def _parse_build(table: Any, problems: list[str]) -> BuildSettings:
    if not isinstance(table, dict):
        return BuildSettings()
    for name in table:
        if name in _BUILD_DEFAULTS:
            continue
        matches = difflib.get_close_matches(name, _BUILD_DEFAULTS, n=1)
        hint = f"; did you mean {matches[0]}?" if matches else ""
        problems.append(f"Unknown key build.{name}{hint}")
    return BuildSettings(**_typed_values("build", table, _BUILD_DEFAULTS, problems))


def _typed_values(
    table_name: str, table: dict[str, Any], defaults: dict[str, Any], problems: list[str]
) -> dict[str, Any]:
    """Return the known keys in ``table`` whose type matches their default's type."""
    values = {}
    for name, default in defaults.items():
        if name not in table:
            continue
        value = table[name]
        if isinstance(value, list) and all(isinstance(entry, str) for entry in value):
            value = tuple(value)
        if isinstance(value, type(default)):
            values[name] = value
        else:
            expected = _TYPE_NAMES[type(default)]
            problems.append(f"{table_name}.{name} must be {expected}, got {value!r}")
    return values


def _normalize_site(site: SiteSettings, problems: list[str]) -> SiteSettings:
    """Check the URL settings and drop their trailing slashes."""
    if site.url and not _is_site_url(site.url):
        problems.append(
            f"site.url must look like https://example.com with no path, got {site.url!r}"
        )
    baseurl = site.baseurl.rstrip("/")
    if baseurl and (
        not baseurl.startswith("/")
        or baseurl.startswith("//")
        or ".." in baseurl.split("/")
        or any(character in baseurl for character in "?#\\")
    ):
        problems.append(f"site.baseurl must be a path like /blog, got {site.baseurl!r}")
    return replace(site, url=site.url.rstrip("/"), baseurl=baseurl)


def _is_site_url(url: str) -> bool:
    try:
        parts = urlsplit(url)
        hostname = parts.hostname
    except ValueError:
        return False
    has_extras = parts.path.strip("/") or parts.query or parts.fragment
    return parts.scheme in ("http", "https") and bool(hostname) and not has_extras


def _check_build(build: BuildSettings, problems: list[str]) -> None:
    is_custom_permalink = build.permalink.startswith("/") and ".." not in build.permalink.split("/")
    if build.permalink not in PERMALINK_STYLES and not is_custom_permalink:
        problems.append(
            f"build.permalink must be one of {', '.join(PERMALINK_STYLES)}, or a pattern "
            f"starting with / such as /:year/:title/, got {build.permalink!r}"
        )
    # UTC is accepted without a lookup because minimal systems may have no timezone database.
    if build.timezone != "UTC":
        try:
            ZoneInfo(build.timezone)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            problems.append(
                f"build.timezone must be a name like America/Chicago, got {build.timezone!r}"
            )


def _resolve_destination(
    source_dir: Path, build: BuildSettings, overrides: ConfigOverrides, problems: list[str]
) -> Path:
    """Resolve the output directory.

    The config value is relative to the source; the command-line value is relative to the
    working directory. Builds clean this directory, so it must never contain the source.
    """
    if overrides.destination is not None:
        destination_dir = overrides.destination.resolve()
    else:
        destination_dir = (source_dir / build.destination).resolve()
    if source_dir.is_relative_to(destination_dir):
        problems.append(
            f"The destination must not be the source directory or a parent of it: {destination_dir}"
        )
    return destination_dir


def _select_environment(environment_variables: Mapping[str, str]) -> str:
    for name in ENVIRONMENT_VARIABLES:
        if environment_variables.get(name):
            return environment_variables[name]
    return DEFAULT_ENVIRONMENT


def _log_config(config: FalconConfig) -> None:
    _logger.debug("source=%s destination=%s", config.source_dir, config.destination_dir)
    _logger.debug("environment=%r", config.environment)
    for name in _SITE_DEFAULTS:
        _logger.debug("site.%s=%r", name, getattr(config.site, name))
    for name in _BUILD_DEFAULTS:
        if name != "destination":
            _logger.debug("build.%s=%r", name, getattr(config.build, name))
    # Only the names: custom values are free-form and could hold something private.
    _logger.debug("site custom keys=%s", sorted(config.site.custom))
