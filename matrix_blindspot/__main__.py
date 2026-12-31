"""Bounded CLI, with no provider access or job execution."""

import argparse
import json
import os
import stat
import sys

from .model import MAX_BYTES, ManifestError, Report, audit


def _read(path: str) -> bytes:
    if path == "-":
        return sys.stdin.buffer.read(MAX_BYTES + 1)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ManifestError("input must be a regular file")
        return f.read(MAX_BYTES + 1)


def _text(report: Report) -> str:
    def describe(row: dict[str, str]) -> str:
        return ", ".join(f"{key}={value}" for key, value in row.items())

    lines = [f"{report['covered_pairs']}/{report['feasible_pairs']} feasible pairs observed;",
             f"{len(report['infeasible_pairs'])} impossible pair(s) excluded from coverage."]
    for gap in report["missing_pairs"]:
        lines.append(f"  missing: {describe(gap['pair'])}; e.g. {describe(gap['witness'])}")
    if (suggestion := report["next_row"]) is not None:
        gain = suggestion["newly_covered_pairs"]
        lines.append(f"Best single next row (+{gain}): {describe(suggestion['row'])}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Find pairwise gaps in a supplied test matrix.")
    parser.add_argument("manifest", help="UTF-8 JSON regular file or - for stdin")
    parser.add_argument("--json", action="store_true", help="print versioned report JSON")
    args = parser.parse_args()
    try:
        report = audit(_read(args.manifest))
    except OSError:
        print("matrix-blindspot: could not read a regular manifest file", file=sys.stderr)
        return 2
    except ManifestError as exc:
        print(f"matrix-blindspot: {exc}", file=sys.stderr)
        return 2
    try:
        print(json.dumps(report, indent=2) if args.json else _text(report), flush=True)
    except BrokenPipeError:
        # Discard the failed buffered write before interpreter shutdown.
        # The platform null device is not a user-controlled output path.
        with open(os.devnull, "w") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        print("matrix-blindspot: could not write report", file=sys.stderr)
        return 2
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
