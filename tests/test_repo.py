from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from scripts.origin_audit import PUBLIC_LINK, audit, read_terms
from scripts.sort_brain_dump import entry, render_html, render_markdown, sort_dump
from scripts.validate_hub import ROOMS as ROOM_TITLES, read_export, validate


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    ".gitignore", "AGENTS.md", "LICENSE", "README.md",
    "scripts/origin_audit.py", "scripts/validate_hub.py", "scripts/sort_brain_dump.py",
    "tests/__init__.py", "tests/test_repo.py",
    "templates/01-year-design-interview.md", "templates/02-day-itinerary.md",
    "templates/03-life-hub-data.md", "templates/04-dashboard.html",
    "templates/05-weekly-reset.md", "templates/06-holiday-interview.md",
    "templates/07-hot-girl-loop.md",
}
ROOMS = [
    "Vision & 2027 Goals", "Weekly Plan", "Brain Dump Sorter", "People & Birthdays",
    "Self-Care", "Money", "Home & Meals", "Vault",
]
ROOM_KEYS = ["vision", "weekly", "brain_dump", "people", "self_care", "money", "home_meals", "vault"]
TEMPLATE = ROOT / "templates/04-dashboard.html"


class DashboardParser(HTMLParser):
    VOID = {"meta", "link", "img", "br", "hr", "input", "source", "area", "wbr", "col"}

    def __init__(self):
        super().__init__()
        self.open = []
        self.ids = set()
        self.remote = []
        self.spokes = 0

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag not in self.VOID:
            self.open.append(tag)
        if "id" in fields:
            if fields["id"] in self.ids:
                raise ValueError("Duplicate ID")
            self.ids.add(fields["id"])
        if tag in {"iframe", "link", "object", "embed"} or {"src", "srcset", "href"} & fields.keys():
            self.remote.append(tag)
        self.spokes += tag == "line"

    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            raise ValueError(f"Unexpected close: {tag}")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)


