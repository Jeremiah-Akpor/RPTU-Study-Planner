import type { StudentMe } from "@/lib/api/schemas/student";
import type { Lang } from "@/app/i18n/types";

export type ModuleSummary = {
  code: string;
  title: string;
  semester: number;
  creditPoints: number;
  status: "passed" | "failed" | "planned";
  planStatus: "passed" | "failed" | "planned";
  url?: string | null;
  kind: "catalog" | "custom";
  moduleType?: string | null;
  attempts?: number;
  maxAttempts?: number | null;
  offeredIn?: string | null;
  bucketKey?: string | null;
  bucketType?: string | null;
  bucketHint?: string | null;
};

export function summarizePlanItems(me: StudentMe, lang: Lang): ModuleSummary[] {
  const items = me.plan.items ?? [];
  const catalog = me.plan.catalog ?? {};
  const custom = me.plan.custom ?? {};
  const buckets = me.plan.buckets ?? {};
  const attemptsByCode: Record<
    string,
    { count: number; hasPassed: boolean; hasFailed: boolean }
  > = {};

  for (const attempt of me.plan.exam_attempts ?? []) {
    const code = attempt.module_ref.code;
    if (!attemptsByCode[code]) {
      attemptsByCode[code] = { count: 0, hasPassed: false, hasFailed: false };
    }
    attemptsByCode[code].count += 1;
    if (attempt.status === "passed") {
      attemptsByCode[code].hasPassed = true;
    } else if (attempt.status === "failed") {
      attemptsByCode[code].hasFailed = true;
    }
  }

  return items.map((item) => {
    const attemptSummary = attemptsByCode[item.ref.code];
    const planStatus: "planned" | "passed" | "failed" =
      item.status === "passed"
        ? "passed"
        : item.status === "failed"
          ? "failed"
          : "planned";
    const derivedStatus: "planned" | "passed" | "failed" = attemptSummary?.hasPassed
      ? "passed"
      : attemptSummary?.hasFailed
        ? "failed"
        : planStatus;
    if (item.ref.kind === "catalog") {
      const entry = catalog[item.ref.code];
      const namePrimary = lang === "de" ? entry?.name_de : entry?.name_en;
      const nameFallback = lang === "de" ? entry?.name_en : entry?.name_de;
      const bucketKey = entry?.bucket ?? null;
      const bucketType = bucketKey ? buckets[bucketKey]?.bucket_type ?? null : null;
      return {
        code: item.ref.code,
        title: namePrimary || nameFallback || item.ref.code,
        semester: item.semester,
        creditPoints: entry?.credit_points ?? 0,
        url: entry?.url ?? null,
        kind: "catalog",
        planStatus,
        status: derivedStatus,
        moduleType: entry?.area ?? null,
        attempts: entry?.attempts ?? attemptSummary?.count ?? 0,
        maxAttempts: entry?.max_attempts ?? null,
        offeredIn: entry?.offered_in ?? null,
        bucketKey,
        bucketType,
      };
    }

    const entry = custom[item.ref.code];
    return {
      code: item.ref.code,
      title: entry?.title || item.ref.code,
      semester: item.semester,
      creditPoints: entry?.credit_points ?? 0,
      url: null,
      kind: "custom",
      planStatus,
      status: derivedStatus,
      moduleType: entry?.module_type ?? null,
      attempts: entry?.attempts ?? attemptSummary?.count ?? 0,
      maxAttempts: entry?.max_attempts ?? null,
      offeredIn: entry?.offered_in ?? null,
      bucketKey: null,
      bucketType: null,
      bucketHint: entry?.bucket_hint ?? null,
    };
  });
}
