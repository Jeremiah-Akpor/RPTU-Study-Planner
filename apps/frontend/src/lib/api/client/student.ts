import { apiFetch } from "@/lib/api/apiFetcher";
import {
  ProfileSchema,
  StudentMeSchema,
  StudentProfile,
  SpecializationModulesOutSchema,
  SupplementaryModulesPickInSchema,
  SupplementaryCustomPickInSchema,
  CustomModuleCreateInSchema,
  CustomModuleUpdateInSchema,
  CustomModuleListSchema,
  PlanItemUpdateInSchema,
  ExamAttemptCreateInSchema,
  ModuleReplacementApplyInSchema,
  ModuleReplacementApplyOutSchema,
  CalendarImportListSchema,
  CalendarImportSchema,

  ModuleReplacementListSchema,
  ProfileUpdateInSchema,
  ProfileIdentityUpdateInSchema,
  type StudentMe,
  type SpecializationModulesOut,
  type SupplementaryCustomPickIn,
  type CustomModuleCreateIn,
  type CustomModuleUpdateIn,
  type CustomModuleOut,
  type PlanItemUpdateIn,
  type ExamAttemptCreateIn,
  type ModuleReplacementApplyIn,
  type ModuleReplacementApplyOut,

  type ModuleReplacementList,
  type CalendarImportList,
  type CalendarImport,
  type ProfileUpdateIn,
  type ProfileIdentityUpdateIn,
} from "@/lib/api/schemas/student";
import { TermsOutSchema, type TermsOut } from "@/lib/api/schemas/terms";
import  {
  type ProgramPickIn,
   ProgramPickInSchema,
} from "@/lib/api/schemas/student";
import { ValidateMeSchema } from "@/lib/api/schemas/catalog/ruleset";
import { RulesetSchema } from "@/lib/api/schemas/catalog/ruleset";

