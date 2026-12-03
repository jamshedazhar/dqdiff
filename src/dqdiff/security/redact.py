from collections.abc import Mapping


def redact_sql(sql: str, secrets: Mapping[str, str]) -> str:
    for value in sorted({value for value in secrets.values() if value}, key=len, reverse=True):
        sql = sql.replace(value, "***")
    return sql
