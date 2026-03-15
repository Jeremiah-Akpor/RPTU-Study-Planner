import { useMutation } from "@tanstack/react-query";
import { getRuleset } from "@/lib/api/client/student";

// --------------------------------------------------------
// Ruleset by Program Outcome
// --------------------------------------------------------

export function useRuleset() {
  return useMutation({
    mutationFn: (poCode: string) => getRuleset(poCode),
  });
}