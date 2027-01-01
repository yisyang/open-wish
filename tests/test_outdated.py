import json
import subprocess

from tests.test_memory import MemoryCase

RENT = ("The daily rent of a building is two percent of its base price per real day, and the deposit for a lease covers "
        "three days of that rent, which the landlord pays back at the end.")
FILLER = "Towns have a name, a river and a {} where people meet on market days to talk about the weather and about the {} harvest again."


class OutdatedTests(MemoryCase):
    def setUp(self):
        super().setUp()
        rows = "\n".join(f"| {word} | the base price of a market stand by town and day |" for word in "abcdefghijklmnopqrst")
        for path, text in {"docs/rent.md": f"# Rent\n\n{RENT}\n", "docs/2026-01-02-rent.md": RENT, "art/rent.md": RENT,
                           "docs/towns.md": "\n\n".join(FILLER.format(a, b) for a, b in (("square", "wheat"), ("park", "apple"), ("hall", "plum"))),
                           "docs/table.md": rows, "src/lease.py": "def daily_rent(base):\n    return base * 2 // 100\n",
                           "e2e/rent.spec.ts": "old"}.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text)
        self.git("init", "-q")
        self.commit("start")
        (self.root / "src/lease.py").write_text("def daily_rent(base, payroll):\n    return base * 2 // 100 + payroll  # the building's staff\n")
        (self.root / "e2e/rent.spec.ts").unlink()
        self.commit("Charge the building payroll with the rent")

    def git(self, *arguments):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *arguments],
                       cwd=self.root, check=True, capture_output=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def test_guide_passages_about_the_changed_code_come_first_and_records_stay_out(self):
        data = json.loads(self.cli("outdated", "--since", "HEAD~1", "--json").stdout)
        self.assertEqual((data["changed"], data["removed"], data["notes"]), (["src/lease.py"], ["e2e/rent.spec.ts"], []))
        self.assertEqual(data["passages"][0], {"path": "docs/rent.md", "line": 3, "text": RENT})
        self.assertTrue(RENT.startswith(data["openings"]["docs/rent.md"]))
        self.assertEqual({p["path"] for p in data["passages"]} & {"docs/2026-01-02-rent.md", "art/rent.md"}, set())
        self.assertLess(max(len(p["text"].split()) for p in data["passages"]), 170)  # The long table comes in parts.
        self.assertIn("docs/rent.md:3", self.cli("outdated", "--since", "HEAD~1").stdout)
        self.assertIn("No note or guide", self.cli("outdated", "--since", "HEAD").stdout)
        self.assertIn("Cannot read the change", self.cli("outdated", "--since", "nowhere", success=False).stderr)

    def test_only_this_branch_counts_and_a_linked_guide_is_listed_once(self):
        self.git("branch", "-M", "main")
        self.git("switch", "-qc", "work", "HEAD~1")
        self.git("switch", "-q", "main")
        (self.root / "src/other.py").write_text("x = 1\n")
        self.commit("Another change")
        self.git("switch", "-q", "work")
        (self.root / "src/lease.py").write_text("def deposit(rent):\n    return rent * 4  # four days of daily rent, for the landlord\n")
        (self.root / "docs/linked.md").symlink_to("rent.md")
        self.commit("Ask a deposit of four days")
        data = json.loads(self.cli("outdated", "--since", "main", "--json").stdout)
        self.assertEqual((sorted(data["changed"]), data["removed"]), (["docs/linked.md", "src/lease.py"], []))
        self.assertEqual([p["path"] for p in data["passages"] if p["text"] == RENT], ["docs/rent.md"])

    def test_notes_come_from_a_provider_that_can_find_them(self):
        self.enable()
        self.assertIn("cannot list notes by file", self.cli("outdated", "--since", "HEAD~1").stderr)
        note = {"id": "m-0000000000000001", "kind": "pitfall", "text": "The rent spec needs the API.", "paths": ["e2e/rent.spec.ts"]}
        self.script(handshake={"response": {"contract": 1, "provider": "fake", "version": "0", "capabilities": ["affected"]}},
                    affected={"response": {"items": [note, {**note, "text": "hidden \x1b[2J"}, "junk"]}})
        data = json.loads(self.cli("outdated", "--since", "HEAD~1", "--json").stdout)
        self.assertEqual(data["notes"], [note])
        self.assertEqual(self.calls("affected")[0]["request"]["removed"], ["e2e/rent.spec.ts"])
        self.cli("memory", "feedback", note["id"], "outdated", "--reason", "the spec is gone")
        self.assertEqual(self.events()[-1]["data"]["verdict"], "outdated")
