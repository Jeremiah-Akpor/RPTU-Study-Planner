import { useQuery } from "@tanstack/react-query";
import { getPrograms } from "@/lib/api/client/catalog";



export function usePrograms() {
  return useQuery({
    queryKey: ["catalog.programs"],
    queryFn: getPrograms,
    staleTime: 5 * 60_000,
    retry: 1,
  });
}
