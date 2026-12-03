# hirsel.ai/decimal

Exact fixed-point decimal arithmetic for Hirsel `std@1`.

A `decimal.Decimal` is a signed integer coefficient and a scale: its value is
`coefficient × 10^-scale`. The coefficient is the full signed 128-bit integer
range, stored internally as two 64-bit limbs, and the maximum scale is 38. That
covers SQL `DECIMAL(38)` precision. Arithmetic never passes through a binary
floating-point value.

## Behavior

- `parse` accepts a decimal sign, digits, an optional fraction, and an optional
  exponent. It canonicalizes leading zeroes while preserving fraction scale:
  parsing and printing `0.10` produces exactly `0.10`.
- Input outside the coefficient or scale range is `ParseOutOfRange`. Malformed
  input is `ParseInvalid(position)` or `ParseEmpty`. There is no rounding while
  parsing, no locale or thousands separators, and no NaN or infinity.
- `add` and `sub` are exact and use the greater input scale. `mul` is exact
  and uses the sum of input scales. Results outside the signed coefficient
  boundary or maximum scale return typed `Overflow`.
- `div` always takes an explicit target scale and rounding mode. Division by
  zero returns typed `DivisionByZero`.
- `rescale` takes an explicit rounding mode. The supported modes are
  `HalfEven`, `HalfUp`, `HalfDown`, `Up`, `Down`, `Ceiling`, and `Floor`;
  there is deliberately no default.
- `compare` and `numeric_eq` compare numerical value and ignore scale.
  `same_representation` is the separate strict comparison of sign, coefficient,
  and scale.
- `decimal.Decimal` has a `std.codec` mapping carried as its canonical decimal text.
  Consequently JSON-shaped encodings use a string, never a binary float.

## Example

```hirsel
let price: decimal.Decimal = result.unwrap(decimal.parse("5.75"))
let quantity = result.unwrap(decimal.parse("3.3"))
let total = result.unwrap(decimal.add(price, quantity))
// decimal.print(total) == "9.05"

let unit = result.unwrap(decimal.div(
    result.unwrap(decimal.parse("10")),
    result.unwrap(decimal.parse("4")),
    2,
    HalfEven,
))
// decimal.print(unit) == "2.50"
```

`examples/consumer` contains a complete separately packed consumer. It is
executed by `tools/check-packed`, which packs this repository, locks and runs
the consumer against the archive, prints `hirsel audit --json`, and fails if
the package loses `pure` or gains authority.

## Corpus and laws

The laws cover parse/print scale preservation, exact arithmetic, every rounding
mode, numeric versus representation equality, the signed 128-bit boundary,
division-by-zero, overflow, and canonical codec bytes. The differential corpus
in `fixtures/dectest` is mechanically harvested and cross-checked against Python's `decimal` module from the IBM/Speleotrove
General Decimal Arithmetic Testcases 2.62. The current row accounting is in
`fixtures/dectest/cases.json`; at generation time it ran 2,435 rows and skipped
2,908 rows with machine-recorded reasons. Skips are dominated by inputs or
context results outside this package's fixed coefficient/scale contract,
non-finite values, nonterminating exact division, and unsupported quantize
targets.

Regenerate the corpus only against an upstream checkout outside the repository:

```sh
python3 tools/harvest_dectest.py /tmp/ref-dectest
```

## Verification

```sh
hirsel fmt --check
hirsel check --frozen
hirsel audit --frozen
hirsel test . --frozen --rerun -j 2 --backend cranelift,llvm
tools/check-packed
```

These commands require Hirsel 0.4.4 with the `core_decimal` module rename.
The GitHub Actions workflow still pins `v0.4.2-pre`, which rejects the package
manifest.
