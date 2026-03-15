import { apiFetch, ApiError } from "../apiFetcher";

export const apiGet = <T>(path: string) =>
  apiFetch<T>(path, { method: "GET" });

export const apiPostJson = <T>(path: string, body: unknown) =>
  apiFetch<T>(path, {
    method: "POST",
    body: JSON.stringify(body),
  });

export function getErrorKey(err: unknown): string {
  if (err instanceof ApiError && err.message) return err.message;
  if (err instanceof Error && err.message) return err.message;
  return "unknown_error";
}
