import { useMutation, useQueryClient } from "@tanstack/react-query";

import {
  createSupplementaryCustomModule,
  clearSupplementaryModules,
  deleteCustomModule,
  pickSupplementaryCustomModules,
  saveSupplementaryModules,
  updateSupplementaryCustomModule,
  updatePlanItem,
} from "@/lib/api/client/student";
import type {
  CustomModuleCreateIn,
  CustomModuleUpdateIn,
  PlanItemUpdateIn,
  SupplementaryCustomPickIn,
} from "@/lib/api/schemas/student";

export function useSaveSupplementaryModules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (codes: string[]) => saveSupplementaryModules(codes),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useClearSupplementaryModules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => clearSupplementaryModules(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function usePickSupplementaryCustomModules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: SupplementaryCustomPickIn) =>
      pickSupplementaryCustomModules(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useCreateSupplementaryCustomModule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CustomModuleCreateIn) =>
      createSupplementaryCustomModule(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useUpdateSupplementaryCustomModule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ code, payload }: { code: string; payload: CustomModuleUpdateIn }) =>
      updateSupplementaryCustomModule(code, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useDeleteCustomModule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (code: string) => deleteCustomModule(code),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}

export function useUpdatePlanItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kind,
      code,
      payload,
    }: {
      kind: "catalog" | "custom";
      code: string;
      payload: PlanItemUpdateIn;
    }) => updatePlanItem(kind, code, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["student.me"] }),
  });
}
