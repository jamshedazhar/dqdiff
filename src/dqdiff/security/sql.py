import re

from dqdiff.errors import MappingValidationError

FORBIDDEN = frozenset(
    {
        "alter",
        "analyze",
        "attach",
        "call",
        "checkpoint",
        "copy",
        "create",
        "delete",
        "detach",
        "drop",
        "execute",
        "export",
        "grant",
        "import",
        "insert",
        "install",
        "into",
        "load",
        "merge",
        "pragma",
        "reset",
        "revoke",
        "set",
        "truncate",
        "update",
        "vacuum",
    }
)
FORBIDDEN_FUNCTIONS = frozenset(
    {
        "benchmark",
        "dblink",
        "dblink_connect",
        "dblink_exec",
        "load_file",
        "lo_export",
        "lo_import",
        "lo_unlink",
        "nextval",
        "openrowset",
        "opendatasource",
        "pg_cancel_backend",
        "pg_execute_server_program",
        "pg_ls_dir",
        "pg_read_binary_file",
        "pg_read_file",
        "pg_sleep",
        "pg_stat_file",
        "pg_terminate_backend",
        "read_blob",
        "read_csv",
        "read_csv_auto",
        "read_json",
        "read_json_auto",
        "read_ndjson",
        "read_parquet",
        "read_text",
        "scan_csv",
        "scan_parquet",
        "setval",
        "sleep",
        "sp_executesql",
        "utl_file",
        "utl_http",
        "xp_cmdshell",
    }
)
WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
DOLLAR_RE = re.compile(r"\$[A-Za-z0-9_]*\$")


def strip_literals(sql: str, kind: str) -> str:
    cleaned: list[str] = []
    index = 0
    while index < len(sql):
        char = sql[index]
        if char == "'":
            index = _skip_quoted(sql, index, "'", "''", kind)
            cleaned.append("''")
            continue
        if char == '"':
            index = _skip_quoted(sql, index, '"', '""', kind)
            cleaned.append(" ")
            continue
        if char == "`":
            index = _skip_quoted(sql, index, "`", "``", kind)
            cleaned.append(" ")
            continue
        if char == "[":
            index = _skip_bracket(sql, index, kind)
            cleaned.append(" ")
            continue
        if char == "$":
            match = DOLLAR_RE.match(sql, index)
            if match:
                tag = match.group(0)
                end = sql.find(tag, match.end())
                if end == -1:
                    raise MappingValidationError(f"{kind} has an unterminated dollar quote")
                index = end + len(tag)
                cleaned.append(" ")
                continue
        if sql.startswith("--", index) or char == "#":
            raise MappingValidationError(f"{kind} must not contain SQL comments")
        if sql.startswith("/*", index):
            raise MappingValidationError(f"{kind} must not contain SQL comments")
        cleaned.append(char)
        index += 1
    return "".join(cleaned)


def _skip_quoted(sql: str, start: int, quote: str, doubled: str, kind: str) -> int:
    index = start + 1
    while index < len(sql):
        if sql.startswith(doubled, index):
            index += len(doubled)
            continue
        if sql[index] == quote:
            return index + 1
        index += 1
    raise MappingValidationError(f"{kind} has an unterminated quoted value")


def _skip_bracket(sql: str, start: int, kind: str) -> int:
    index = start + 1
    while index < len(sql):
        if sql.startswith("]]", index):
            index += 2
            continue
        if sql[index] == "]":
            return index + 1
        index += 1
    raise MappingValidationError(f"{kind} has an unterminated quoted identifier")


def words(sql: str) -> list[str]:
    return [match.group(0).lower() for match in WORD_RE.finditer(sql)]


def reject_forbidden(sql: str, kind: str) -> None:
    found = FORBIDDEN.intersection(words(sql))
    if found:
        raise MappingValidationError(
            f"{kind} contains a forbidden statement: {', '.join(sorted(found))}"
        )
    found_functions = FORBIDDEN_FUNCTIONS.intersection(words(sql))
    if found_functions:
        raise MappingValidationError(
            f"{kind} contains a forbidden function: {', '.join(sorted(found_functions))}"
        )


def balanced_parentheses(sql: str, kind: str) -> None:
    depth = 0
    for char in sql:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise MappingValidationError(f"{kind} has unbalanced parentheses")
    if depth:
        raise MappingValidationError(f"{kind} has unbalanced parentheses")
