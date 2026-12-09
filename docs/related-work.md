# Related work

On December 9, 2026 UTC, before writing the tool, we checked the personal
portfolio and public repositories and searched on the Mac for pairwise
coverage measurement, coverage checkers and matrix generation tools.

| Primary source | Documented overlap | Where this tool is narrower or different |
| --- | --- | --- |
| [NIST Combinatorial Coverage Measurement](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/downloadable-tools) | Direct closest comparable: measures the coverage of an existing set of tests, rather than merely generating a suite. | Our bounded, dependency-free model focuses on two-axis projections of explicit exclusions, an exact source witness for each gap, and the best *single* next observation. It is not a general t-way measurement suite or CCM replacement. |
| [Microsoft PICT](https://github.com/microsoft/pict) and [allpairspy](https://github.com/thombashi/allpairspy) | Pairwise testing over configurable parameters; these tools generate candidate test cases. | We start with declared observations, report residual gaps and one next job; we do not generate a complete optimized suite or support their grammars. |
| [GitHub Actions matrix](https://docs.github.com/en/actions/using-jobs/using-a-matrix-for-your-jobs) | Expands axes into combinations and supports excludes. | This tool does not inspect GitHub, parse workflow YAML, implement include, or execute any jobs. Its explicit finite model is checked entirely offline. |

The synthetic CLI example shows why reviewing each axis independently
is insufficient: every OS and Python value appears somewhere, but the
legal Windows/Python 3.13 pair has no observed run. Windows/disk is
impossible under the declared model and is not counted as a blind spot.
This is a limited public-documentation comparison, not a uniqueness claim.
No comparator implementation, fixture, library or asset was copied or
installed. See [NOTICE](../NOTICE.md).
