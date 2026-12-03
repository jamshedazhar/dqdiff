import re
from collections.abc import Mapping

QUOTED_VALUE_RE = re.compile(r"'(?:''|[^'])*'")


def _secret_values(secrets: Mapping[str, object]) -> set[str]:
    values: set[str] = set()
    for value in secrets.values():
        if isinstance(value, Mapping):
            values.update(_secret_values(value))
        elif isinstance(value, str) and value:
            values.add(value)
    return values


def redact_sql(sql: str, secrets: Mapping[str, object]) -> str:
    for value in sorted(_secret_values(secrets), key=len, reverse=True):
        sql = sql.replace(value, "***")
    return sql


def redact_text(text: str, secrets: Mapping[str, object]) -> str:
    redacted = redact_sql(text, secrets)
    return QUOTED_VALUE_RE.sub("'***'", redacted)