// ----------------------------------------------------------------
// GET Student Profile
// ----------------------------------------------------------------
export async function getStudentMe(): Promise<StudentMe> {
  const raw = await apiFetch<unknown>("/api/student/me", { method: "GET" });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// PATCH Student Profile
// ----------------------------------------------------------------
export async function updateStudentProfile(
  payload: ProfileUpdateIn
): Promise<StudentMe> {
  const parsed = ProfileUpdateInSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/student/me/profile", {
    method: "PATCH",
    body: JSON.stringify(parsed),
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// PATCH Profile identity
// ----------------------------------------------------------------
export async function updateStudentIdentity(
  payload: ProfileIdentityUpdateIn
): Promise<StudentMe> {
  const parsed = ProfileIdentityUpdateInSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/student/me/profile/identity", {
    method: "PATCH",
    body: JSON.stringify(parsed),
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Delete Student Data
// ----------------------------------------------------------------
export async function deleteStudentAccount(): Promise<void> {
  await apiFetch<unknown>("/api/student/me/delete-account", {
    method: "POST",
  });
}

// ----------------------------------------------------------------
// POST  Reset Plan to Default
// ----------------------------------------------------------------
export async function resetPlanToDefault(): Promise<StudentMe> {
  const raw = await apiFetch<unknown>("/api/student/me/plan/reset-default", {
    method: "POST",
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// GET terms and conditions
// ----------------------------------------------------------------
export async function getMyTerms(lang: "en" | "de"): Promise<TermsOut> {
  const raw = await apiFetch<unknown>("/api/student/me/get-terms", {
    method: "POST",
    cache: "no-store",
    redirectOnAuthError: true,
    body: JSON.stringify({
      lang: lang,
    }),
  });

  return TermsOutSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST accept terms and conditions
// ----------------------------------------------------------------
export async function acceptMyTerms(): Promise<StudentProfile> {
  const raw = await apiFetch<unknown>("/api/student/me/accept-terms", {
    method: "POST",
    cache: "no-store",
    redirectOnAuthError: true,
    body: JSON.stringify({}), // safe: some backends dislike missing body
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Program Pick
// ----------------------------------------------------------------

export async function setProgram(input: ProgramPickIn) {
  const parsed = ProgramPickInSchema.parse(input);

  const raw = await apiFetch<unknown>("/api/student/me/program", {
    method: "POST",
    body: JSON.stringify(parsed),
  });

  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Reset Program
// ----------------------------------------------------------------
export async function resetProgram(): Promise<StudentProfile> {
  const raw = await apiFetch<unknown>("/api/student/me/reset-program", {
    method: "POST",
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Specialization Pick
// ----------------------------------------------------------------
export async function setSpecialization(payload: { specialization_key: string }): Promise<StudentProfile> {
  const raw = await apiFetch<unknown>("/api/student/me/specialization", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Clear Specialization
// ----------------------------------------------------------------
export async function clearSpecialization(): Promise<StudentProfile> {
  const raw = await apiFetch<unknown>("/api/student/me/clear-specialization", {
    method: "POST",
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Clear Supplementary Selection
// ----------------------------------------------------------------
export async function clearSupplementaryModules(): Promise<StudentProfile> {
  const raw = await apiFetch<unknown>("/api/student/me/clear-supplementary", {
    method: "POST",
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Save Specialization  Module Pick
// ----------------------------------------------------------------
export async function saveSpecializationModules(
  module_codes: string[]
): Promise<SpecializationModulesOut> {
  const raw = await apiFetch<unknown>("/api/student/me/specialization-modules", {
    method: "POST",
    body: JSON.stringify({ module_codes }),
  });
  return SpecializationModulesOutSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Save Supplementary Module Pick
// ----------------------------------------------------------------
export async function saveSupplementaryModules(
  module_codes: string[]
): Promise<StudentProfile> {
  const parsed = SupplementaryModulesPickInSchema.parse({ module_codes });
  const raw = await apiFetch<unknown>("/api/student/me/supplementary-modules", {
    method: "POST",
    body: JSON.stringify(parsed),
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Pick Supplementary Custom Modules
// ----------------------------------------------------------------
export async function pickSupplementaryCustomModules(
  payload: SupplementaryCustomPickIn
): Promise<StudentProfile> {
  const parsed = SupplementaryCustomPickInSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/student/me/supplementary-custom/pick", {
    method: "POST",
    body: JSON.stringify(parsed),
  });
  return ProfileSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Create Supplementary Custom Module
// ----------------------------------------------------------------
export async function createSupplementaryCustomModule(
  payload: CustomModuleCreateIn
): Promise<StudentMe> {
  const parsed = CustomModuleCreateInSchema.parse(payload);
  const raw = await apiFetch<unknown>(
    "/api/student/me/supplementary-custom-modules",
    {
      method: "POST",
      body: JSON.stringify(parsed),
    }
  );
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// PATCH  Update Supplementary Custom Module
// ----------------------------------------------------------------
export async function updateSupplementaryCustomModule(
  code: string,
  payload: CustomModuleUpdateIn
): Promise<StudentMe> {
  const parsed = CustomModuleUpdateInSchema.parse(payload);
  const raw = await apiFetch<unknown>(
    `/api/student/me/supplementary-custom-modules/${code}`,
    {
      method: "PATCH",
      body: JSON.stringify(parsed),
    }
  );
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// DELETE  Custom Module
// ----------------------------------------------------------------
export async function deleteCustomModule(code: string): Promise<StudentMe> {
  const raw = await apiFetch<unknown>(`/api/student/custom-modules/${code}`, {
    method: "DELETE",
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// PATCH  Update Plan Item
// ----------------------------------------------------------------
export async function updatePlanItem(
  kind: "catalog" | "custom",
  code: string,
  payload: PlanItemUpdateIn
): Promise<StudentMe> {
  const parsed = PlanItemUpdateInSchema.parse(payload);
  const raw = await apiFetch<unknown>(`/api/student/plan/items/${kind}/${code}`, {
    method: "PATCH",
    body: JSON.stringify(parsed),
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Create Exam Attempt
// ----------------------------------------------------------------
export async function createExamAttempt(
  payload: ExamAttemptCreateIn
): Promise<StudentMe> {
  const parsed = ExamAttemptCreateInSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/student/me/exam-attempts", {
    method: "POST",
    body: JSON.stringify(parsed),
  });
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Reset Exam Attempts
// ----------------------------------------------------------------
export async function resetExamAttempts(
  kind: "catalog" | "custom",
  code: string
): Promise<StudentMe> {
  const raw = await apiFetch<unknown>(
    `/api/student/me/exam-attempts/${kind}/${code}/reset`,
    { method: "POST" }
  );
  return StudentMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Validate Plan
// ----------------------------------------------------------------
export async function validateMe(options?: { enforceTotalCp?: boolean }) {
  const params = options?.enforceTotalCp ? "?enforce_total_cp=true" : "";
  const raw = await apiFetch<unknown>(`/api/rules/plan/validate-me${params}`, {
    method: "POST",
  });
  return ValidateMeSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Get Ruleset
// ----------------------------------------------------------------


export async function getRuleset(poCode: string) {
  const raw = await apiFetch<unknown>("/api/rules/", {
    method: "POST",
    body: JSON.stringify({ po_code: poCode }),
  });
  return RulesetSchema.parse(raw);
}

// ----------------------------------------------------------------
// POST  Apply Module Replacement
// ----------------------------------------------------------------
export async function applyModuleReplacement(
  payload: ModuleReplacementApplyIn
): Promise<ModuleReplacementApplyOut> {
  const parsed = ModuleReplacementApplyInSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/student/me/replacements", {
    method: "POST",
    body: JSON.stringify(parsed),
  });
  return ModuleReplacementApplyOutSchema.parse(raw);
}

// ----------------------------------------------------------------
// GET  Module Replacement History
// ----------------------------------------------------------------
export async function getModuleReplacements(): Promise<ModuleReplacementList> {
  const raw = await apiFetch<unknown>("/api/student/me/replacements", {
    method: "GET",
  });
  return ModuleReplacementListSchema.parse(raw);
}

// ----------------------------------------------------------------
// Calendar imports
// ----------------------------------------------------------------
export async function getCalendarImports(): Promise<CalendarImportList> {
  const raw = await apiFetch<unknown>("/api/student/me/calendar", {
    method: "GET",
  });
  return CalendarImportListSchema.parse(raw);
}

export async function uploadCalendarImport(file: File): Promise<CalendarImport> {
  const form = new FormData();
  form.append("file", file);
  const raw = await apiFetch<unknown>("/api/student/me/calendar", {
    method: "POST",
    body: form,
  });
  return CalendarImportSchema.parse(raw);
}

export async function clearCalendarImports(): Promise<CalendarImportList> {
  const raw = await apiFetch<unknown>("/api/student/me/calendar", {
    method: "DELETE",
  });
  return CalendarImportListSchema.parse(raw);
}

// ----------------------------------------------------------------
// GET  Custom Modules
// ----------------------------------------------------------------
export async function getCustomModules(): Promise<CustomModuleOut[]> {
  const raw = await apiFetch<unknown>("/api/student/custom-modules", {
    method: "GET",
  });
  return CustomModuleListSchema.parse(raw);
}
