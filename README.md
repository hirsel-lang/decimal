# hirsel.ai/decimal

Exact fixed-point decimal arithmetic for Hirsel `std@1`.

A `decimal.Decimal` is a signed integer coefficient and a scale: its value is
`coefficient × 10^-scale`. The coefficient is the full signed 128-bit integer
range, stored internally as two 64-bit limbs, and the maximum scale is 38. That
covers SQL `DECIMAL(38)` precision. Arithmetic never passes through a binary
floating-point value. A `Decimal` is copyable, and only `print` and the text type
below allocate.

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
- `decimal.DecimalText` is the type for encoded fields. `std.codec` carries it as the
  canonical decimal text, so JSON-shaped encodings use a string, never a binary float.
  `to_text` makes one from a `Decimal` and `from_text` reads the `Decimal` back.
  Decoding accepts what `parse` accepts.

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

type Invoice: codec { total: decimal.DecimalText }
let invoice = Invoice(total: decimal.to_text(total))
```

## Corpus and laws

The laws cover parse/print scale preservation, exact arithmetic, every rounding
mode, numeric versus representation equality, the signed 128-bit boundary,
division-by-zero, overflow, and canonical codec bytes. `laws/algebra.hirsel` pins
scale 38 as the last in range in `parse`, `mul`, `rescale` and `div`, with 1e-39 and a
39-scale product of small coefficients refused. It also checks, with `std.prop`, that
exact arithmetic is a commutative ring ordered by `compare`, that `a × b / b` is `a` in
every rounding mode, and that rescaling up and back down is the identity. The differential corpus
in `fixtures/dectest` transcribes all 5,343 rows of the six arithmetic files of the
IBM/Speleotrove General Decimal Arithmetic Testcases 2.62: 2,435 checked exactly,
660 checked after rounding to the scale of IBM's result, 1,747 refused with the error
this package's contract names, and 501 skipped with a named reason. Seven more files
(`base`, `rounding`, `rescale`, `randoms`, `inexact`, `tointegralx`, `divideint`) supply
3,584 further rows. `fixtures/dectest/README.md` has the table and `cases.json` lists
every row by upstream ID.

## Verification

```sh
hirsel fmt --check
hirsel check --frozen
hirsel audit --frozen
hirsel test . --all --frozen -j 2
```
