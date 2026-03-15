from __future__ import annotations

from django.test import TestCase

from apps.backend.apps.rules.services.plan_engine import validate_plan
from apps.rules.services.plan_normalize import normalize_plan

from apps.rules.models import PoRuleSet, Metric, Constraint
from apps.catalog.models import Program, POVersion, Module
from apps.catalog.models import DenyList
from datetime import date


def _attach_metric(ruleset: PoRuleSet, metric: Metric) -> None:
    """
    Attach metric to ruleset whether the relation is M2M or FK.
    """
    if hasattr(ruleset, "metrics") and hasattr(ruleset.metrics, "add"):
        ruleset.metrics.add(metric)
        return

    # FK-style fallback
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


class SelectorIntegrationDatasetTests(TestCase):
    """
    Integration-level tests for:
      - normalize_plan(buckets->modules)
      - selector metric compute from UI JSON (dict with `filters`)
      - aggregations & operators
      - denylist lookup via DB
    """

    @classmethod
    def setUpTestData(cls):
        # --- Minimal catalog context (enough for DenyList resolver) ---
        cls.program = Program.objects.create(code="BSC-INF", name="BSc Informatik")
        cls.po = POVersion.objects.create(
            program=cls.program, year=2018, status="active", effective_from=date(2018, 10, 1)
        )

        cls.ruleset = PoRuleSet.objects.create(po_version=cls.po, status="active")

        # --- Create modules used by your API example ---
        # Pick credit_points that match your log/result expectation: 4 modules -> sum 20 => 5 each.
        # If your real catalog says 4 each, change these to 4 and expectations below will still work
        # because we compute expected sums dynamically.
        cls.m1 = Module.objects.create(
            code="INF-40-04-M-5",
            credit_points=5,
            area="VERT",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE/EN",
        )
        cls.m2 = Module.objects.create(
            code="INF-40-45-M-4",
            credit_points=5,
            area="VERT",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE/EN",
        )
        cls.m3 = Module.objects.create(
            code="INF-41-22-M-5",
            credit_points=5,
            area="VERT",
            type="PROJEKT",
            status="active",
            offered_in="WS",
            language="EN",
        )
        cls.m4 = Module.objects.create(
            code="INF-42-52-M-5",
            credit_points=5,
            area="VERT",
            type="SEMINAR",
            status="active",
            offered_in="SS",
            language="DE",
        )

        # A CORE module for cross-checks
        cls.core = Module.objects.create(
            code="INF-CORE-TEST",
            credit_points=6,
            area="CORE",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE",
        )

        # DenyList: deny one of the VERT modules PO-specific
        DenyList.objects.create(
            denied_module=cls.m3,
            po_version=cls.po,
            program=cls.program,
            reason="Not allowed in this PO (test)",
        )

        # --- Metrics ---
        # 1) selector sum credit_points where module.area == VERT
        cls.metric_vert_sum = Metric.objects.create(
            ruleset=cls.ruleset,
            code="minimum.vertifung.lp",
            title="Minimum Specialization credit Points",
            metric_type="selector",
            aggregation="sum",
            value_field="credit_points",
            distinct=False,
            round_to=None,

            # Full config (what your engine reads in logs)
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": "=", "field": "module.area", "value": "VERT"},
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "sum",
                "value_field": "credit_points",
            },

            # Minimal params (what your model validation complains about)
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": "=", "field": "module.area", "value": "VERT"},
                ],
            },
        )

        _attach_metric(cls.ruleset, cls.metric_vert_sum)

        # 2) selector COUNT modules where module.area == VERT
        cls.metric_vert_count = Metric.objects.create(
            ruleset=cls.ruleset,
            code="vert.count",
            title="VERT modules count",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",  # irrelevant for count, but harmless
            distinct=False,
            round_to=None,

            # Full selector config (engine/UI-like)
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "VERT"}],
                "distinct": False,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },

            # Minimal params (model validation expects filters here)
            selector_params={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "VERT"}],
            },
        )

        # If your test helper still attaches, it's okay (but redundant if ruleset is set)
        _attach_metric(cls.ruleset, cls.metric_vert_count)


        # 3) selector SUM credit_points where denylist is True
        cls.metric_denied_sum = Metric.objects.create(
            ruleset=cls.ruleset,
            code="denied.sum",
            title="Denied modules LP sum",
            metric_type="selector",
            aggregation="sum",
            value_field="credit_points",
            distinct=False,
            round_to=None,

            selector_jsonb={
                "domain": "planned_modules",
                "filters": [{"op": "is", "field": "denylist", "value": True}],
                "distinct": False,
                "round_to": None,
                "aggregation": "sum",
                "value_field": "credit_points",
            },

            selector_params={
                "domain": "planned_modules",
                "filters": [{"op": "is", "field": "denylist", "value": True}],
            },
        )

        _attach_metric(cls.ruleset, cls.metric_denied_sum)


        # --- Constraints (simple sanity ones) ---
        cls.c_vert_min = Constraint.objects.create(
            ruleset=cls.ruleset,
            key="minimum.speciailization.lp",
            severity="error",
            expr_jsonb={"and": [{">=": [{"var": "metrics.minimum.vertifung.lp"}, 16]}]},
            message_template="",
        )

        _attach_constraint(cls.ruleset, cls.c_vert_min)


    def _api_plan(self):
        # The same shape as your Ninja input (buckets -> modules -> code)
        return {
            "buckets": [
                {
                    "key": "inf-distributed-and-network-system",
                    "name": "Verteilte und vernetzte Systeme",
                    "modules": [
                        {"code": "INF-40-04-M-5"},
                        {"code": "INF-40-45-M-4"},
                        {"code": "INF-41-22-M-5"},
                        {"code": "INF-42-52-M-5"},
                    ],
                }
            ]
        }

    def test_normalize_plan_enriches_modules(self):
        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        self.assertIn("modules", plan)
        self.assertEqual(len(plan["modules"]), 4)

        # Ensure selector-relevant fields exist
        m = plan["modules"][0]
        for k in (
            "module_code",
            "bucket",
            "credit_points",
            "area",
            "type",
            "status",
            "offered_in",
            "language",
        ):
            self.assertIn(k, m)

    def test_selector_sum_area_vert(self):
        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        # expected = sum of credit_points for all VERT modules in this plan
        expected = (
            sum(
                m["credit_points"]
                for m in res["metrics_source"]["modules"]
                if m["area"] == "VERT"
            )
            if "metrics_source" in res
            else None
        )

        # If you don't expose metrics_source, compute from normalized plan directly:
        if expected is None:
            expected = sum(
                m["credit_points"] for m in plan["modules"] if m["area"] == "VERT"
            )

        self.assertEqual(res["metrics"]["minimum.vertifung.lp"], expected)

    def test_selector_count_area_vert(self):
        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)
        expected = sum(1 for m in plan["modules"] if m["area"] == "VERT")
        self.assertEqual(res["metrics"]["vert.count"], expected)

    def test_selector_denylist_true_sum(self):
        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        # Denied is m3 (INF-41-22-M-5) in setUpTestData
        expected = 0
        for m in plan["modules"]:
            if m["module_code"] == "INF-41-22-M-5":
                expected += m["credit_points"]
        self.assertEqual(res["metrics"]["denied.sum"], expected)

    def test_selector_in_operator_language(self):
        # Create a selector metric that filters by language in ("EN", "DE/EN")
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="lang.in.sum",
            title="Language in (EN, DE/EN) sum",
            metric_type="selector",
            aggregation="sum",
            value_field="credit_points",
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": "in", "field": "module.language", "value": ["EN", "DE/EN"]}
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "sum",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": "in", "field": "module.language", "value": ["EN", "DE/EN"]}
                ],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        expected = sum(
            m["credit_points"]
            for m in plan["modules"]
            if str(m["language"]) in {"EN", "DE/EN"}
        )
        self.assertEqual(res["metrics"]["lang.in.sum"], expected)


    def test_selector_between_operator_credit_points(self):
        # filter credit_points between 5 and 5 => keeps all 5-CP modules
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="cp.between.count",
            title="Credit points between (5,5) count",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",  # harmless even for count
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": "between", "field": "module.credit_points", "value": [5, 5]}
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": "between", "field": "module.credit_points", "value": [5, 5]}
                ],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        expected = sum(1 for m in plan["modules"] if 5 <= float(m["credit_points"]) <= 5)
        self.assertEqual(res["metrics"]["cp.between.count"], expected)
        
    def test_selector_not_in_operator_language(self):
    # Exclude language == "DE"
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="lang.notin.sum",
            title="Language not in (DE) sum",
            metric_type="selector",
            aggregation="sum",
            value_field="credit_points",
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": "not_in", "field": "module.language", "value": ["DE"]}
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "sum",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": "not_in", "field": "module.language", "value": ["DE"]}
                ],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        expected = sum(
            m["credit_points"]
            for m in plan["modules"]
            if str(m["language"]) not in {"DE"}
        )
        self.assertEqual(res["metrics"]["lang.notin.sum"], expected)

    def test_selector_numeric_gte_operator_credit_points(self):
        # Count modules with credit_points >= 5 (with your dataset should be 4)
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="cp.gte5.count",
            title="Credit points >= 5 count",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",  # harmless for count
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": ">=", "field": "module.credit_points", "value": 5}
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": ">=", "field": "module.credit_points", "value": 5}
                ],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        expected = sum(1 for m in plan["modules"] if float(m["credit_points"]) >= 5)
        self.assertEqual(res["metrics"]["cp.gte5.count"], expected)

    def test_selector_numeric_gt_operator_credit_points_empty(self):
        # Count modules with credit_points > 5 (with your dataset should be 0)
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="cp.gt5.count",
            title="Credit points > 5 count",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [
                    {"op": ">", "field": "module.credit_points", "value": 5}
                ],
                "distinct": False,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [
                    {"op": ">", "field": "module.credit_points", "value": 5}
                ],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        expected = sum(1 for m in plan["modules"] if float(m["credit_points"]) > 5)
        self.assertEqual(res["metrics"]["cp.gt5.count"], expected)

    def test_selector_distinct_count_credit_points(self):
        # Distinct=True should dedupe the extracted values BEFORE aggregation.
        # Here all VERT modules have the same credit_points (5), so distinct values = {5} => count = 1.
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="cp.distinct.count",
            title="Distinct credit_points count (VERT)",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",
            distinct=True,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "VERT"}],
                "distinct": True,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [{"op": "=", "field": "module.area", "value": "VERT"}],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        vals = [m["credit_points"] for m in plan["modules"] if m["area"] == "VERT"]
        expected = len(list(dict.fromkeys(vals)))  # preserve order + dedupe like your engine
        self.assertEqual(res["metrics"]["cp.distinct.count"], expected)

    def test_selector_is_not_operator_denylist(self):
        # Select all modules that are NOT denied (denylist is_not True)
        metric = Metric.objects.create(
            ruleset=self.ruleset,
            code="deny.isnot.count",
            title="Not denied modules count",
            metric_type="selector",
            aggregation="count",
            value_field="credit_points",
            distinct=False,
            round_to=None,
            selector_jsonb={
                "domain": "planned_modules",
                "filters": [{"op": "is_not", "field": "denylist", "value": True}],
                "distinct": False,
                "round_to": None,
                "aggregation": "count",
                "value_field": "credit_points",
            },
            selector_params={
                "domain": "planned_modules",
                "filters": [{"op": "is_not", "field": "denylist", "value": True}],
            },
        )
        _attach_metric(self.ruleset, metric)

        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        # In this dataset, exactly one module is denied (m3), so expected = 3.
        expected = sum(1 for m in plan["modules"] if m["module_code"] != "INF-41-22-M-5")
        self.assertEqual(res["metrics"]["deny.isnot.count"], expected)


