from django.test import SimpleTestCase

from apps.backend.apps.rules.services.plan_engine import evaluate_constraints


class ConstraintEvaluationPipelineTests(SimpleTestCase):
    """
    Unit tests for the constraint evaluation pipeline.

    IMPORTANT:
    - validate_plan() no longer accepts injected metrics, so these tests must not
      call validate_plan() unless they build real Metric objects.
    - Here we test constraint logic by calling evaluate_constraints(metrics, ruleset)
      directly, then we compute an "ok / warnings / errors" summary like validate_plan.
    """

    def make_ruleset(self, constraints, metrics=None):
        return {
            "ruleset_id": 1,
            "po_version_id": 1,
            "metrics": metrics or [],
            "constraints": constraints,
        }

    def make_constraint(
        self,
        *,
        key,
        severity="error",
        expr_jsonb,
        message_template="failed",
        notes="",
    ):
        return {
            "key": key,
            "severity": severity,
            "expr_jsonb": expr_jsonb,
            "message_template": message_template,
            "notes": notes,
        }

    def _run_pipeline(self, metrics: dict, ruleset: dict):
        """
        Runs evaluate_constraints and produces a validate_plan-like summary.
        """
        results = evaluate_constraints(metrics, ruleset)

        violations = [r for r in results if not r.get("passed", False)]

        errors = sum(1 for v in violations if v.get("severity") == "error")
        warnings = sum(1 for v in violations if v.get("severity") == "warning")

        ok = errors == 0
        has_warnings = warnings > 0

        return {
            "ok": ok,
            "has_warnings": has_warnings,
            "summary": {"errors": errors, "warnings": warnings},
            "violations": violations,
            "constraint_results": results,
            "metrics": metrics,
        }

    # Test that a single constraint that passes is evaluated correctly
    def test_single_constraint_passes(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="core_exact",
                    severity="error",
                    expr_jsonb={"==": [{"var": "metrics.total_core_sum"}, 130]},
                    message_template="Core must be exactly 130",
                )
            ]
        )

        metrics = {"total_core_sum": 130}
        res = self._run_pipeline(metrics, ruleset)

        self.assertTrue(res["ok"])
        self.assertEqual(res["summary"]["errors"], 0)
        self.assertEqual(len(res["violations"]), 0)

        # also sanity-check raw result shape
        self.assertEqual(len(res["constraint_results"]), 1)
        self.assertTrue(res["constraint_results"][0]["passed"])
        self.assertEqual(res["constraint_results"][0]["key"], "core_exact")

    # Test that an error constraint failure makes the plan invalid
    def test_error_constraint_failure_makes_plan_invalid(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="core_exact",
                    severity="error",
                    expr_jsonb={"==": [{"var": "metrics.total_core_sum"}, 130]},
                    message_template="Core must be exactly 130",
                )
            ]
        )

        metrics = {"total_core_sum": 120}
        res = self._run_pipeline(metrics, ruleset)

        self.assertFalse(res["ok"])
        self.assertEqual(res["summary"]["errors"], 1)
        self.assertEqual(len(res["violations"]), 1)
        self.assertEqual(res["violations"][0]["key"], "core_exact")

    # Test that a warning constraint failure does not block plan validity
    def test_warning_failure_does_not_block_ok(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="nice_to_have",
                    severity="warning",
                    expr_jsonb={">=": [{"var": "metrics.some_metric"}, 1]},
                    message_template="Some metric should be >= 1",
                )
            ]
        )

        metrics = {"some_metric": 0}
        res = self._run_pipeline(metrics, ruleset)

        self.assertTrue(res["has_warnings"])
        self.assertTrue(res["ok"])  # warnings don't block
        self.assertEqual(res["summary"]["warnings"], 1)
        self.assertEqual(res["summary"]["errors"], 0)
        self.assertEqual(len(res["violations"]), 1)
        self.assertEqual(res["violations"][0]["key"], "nice_to_have")

    # Test that an AND expression requires all clauses to pass
    def test_and_expression_requires_all_clauses(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="and_rule",
                    severity="error",
                    expr_jsonb={
                        "and": [
                            {"==": [{"var": "metrics.a"}, 1]},
                            {"==": [{"var": "metrics.b"}, 1]},
                        ]
                    },
                    message_template="a and b must be 1",
                )
            ]
        )

        metrics = {"a": 1, "b": 0}
        res = self._run_pipeline(metrics, ruleset)
        self.assertFalse(res["ok"])
        self.assertEqual(res["summary"]["errors"], 1)

    # Test that an OR expression passes if at least one clause passes
    def test_or_expression_allows_any_clause(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="or_rule",
                    severity="error",
                    expr_jsonb={
                        "or": [
                            {"==": [{"var": "metrics.a"}, 1]},
                            {"==": [{"var": "metrics.b"}, 1]},
                        ]
                    },
                    message_template="a or b must be 1",
                )
            ]
        )

        metrics = {"a": 1, "b": 0}
        res = self._run_pipeline(metrics, ruleset)
        self.assertTrue(res["ok"])
        self.assertEqual(res["summary"]["errors"], 0)

    # missing metric reference should not crash; should evaluate as failure
    def test_missing_metric_reference_is_handled(self):
        ruleset = self.make_ruleset(
            [
                self.make_constraint(
                    key="needs_x",
                    severity="error",
                    expr_jsonb={"==": [{"var": "metrics.x"}, 1]},
                    message_template="x must be 1",
                )
            ]
        )

        metrics = {}  # x missing
        res = self._run_pipeline(metrics, ruleset)

        self.assertFalse(res["ok"])
        self.assertEqual(res["summary"]["errors"], 1)
        self.assertEqual(len(res["violations"]), 1)
        self.assertEqual(res["violations"][0]["key"], "needs_x")
