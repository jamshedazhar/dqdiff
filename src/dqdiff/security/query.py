from dqdiff.errors import MappingValidationError
from dqdiff.security.sql import (
    FORBIDDEN,
    balanced_parentheses,
    reject_forbidden,
    strip_literals,
    words,
)

QUERY_ONLY_FORBIDDEN = frozenset({"outfile", "dumpfile"})
WHERE_ONLY_FORBIDDEN = frozenset(
    {
        "checkpoint",
        "dumpfile",
        "from",
        "import",
        "join",
        "outfile",
        "select",
        "union",
        "where",
    }
)
GROUPING_WORDS = frozenset({"and", "in", "not", "or"})


def validate_read_query(sql: str, single_chunk: bool = False) -> None:
    if "\\" in sql:
        raise MappingValidationError("query must not contain backslashes")
    cleaned = strip_literals(sql, "query").strip()
    if not cleaned:
        raise MappingValidationError("query must not be empty")
    if ";" in cleaned:
        raise MappingValidationError("query must contain exactly one SELECT statement")
    tokens = words(cleaned)
    if not tokens or tokens[0] not in {"select", "with"}:
        raise MappingValidationError("query must start with SELECT or WITH")
    reject_forbidden(cleaned, "query")
    found = (FORBIDDEN | QUERY_ONLY_FORBIDDEN).intersection(tokens)
    if found:
        raise MappingValidationError(
            f"query contains a forbidden statement: {', '.join(sorted(found))}"
        )
    if not single_chunk:
        if "limit" in tokens:
            raise MappingValidationError("query must not use LIMIT; mark the table single_chunk")
        pairs = zip(tokens, tokens[1:], strict=False)
        if any(left == "order" and right == "by" for left, right in pairs):
            raise MappingValidationError("query must not use ORDER BY; mark the table single_chunk")


def validate_predicate(sql: str, kind: str = "where") -> None:
    if "\\" in sql:
        raise MappingValidationError(f"{kind} must not contain backslashes")
    cleaned = strip_literals(sql, kind)
    if ";" in cleaned:
        raise MappingValidationError(f"{kind} must be a single boolean expression")
    balanced_parentheses(cleaned, kind)
    reject_forbidden(cleaned, kind)
    tokens = words(cleaned)
    found = WHERE_ONLY_FORBIDDEN.intersection(tokens)
    if found:
        raise MappingValidationError(
            f"{kind} contains a forbidden expression: {', '.join(sorted(found))}"
        )
    _reject_function_calls(cleaned, kind)


def _reject_function_calls(sql: str, kind: str) -> None:
    for match in words_with_following_paren(sql):
        if match not in GROUPING_WORDS:
            raise MappingValidationError(f"{kind} must not call functions; found {match!r}")


def words_with_following_paren(sql: str) -> list[str]:
    found = []
    index = 0
    while index < len(sql):
        char = sql[index]
        if char.isalpha() or char == "_":
            start = index
            index += 1
            while index < len(sql) and (sql[index].isalnum() or sql[index] in "_$"):
                index += 1
            word = sql[start:index].lower()
            probe = index
            while probe < len(sql) and sql[probe].isspace():
                probe += 1
            if probe < len(sql) and sql[probe] == "(":
                found.append(word)
            continue
        index += 1
    return found
