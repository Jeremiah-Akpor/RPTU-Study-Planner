import { apiFetch } from "@/lib/api/apiFetcher";
import { ProgramListSchema, type ProgramList } from "../schemas/catalog/program";
import {
  BucketWithModulesSchema,
  type BucketWithModules,
} from "../schemas/catalog/bucket";

export async function getPrograms(): Promise<ProgramList> {
  const raw = await apiFetch<unknown>("/api/catalog/programs/", { method: "GET" });
  return ProgramListSchema.parse(raw);
}

export async function getBucketWithModules(
  poCode: string,
  bucketKey: string
): Promise<BucketWithModules> {
  const raw = await apiFetch<unknown>("/api/catalog/buckets/po_code//bucket/", {
    method: "POST",
    body: JSON.stringify({
      po_version_code: poCode,
      bucket_key: bucketKey,
    }),
  });
  return BucketWithModulesSchema.parse(raw);
}
