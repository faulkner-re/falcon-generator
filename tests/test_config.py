"""Tests for loading and validating falcon.toml."""

import tomllib
from pathlib import Path

import pytest

from falcon_generator.config import ConfigError, ConfigOverrides, load_config

EXAMPLE_CONFIG = Path(__file__).parent.parent / "falcon.example.toml"


def write_config(source_dir, text):
    (source_dir / "falcon.toml").write_text(text, encoding="utf-8")


def load_problems(source_dir, text):
    write_config(source_dir, text)
    with pytest.raises(ConfigError) as caught:
        load_config(source_dir, {})
    return caught.value.problems


def test_missing_file_uses_jekyll_style_defaults(tmp_path):
    config = load_config(tmp_path, {})
    assert config.destination_dir == tmp_path.resolve() / "_site"
    assert config.environment == "development"
    assert config.build.permalink == "date"
    assert config.build.include == (".htaccess",)
    assert config.build.future is False
    assert config.build.show_drafts is False


def test_example_config_is_valid(tmp_path):
    text = EXAMPLE_CONFIG.read_text(encoding="utf-8")
    write_config(tmp_path, text)
    config = load_config(tmp_path, {})
    assert config.site.title == tomllib.loads(text)["site"]["title"]


def test_values_and_custom_keys_are_loaded(tmp_path):
    write_config(
        tmp_path,
        '[site]\ntitle = "Blog"\nurl = "https://example.com/"\nbaseurl = "/blog/"\n'
        'author = { name = "Sam" }\n'
        '[build]\ndestination = "public"\nexclude = ["notes"]\ntimezone = "America/Chicago"\n',
    )
    config = load_config(tmp_path, {})
    assert (config.site.url, config.site.baseurl) == ("https://example.com", "/blog")
    assert config.site.custom == {"author": {"name": "Sam"}}
    assert config.destination_dir == tmp_path.resolve() / "public"
    assert "notes" in config.build.exclude
    assert "falcon.toml" in config.build.exclude


def test_overrides_win(tmp_path):
    write_config(tmp_path, '[site]\nbaseurl = "/old"\n[build]\ndestination = "public"\n')
    overrides = ConfigOverrides(
        destination=tmp_path / "elsewhere", baseurl="", future=True, show_drafts=True
    )
    config = load_config(tmp_path, {}, overrides=overrides)
    assert config.destination_dir == tmp_path.resolve() / "elsewhere"
    assert config.site.baseurl == ""
    assert config.build.future is True
    assert config.build.show_drafts is True


@pytest.mark.parametrize(
    ("environment_variables", "expected"),
    [
        ({"JEKYLL_ENV": "production"}, "production"),
        ({"FALCON_ENV": "staging", "JEKYLL_ENV": "production"}, "staging"),
        ({"FALCON_ENV": ""}, "development"),
    ],
)
def test_environment(tmp_path, environment_variables, expected):
    assert load_config(tmp_path, environment_variables).environment == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[site]\ntitle = 5\n", "site.title must be a string, got 5"),
        ('[build]\nfuture = "no"\n', "build.future must be true or false"),
        ("[build]\nexclude = [1]\n", "build.exclude must be a list of strings"),
        ("[build]\npermalnk = 'date'\n", "did you mean permalink?"),
        ("[site]\npermalink = 'date'\n", "site.permalink belongs in the [build] table"),
        ("title = 'Blog'\n", "title must be inside the [site] table"),
        ("future = true\n", "future must be inside the [build] table"),
        ("site = 'Blog'\n", "site must be a table"),
        ("[sites]\n", "Unknown table [sites]"),
        ("[site]\nurl = 'example.com'\n", "site.url must look like"),
        ("[site]\nurl = 'https://[bad'\n", "site.url must look like"),
        ("[site]\nbaseurl = 'blog'\n", "site.baseurl must be a path"),
        ("[build]\npermalink = 'fancy'\n", "build.permalink must be one of"),
        ("[build]\npermalink = '/../:title'\n", "build.permalink must be one of"),
        ("[build]\ntimezone = 'Mars/Base'\n", "build.timezone must be a name"),
        ("[build]\ndestination = '.'\n", "The destination must not be"),
        ("[build]\ndestination = '..'\n", "The destination must not be"),
        ("[site\n", "is not valid TOML"),
    ],
)
def test_invalid_config_is_explained(tmp_path, text, expected):
    problems = load_problems(tmp_path, text)
    assert len(problems) == 1
    assert expected in problems[0]


def test_all_problems_are_reported_together(tmp_path):
    problems = load_problems(tmp_path, "[site]\ntitle = 5\n[build]\nfuture = 1\n")
    assert len(problems) == 2


def test_explicit_config_must_exist(tmp_path):
    with pytest.raises(ConfigError, match="does not exist"):
        load_config(tmp_path, {}, config_path=tmp_path / "missing.toml")


def test_non_utf8_config_is_explained(tmp_path):
    (tmp_path / "falcon.toml").write_bytes(b'[site]\ntitle = "\xff"\n')
    with pytest.raises(ConfigError, match="not valid UTF-8"):
        load_config(tmp_path, {})
