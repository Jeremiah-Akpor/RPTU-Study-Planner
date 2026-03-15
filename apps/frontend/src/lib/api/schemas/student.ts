import { z } from "zod";
import { ValidateMeSchema } from "@/lib/api/schemas/catalog/ruleset";


/**
 * Shared "ref" type for plan items (catalog/custom)
 */
export const ModuleRefSchema = z.object({
  kind: z.enum(["catalog", "custom"]),
  code: z.string().min(1),
});

export const ProfileSchema = z.object({
  name: z.string().catch(""),
  first_name: z.string().catch(""),
  last_name: z.string().catch(""),
  email: z.string().catch(""),
  po_code: z.string().catch(""),
  specialization_code: z.string().catch(""),
  starting_semester: z.string().catch(""),
  current_semester: z.number().int().catch(1),
  target_semesters: z.number().int().nullable().catch(null),
  avg_cp_per_semester: z.number().int().nullable().catch(null),
  earned_credit_points: z.number().int().nullable().catch(null),
  required_total_credit_points: z.number().int().nullable().catch(null),
  program_code: z.string().catch(""),
  onboarding_status: z.string().catch(""),
  onboarding_progress: z.string().catch(""),
  matriculation_number: z.string().catch(""),
});

export const PlanItemSchema = z.object({
  ref: ModuleRefSchema,
  semester: z.number().int().nonnegative(),
  status: z.string(),
  note: z.string().catch(""),
});

export const CatalogModuleSchema = z.object({
  code: z.string(),
  name_de: z.string().catch(""),
  name_en: z.string().catch(""),
  credit_points: z.number().nonnegative(),
  area: z.string().catch(""),
  offered_in: z.string().catch(""),
  url: z.url().nullable().optional(),
  bucket: z.string().nullable().optional(),
  parent_bucket: z.string().nullable().optional(),
  attempts: z.number().int().nullable().optional(),
  max_attempts: z.number().int().nullable().optional(),
});

export const CustomModuleSchema = z.object({
  code: z.string(),
  title: z.string().catch(""),
  credit_points: z.number().nonnegative(),
  bucket_hint: z.string().catch(""),
  module_type: z.string().catch(""),
  offered_in: z.string().catch(""),
  attempts: z.number().int().nullable().optional(),
  max_attempts: z.number().int().nullable().optional(),
});

export const CustomModuleOutSchema = z.object({
  code: z.string(),
  title: z.string().catch(""),
  credit_points: z.number().nonnegative(),
  bucket_hint: z.string().catch(""),
  module_type: z.string().catch(""),
  offered_in: z.string().catch(""),
});

export const CustomModuleListSchema = z.array(CustomModuleOutSchema).default([]);

export const BucketSchema = z.object({
  key: z.string(),
  name_de: z.string().catch(""),
  name_en: z.string().catch(""),
  bucket_type: z.string().catch(""),
});

export const ExamAttemptSchema = z.object({
  module_ref: ModuleRefSchema,
  kind: z.string().catch(""),
  status: z.string().catch(""),
  exam_period: z.string().catch(""),
  attempt_no: z.number().int().nonnegative(),
});

export const ExamAttemptCreateInSchema = z.object({
  ref: ModuleRefSchema,
  exam_period: z.string().min(1).max(16),
  attempt_no: z.number().int().min(1).default(1),
  kind: z.string().optional(),
  status: z.string().min(1),
});

export const ModuleReplacementApplyInSchema = z.object({
  from_module_code: z.string().min(1),
  to_module_code: z.string().min(1),
  notes: z.string().optional(),
});

export const ModuleReplacementSchema = z.object({
  id: z.number().int(),
  created_at: z.string(),
  updated_at: z.string(),
  from_module_code: z.string(),
  to_module_code: z.string(),
  from_module_name_en: z.string().nullable().optional(),
  from_module_name_de: z.string().nullable().optional(),
  to_module_name_en: z.string().nullable().optional(),
  to_module_name_de: z.string().nullable().optional(),
  from_bucket_key: z.string().nullable().optional(),
  to_bucket_key: z.string().nullable().optional(),
  rule_key: z.string().nullable().optional(),
  transfer_exam_state: z.boolean(),
  irreversible: z.boolean(),
  is_active: z.boolean(),
  notes: z.string().catch(""),
  po_code: z.string().nullable().optional(),
});

export const ModuleReplacementListSchema = z.object({
  items: z.array(ModuleReplacementSchema).default([]),
});

export const ModuleReplacementApplyOutSchema = z.object({
  ok: z.boolean(),
  message: z.string().nullable().optional(),
  replacement: ModuleReplacementSchema.nullable().optional(),
  validation: z.any().optional(),
});

export const CalendarEventSchema = z.object({
  uid: z.string().nullable().optional(),
  summary: z.string().nullable().optional(),
  dtstart: z.string().nullable().optional(),
  dtend: z.string().nullable().optional(),
  location: z.string().nullable().optional(),
  description: z.string().nullable().optional(),
});

