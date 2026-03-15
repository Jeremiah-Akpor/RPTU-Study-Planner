import { z } from "zod";

export const SupplementaryModuleSchema = z.object({
  code: z.string(),
  name_de: z.string().nullable().optional(),
  name_en: z.string().nullable().optional(),
  credit_points: z.number(),
  url: z.string().nullable().optional(),
  offered_in: z.string().nullable().optional(),
  workload: z.string().nullable().optional(),
  bucket_key: z.string().nullable().optional(),
  specialization_keys: z.array(z.string()).default([]),
});

export const SupplementaryBucketSchema = z.object({
  key: z.string(),
  name_de: z.string().nullable().optional(),
  name_en: z.string().nullable().optional(),
});

export const SupplementarySpecializationSchema = z.object({
  key: z.string(),
  name_de: z.string().nullable().optional(),
  name_en: z.string().nullable().optional(),
});

export const SupplementaryOptionsSchema = z.object({
  po_version_code: z.string(),
  specialization_code: z.string(),
  supplementary_bucket_key: z.string().nullable().optional(),
  specializations: z.array(SupplementarySpecializationSchema).default([]),
  buckets: z.array(SupplementaryBucketSchema).default([]),
  modules: z.array(SupplementaryModuleSchema).default([]),
});

export const SupplementaryOptionsRequestSchema = z.object({
  po_version_code: z.string().min(1),
  specialization_code: z.string().min(1),
});

export type SupplementaryModule = z.infer<typeof SupplementaryModuleSchema>;
export type SupplementaryOptions = z.infer<typeof SupplementaryOptionsSchema>;
export type SupplementaryBucket = z.infer<typeof SupplementaryBucketSchema>;
export type SupplementarySpecialization = z.infer<
  typeof SupplementarySpecializationSchema
>;
export type SupplementaryOptionsRequest = z.infer<
  typeof SupplementaryOptionsRequestSchema
>;
