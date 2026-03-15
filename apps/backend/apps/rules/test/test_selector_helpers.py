from django.test import SimpleTestCase

from apps.rules.services.selector_resolver import (
    _parse_list,
    _coerce_number,
    _parse_between,
    _resolve_value_field,
    _aggregate,
    resolve_field,
)


class DummyResolver:
    """Test stub for SelectorResolver (no DB)."""

    def __init__(self, deny_ids=None):
        self.deny_ids = set(deny_ids or [])

    def is_denied(self, module_id):
        return bool(module_id) and module_id in self.deny_ids


class ParseListTests(SimpleTestCase):
    def test_none_becomes_empty(self):
        self.assertEqual(_parse_list(None), [])

    def test_single_scalar_becomes_list(self):
        self.assertEqual(_parse_list("CORE"), ["CORE"])
        self.assertEqual(_parse_list(5), ["5"])

    def test_list_is_cleaned(self):
        self.assertEqual(_parse_list([" CORE ", "", None, "VERT"]), ["CORE", "None", "VERT"])

    def test_csv_string_splits(self):
        self.assertEqual(_parse_list("a,b,c"), ["a", "b", "c"])
        self.assertEqual(_parse_list("a; b ;c "), ["a", "b", "c"])


class CoerceNumberTests(SimpleTestCase):
    def test_numbers_pass(self):
        self.assertEqual(_coerce_number(3), 3.0)
        self.assertEqual(_coerce_number(3.5), 3.5)

    def test_numeric_strings_parse(self):
        self.assertEqual(_coerce_number(" 4 "), 4.0)
        self.assertEqual(_coerce_number("4.25"), 4.25)

    def test_invalid_returns_none(self):
        self.assertIsNone(_coerce_number(None))
        self.assertIsNone(_coerce_number("abc"))


class ParseBetweenTests(SimpleTestCase):
    def test_list_pair(self):
        self.assertEqual(_parse_between([1, 2]), (1.0, 2.0))

    def test_csv_pair(self):
        self.assertEqual(_parse_between("1,2"), (1.0, 2.0))
        self.assertEqual(_parse_between(" 1 ; 2 "), (1.0, 2.0))

    def test_invalid_returns_none(self):
        self.assertIsNone(_parse_between("x,y"))
        self.assertIsNone(_parse_between([1]))
        self.assertIsNone(_parse_between(None))


class ResolveValueFieldTests(SimpleTestCase):
    def test_default(self):
        self.assertEqual(_resolve_value_field(None), "module.credit_points")
        self.assertEqual(_resolve_value_field(""), "module.credit_points")

    def test_unqualified_is_prefixed(self):
        self.assertEqual(_resolve_value_field("credit_points"), "module.credit_points")

    def test_qualified_passes_through(self):
        self.assertEqual(_resolve_value_field("module.credit_points"), "module.credit_points")


class AggregateTests(SimpleTestCase):
    def test_sum(self):
        self.assertEqual(_aggregate([1, 2, 3], "sum"), 6)

    def test_count(self):
        self.assertEqual(_aggregate([1, None, "x"], "count"), 3)

    def test_avg_ignores_non_numeric(self):
        self.assertEqual(_aggregate([1, 2, "x", None], "avg"), 1.5)

    def test_min_max(self):
        self.assertEqual(_aggregate([5, 2, 9], "min"), 2)
        self.assertEqual(_aggregate([5, 2, 9], "max"), 9)


class ResolveFieldTests(SimpleTestCase):
    def _mk_maps(self, module):
        """
        Build the two lookup maps required by resolve_field().

        resolve_field now needs:
          - code_to_id: code -> module_id
          - code_to_module: code -> module dict

        In unit tests we often don't have a full module_code.
        We'll try module_code, then code, else None.
        """
        code = module.get("module_code") or module.get("code")
        code_to_id = {}
        code_to_module = {code: module}
        return code, code_to_id, code_to_module

    def test_module_field(self):
        # include module_code to make mapping realistic
        module = {"module_code": "MCORE", "area": "CORE", "credit_points": 6}
        resolver = DummyResolver()

        _, code_to_id, code_to_module = self._mk_maps(module)

        self.assertEqual(
            resolve_field(
                module,
                "module.area",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            ),
            "CORE",
        )

        self.assertEqual(
            resolve_field(
                module,
                "module.credit_points",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            ),
            6,
        )

    def test_spec_field(self):
        module = {"module_code": "MSPEC", "spec": {"role": "VERT", "kind": "LECTURE"}}
        resolver = DummyResolver()

        _, code_to_id, code_to_module = self._mk_maps(module)

        self.assertEqual(
            resolve_field(
                module,
                "spec.role",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            ),
            "VERT",
        )
        self.assertEqual(
            resolve_field(
                module,
                "spec.kind",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            ),
            "LECTURE",
        )

    def test_denylist_true_false(self):
        module = {"module_code": "M1"}
        code_to_id = {"M1": 10}
        code_to_module = {"M1": module}

        resolver = DummyResolver(deny_ids={10})
        self.assertTrue(
            resolve_field(
                module,
                "denylist",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            )
        )

        resolver2 = DummyResolver(deny_ids=set())
        self.assertFalse(
            resolve_field(
                module,
                "denylist",
                resolver=resolver2,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            )
        )

    def test_unknown_field_returns_none(self):
        module = {"module_code": "MX", "x": 1}
        resolver = DummyResolver()

        _, code_to_id, code_to_module = self._mk_maps(module)

        self.assertIsNone(
            resolve_field(
                module,
                "weird.field",
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            )
        )
