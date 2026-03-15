import { useQuery } from "@tanstack/react-query";

import { getSupplementaryOptions } from "@/lib/api/client/supplementary";

export function useSupplementaryOptions(
  poCode: string | null | undefined,
  specializationCode: string | null | undefined
) {
  return useQuery({
    queryKey: ["catalog.supplementary.options", poCode, specializationCode],
    queryFn: () =>
      getSupplementaryOptions({
        po_version_code: String(poCode),
        specialization_code: String(specializationCode),
      }),
    enabled: Boolean(poCode && specializationCode),
    staleTime: 5 * 60_000,
    retry: 1,
  });
}
