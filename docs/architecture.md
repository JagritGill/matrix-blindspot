# Architecture and bounds

[The model](../matrix_blindspot/model.py) consumes a strict JSON manifest
and canonicalizes axis names and values in lexicographic order. It expands
the bounded product, filters full rows by partial exclusions, then
projects legal and observed full rows onto all distinct axis pairs.
[The CLI](../matrix_blindspot/__main__.py) adds a bounded file/stdin read
and text/JSON formatting; it does not inspect or modify a CI system.

A pair is feasible exactly when at least one legal full row contains
both values. Filtering before projection matters: a pair of values from
different axes can be impossible due to restrictions involving a third
axis. Evidence for each missing pair is the first legal full row
containing it. The best next row is selected by current missing-pair
gain, not by path, runner cost or presumed execution probability.
The chosen next row cannot already be observed, since an observed row
covers no missing pair.

The explicit Cartesian bound makes the simple enumeration predictable.
With M candidate rows, E exclusions and A axes, filtering costs O(M × E × A)
and pair projection and scoring O(M × A²) in the worst case. Report
counting is exact for this declared matrix, not a statistical estimate.
Exit status does not assert t-way coverage above two axes, test outcome,
cost effectiveness, or parity with a hosting provider. There is no
implicit include, expression expansion or remote read. STDIN may wait
for EOF; named file reading is POSIX-specific and rejects final symlinks.
Report output is flushed before reporting success; a closed downstream
pipe reports a bounded diagnostic and exit 2 rather than a traceback.
