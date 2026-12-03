import re

from dqdiff.errors import MappingValidationError

FORBIDDEN = frozenset(
    {
        "alter",
        "analyze",
        "attach",
        "call",
        "copy",
        "create",
        "delete",
        "detach",
        "drop",
        "execute",
        "grant",
        "insert",
        "install",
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
TOKEN_RE = re.compile(r"[A-Za-z_]+")
STRING_RE = re.compile(r"'(?:''|[^'])*'")
QUOTED_RE = re.compile(r'"(?:\"\"|[^"])*"|`(?:``|[^`])*`|\[(?:\]\]|[^\]])*\]')


def _uncommented(sql: str) -> str:
    without_blocks = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    without_lines = re.sub(r"--[^\n]*", " ", without_blocks)
    return STRING_RE.sub(" ", QUOTED_RE.sub(" ", without_lines))


def _tokens(sql: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(_uncommented(sql))]


def _reject_forbidden(sql: str, kind: str) -> None:
    forbidden = FORBIDDEN.intersection(_tokens(sql))
    if forbidden:
        names = ", ".join(sorted(forbidden))
        raise MappingValidationError(f"{kind} contains a forbidden statement: {names}")


def validate_read_query(sql: str, single_chunk: bool = False) -> None:
    stripped = sql.strip()
    if not stripped:
        raise MappingValidationError("query must not be empty")
    if ";" in _uncommented(stripped):
        raise MappingValidationError("query must contain exactly one SELECT statement")
    tokens = _tokens(stripped)
    if not tokens or tokens[0] not in {"select", "with"}:
        raise MappingValidationError("query must start with SELECT or WITH")
    _reject_forbidden(stripped, "query")
    if not single_chunk:
        if "limit" in tokens:
            raise MappingValidationError("query must not use LIMIT; mark the table single_chunk")
        pairs = zip(tokens, tokens[1:], strict=False)
        if any(left == "order" and right == "by" for left, right in pairs):
            raise MappingValidationError("query must not use ORDER BY; mark the table single_chunk")


def validate_predicate(sql: str, kind: str = "where") -> None:
    if ";" in _uncommented(sql):
        raise MappingValidationError(f"{kind} must be a single boolean expression")
    _reject_forbidden(sql, kind)
