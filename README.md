# matrix-blindspot

**Find pairs your test matrix never exercised, even when every individual
option appears in a run.**

In the example, Linux and Windows both ran, and so did Python 3.13 and
3.15. But **Windows on Python 3.13 never ran**. The best next job is
Windows / Python 3.13 / memory: it closes two gaps at once. Windows / disk
is disallowed in this model, so it does not count as missing coverage.

## Try it

From the project root with Python 3.13+ on macOS or Linux. No install.

~~~sh
python3 -B -m matrix_blindspot examples/hidden-gap.json
~~~

~~~text
8/11 feasible pairs observed;
1 impossible pair(s) excluded from coverage.
  missing: os=windows, python=3.13; e.g. os=windows, python=3.13, store=memory
  missing: python=3.13, store=memory; e.g. os=linux, python=3.13, store=memory
  missing: python=3.15, store=disk; e.g. os=linux, python=3.15, store=disk
Best single next row (+2): os=windows, python=3.13, store=memory
~~~

~~~sh
python3 -B -m matrix_blindspot --json - < examples/hidden-gap.json
python3 -B -m matrix_blindspot examples/complete.json
~~~

[hidden-gap.json](examples/hidden-gap.json) exits **1**. [complete.json](examples/complete.json)
adds the two needed jobs and exits **0** with 11/11 pairs. Invalid input
exits **2**; a closed report output pipe also exits **2**, without a
Python traceback. “Complete” means pairwise coverage only, not every feasible
full job. It says nothing about whether any test passed.

## Supply a finite matrix

~~~json
{
  "axes": {"os": ["linux", "windows"], "python": ["3.13", "3.15"]},
  "exclude": [{"os": "windows", "python": "3.15"}],
  "observed": [{"os": "linux", "python": "3.13"}]
}
~~~

- An exclusion is a nonempty partial row. If **all** values in any one
  exclusion match, the full row is illegal. A pair counts only when
  at least one legal full row contains it.
- Each supplied observation must name every axis and be legal. Repeated
  observations add no coverage and are counted separately. Excluding the
  whole grid is invalid, not a vacuous pass.
- JSON lists infeasible pairs separately and includes a legal full-row
  witness per feasible missing pair. The best single next row maximizes the
  number of currently missing pairs covered; ties use sorted full rows.
  It is not an optimized multi-job test plan.
- Limits: 256 KiB UTF-8 JSON, 2 to 6 axes with 1 to 8 choices each, 4,096
  full Cartesian rows before exclusions, 128 exclusion patterns and
  4,096 observations. The input is one regular file or stdin.

This does not call GitHub, start jobs, parse workflow YAML, estimate
reliability or model higher-order interactions. Supply known observations
and separately check outcomes, required jobs and artifact names.

## Verify

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
git diff --check HEAD
~~~

[Architecture](docs/architecture.md) · [Related work](docs/related-work.md) ·
[Agent handoff](AGENTS.md) · [Provenance](NOTICE.md) · [MIT](LICENSE)
