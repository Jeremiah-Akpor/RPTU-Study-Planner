import { z } from "zod";


export const PaginationMetaSchema = z.object({
  count: z.number(),
  limit: z.number(),
  offset: z.number(),
});

export const SpecializationSchema = z.object({
  key: z.string(),
  name_de: z.string().nullable().optional(),
  name_en: z.string().nullable().optional(),
  description_de: z.string().nullable().optional(),
  description_en: z.string().nullable().optional(),
  specialization_coordinator: z.string().nullable().optional(),
  career_opportunities: z.string().nullable().optional(),
  program: z
    .object({
      code: z.string(),
      name: z.string(),
    })
    .nullable()
    .optional(),
  created_at: z.string().optional(),
  updated_at: z.string().optional(),
});

export const SpecializationListSchema = z.object({
  meta: PaginationMetaSchema,
  items: z.array(SpecializationSchema),
});

export type SpecializationItem = z.infer<typeof SpecializationSchema>;
export type SpecializationList = z.infer<typeof SpecializationListSchema>;


//-------------------------------------------------------------------------
// -------- request body for /api/catalog/specializations/po_code/ --------
//-------------------------------------------------------------------------
export const SpecializationFilterSchema = z.object({
  limit: z.number().optional(),
  offset: z.number().optional(),
  query: z.string().optional(),
  po_version_code: z.string().optional(),
  key_exact: z.string().optional(),
  name_de: z.string().optional(),
  name_en: z.string().optional(),
  order: z.string().optional(),
});

export const SpecializationsByPoInSchema = z.object({
  po_version_code: z.string().min(1),
  filter: SpecializationFilterSchema.optional(),
});

export type SpecializationsByPoIn = z.infer<typeof SpecializationsByPoInSchema>;


//-------------------------------------------------------------------------
// Getting specialization by code Schema
// -------- response body for /api/catalog/specializations/code/ ----------
//-------------------------------------------------------------------------
export const SpecModuleSchema = z.object({
  code: z.string(),
  name_de: z.string().nullable().optional(),
  name_en: z.string().nullable().optional(),
  credit_points: z.number(),
  url: z.string().nullable().optional(),
  offered_in: z.string().nullable().optional(),
  workload: z.string().nullable().optional(),
});

export const SpecializationDetailSchema = SpecializationSchema.extend({
  modules: z.array(SpecModuleSchema).default([]),
});

export type SpecializationDetail = z.infer<typeof SpecializationDetailSchema>;
export type SpecializationModule = z.infer<typeof SpecModuleSchema>;
