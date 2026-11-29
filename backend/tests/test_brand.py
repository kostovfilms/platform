"""Brand configuration: one JSON file, overridable per environment."""

from __future__ import annotations

import json

import pytest

from app import brand


@pytest.fixture(autouse=True)
def _fresh_cache():
    brand.brand.cache_clear()
    yield
    brand.brand.cache_clear()


def test_defaults_come_from_the_repo_file():
    on_disk = json.loads(brand.DEFAULT_PATH.read_text(encoding="utf-8"))
    assert brand.name() == on_disk["name"]
    assert brand.slug() == on_disk["slug"]
    assert brand.url("h5") == on_disk["urls"]["h5"].rstrip("/")


def test_env_key_follows_the_json_path():
    assert brand.env_key(("name",)) == "BRAND_NAME"
    assert brand.env_key(("urls", "site")) == "BRAND_URLS_SITE"
    assert brand.env_key(("app", "iosBundleId")) == "BRAND_APP_IOS_BUNDLE_ID"


def test_env_overrides_a_value(monkeypatch):
    monkeypatch.setenv("BRAND_NAME", "Example")
    monkeypatch.setenv("BRAND_URLS_H5", "https://watch.example.com/")
    assert brand.name() == "Example"
    assert brand.url("h5") == "https://watch.example.com"


def test_empty_env_value_does_not_blank_the_default(monkeypatch):
    monkeypatch.setenv("BRAND_NAME", "")
    assert brand.name() == json.loads(brand.DEFAULT_PATH.read_text(encoding="utf-8"))["name"]


def test_brand_config_path_can_be_replaced(monkeypatch, tmp_path):
    custom = json.loads(brand.DEFAULT_PATH.read_text(encoding="utf-8"))
    custom["name"] = "Other"
    path = tmp_path / "brand.json"
    path.write_text(json.dumps(custom), encoding="utf-8")
    monkeypatch.setenv("BRAND_CONFIG", str(path))
    assert brand.name() == "Other"


def test_cors_defaults_are_the_brand_origins():
    from app.main import _default_origins

    origins = _default_origins()
    for which in ("site", "h5", "admin"):
        assert brand.url(which) in origins
    assert not any("minitv" in origin for origin in origins)


def test_verification_email_uses_the_brand_name(monkeypatch):
    from app.modules.account import service

    sent = {}
    monkeypatch.setattr(service, "send_email", lambda **kwargs: sent.update(kwargs) or "id")
    monkeypatch.setenv("BRAND_NAME", "Example")
    service.send_verification_code(to="u@example.com", code="123456", purpose="login")
    assert sent["subject"] == "Your Example sign-in code"
    assert "Example" in sent["text"] and "123456" in sent["text"]
