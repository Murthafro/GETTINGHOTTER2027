"""Scan all release files without echoing any sensitive matches."""

import argparse
import os
from pathlib import Path
import re


PUBLIC_LINK = "https:" + "//" + "github.com/Murthafro/GETTINGHOTTER2027"
LINK_DOCS = frozenset({"README.md", "AGENTS.md"})
PATTERNS = {
    "external URL": re.compile(r"\b(?:https?|ftp)://\S+|\bwww\.\S+|(?<=[\"'])//[\w-]+\.", re.I),
    "email or handle": re.compile(r"(?<![\w@])@[A-Za-z0-9_][A-Za-z0-9_.-]*|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    "credential assignment": re.compile(
        r"""\b(?:[\w-]*(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password))\b["']?\s*(?:=|:)\s*["']?[A-Za-z0-9][\w./+=-]{7,}""",
        re.I,
    ),
    "credential token": re.compile(
        r"(?:-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|\bBearer[ \t]+[a-z0-9._~+/=-]{16,}|\b(?:gh[pousr]_|github_pat_|sk[-_](?:live[_-]|proj[_-])?|xox[baprs]-|AIza|AKIA)[a-z0-9_-]{14,})",
        re.I,
    ),
    "embedded media": re.compile(r"\bdata:(?:image|audio|video|application|font)/", re.I),
}
SKIP_DIRS = frozenset({".git", "__pycache__"})
PRIVATE_DIRS = frozenset({"private", "context"})
PRIVATE_FILES = frozenset({"dashboard.html", "life-hub-data.md"})


def read_terms(path):
    terms = tuple(
        term.casefold()
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if (term := line.strip()) and not term.startswith("#")
    )
    if not terms:
        raise ValueError("The external terms file is empty.")
    return terms


def classify(value, terms):
    labels = [label for label, pattern in PATTERNS.items() if pattern.search(value)]
    folded = value.casefold()
    if any(marker in folded for marker in terms):
        labels.append("external denylist term")
    return labels


def audit(root, terms=(), *, require_public_links=True):
    if not root.is_dir():
        raise ValueError("Expected a release directory.")
    pending = set(LINK_DOCS)
    count = 0
    findings = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if SKIP_DIRS.intersection(relative.parts):
            continue
        if path.is_symlink():
            findings.append("Symlink in release tree.")
            continue
        if not path.is_file():
            continue
        count += 1
        name = relative.as_posix()
        position = f"File {count}"
        labels = classify(name, terms)
        if labels:
            findings.append(f"{position} (filename): " + ", ".join(labels))
        if (
            PRIVATE_DIRS.intersection(part.casefold() for part in relative.parts[:-1])
            or path.name.casefold() in PRIVATE_FILES
            or path.name.casefold() == ".env"
            or path.name.casefold().startswith(".env.")
        ):
            findings.append(f"{position}: private working file")
        try:
            body = path.read_text(encoding="utf-8-sig")
            if "\0" in body:
                raise UnicodeError
        except UnicodeError:
            findings.append(f"{position}: binary or non-UTF-8 file")
            continue
        for number, line in enumerate(body.splitlines(), 1):
            if name in pending and line == PUBLIC_LINK:
                pending.remove(name)
                continue
            labels = classify(line, terms)
            if labels:
                findings.append(f"{position}, line {number}: " + ", ".join(labels))
    if not count:
        findings.append("No release files found.")
    if require_public_links:
        findings.extend(f"{name}: missing standalone public repo link" for name in sorted(pending))
    return count, findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="release directory")
    parser.add_argument("--terms-file", type=Path, default=os.environ.get("ORIGIN_AUDIT_TERMS_FILE"),
                        help="external literal terms file; defaults to ORIGIN_AUDIT_TERMS_FILE")
    args = parser.parse_args()
    try:
        if args.terms_file is None or args.terms_file.resolve().is_relative_to(args.target.resolve()):
            raise ValueError("Provide a terms file outside the release directory.")
        count, findings = audit(args.target, read_terms(args.terms_file))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Origin audit could not complete: {type(error).__name__}\n")
    if findings:
        for finding in findings:
            print(finding)
        parser.exit(1, f"FAIL: {len(findings)} hit(s) across {count} release files.\n")
    print(f"PASS: 0 hits across {count} release files (origin terms, unapproved URLs, handles and credentials).")


if __name__ == "__main__":
    main()
