import { headers } from "next/headers";
import { redirect } from "next/navigation";
import type { Lang } from "@/app/i18n/types";
import { apiFetch, ApiError } from "@/lib/api/apiFetcher";
import type { StudentMe } from "@/lib/api/schemas/student";

export function isOnboardingDone(progress?: string | null) {
  if (!progress) return false;
  return progress.toLowerCase() === "done";
}

export async function getStudentMeServer({
  lang,
  nextPath,
}: {
  lang: Lang;
  nextPath: string;
}): Promise<StudentMe | null> {
  const cookieHeader = (await headers()).get("cookie") ?? "";
  try {
    return await apiFetch<StudentMe>("/api/student/me", {
      method: "GET",
      cookie: cookieHeader,
      redirectOnAuthError: false,
      cache: "no-store",
    });
  } catch (err) {
    const status = err instanceof ApiError ? err.status : null;
    if (status === 401 || status === 403) {
      redirect(`/${lang}/login?next=${encodeURIComponent(nextPath)}`);
    }
    return null;
  }
}
