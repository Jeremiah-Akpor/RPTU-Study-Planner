import { z } from "zod";

export const RulesetMetricSchema = z.object({
  code: z.string(),
  title: z.string().optional(),
  metric_type: z.string().optional(),
  bucket_key: z.string().nullable().optional(),
  bucket_type: z.string().nullable().optional(),
  bucket_purpose: z.string().nullable().optional(),
  parent_bucket: z.string().nullable().optional(),
  selector_jsonb: z.any().optional(),
  selector_params: z.any().optional(),
  aggregation: z.string().nullable().optional(),
  value_field: z.string().nullable().optional(),
  distinct: z.boolean().optional(),
  round_to: z.number().nullable().optional(),
});

export const RulesetConstraintSchema = z.object({
  key: z.string(),
  severity: z.string().optional(),
  sort_order: z.number().optional(),
  message_template_de: z.string().optional(),
  message_template_en: z.string().optional(),
  expr_jsonb: z.any().optional(),
  notes: z.string().optional(),
});

export const RulesetSchema = z.object({
  ok: z.boolean(),
  status: z.string().optional(),
  po_code: z.string(),
  required_total_credit_points: z.number().nullable().optional(),
  metrics: z.array(RulesetMetricSchema).default([]),
  constraints: z.array(RulesetConstraintSchema).default([]),
  exam_rules: z
    .array(
      z.object({
        key: z.string(),
        title: z.string().optional(),
        severity: z.string().optional(),
        kind: z.string().optional(),
        is_active: z.boolean().optional(),
        sort_order: z.number().optional(),
        message_template_de: z.string().optional(),
        message_template_en: z.string().optional(),
        bucket_key: z.string().nullable().optional(),
        specialization_key: z.string().nullable().optional(),
        replacement_from_bucket_key: z.string().nullable().optional(),
        replacement_to_bucket_key: z.string().nullable().optional(),
        params_jsonb: z.any().optional(),
      })
    )
    .default([]),
  summary: z.record(z.string(), z.number()).optional(),
  errors: z.array(z.string()).optional(),
});

export const ValidationConstraintSchema = z.object({
  key: z.string(),
  severity: z.string(),
  passed: z.boolean(),
  message_de: z.string().optional(),
  message_en: z.string().optional(),
  expr: z.any().optional(),
});

export const ValidateMeSchema = z.object({
  status: z.string(),
  passed: z.boolean(),
  ok: z.boolean(),
  has_warnings: z.boolean().optional(),
  metrics: z.record(z.string(), z.number()).default({}),
  constraints: z.array(ValidationConstraintSchema).default([]),
  violations: z.array(ValidationConstraintSchema).default([]),
  summary: z.object({
    errors: z.number().default(0),
    warnings: z.number().default(0),
  }).optional(),
});
