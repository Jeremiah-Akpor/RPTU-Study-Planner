import { z } from "zod";

export const BucketModuleSchema = z.object({
  code: z.string(),
  name_de: z.string().optional(),
  name_en: z.string().optional(),
  credit_points: z.number().nonnegative().optional(),
});

export const BucketWithModulesSchema = z.object({
  key: z.string(),
  name_de: z.string().optional(),
  name_en: z.string().optional(),
  description_de: z.string().nullable().optional(),
  description_en: z.string().nullable().optional(),
  parent_bucket: z
    .object({
      key: z.string().optional(),
      name_de: z.string().optional(),
      name_en: z.string().optional(),
    })
    .nullable()
    .optional(),
  modules: z.array(BucketModuleSchema).default([]),
});

export type BucketWithModules = z.infer<typeof BucketWithModulesSchema>;
