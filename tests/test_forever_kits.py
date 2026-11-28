"""The ForeverCore kit variants (data/forever_kits.json).

The Turtle kits stay unchanged: trl/talents.py keeps its Turtle marker talents and
data/gear_kits.json keeps the player kits. A bench host that runs the trials on a core
without Turtle content reads this file instead; the tests below pin that every swap
names a spell the spell table knows, that no Turtle-only id survives in a Forever kit,
and that every blue-gear trial has a kit at a level it can wear.
"""

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from trl import talents  # noqa: E402
import trl.spells as spells  # noqa: E402

KITS = ROOT / "data" / "forever_kits.json"
TRIALS = ROOT / "trials"
MAX_LEVEL_GAP = 9


def load():
    with open(KITS) as f:
        return json.load(f)


class ForeverKitsTest(unittest.TestCase):
    def test_every_forever_kit_is_a_swap_of_a_known_turtle_kit(self):
        doc = load()
        specs = doc.get("specs") or {}
        for klass, by_spec in specs.items():
            for spec, entry in by_spec.items():
                marker = talents.marker_for(klass, spec)
                self.assertIsNotNone(marker, "%s/%s has no Turtle marker" % (klass, spec))
                forever = [int(i) for i in entry.get("forever") or []]
                self.assertTrue(forever, "%s/%s has no Forever spell" % (klass, spec))
                self.assertEqual(sorted(marker.ranks), sorted(int(i) for i in entry.get("turtle") or []),
                                 "%s/%s: the swapped Turtle ids must be the marker's own ranks" % (klass, spec))
                for spell_id in forever:
                    self.assertTrue(spells.has_id(spell_id),
                                    "%s/%s: %d is not in data/spells.json" % (klass, spec, spell_id))
                self.assertFalse(set(forever) & set(marker.ranks),
                                 "%s/%s: a Turtle-only id survived the swap" % (klass, spec))

    def test_the_turtle_markers_are_unchanged(self):
        self.assertEqual(talents.marker_for("paladin", "protection").ranks, (51328, 51329, 51330))
        self.assertEqual(talents.marker_for("rogue", "combat").ranks, (52507, 52508))

    def test_gear_kits_are_whole(self):
        doc = load()
        gear = doc.get("gear") or {}
        for klass, by_gear in gear.items():
            for gear_name, by_level in by_gear.items():
                self.assertTrue(by_level, "%s/%s has no level" % (klass, gear_name))
                for level, items in by_level.items():
                    int(level)
                    self.assertTrue(items, "%s/%s/%s is empty" % (klass, gear_name, level))
                    slots = set()
                    for item in items:
                        self.assertGreater(int(item["entry"]), 0, "%s/%s/%s has a bad entry" % (klass, gear_name, level))
                        self.assertTrue(item.get("name"), "%s/%s/%s has an unnamed item" % (klass, gear_name, level))
                        self.assertNotIn(item.get("slot"), slots,
                                         "%s/%s/%s wears two pieces in %r" % (klass, gear_name, level, item.get("slot")))
                        slots.add(item.get("slot"))

    def test_every_blue_gear_trial_has_a_wearable_kit(self):
        gear = load().get("gear") or {}
        missing = []
        for path in sorted(TRIALS.rglob("*.json")):
            if "_fixtures" in path.parts:
                continue
            with open(path) as f:
                trial = json.load(f)
            bots = [trial.get("bot") or {}] + list(trial.get("extra_bots") or [])
            for bot in bots:
                if bot.get("gear") != "blue":
                    continue
                klass = str(bot.get("class") or "").lower()
                level = int(bot.get("level") or 0)
                if not klass or level <= 0:
                    continue
                levels = [int(n) for n in ((gear.get(klass) or {}).get("blue") or {})]
                if not any(level - MAX_LEVEL_GAP <= n <= level for n in levels):
                    missing.append("%s: %s level %d" % (path.relative_to(ROOT), klass, level))
        self.assertEqual(missing, [], "no ForeverCore blue kit for: %s" % "; ".join(missing))


if __name__ == "__main__":
    unittest.main()