export const CalendarImportSchema = z.object({
  id: z.number().int(),
  filename: z.string().default("calendar.ics"),
  created_at: z.string(),
  events: z.array(CalendarEventSchema).default([]),
});

export const CalendarImportListSchema = z.object({
  items: z.array(CalendarImportSchema).default([]),
});

export const ProgramPickInSchema = z.object({
  program_code: z.string().min(1),
  starting_semester: z.string().min(1),
  matriculation_number: z.string().trim().min(1).max(32).optional(),
  target_semesters: z.number().int().min(1).optional(),
});

export const SpecializationPickInSchema = z.object({
  specialization_key: z.string().min(1),
});

export const SupplementaryModulesPickInSchema = z.object({
  module_codes: z.array(z.string().min(1)).min(1),
});

export const SupplementaryCustomPickInSchema = z.object({
  custom_codes: z.array(z.string().min(1)).min(1),
  semester: z.number().int().min(1),
});

export const CustomModuleCreateInSchema = z.object({
  code: z.string().min(1),
  title: z.string().min(1),
  credit_points: z.number().int().min(1),
  bucket_hint: z.string().optional(),
  module_type: z.string().min(1),
  offered_in: z.enum(["WS", "SS", "WS/SS"]),
});

export const CustomModuleUpdateInSchema = z.object({
  title: z.string().min(1).optional(),
  credit_points: z.number().int().min(1).optional(),
  module_type: z.string().min(1).optional(),
  offered_in: z.enum(["WS", "SS", "WS/SS"]).optional(),
});

export const PlanItemUpdateInSchema = z.object({
  semester: z.number().int().min(1).optional(),
  status: z.string().optional(),
  note: z.string().optional(),
});

export const ProfileUpdateInSchema = z.object({
  avg_cp_per_semester: z.number().int().min(1).nullable().optional(),
  target_semesters: z.number().int().min(1).nullable().optional(),
  current_semester: z.number().int().min(1).nullable().optional(),
  regenerate_plan: z.boolean().optional(),
});

export const ProfileIdentityUpdateInSchema = z.object({
  first_name: z.string().optional(),
  last_name: z.string().optional(),
  email: z.string().optional(),
  matriculation_number: z.string().optional(),
});


/**
 * Your snapshot uses objects with dynamic keys (additionalProp1/2/3).
 * So we model them as Record<string, ...>.
 */
export const StudentPlanSchema = z.object({
  items: z.array(PlanItemSchema).default([]),

  catalog: z.record(z.string(), CatalogModuleSchema).default({}),
  custom: z.record(z.string(), CustomModuleSchema).default({}),
  buckets: z.record(z.string(), BucketSchema).default({}),

  exam_attempts: z.array(ExamAttemptSchema).default([]),
});

export const StudentMeSchema = z.object({
  profile: ProfileSchema,
  plan: StudentPlanSchema,
});

export const SpecializationModulesOutSchema = z.object({
  profile: ProfileSchema,
  validation: ValidateMeSchema,
});

export type StudentMe = z.infer<typeof StudentMeSchema>;
export type StudentProfile = z.infer<typeof ProfileSchema>;
export type SpecializationModulesOut = z.infer<typeof SpecializationModulesOutSchema>;
export type ProgramPickIn = z.infer<typeof ProgramPickInSchema>;
export type SpecializationPickIn = z.infer<typeof SpecializationPickInSchema>;
export type SupplementaryModulesPickIn = z.infer<
  typeof SupplementaryModulesPickInSchema
>;
export type SupplementaryCustomPickIn = z.infer<
  typeof SupplementaryCustomPickInSchema
>;
export type CustomModuleCreateIn = z.infer<typeof CustomModuleCreateInSchema>;
export type CustomModuleUpdateIn = z.infer<typeof CustomModuleUpdateInSchema>;
export type PlanItemUpdateIn = z.infer<typeof PlanItemUpdateInSchema>;
export type ExamAttemptCreateIn = z.infer<typeof ExamAttemptCreateInSchema>;
export type ProfileUpdateIn = z.infer<typeof ProfileUpdateInSchema>;
export type ProfileIdentityUpdateIn = z.infer<
  typeof ProfileIdentityUpdateInSchema
>;
export type ModuleReplacementApplyIn = z.infer<
  typeof ModuleReplacementApplyInSchema
>;
export type ModuleReplacement = z.infer<typeof ModuleReplacementSchema>;
export type ModuleReplacementList = z.infer<typeof ModuleReplacementListSchema>;
export type CustomModuleOut = z.infer<typeof CustomModuleOutSchema>;
export type ModuleReplacementApplyOut = z.infer<
  typeof ModuleReplacementApplyOutSchema
>;
export type CalendarEvent = z.infer<typeof CalendarEventSchema>;
export type CalendarImport = z.infer<typeof CalendarImportSchema>;
export type CalendarImportList = z.infer<typeof CalendarImportListSchema>;
