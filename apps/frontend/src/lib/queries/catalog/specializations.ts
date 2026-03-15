import { useQuery } from "@tanstack/react-query";


import { listSpecializationsByPo } from "@/lib/api/client/specialization";
import { getSpecializationDetail } from "@/lib/api/client/specialization";

// --------------------------------------------------------
// Specializations by Program Outcome
// --------------------------------------------------------

export function useSpecializationsByPo(poCode: string) {
  return useQuery({
    queryKey: ["catalog.specializationsByPo", poCode],
    queryFn: () =>
      listSpecializationsByPo(poCode),
    enabled: Boolean(poCode),
    staleTime: 5 * 60_000,
    retry: 1,
  });
}

// --------------------------------------------------------
// Specialization with modules detail
// --------------------------------------------------------

export function useSpecializationDetail(specCode: string | null | undefined) {
  return useQuery({
    queryKey: ["catalog.specialization.detail", specCode],
    queryFn: () => getSpecializationDetail(String(specCode)),
    enabled: Boolean(specCode),
    staleTime: 5 * 60_000,
  });
}