class RepoTests(unittest.TestCase):
    def test_exact_release_inventory(self):
        paths = {
            path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*")
            if path.is_file() and not {".git", "__pycache__"}.intersection(path.relative_to(ROOT).parts)
        }
        self.assertEqual(paths, REQUIRED)

    def test_all_eight_rooms(self):
        markdown = (ROOT / "templates/03-life-hub-data.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", markdown, re.M), ROOMS)
        page = (ROOT / "templates/04-dashboard.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'^\s+\["[a-z_]+", "([^"]+)",', page, re.M), ROOMS)
        self.assertEqual(list(ROOM_TITLES.items()), list(zip(ROOM_KEYS, ROOMS)))

    def test_dashboard_structure_and_empty_data(self):
        page = (ROOT / "templates/04-dashboard.html").read_text(encoding="utf-8")
        parser = DashboardParser()
        parser.feed(page)
        parser.close()
        self.assertFalse(parser.open)
        self.assertFalse(parser.remote)
        self.assertNotRegex(page, r"(?i)\burl\(")
        self.assertEqual(parser.spokes, 10)
        payload = re.search(r'<script type="application/json" id="hub-data">\s*(.*?)\s*</script>', page, re.S)
        data = json.loads(payload[1])
        self.assertEqual(data["rooms"], dict.fromkeys(ROOM_KEYS, []))
        self.assertEqual(data["wheel"], {"note": "", "now": [], "follow_up": []})
        self.assertEqual(validate(read_export(TEMPLATE)), [])

    def test_itinerary_has_two_options_and_preserves_breaks(self):
        itinerary = (ROOT / "templates/02-day-itinerary.md").read_text(encoding="utf-8")
        morning, sprint = itinerary.split("## 90-minute sprint")
        self.assertEqual(morning.count("**Break**"), 2)
        self.assertEqual(sprint.count("**Break**"), 2)
        self.assertIn("8:00–8:15", morning)
        self.assertIn("12:10–12:20", morning)
        self.assertIn("82–90", sprint)

    def test_hot_girl_loop_keeps_all_five_locked_steps_in_order(self):
        expected = [
            "ASK FOR WHAT YOU WANT", "Map the plan", "Define done",
            "Second opinion", "Mistakes become rules",
        ]
        files = (
            "01-year-design-interview.md", "03-life-hub-data.md",
            "05-weekly-reset.md", "07-hot-girl-loop.md",
        )
        for filename in files:
            with self.subTest(template=filename):
                guide = (ROOT / "templates" / filename).read_text(encoding="utf-8")
                self.assertIn("The Hot Girl Loop", guide)
                loop = guide.split("The Hot Girl Loop", 1)[1].split("\n## ", 1)[0]
                self.assertEqual(re.findall(r"^\d+\. \*\*(.+?)\*\*", loop, re.M), expected)

    def test_holiday_brief_routes_to_a_private_build_and_reset(self):
        for filename in ("README.md", "AGENTS.md"):
            entry = (ROOT / filename).read_text(encoding="utf-8")
            self.assertIn("One-Page 2027 Brief", entry)
            self.assertIn("templates/07-hot-girl-loop.md", entry)
        loop = (ROOT / "templates/07-hot-girl-loop.md").read_text(encoding="utf-8")
        self.assertIn("Don't restart the interview", loop)
        self.assertIn("first 24-hour move", loop)
        self.assertRegex(loop, r"wait for explicit approval.*produce the actual draft.*evidence per line")
        self.assertIn("05-weekly-reset.md", loop)

    def test_weekly_mantra_routes_to_private_opt_in(self):
        for filename in ("README.md", "AGENTS.md", "templates/07-hot-girl-loop.md"):
            with self.subTest(entry=filename):
                self.assertIn("05-weekly-reset.md#weekly-mantra", (ROOT / filename).read_text())
        reset = (ROOT / "templates/05-weekly-reset.md").read_text()
        guide = reset.split("## Weekly mantra\n", 1)[1].split("\n## ", 1)[0]
        for phrase in ("off by default", "explicit opt-in", "private notifications",
                       "no promise of a future push", "disable the task"):
            self.assertIn(phrase, guide)
        prompt = "\n".join(line for line in guide.split("### Private task to copy")[1].splitlines()
                           if line.startswith(">"))
        for field in ("[day]", "[time]", "[time zone]", "[goal]", "[week dates]", "[action]"):
            self.assertIn(field, prompt)
        self.assertIn("On Sunday, prefer the upcoming week", prompt)
        self.assertIn("missing or out of date", prompt)
        weekly = (ROOT / "templates/03-life-hub-data.md").read_text().split("## Weekly Plan")[1]
        self.assertIn("Weekly mantra", weekly.split("\n## ", 1)[0])

    def test_release_avoids_excluded_framing(self):
        self.assertEqual(audit(ROOT, ("de" + "lulu", "de" + "lusional"))[1], [])

    def test_origin_audit_accepts_release(self):
        self.assertEqual(audit(ROOT), (len(REQUIRED), []))

    def test_origin_audit_catches_injected_leaks(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            release = root / "release"
            release.mkdir()
            terms_file = root / "private-terms.txt"
            terms_file.write_text("# local only\nFORBIDDEN_MARKER_ALPHA\nFORBIDDEN_MARKER_BETA\n", encoding="utf-8")
            (release / "note.md").write_text(
                "forbidden_marker_alpha\n"
                + "https:" + "//" + "outside.invalid/\nmember" + "@" + "example.invalid\n"
                + "password" + ": example-test-credential\n",
                encoding="utf-8",
            )
            (release / "FORBIDDEN_MARKER_BETA.md").touch()
            count, findings = audit(release, read_terms(terms_file), require_public_links=False)
            self.assertEqual(count, 2)
            self.assertEqual(findings, [
                "File 1 (filename): external denylist term",
                "File 2, line 1: external denylist term",
                "File 2, line 2: external URL",
                "File 2, line 3: email or handle",
                "File 2, line 4: credential assignment",
            ])

    def test_origin_audit_limits_allowlisted_link(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("README.md", "AGENTS.md"):
                (root / name).write_text(PUBLIC_LINK + "\n", encoding="utf-8")
            self.assertEqual(audit(root), (2, []))
            (root / "README.md").write_text((PUBLIC_LINK + "\n") * 2, encoding="utf-8")
            self.assertEqual(audit(root)[1], ["File 2, line 2: external URL"])

    def test_origin_audit_rejects_empty_or_binary_release(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(audit(root, require_public_links=False), (0, ["No release files found."]))
            (root / "opaque.bin").write_bytes(b"\xff")
            self.assertEqual(audit(root, require_public_links=False), (1, ["File 1: binary or non-UTF-8 file"]))

    def test_origin_audit_rejects_an_empty_terms_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "terms.txt"
            path.write_text("# no terms\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "terms file is empty"):
                read_terms(path)


class HubExportTests(unittest.TestCase):
    def test_missing_malformed_and_unknown_rooms_report_exact_safe_labels(self):
        data = read_export(TEMPLATE)
        del data["rooms"]["people"]
        data["rooms"]["weekly"] = {}
        data["rooms"]["vault"] = [{"title": "missing fields"}]
        data["rooms"]["unknown"] = []
        self.assertEqual(validate(data), [
            "Rooms: unknown room ID present.",
            "Weekly Plan (weekly): expected an item array.",
            "People & Birthdays (people): expected an item array.",
            "Vault (vault), item 1: expected id, title, status, detail and meta.",
        ])

    def test_sensitive_patterns_are_blocked_in_every_room_without_echoes(self):
        synthetic = (
            "123-45-6789", "4111 1111 1111 1111",
            "passphrase" + " is demo-phrase",
            "API key" + ": demo-key-value",
            "gh" + "p_" + "a" * 20,
        )
        for room in ROOM_KEYS:
            for secret in synthetic:
                with self.subTest(room=room, pattern=synthetic.index(secret)):
                    data = read_export(TEMPLATE)
                    data["rooms"][room] = [entry("TEST-01", "Private note", "", secret)]
                    errors = validate(data)
                    self.assertEqual(errors, [
                        f"{ROOM_TITLES[room]} ({room}), item 1 detail: sensitive pattern blocked.",
                    ])
                    self.assertNotIn(secret, "\n".join(errors))

    def test_ordinary_details_and_partial_wheel_are_valid(self):
        data = read_export(TEMPLATE)
        data["wheel"]["follow_up"] = [7] + [None] * 9
        data["rooms"]["vault"] = [
            entry("V-01", "Air filter size 16 × 20 × 1", "Reference"),
            entry("V-02", "Flight credit $180", "Expires in March"),
        ]
        self.assertEqual(validate(data), [])

    def test_messy_dump_routes_all_rooms_and_omits_sensitive_input_in_both_exports(self):
        secret = "123-45-6789"
        messy = (
            "Okay I need to book the facial before Friday, Mom's birthday gift is a mug, "
            "grab oat milk and salmon for Sunday meal prep, check the flight credit, "
            "move the Q1 review to Tuesday at 10, cancel the $29 subscription, "
            "goal is two screen-free evenings, find that thing I forgot, save non-secret reference " + secret
        )
        data = read_export(TEMPLATE)
        self.assertEqual(sort_dump(messy, data), (8, 1))
        expected = {
            "vision": "goal is two screen-free evenings",
            "weekly": "move the Q1 review to Tuesday at 10",
            "brain_dump": "find that thing I forgot",
            "people": "Mom's birthday gift is a mug",
            "self_care": "book the facial before Friday",
            "money": "cancel the $29 subscription",
            "home_meals": "grab oat milk and salmon for Sunday meal prep",
            "vault": "check the flight credit",
        }
        markdown, html = render_markdown(data), render_html(data)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "dashboard.html"
            path.write_text(html, encoding="utf-8")
            exported = read_export(path)
        self.assertEqual(validate(exported), [])
        self.assertEqual(exported, data)
        for room, title in expected.items():
            with self.subTest(room=room):
                self.assertEqual(exported["rooms"][room][0]["title"], title)
                section = markdown.split("## " + ROOM_TITLES[room] + "\n", 1)[1].split("\n## ", 1)[0]
                self.assertIn(title, section)
        self.assertEqual(exported["rooms"]["weekly"][0]["status"], "Draft schedule change · not scheduled")
        self.assertEqual(exported["rooms"]["money"][0]["status"], "Draft cancellation · not canceled")
        self.assertIn("1 sensitive input(s) omitted; no value kept.", markdown)
        self.assertNotIn(secret, markdown)
        self.assertNotIn(secret, html)

    def test_empty_dump_does_not_create_a_receipt(self):
        data = read_export(TEMPLATE)
        self.assertEqual(sort_dump(" \n ; ", data), (0, 0))
        self.assertEqual(data, read_export(TEMPLATE))

    def test_sorter_distinguishes_a_reference_from_a_household_task(self):
        data = read_export(TEMPLATE)
        self.assertEqual(sort_dump("save air filter size 16 × 20 × 1; replace the air filter", data), (2, 0))
        self.assertIn("filter size", data["rooms"]["vault"][0]["title"])
        self.assertIn("replace the air filter", data["rooms"]["home_meals"][0]["title"])


if __name__ == "__main__":
    unittest.main()
