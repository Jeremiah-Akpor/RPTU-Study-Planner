from __future__ import annotations

from datetime import date
from django.test import TestCase

from apps.rules.models import PoRuleSet, Metric, Constraint
from apps.catalog.models import Program, POVersion, Module

from apps.rules.services.plan_normalize import normalize_plan
from apps.backend.apps.rules.services.plan_engine import validate_plan


def _attach_metric(ruleset: PoRuleSet, metric: Metric) -> None:
    """
    Attach metric to ruleset whether the relation is M2M or FK.
    """
    if hasattr(ruleset, "metrics") and hasattr(ruleset.metrics, "add"):
        ruleset.metrics.add(metric)
        return

    for fk_name in ("ruleset", "po_rule_set", "po_ruleset"):
        if hasattr(metric, fk_name):
            setattr(metric, fk_name, ruleset)
            metric.save()
            return

    raise RuntimeError("Cannot attach Metric to PoRuleSet: unknown relation shape")


def _attach_constraint(ruleset: PoRuleSet, constraint: Constraint) -> None:
    """
    Attach constraint to ruleset whether the relation is M2M or FK.
    """
    if hasattr(ruleset, "constraints") and hasattr(ruleset.constraints, "add"):
        ruleset.constraints.add(constraint)
        return

    for fk_name in ("ruleset", "po_rule_set", "po_ruleset"):
        if hasattr(constraint, fk_name):
            setattr(constraint, fk_name, ruleset)
            constraint.save()
            return

    raise RuntimeError("Cannot attach Constraint to PoRuleSet: unknown relation shape")


class ValidatePlanConstraintsIntegrationTests(TestCase):
    """
    End-to-end integration tests for validate_plan():

      API-ish plan (buckets -> modules -> code)
        -> normalize_plan()
        -> validate_plan()
             - computes metrics from DB-defined Metric objects
             - evaluates DB-defined Constraint objects
             - returns ok/summary/violations
    """

    @classmethod
    def setUpTestData(cls):
        cls.program = Program.objects.create(code="BSC-INF", name="BSc Informatik")
        cls.po = POVersion.objects.create(
            program=cls.program,
            year=2018,
            status="active",
            effective_from=date(2018, 10, 1),
        )
        cls.ruleset = PoRuleSet.objects.create(po_version=cls.po, status="active")

        # --- Modules (2 CORE + 1 VERT) ---
        # CORE total = 6 + 6 = 12
        cls.core1 = Module.objects.create(
            code="INF-CORE-1",
            credit_points=6,
            area="CORE",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE",
        )
        cls.core2 = Module.objects.create(
            code="INF-CORE-2",
            credit_points=6,
            area="CORE",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE",
        )
        cls.vert1 = Module.objects.create(
            code="INF-VERT-1",
            credit_points=5,
            area="VERT",
            type="SEMINAR",
            status="active",
            offered_in="SS",
            language="EN",
        )

        # --- Metric: CORE sum ---
        cls.metric_core_sum = Metric.objects.create(
            ruleset=cls.ruleset,
            code="core.sum",
            title="CORE credit points sum",
            metric_type="selector",
            aggregation="sum",
            value_field="credit_points",
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "CORE"}],
                "distinct": False,
                "round_to": None,
                "aggregation": "sum",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "CORE"}],
            },
        )
        _attach_metric(cls.ruleset, cls.metric_core_sum)

        # --- Constraint: CORE must equal 12 ---
        cls.c_core_exact = Constraint.objects.create(
            ruleset=cls.ruleset,
            key="core.exact.12",
            severity="error",
            expr_jsonb={"==": [{"var": "metrics.core.sum"}, 12]},
            message_template="CORE must be exactly 12 LP",
        )
        _attach_constraint(cls.ruleset, cls.c_core_exact)

        # --- Warning constraint (nice-to-have): CORE >= 15 (will warn for our plan) ---
        cls.c_core_warn = Constraint.objects.create(
            ruleset=cls.ruleset,
            key="core.warn.15",
            severity="warning",
            expr_jsonb={">=": [{"var": "metrics.core.sum"}, 15]},
            message_template="CORE should be at least 15 LP",
        )
        _attach_constraint(cls.ruleset, cls.c_core_warn)

    def _api_plan_with(self, module_codes: list[str]) -> dict:
        return {
            "buckets": [
                {
                    "key": "core-bucket",
                    "name": "Core",
                    "modules": [{"code": c} for c in module_codes],
                }
            ]
        }

    def test_validate_plan_passes_error_constraint_and_has_warning(self):
        # CORE = 12 -> passes error "== 12"
        # but triggers warning ">= 15" -> has_warnings True, ok True
        plan = normalize_plan(
            self._api_plan_with(["INF-CORE-1", "INF-CORE-2", "INF-VERT-1"]),
            ruleset=self.ruleset,
        )
        res = validate_plan(plan, self.ruleset)

        self.assertIn("metrics", res)
        self.assertEqual(res["metrics"]["core.sum"], 12.0)

        self.assertTrue(res["ok"])  # error constraint passes
        self.assertTrue(res["has_warnings"])  # warning constraint fails

        self.assertEqual(res["summary"]["errors"], 0)
        self.assertEqual(res["summary"]["warnings"], 1)

        # only the warning should be a violation
        self.assertEqual(len(res["violations"]), 1)
        self.assertEqual(res["violations"][0]["key"], "core.warn.15")
        self.assertEqual(res["violations"][0]["severity"], "warning")

    def test_validate_plan_fails_error_constraint(self):
        # CORE = 6 -> fails error "== 12"
        plan = normalize_plan(
            self._api_plan_with(["INF-CORE-1", "INF-VERT-1"]),
            ruleset=self.ruleset,
        )
        res = validate_plan(plan, self.ruleset)

        self.assertIn("metrics", res)
        self.assertEqual(res["metrics"]["core.sum"], 6.0)

        self.assertFalse(res["ok"])
        self.assertTrue(res["has_warnings"])  # warning also fails (CORE < 15)

        self.assertEqual(res["summary"]["errors"], 1)
        self.assertEqual(res["summary"]["warnings"], 1)

        keys = {v["key"] for v in res["violations"]}
        self.assertIn("core.exact.12", keys)
        self.assertIn("core.warn.15", keys)
