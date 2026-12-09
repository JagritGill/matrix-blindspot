"""Validate the intentional public text files and local documentation links."""

from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote, urlsplit

PUBLIC = frozenset({
    ".github/workflows/verify.yml", ".gitignore", "AGENTS.md", "LICENSE", "NOTICE.md", "README.md",
    "docs/architecture.md", "docs/related-work.md", "examples/complete.json", "examples/hidden-gap.json",
    "matrix_blindspot/__init__.py", "matrix_blindspot/__main__.py", "matrix_blindspot/model.py",
    "scripts/check_release.py", "tests/test_cli.py", "tests/test_model.py", "tests/test_release.py",
})
SENSITIVE = re.compile("|".join((
    r"-----BEGIN [A-Z ]+" + "PRIVATE KEY-----",
    r"\bgh" + r"[pousr]_[A-Za-z0-9]{30,}", r"\bgithub" + r"_pat_[A-Za-z0-9_]{35,}",
    r"\b(?:AK" + r"IA|AS" + r"IA)[A-Z0-9]{16}\b",
    r"https?://[^\s/@]+:[^\s/@]+@", r"(?:/" + r"Users/|/" + r"home/)[A-Za-z0-9_.-]+/",
)))
LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")


def verify(root: Path) -> tuple[int, int, int]:
    root = root.resolve()
    seen = set()
    links = syntax = 0
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if rel.parts[0] == ".git":
            continue
        name = rel.as_posix()
        mode = p.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode) or mode & 0o111:
            raise ValueError(f"unexpected file type or mode: {name}")
        if name not in PUBLIC:
            raise ValueError(f"unexpected public path: {name}")
        seen.add(name)
        with p.open("rb") as f:
            raw = f.read(65_537)
        if len(raw) > 65_536 or any(n not in (9, 10) and (n < 32 or n == 127) for n in raw):
            raise ValueError(f"oversized or non-text file: {name}")
        text = raw.decode("utf-8")
        if not text.endswith("\n") or any(line.endswith((" ", "\t")) for line in text.split("\n")):
            raise ValueError(f"bad whitespace: {name}")
        if SENSITIVE.search(text):
            raise ValueError(f"possible secret or local path: {name}")
        if rel.suffix == ".py":
            compile(text, name, "exec")
            syntax += 1
        elif rel.suffix == ".md":
            for href in LINK.findall(text):
                part = urlsplit(href)
                if part.scheme or part.netloc or not part.path:
                    continue
                local = (p.parent / unquote(part.path)).resolve()
                if not local.is_relative_to(root) or not local.is_file():
                    raise ValueError(f"broken local link: {name}")
                links += 1
    if seen != PUBLIC:
        raise ValueError(f"missing public paths: {sorted(PUBLIC - seen)}")
    return len(seen), links, syntax


if __name__ == "__main__":
    try:
        n, links, syntax = verify(Path(__file__).resolve().parents[1])
    except (OSError, ValueError, SyntaxError) as error:
        print(f"Release check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    print(f"Release check passed: {n} public files, {links} local links, {syntax} Python syntax checks.")
