import { apiFetch } from "@/lib/api/apiFetcher";
import {
  SpecializationDetailSchema,
  SpecializationListSchema,
  type SpecializationDetail,
} from "../schemas/catalog/specialization";

export async function listSpecializationsByPo(poVersionCode: string) {
  const raw = await apiFetch<unknown>("/api/catalog/specializations/po_code/", {
    method: "POST",
    body: JSON.stringify({
      po_version_code: poVersionCode,
      filter: { limit: 100, offset: 0, order: "key" },
    }),
  });
  return SpecializationListSchema.parse(raw);
}

export async function getSpecializationDetail(specializationCode: string): Promise<SpecializationDetail> {
  const raw = await apiFetch<unknown>("/api/catalog/specializations/code/", {
    method: "POST",
    body: JSON.stringify({
      specialization_code: specializationCode,
    }),
  });
  return SpecializationDetailSchema.parse(raw);
}
