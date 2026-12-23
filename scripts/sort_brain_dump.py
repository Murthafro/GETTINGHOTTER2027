"""Triage a private text dump into draft notes; nothing is booked, moved or canceled."""

import argparse
from html import escape
import json
from pathlib import Path
import re

if __package__:
    from .validate_hub import ROOMS, has_sensitive, read_export, validate
else:
    from validate_hub import ROOMS, has_sensitive, read_export, validate


TEMPLATE = Path(__file__).resolve().parents[1] / "templates/04-dashboard.html"
CLAUSES = re.compile(
    r"[\n;]+|,\s+|[.!?]\s+|\s+and\s+(?=(?:please\s+)?(?:remember|book|schedule|move|reschedule|cancel|buy|grab|pick up|check|note|save|keep|plan|pay|set|goal)\b)",
    re.I,
)
RULES = (
    ("vision", r"\b(?:goal|vision|life wheel|big three)\b", "Goal candidate · not confirmed"),
    ("weekly", r"\b(?:move|reschedule|shift|schedule)\b.*\b(?:review|meeting|appointment|calendar|call)\b", "Draft schedule change · not scheduled"),
    ("people", r"\b(?:birthday|anniversary|gift|celebrate|rsvp)\b", "Follow-up note · nothing sent or bought"),
    ("self_care", r"\b(?:facial|dentist|doctor|therapy|workout|bedtime|self-care|rest day)\b", "Draft care to-do · not booked"),
    ("money", r"\b(?:subscription|budget|bill|invoice|payment|expense)\b", "Draft money to-do · no changes made"),
    ("vault", r"\b(?:flight credit|renewal date|nail color|filter size|non-secret reference)\b", "Reference · verify details as needed"),
    ("home_meals", r"\b(?:groceries|grocery|meal prep|dinner|household|air filter)\b", "Draft home to-do"),
    ("weekly", r"\b(?:deadline|meeting|appointment|to-do|follow up)\b", "Draft plan · no changes made"),
)
PATTERNS = [(room, re.compile(pattern, re.I), status) for room, pattern, status in RULES]


def entry(identifier, title, status, detail="", meta=""):
    return {"id": identifier, "title": title, "status": status, "detail": detail, "meta": meta}


def sort_dump(text, data):
    rooms = data["rooms"]
    used = {item["id"] for items in rooms.values() for item in items}
    next_id = 1

    def identifier():
        nonlocal next_id
        while f"BD-{next_id:02}" in used:
            next_id += 1
        result = f"BD-{next_id:02}"
        used.add(result)
        return result

    routed = []
    blocked = 0
    for clause in CLAUSES.split(text):
        clause = re.sub(r"^\s*(?:okay[, ]+)?(?:i need to\s+|please\s+|and\s+)?", "", clause, flags=re.I).strip()
        if not clause:
            continue
        if has_sensitive(clause):
            blocked += 1
            continue
        room, status = next(
            ((key, status) for key, pattern, status in PATTERNS if pattern.search(clause)),
            ("brain_dump", "Needs routing confirmation"),
        )
        if room == "money" and re.search(r"\bcancel\b", clause, re.I):
            status = "Draft cancellation · not canceled"
        item = entry(identifier(), clause, status)
        rooms[room].append(item)
        routed.append(f"{item['id']} → {ROOMS[room]}")
    if routed or blocked:
        detail = "\n".join(routed)
        if blocked:
            detail += ("\n" if detail else "") + f"{blocked} sensitive input(s) omitted; no value kept."
        rooms["brain_dump"].append(entry(identifier(), "Brain dump routing receipt", "Draft only", detail))
    return len(routed), blocked


def render_html(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("<", r"\u003c")
    opening = '<script type="application/json" id="hub-data">'
    start = template.index(opening) + len(opening)
    end = template.index("</script>", start)
    return template[:start] + "\n" + payload + "\n" + template[end:]


def render_markdown(data):
    lines = ["# GETTINGHOTTER2027 · Private brain dump", "", "Draft notes · no actions taken.", ""]
    for key, title in ROOMS.items():
        lines.extend((f"## {title}", ""))
        for item in data["rooms"][key]:
            values = [escape(item[field], quote=False) for field in ("id", "title", "status", "detail", "meta") if item[field]]
            lines.append("- " + " · ".join(value.replace("\n", " / ") for value in values))
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="private text file with the unstructured note")
    parser.add_argument("output", type=Path, help="existing private output directory")
    parser.add_argument("--base", type=Path, default=TEMPLATE, help="optional validated HTML or JSON hub")
    args = parser.parse_args()
    try:
        data = read_export(args.base)
        if validate(data):
            raise ValueError("invalid base data")
        count, blocked = sort_dump(args.input.read_text(encoding="utf-8"), data)
        if validate(data):
            raise ValueError("invalid sorted data")
        (args.output / "dashboard.html").write_text(render_html(data), encoding="utf-8")
        (args.output / "life-hub-data.md").write_text(render_markdown(data), encoding="utf-8")
    except (OSError, ValueError, RecursionError):
        parser.exit(1, "FAIL: Could not safely sort and export the private note.\n")
    print(f"PASS: {count} item(s) routed; {blocked} sensitive input(s) omitted; no actions taken.")


if __name__ == "__main__":
    main()
