from dqdiff.config.models import ConnectionConfig
from dqdiff.security.secrets import SecretResolver


def test_resolve_all_uses_connection_prefixed_environment():
    resolver = SecretResolver(
        {
            "DQDIFF_SRC_USER": "reader",
            "DQDIFF_SRC_PASSWORD": "secret",
            "UNRELATED": "ignored",
        }
    )

    secrets = resolver.resolve_all({"src": ConnectionConfig(type="postgres")})

    assert secrets == {"src": {"user": "reader", "password": "secret"}}


def test_resolve_all_keeps_connection_options_and_env_override():
    resolver = SecretResolver({"DQDIFF_SRC_PASSWORD": "from-env"})

    secrets = resolver.resolve_all(
        {
            "src": ConnectionConfig(
                type="postgres",
                options={"host": "db", "password": "from-options"},
            )
        }
    )

    assert secrets["src"]["host"] == "db"
    assert secrets["src"]["password"] == "from-env"
