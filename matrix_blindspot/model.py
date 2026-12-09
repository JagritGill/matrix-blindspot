"""Finite matrix validation, pair projection and deterministic gap witnesses."""

from itertools import combinations, product
import json
import math
import re
from typing import Literal, TypedDict, cast

MAX_BYTES = 262_144
MAX_ROWS = 4096
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
type Row = tuple[str, ...]
type Pair = tuple[int, str, int, str]


class ManifestError(ValueError):
    """Invalid manifest; user values are not printed in diagnostics."""


class _Missing(TypedDict):
    pair: dict[str, str]
    witness: dict[str, str]


class _Next(TypedDict):
    row: dict[str, str]
    newly_covered_pairs: int


class Report(TypedDict):
    schema_version: Literal[1]
    complete: bool
    legal_rows: int
    observed_rows: int
    duplicate_observations: int
    feasible_pairs: int
    covered_pairs: int
    infeasible_pairs: list[dict[str, str]]
    missing_pairs: list[_Missing]
    next_row: _Next | None


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    record: dict[str, object] = {}
    for key, value in pairs:
        if key in record:
            raise ManifestError("duplicate JSON object key")
        record[key] = value
    return record


def _id(value: object, where: str) -> str:
    if not isinstance(value, str) or NAME.fullmatch(value) is None:
        raise ManifestError(f"{where} contains an invalid identifier")
    return value


def _axes(raw: object) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...]]:
    if not isinstance(raw, dict) or not 2 <= len(raw) <= 6:
        raise ManifestError("axes must contain 2 to 6 named axes")
    names = tuple(sorted(_id(k, "axes") for k in raw))
    values: list[tuple[str, ...]] = []
    for name in names:
        axis = raw[name]
        if not isinstance(axis, list) or not 1 <= len(axis) <= 8:
            raise ManifestError("each axis must contain 1 to 8 values")
        options = tuple(sorted(_id(v, "axis values") for v in axis))
        if len(set(options)) != len(options):
            raise ManifestError("axis values must be distinct")
        values.append(options)
    if math.prod(map(len, values)) > MAX_ROWS:
        raise ManifestError(f"full Cartesian grid exceeds {MAX_ROWS} rows")
    return names, tuple(values)


def _records(raw: object, names: tuple[str, ...], values: tuple[tuple[str, ...], ...],
             *, exclusions: bool) -> list[dict[str, str]]:
    maximum = 128 if exclusions else MAX_ROWS
    where = "exclude" if exclusions else "observed"
    if not isinstance(raw, list) or len(raw) > maximum:
        raise ManifestError(f"{where} must be a list with at most {maximum} entries")
    records: list[dict[str, str]] = []
    for number, entry in enumerate(raw, 1):
        label = f"{where} row {number}"
        if not isinstance(entry, dict) or not 1 <= len(entry) <= len(names):
            raise ManifestError(f"{label} must specify named axes")
        if not exclusions and entry.keys() != set(names):
            raise ManifestError(f"{label} must specify all axes")
        for key, value in entry.items():
            if key not in names or value not in values[names.index(key)]:
                raise ManifestError(f"{label} contains an unknown axis or value")
        records.append(cast(dict[str, str], entry))
    return records


def _pairs(row: Row) -> tuple[Pair, ...]:
    return tuple((i, row[i], j, row[j]) for i, j in combinations(range(len(row)), 2))


def audit(raw: bytes) -> Report:
    """Return exact pair coverage and legal witnesses in a bounded manifest."""
    if len(raw) > MAX_BYTES:
        raise ManifestError(f"manifest exceeds {MAX_BYTES} bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
    except ManifestError:
        raise
    except (ValueError, RecursionError):
        raise ManifestError("expected a UTF-8 JSON object") from None
    if not isinstance(data, dict) or data.keys() != {"axes", "exclude", "observed"}:
        raise ManifestError("manifest requires exactly axes, exclude, observed")
    names, values = _axes(data["axes"])
    masks = [tuple((names.index(k), v) for k, v in d.items())
             for d in _records(data["exclude"], names, values, exclusions=True)]
    observations = _records(data["observed"], names, values, exclusions=False)
    seen: set[Row] = {tuple(record[k] for k in names) for record in observations}
    legal: dict[Row, tuple[Pair, ...]] = {}
    witnesses: dict[Pair, Row] = {}
    for row in product(*values):
        if any(all(row[i] == val for i, val in mask) for mask in masks):
            continue
        signature = _pairs(row)
        legal[row] = signature
        for pair in signature:
            witnesses.setdefault(pair, row)
    if not legal:
        raise ManifestError("exclusions leave no legal rows")
    if not seen <= legal.keys():
        raise ManifestError("an observed row matches an exclusion")

    covered = {p for row in seen for p in legal[row]}
    missing = witnesses.keys() - covered
    theoretical = {
        (i, x, j, y) for i, j in combinations(range(len(names)), 2)
        for x, y in product(values[i], values[j])
    }

    def row_json(row: Row) -> dict[str, str]:
        return dict(zip(names, row, strict=True))

    def pair_json(p: Pair) -> dict[str, str]:
        i, a, j, b = p
        return {names[i]: a, names[j]: b}

    best: _Next | None = None
    if missing:
        best_row = max(legal, key=lambda row: len(missing.intersection(legal[row])))
        best = {
            "row": row_json(best_row),
            "newly_covered_pairs": len(missing.intersection(legal[best_row])),
        }
    return {
        "schema_version": 1, "complete": not missing, "legal_rows": len(legal),
        "observed_rows": len(seen), "duplicate_observations": len(observations) - len(seen),
        "feasible_pairs": len(witnesses), "covered_pairs": len(covered),
        "infeasible_pairs": [pair_json(p) for p in sorted(theoretical - witnesses.keys())],
        "missing_pairs": [{"pair": pair_json(p), "witness": row_json(witnesses[p])}
                          for p in sorted(missing)],
        "next_row": best,
    }
