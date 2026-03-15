import { z } from "zod";

export const TermsOutSchema = z.object({
  terms_version: z.string().min(1),
  terms_content: z.string().min(1),
});

export type TermsOut = z.infer<typeof TermsOutSchema>;
