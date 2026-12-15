import unittest
from installed_profile import COMMON, SPECIFIC, validate


class Installed(unittest.TestCase):
    def test_both(self):
        for profile in SPECIFIC:
            result = dict(distribution="maneuver-calculus", version="0.1.0a3", profile=profile,
                          status="PASS", checks=[dict(name=name, status="PASS")
                          for name in sorted(COMMON | SPECIFIC[profile])])
            validate(result, profile, "0.1.0a3")
            for change in ({"version":"0.1.0a2"}, {"profile":"other"}, {"checks":[]},
                           {"checks":result["checks"]*2}, {"checks":result["checks"][:-1]},
                           {"checks":result["checks"]+[dict(name="new", status="SKIPPED")]}):
                with self.assertRaises(ValueError):
                    validate(result | change, profile, "0.1.0a3")
