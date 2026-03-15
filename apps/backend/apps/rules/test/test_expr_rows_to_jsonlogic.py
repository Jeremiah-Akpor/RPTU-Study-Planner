from django.test import SimpleTestCase

from apps.rules.admin_forms import expr_rows_to_jsonlogic  # adjust import


class FakeForm:
    def __init__(self, cleaned_data):
        self.cleaned_data = cleaned_data


class FakeFormSet:
    def __init__(self, forms):
        self.forms = forms


class ExprRowsToJsonLogicTests(SimpleTestCase):
    def test_wraps_even_for_single_clause(self):
        fs = FakeFormSet([
            FakeForm({
                "DELETE": False,
                "op": "==",
                "left_metric": "total_core_sum",
                "right_kind": "const",
                "right_const": "120",
            })
        ])
        expr = expr_rows_to_jsonlogic(fs, combine="and")
        self.assertEqual(
            expr,
            {"and": [{"==": [{"var": "metrics.total_core_sum"}, 120]}]}
        )

    def test_or_wrap(self):
        fs = FakeFormSet([
            FakeForm({
                "DELETE": False,
                "op": ">=",
                "left_metric": "x",
                "right_kind": "metric",
                "right_metric": "y",
            }),
            FakeForm({
                "DELETE": False,
                "op": "!=",
                "left_metric": "x",
                "right_kind": "const",
                "right_const": "0",
            }),
        ])
        expr = expr_rows_to_jsonlogic(fs, combine="or")
        self.assertEqual(
            expr,
            {"or": [
                {">=": [{"var": "metrics.x"}, {"var": "metrics.y"}]},
                {"!=": [{"var": "metrics.x"}, 0]},
            ]}
        )
