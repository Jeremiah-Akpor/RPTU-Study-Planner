from django.test import TestCase

from apps.rules.jsonlogic_eval import eval_constraint_expr


class ConstraintJsonLogicEvalTests(TestCase):
    def test_and_two_clauses_true(self):
        expr = {
            "and": [
                {"==": [{"var": "metrics.total_core_sum"}, 130]},
                {"!=": [{"var": "metrics.total_core_sum"}, 0]},
            ]
        }
        self.assertTrue(eval_constraint_expr(expr, {"total_core_sum": 130}))

    def test_and_two_clauses_false(self):
        expr = {
            "and": [
                {"==": [{"var": "metrics.total_core_sum"}, 130]},
                {"!=": [{"var": "metrics.total_core_sum"}, 0]},
            ]
        }
        self.assertFalse(eval_constraint_expr(expr, {"total_core_sum": 0}))
        self.assertFalse(eval_constraint_expr(expr, {"total_core_sum": 5}))

    def test_or_two_clauses(self):
        expr = {
            "or": [
                {"==": [{"var": "metrics.x"}, 1]},
                {"==": [{"var": "metrics.x"}, 2]},
            ]
        }
        self.assertTrue(eval_constraint_expr(expr, {"x": 1}))
        self.assertTrue(eval_constraint_expr(expr, {"x": 2}))
        self.assertFalse(eval_constraint_expr(expr, {"x": 3}))

    def test_missing_metric_defaults_to_false_for_comparisons(self):
        expr = {"==": [{"var": "metrics.missing"}, 10]}
        self.assertFalse(eval_constraint_expr(expr, {"x": 1}))
