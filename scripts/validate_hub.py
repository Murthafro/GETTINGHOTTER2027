"""Validate a private Life Hub export without printing member data."""

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata


ROOMS = {
    "vision": "Vision & 2027 Goals",
    "weekly": "Weekly Plan",
    "brain_dump": "Brain Dump Sorter",
    "people": "People & Birthdays",
    "self_care": "Self-Care",
    "money": "Money",
    "home_meals": "Home & Meals",
    "vault": "Vault",
}
ITEM_FIELDS = ("id", "title", "status", "detail", "meta")
SENSITIVE = (
    r"(?<![0-9])[0-9]{3}-[0-9]{2}-[0-9]{4}(?![0-9])",
    r"""\b(?:password|passphrase|passcode|pwd|(?:api|access|auth|refresh|secret|client)[ _-]*(?:key|token|secret)|token)\b["']?\s*(?:[:=]|\bis\b)\s*["']?[^\s,;]+""",
    r"\b(?:Bearer\s+[a-z0-9._~+/=-]{8,}|(?:gh[pousr]_|github_pat_|sk[-_]|xox[baprs]-|AIza|AKIA|eyJ)[a-z0-9._-]{12,})",
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
)
SENSITIVE = tuple(re.compile(pattern, re.I) for pattern in SENSITIVE)
CARD_CANDIDATE = re.compile(r"(?<![0-9])[0-9](?:[ -]?[0-9]){12,}")


def luhn_valid(digits):
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char) * (2 if index % 2 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def has_sensitive(text):
    text = unicodedata.normalize("NFKC", text)
    if any(pattern.search(text) for pattern in SENSITIVE):
        return True
    for match in CARD_CANDIDATE.finditer(text):
        digits = re.sub(r"[^0-9]", "", match[0])
        if 13 <= len(digits) <= 19 and luhn_valid(digits):
            return True
    return False


def text_problem(value, *, required=False):
    if not isinstance(value, str) or (required and not value.strip()):
        return "expected non-empty text" if required else "expected text"
    if has_sensitive(value):
        return "sensitive pattern blocked"
    return None


def validate(data):
    if not isinstance(data, dict):
        return ["Export: expected a JSON object."]
    problems = []

    def check_text(value, where, *, required=False):
        if problem := text_problem(value, required=required):
            problems.append(f"{where}: {problem}.")

    if set(data) != {"revision", "week", "wheel", "rooms"}:
        problems.append("Export: expected only revision, week, wheel and rooms.")
    for key in ("revision", "week"):
        check_text(data.get(key), f"Export {key}")
    wheel = data.get("wheel")
    if not isinstance(wheel, dict) or set(wheel) != {"note", "now", "follow_up"}:
        problems.append("Life Wheel: expected note, now and follow_up.")
    else:
        check_text(wheel["note"], "Life Wheel note")
        for key in ("now", "follow_up"):
            values = wheel[key]
            if not isinstance(values, list) or len(values) not in (0, 10) or any(
                value is not None and (type(value) is not int or not 1 <= value <= 10) for value in values
            ):
                problems.append(f"Life Wheel {key}: expected no scores or ten slots with numbers 1–10 or null.")
    rooms = data.get("rooms")
    if not isinstance(rooms, dict):
        rooms = {}
    if set(rooms) - ROOMS.keys():
        problems.append("Rooms: unknown room ID present.")
    for key, title in ROOMS.items():
        items = rooms.get(key)
        label = f"{title} ({key})"
        if not isinstance(items, list):
            problems.append(f"{label}: expected an item array.")
            continue
        for index, item in enumerate(items, 1):
            where = f"{label}, item {index}"
            if not isinstance(item, dict) or set(item) != set(ITEM_FIELDS):
                problems.append(f"{where}: expected id, title, status, detail and meta.")
                continue
            for field in ITEM_FIELDS:
                check_text(item[field], f"{where} {field}", required=field in ("id", "title"))
    return problems


class HubDataParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if dict(attrs).get("id") == "hub-data":
            if tag != "script" or dict(attrs).get("type") != "application/json":
                raise ValueError("invalid data block")
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.blocks.append("".join(self.current))
            self.current = None


def read_export(path):
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".html":
        parser = HubDataParser()
        parser.feed(text)
        parser.close()
        if len(parser.blocks) != 1 or parser.current is not None:
            raise ValueError("expected one data block")
        text = parser.blocks[0]
    elif path.suffix.lower() != ".json":
        raise ValueError("unexpected file type")
    return json.loads(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="private HTML or JSON export")
    args = parser.parse_args()
    try:
        data = read_export(args.export)
    except (OSError, ValueError, RecursionError):
        parser.exit(1, "FAIL: Could not read a single valid hub JSON object from the export.\n")
    problems = validate(data)
    if problems:
        print("\n".join(problems))
        parser.exit(1, f"FAIL: {len(problems)} problem(s); do not share or open this export.\n")
    total = sum(map(len, data["rooms"].values()))
    print(f"PASS: 8 rooms validated; {total} item(s); 0 sensitive patterns detected.")


if __name__ == "__main__":
    main()
