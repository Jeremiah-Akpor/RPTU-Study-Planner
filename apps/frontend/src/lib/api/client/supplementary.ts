import { apiFetch } from "@/lib/api/apiFetcher";
import {
  SupplementaryOptionsRequestSchema,
  SupplementaryOptionsSchema,
  type SupplementaryOptions,
  type SupplementaryOptionsRequest,
} from "@/lib/api/schemas/catalog/supplementary";

export async function getSupplementaryOptions(
  payload: SupplementaryOptionsRequest
): Promise<SupplementaryOptions> {
  const parsed = SupplementaryOptionsRequestSchema.parse(payload);
  const raw = await apiFetch<unknown>("/api/catalog/supplementary/options/", {
    method: "POST",
    body: JSON.stringify(parsed),
  });
  return SupplementaryOptionsSchema.parse(raw);
}
