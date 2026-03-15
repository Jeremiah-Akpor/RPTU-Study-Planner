import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  deleteStudentAccount,
  getStudentMe,
  resetPlanToDefault,
  updateStudentIdentity,
  updateStudentProfile,
} from "@/lib/api/client/student";
import type { ApiError } from "@/lib/api/apiFetcher";
import type { ProfileIdentityUpdateIn, ProfileUpdateIn } from "@/lib/api/schemas/student";

export function useStudentMe() {
  return useQuery({
    queryKey: ["student.me"],
    queryFn: getStudentMe,
    staleTime: 30_000,
    retry: (count, err: unknown) => {
      const status = (err as ApiError)?.status;

      // Don't retry on auth errors
      if (status === 401 || status === 403) return false;

      return count < 2;
    },
  });
}

export function useUpdateStudentProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ProfileUpdateIn) => updateStudentProfile(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useUpdateStudentIdentity() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ProfileIdentityUpdateIn) =>
      updateStudentIdentity(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useDeleteStudentAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => deleteStudentAccount(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useResetPlanToDefault() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => resetPlanToDefault(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}
