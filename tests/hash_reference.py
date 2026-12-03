import datetime as dt
import hashlib
import math
import re
from decimal import Decimal

DECIMAL_RE = re.compile(r"DECIMAL\((\d+),\s*(\d+)\)")


def type_tag(type_name: str) -> str:
    upper = type_name.upper()
    if upper.startswith("DECIMAL"):
        return "dec"
    if upper.startswith(
        (
            "TINYINT",
            "SMALLINT",
            "INTEGER",
            "BIGINT",
            "HUGEINT",
            "UTINYINT",
            "USMALLINT",
            "UINTEGER",
            "UBIGINT",
            "UHUGEINT",
        )
    ):
        return "i64"
    if upper.startswith(("DOUBLE", "FLOAT", "REAL")):
        return "f64"
    if upper == "DATE":
        return "date"
    if upper.startswith("TIMESTAMP"):
        return "ts"
    if upper.startswith("BOOL"):
        return "bool"
    if upper.startswith(("BLOB", "BINARY", "VARBINARY")):
        return "bin"
    if upper.startswith(("VARCHAR", "CHAR", "TEXT", "STRING")):
        return "str"
    raise ValueError(f"unsupported type: {type_name}")


def canonical_value(type_name: str, value: object) -> str:
    tag = type_tag(type_name)
    if value is None:
        return f"N|{tag}"
    if tag == "dec":
        match = DECIMAL_RE.search(type_name.upper())
        scale = int(match.group(2)) if match else 0
        quantum = Decimal(1).scaleb(-scale)
        return f"V|{tag}|{Decimal(str(value)).quantize(quantum)}"
    if tag == "f64":
        number = float(value)
        if number == 0:
            text = "0"
        elif math.isnan(number):
            text = "nan"
        elif math.isinf(number):
            text = "-inf" if number < 0 else "inf"
        else:
            mantissa, exponent = format(number, ".14e").split("e")
            text = f"{mantissa}e{int(exponent)}"
        return f"V|{tag}|{text}"
    if tag == "date":
        if isinstance(value, str):
            value = dt.date.fromisoformat(value)
        return f"V|{tag}|{value.isoformat()}"
    if tag == "ts":
        if isinstance(value, str):
            value = dt.datetime.fromisoformat(value)
        return f"V|{tag}|{value.strftime('%Y-%m-%d %H:%M:%S.%f')}"
    if tag == "bool":
        return f"V|{tag}|{'1' if value else '0'}"
    if tag == "bin":
        if isinstance(value, str):
            value = bytes.fromhex(value)
        return f"V|{tag}|{value.hex().upper()}"
    return f"V|{tag}|{value}"


def digest(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def row_hash(columns: list[dict], values: dict, algorithm: str = "md5") -> str:
    per_column = [
        digest(canonical_value(column["type"], values[column["name"]])) for column in columns
    ]
    return digest("|".join(per_column))
