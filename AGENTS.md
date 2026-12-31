# Agent handoff: matrix-blindspot

Help developers check declared two-axis test coverage without running CI.

- [Model](matrix_blindspot/model.py): strict decode, filters, projections,
  witnesses and maximum gain for one next row.
- [CLI](matrix_blindspot/__main__.py): bounded I/O and report/exit mapping.
- [Architecture](docs/architecture.md), [example](examples/hidden-gap.json),
  [oracle tests](tests/test_model.py), [CLI tests](tests/test_cli.py).
- [Release guard](scripts/check_release.py): exact public text inventory.

Verified from the root on Mac Python 3.13.5/3.15.0, without installation:
~~~sh
python3 --version
python3 -B -m matrix_blindspot examples/hidden-gap.json
python3 -B -m matrix_blindspot examples/complete.json
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
git diff --check HEAD
~~~
Hidden-gap exits 1 intentionally. Complete exits 0; invalid input or a
closed report output pipe exits 2.
No full linter or static typechecking tool is configured.

Always filter full rows before projecting pairs, require observations to
be legal and complete, and do not count duplicates twice. Keep witnesses
complete and deterministic. Watch for exclusions that make other pairs
impossible indirectly. Do not add live CI access, provider credentials,
subprocess execution or write paths to the application. Update
[README](README.md), synthetic fixtures and tests with contract changes.
