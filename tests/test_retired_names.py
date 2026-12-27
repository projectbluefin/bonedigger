"""Fail when a guide still names a tool or file this project retired.

A rename lands in the code and in the guides it touched, but another guide keeps
the old name and every check stays green (see #107 and #124). Each entry below
names the retired thing, what replaced it, and the change that retired it.

Keep the list current: a pull request that retires or renames a tool or file
adds its entry here in the same change, so reviewers check one line instead of
every guide.

A line that carries a pinned-SHA permalink (``/blob/<40-hex>/``) points into
history on purpose and may name a path that no longer exists.
"""

from dataclasses import dataclass
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PERMALINK = re.compile(r"/blob/[0-9a-f]{40}/")


@dataclass(frozen=True)
class Retired:
    name: str
    replacement: str
    change: str


RETIRED = (
    Retired("bonedigger-report", "projectbluefin/bluefin-report", "#124"),
    Retired("60-bonedigger.just", "60-report.just", "#124"),
    Retired("bonedigger-ujust.md", "removed with no replacement", "#124"),
    Retired("bonedigger-templates.md", "removed with template sync", "#160"),
    Retired("sync-templates.yml", "removed with template sync", "#160"),
    Retired("templates/", "each repository owns its .github/ISSUE_TEMPLATE/ forms", "#160"),
)


def guides():
    """Every guide the check reads: the two root guides and docs/**/*.md."""
    return [ROOT / "AGENTS.md", ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]


def display(path):
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def stale_lines(path, retired=RETIRED):
    """Return one ``file:line`` message per retired name still named in ``path``."""
    hits = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if PERMALINK.search(line):
            continue
        for entry in retired:
            if entry.name in line:
                hits.append(
                    f"{display(path)}:{number}: retired name {entry.name!r} -> "
                    f"{entry.replacement} (retired by {entry.change})"
                )
    return hits


def stale_guides(paths=None):
    hits = []
    for path in guides() if paths is None else paths:
        hits.extend(stale_lines(path))
    return hits


class TestGuidesNameNoRetiredThings(unittest.TestCase):
    def test_the_expected_guides_are_scanned(self):
        scanned = guides()
        self.assertIn(ROOT / "AGENTS.md", scanned)
        self.assertIn(ROOT / "README.md", scanned)
        self.assertIn(ROOT / "docs/skills/bonedigger-overview.md", scanned)
        missing = [str(path) for path in scanned if not path.is_file()]
        self.assertEqual(missing, [], "the check would silently skip a missing guide")

    def test_no_guide_names_a_retired_name(self):
        self.assertEqual(stale_guides(), [])

    def test_every_entry_names_a_replacement_and_the_change(self):
        names = [entry.name for entry in RETIRED]
        self.assertEqual(len(names), len(set(names)), f"duplicate entries: {names}")
        for entry in RETIRED:
            with self.subTest(name=entry.name):
                self.assertTrue(entry.name.strip())
                self.assertTrue(entry.replacement.strip())
                self.assertRegex(entry.change, r"^#\d+$")


class TestRuleRejectsTheMistake(unittest.TestCase):
    """The check must fail on a stale guide, or a green run proves nothing."""

    def stale_guide(self, text):
        path = Path(self.tmp.name) / "guide.md"
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink)
        return stale_lines(path)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def assertFlags(self, hits, fragment):
        self.assertTrue(any(fragment in hit for hit in hits), f"{fragment!r} not in {hits}")

    def test_flags_the_retired_client(self):
        hits = self.stale_guide("Implementation belongs in common's `bonedigger-report`.\n")
        self.assertFlags(hits, "guide.md:1: retired name 'bonedigger-report'")
        self.assertFlags(hits, "-> projectbluefin/bluefin-report (retired by #124)")

    def test_flags_the_retired_wrapper(self):
        self.assertFlags(self.stale_guide("The `60-bonedigger.just` wrapper only launches it.\n"), "retired name '60-bonedigger.just'")

    def test_flags_the_retired_guide_file(self):
        self.assertFlags(self.stale_guide("See `bonedigger-ujust.md` for details.\n"), "retired name 'bonedigger-ujust.md'")

    def test_flags_every_offending_line(self):
        hits = self.stale_guide("`bonedigger-report` here\nclean line\n`60-bonedigger.just` there\n")
        self.assertEqual(len(hits), 2, hits)
        self.assertFlags(hits, "guide.md:1:")
        self.assertFlags(hits, "guide.md:3:")

    def test_clean_guide_passes(self):
        self.assertEqual(self.stale_guide("Implementation belongs in `projectbluefin/bluefin-report`.\n"), [])

    def test_allows_a_pinned_sha_permalink(self):
        line = "See https://github.com/projectbluefin/common/blob/cc6734876a6549340d2979d95771752d718f6f0f/system_files/bluefin/usr/libexec/bonedigger-report for history.\n"
        self.assertEqual(self.stale_guide(line), [])

    def test_a_moving_branch_link_is_not_a_permalink(self):
        line = "See https://github.com/projectbluefin/common/blob/main/system_files/bluefin/usr/libexec/bonedigger-report.\n"
        self.assertFlags(self.stale_guide(line), "retired name 'bonedigger-report'")

    def test_scan_covers_every_file_it_is_given(self):
        first = Path(self.tmp.name) / "one.md"
        second = Path(self.tmp.name) / "two.md"
        first.write_text("`bonedigger-report`\n", encoding="utf-8")
        second.write_text("`60-bonedigger.just`\n", encoding="utf-8")
        hits = stale_guides([first, second])
        self.assertFlags(hits, "one.md:1:")
        self.assertFlags(hits, "two.md:1:")


if __name__ == "__main__":
    unittest.main()
