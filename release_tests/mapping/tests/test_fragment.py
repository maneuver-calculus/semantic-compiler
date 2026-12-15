import unittest

try:
    from mc_corpus.fragment import validate_fields
except ImportError:
    validate_fields = None


class FieldTests(unittest.TestCase):
    def test_rejects_out_of_bounds_and_cross_edition_evidence(self):
        self.assertIsNotNone(validate_fields, "shared verifier required")
        block = dict(id="b", text="test data", edition="e", locator="/p[1]", headings=["Report"])
        anchor = dict(block_id="b", edition="e", locator="/p[1]")
        source = dict(source="text", start=0, end=4, **anchor)
        case = dict(quote="test", start=0, end=4,
                    field_evidence={k: source for k in ("subject","object","predicate","modality",
                                                        "scope","polarity","affected_role")})
        validate_fields(case, {"id":"c"}, block)
        for change in ({"end":20}, {"block_id":"other"}, {"edition":"wrong"},
                       {"source":"headings","heading_index":4}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_fields({**case, "field_evidence":{**case["field_evidence"],
                                "object":{**source, **change}}}, {"id":"c"}, block)
