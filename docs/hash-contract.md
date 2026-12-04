# Hash contract

dqdiff compares fingerprints instead of full rows. Every connector and dialect must produce the same canonical key and row hash for the same logical values. The current contract is `hash_version: 2`.

## Hash function

`md5` is the default. `sha256` is available through `runtime.hash_function`. The hash output is lowercase hexadecimal.

## Type tags

Each value carries a logical type tag. The canonicalizer uses the tag in both the null and non-null envelopes.

| Tag | Logical types |
|---|---|
| `i64` | Integer types, including signed and unsigned integer columns |
| `dec` | Decimal and numeric types |
| `f64` | Float, real, and double types |
| `str` | String, varchar, text, and char types |
| `bin` | Binary and blob types |
| `date` | Date types |
| `ts` | Timestamp types |
| `bool` | Boolean and bit types |

## Canonical values

| Tag | Encoding |
|---|---|
| `i64` | Base-10 integer string |
| `dec` | Cast to `DECIMAL(38, scale)` and format as a plain decimal string |
| `f64` | 15 significant digits in normalized scientific notation; zero is `0`, with `nan`, `inf`, and `-inf` as named values |
| `str` | UTF-8 text, unchanged |
| `bin` | Uppercase hexadecimal |
| `date` | `YYYY-MM-DD` |
| `ts` | `YYYY-MM-DD HH:MM:SS.ffffff` in UTC |
| `bool` | `1` or `0` |

Strings are not trimmed, case-folded, or Unicode-normalized. A trailing space changes the hash. NULL and the empty string are different values.

## Key envelope

A key column is encoded as:

```text
V|<tag>|<length>:<value>
```

A NULL key part is encoded as:

```text
N|<tag>
```

Composite key parts are joined with `||`. The length prefix keeps values with separators unambiguous.

Example:

```text
V|str|5:alice||V|i64|3:123
```

## Row hash

Each compared column contributes one hash:

```text
md5("V|<tag>|<value>")   for a non-null value
md5("N|<tag>")           for NULL
```

The row hash is:

```text
md5(concat_ws("|", per_column_hashes))
```

The key columns are excluded from the row hash. Column order follows the table mapping, so all engines must use the same compared-column order.

## Cross-engine requirements

- All engines hash UTF-8 bytes.
- SQL Server must convert text to a UTF-8 `VARCHAR` before calling `HASHBYTES`. Hashing `NVARCHAR` directly produces UTF-16LE bytes.
- Oracle must use an `AL32UTF8` database character set.
- Timestamp sessions must run in UTC. A session timezone change changes the canonical text.
- Decimals must use the same scale on both sides. dqdiff aligns decimal scales before comparison.
- Temporary engine settings that alter date, timestamp, or float text are not compatible with this contract.

## Compatibility

Changing a canonical rule changes every affected hash. Bump `runtime.hash_version` and update `tests/fixtures/hash_parity.json` and the reference implementation in `tests/hash_reference.py` at the same time.

The fixture covers NULL versus empty, trailing spaces, Unicode, decimal scale, timestamps, negative zero, binary values, float precision and range, type-tag collisions, and wide rows. Unit tests check the SQL templates. Live parity tests check the same fixture against each engine.
