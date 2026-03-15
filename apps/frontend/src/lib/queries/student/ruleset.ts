import { useMutation } from "@tanstack/react-query";
import { validateMe } from "@/lib/api/client/student";

// --------------------------------------------------------
// Validate Student Plan Completeness
// --------------------------------------------------------
export function useValidateMe() {
  return useMutation({
    mutationFn: (options?: { enforceTotalCp?: boolean }) => validateMe(options),
  });
}
