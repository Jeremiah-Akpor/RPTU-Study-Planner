import { useMutation, useQueryClient } from "@tanstack/react-query";
import { resetProgram, setProgram } from "@/lib/api/client/student";


export function useSetProgram() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: setProgram,
    onSuccess: async () => {
      // refresh /me snapshot so Wizard advances
      await qc.invalidateQueries({ queryKey: ["student.me"] });
    },
  });
}

export function useResetProgram() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: resetProgram,
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["student.me"] });
    },
  });
}
