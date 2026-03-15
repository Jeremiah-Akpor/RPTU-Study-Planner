import {  useMutation, useQueryClient } from "@tanstack/react-query";

import {
  clearSpecialization,
  saveSpecializationModules,
  setSpecialization,
} from "@/lib/api/client/student";


export function useSetSpecialization() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: setSpecialization,
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["student.me"] });
    },
  });
}



export function useSaveSpecModules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (codes: string[]) => saveSpecializationModules(codes),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useClearSpecialization() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: clearSpecialization,
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["student.me"] });
    },
  });
}
