from datetime import date
from django.test import TestCase

from apps.backend.apps.rules.services.plan_engine import validate_plan
from apps.rules.services.plan_normalize import normalize_plan

from apps.rules.models import PoRuleSet, Metric
from apps.catalog.models import Program, POVersion, Module, Bucket, PoBucket


def _attach_metric(ruleset: PoRuleSet, metric: Metric) -> None:
    if hasattr(ruleset, "metrics") and hasattr(ruleset.metrics, "add"):
        ruleset.metrics.add(metric)
        return

    for fk_name in ("ruleset", "po_rule_set", "po_ruleset"):
        if hasattr(metric, fk_name):
            setattr(metric, fk_name, ruleset)
            metric.save()
            return

    raise RuntimeError("Cannot attach Metric to PoRuleSet: unknown relation shape")


class BucketLpSumIntegrationTests(TestCase):
    """
    Integration test for bucket_lp_sum with the new API plan shape (buckets -> modules -> code).

    Verifies:
      - normalize_plan produces plan["modules"] with bucket + credit_points
      - compute_metrics runs bucket_lp_sum correctly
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

        # Create two buckets worth of modules (same plan, different bucket keys)
        cls.m_a1 = Module.objects.create(
            code="A-1",
            credit_points=5,
            area="CORE",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE",
        )
        cls.m_a2 = Module.objects.create(
            code="A-2",
            credit_points=6,
            area="CORE",
            type="VORLESUNG",
            status="active",
            offered_in="WS/SS",
            language="DE",
        )
        cls.m_b1 = Module.objects.create(
            code="B-1",
            credit_points=7,
            area="VERT",
            type="PROJEKT",
            status="active",
            offered_in="WS",
            language="EN",
        )

        cls.bucket_a = Bucket.objects.create(
            key="bucket-a", name_en="Bucket A", name_de="Bucket A", program=cls.program
        )
        cls.bucket_b = Bucket.objects.create(
            key="bucket-b", name_en="Bucket B", name_de="Bucket B", program=cls.program
        )
        cls.po_bucket_a = PoBucket.objects.create(
            po_version=cls.po, bucket=cls.bucket_a
        )
        cls.po_bucket_b = PoBucket.objects.create(
            po_version=cls.po, bucket=cls.bucket_b
        )

        cls.metric_bucket_a_sum = Metric.objects.create(
            ruleset=cls.ruleset,
            code="bucket.a.sum",
            title="Bucket A sum",
            metric_type="bucket_lp_sum",
            bucket=cls.po_bucket_a,
            value_field="credit_points",
            round_to=None,
        )
        _attach_metric(cls.ruleset, cls.metric_bucket_a_sum)

    def _api_plan(self):
        # New API shape: buckets -> modules -> code
        return {
            "buckets": [
                {
                    "key": "bucket-a",
                    "name": "Bucket A",
                    "modules": [{"code": "A-1"}, {"code": "A-2"}],
                },
                {
                    "key": "bucket-b",
                    "name": "Bucket B",
                    "modules": [{"code": "B-1"}],
                },
            ]
        }

    def test_bucket_lp_sum_bucket_a(self):
        plan = normalize_plan(self._api_plan(), ruleset=self.ruleset)
        res = validate_plan(plan, self.ruleset)

        # Expected: sum of credit_points of modules in bucket-a
        expected = sum(
            float(m["credit_points"])
            for m in plan["modules"]
            if m.get("bucket") == "bucket-a"
        )
        

        self.assertIn("bucket.a.sum", res["metrics"])
        self.assertEqual(float(res["metrics"]["bucket.a.sum"]), expected)
