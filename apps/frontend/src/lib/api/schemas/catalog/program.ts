import { z } from "zod";

export const PaginationMetaSchema = z.object({
  count: z.number(),
  limit: z.number(),
  offset: z.number(),
});

export const ProgramSchema = z.object({
  created_at: z.string(),
  updated_at: z.string(),
  code: z.string(),
  name: z.string(),
});

export const ProgramListSchema = z.object({
  meta: PaginationMetaSchema,
  items: z.array(ProgramSchema),
});

export const ProgramMiniSchema = z.object({
  code: z.string(),
  name: z.string(),
});

export type Program = z.infer<typeof ProgramSchema>;
export type ProgramList = z.infer<typeof ProgramListSchema>;
