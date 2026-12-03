import pytest

from dqdiff.config.models import ConnectionConfig
from dqdiff.errors import SecretResolutionError
from dqdiff.security.redact import redact_sql
from dqdiff.security.secrets import SecretResolver


def connection(**options):
    return ConnectionConfig(type="maxcompute", options=options)


def test_env_overrides_connection_options(monkeypatch):
    monkeypatch.setenv("DQDIFF_MC_ACCESS_KEY_ID", "from-env")
    resolver = SecretResolver()

    resolved = resolver.resolve(
        "mc", connection(access_key_id="from-config"), required=["access_key_id"]
    )

    assert resolved["access_key_id"] == "from-env"


def test_env_only_secret_is_discovered(monkeypatch):
    monkeypatch.setenv("DQDIFF_MC_ACCESS_KEY_SECRET", "secret")
    resolver = SecretResolver()

    resolved = resolver.resolve("mc", connection(), required=["access_key_secret"])

    assert resolved["access_key_secret"] == "secret"


def test_missing_required_secret_names_connection_and_key():
    resolver = SecretResolver()

    with pytest.raises(SecretResolutionError) as exc:
        resolver.resolve("mc", connection(), required=["access_key_id"])

    message = str(exc.value)
    assert "mc" in message
    assert "access_key_id" in message


def test_redact_sql_replaces_secret_values_only():
    sql = "ATTACH 'Account=abc;Secret=top-secret' AS mc"

    redacted = redact_sql(sql, {"access_key_id": "abc", "access_key_secret": "top-secret"})

    assert "abc" not in redacted
    assert "top-secret" not in redacted
    assert redacted.count("***") == 2


def test_redact_sql_ignores_empty_secrets():
    sql = "SELECT 1"

    assert redact_sql(sql, {"empty": ""}) == sql
