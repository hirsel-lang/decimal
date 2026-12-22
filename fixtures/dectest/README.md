# IBM General Decimal Arithmetic corpus

The six arithmetic files (`add`, `subtract`, `multiply`, `divide`, `quantize`,
`compare`) of the Speleotrove/IBM `dectest` distribution, testcase version 2.62
(`https://speleotrove.com/decimal/dectest.zip`, SHA-256
`b70a224cd52e82b7a8150aedac5efa2d0cb3941696fd829bdbe674f9f65c3926`), are
transcribed row by row. The upstream archive stays outside this repository;
unpack it to `/tmp/ref-dectest` to compare.

Every one of the 5343 upstream rows is in exactly one class, listed by upstream
ID in `cases.json`:

| Class | Rows | Where |
| --- | ---: | --- |
| Checked: the exact fixed-point result equals the IBM result | 2435 | `cases.hirsel` |
| Refused by `parse`: `ParseOutOfRange` (coefficient beyond signed 128 bits or scale beyond 38) | 957 | `refusals.hirsel` |
| Refused by `parse`: `ParseInvalid` (NaN, infinities, non-decimal text) | 705 | `refusals.hirsel` |
| Refused by the operation: `Overflow` (exact result or target scale outside the range) | 37 | `refusals.hirsel` |
| Refused by `div`: `DivisionByZero` | 48 | `refusals.hirsel` |
| Checked after rounding: the exact result rounded to the scale of IBM's result, in IBM's mode | 660 | `rows.hirsel` |
| Skipped: IBM rounds the result to a positive exponent; scales are unsigned | 248 | `cases.json` |
| Skipped: nonterminating quotient rounded to a positive exponent | 19 | `cases.json` |
| Skipped: positive quantum exponent; the target scale is unsigned | 148 | `cases.json` |
| Skipped: quantum operand outside the scale range | 59 | `cases.json` |
| Skipped: IBM non-finite result for finite operands | 27 | `cases.json` |

A checked row's expected value is the IBM result, accepted only when exact
integer arithmetic and Python's `decimal` module at 100 digits both agree with
it. A refused row's expected error follows the contract in `decimal.hirsel`.

## Further files

`rows.hirsel` also replays seven more upstream files. Exact rational arithmetic agrees
with IBM on every row kept.

| File | Kept as | Left out |
| --- | --- | --- |
| `rounding` | `add`, `multiply`, `divide` in seven modes | `power`; mode `05up`, which this package lacks |
| `randoms` | `add`, `subtract`, `multiply`, `divide`, `divideint`, `compare` | `power`, `remainder`; 1,680 rows whose operand exponents are out of range, a refusal the other files cover |
| `inexact` | `add`, `divide`, `multiply`, `plus`, `rescale` | `power` |
| `rescale` | `rescale` at the negated exponent | positive exponents, non-finite operands, and refusals that come from IBM's precision |
| `tointegralx` | `rescale` to scale 0 | non-finite operands |
| `divideint` | `div` at scale 0, `Down` | non-finite operands, and refusals that come from IBM's precision |
| `base` | `parse` and `print` of `toSci` rows, syntax errors included | `toEng` and `apply` |

A result with a positive exponent is left out of every file. `cases.json` has the counts.
The rest have no counterpart here: `abs`, `minus`, `plus`, `max`, `min`, `reduce`, `trim`,
`comparetotal`, `remainder`, `fma`, `power`, `squareroot`, `exp`, `ln`, `log10`, the
logical and shift operations, and the fixed-width encodings (`dd*`, `dq*`, `ds*`). There
are no flags or traps: a signalling condition is a typed error.

Upstream copyright notices:

- Copyright (c) Mike Cowlishaw, 1981, 2010. All rights reserved.
- Parts copyright (c) IBM Corporation, 1981, 2008.

See `NOTICE` at the repository root. The upstream files describe themselves as
experimental beta testcases offered as-is; matching them is not represented as
a guarantee of conformance to any standard.
