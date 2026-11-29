# IBM General Decimal Arithmetic corpus

`cases.hirsel` and `cases.json` are generated mechanically by
`tools/harvest_dectest.py` from the decimal arithmetic testcases in the
Speleotrove/IBM `dectest` distribution, testcase version 2.62. The upstream
checkout is deliberately kept outside this repository.

The harvester keeps only rows whose operands, exact fixed-point result, scale,
and signed 128-bit coefficient fit this package's documented representation.
Rows using non-finite values, a wider arithmetic context, nonterminating exact
division, unsupported quantize targets, or representation details outside this
package are skipped. `cases.json` records every included row and the per-reason
skip tally. Exact integer arithmetic normalizes the fixed-point expected results, and
every included row is independently checked against Python's `decimal` module
with a 100-digit context before emission.

Upstream copyright notices:

- Copyright (c) Mike Cowlishaw, 1981, 2010. All rights reserved.
- Parts copyright (c) IBM Corporation, 1981, 2008.

See `NOTICE` at the repository root. The upstream files describe themselves as
experimental beta testcases offered as-is; matching them is not represented as
a guarantee of conformance to any standard.
