import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getMyTerms, acceptMyTerms } from "@/lib/api/client/student";
import { ApiError } from "@/lib/api/apiFetcher";

export function useMyTerms(lang: "en" | "de") {
  return useQuery({
    queryKey: ["student.terms", lang],
    queryFn: () => getMyTerms(lang),
    staleTime: 5 * 60_000,
    retry: (count, err: unknown) => {
        const status = (err as ApiError)?.status;
      if (status === 401 || status === 403) return false;
      return count < 1;
    },
  });
}

export function useAcceptMyTerms() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: acceptMyTerms,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["student.me"] });
      qc.invalidateQueries({ queryKey: ["student.terms"] });
    },
  });
}
