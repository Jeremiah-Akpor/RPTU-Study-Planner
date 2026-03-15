import { z } from "zod";

export const AuthModeSchema = z.enum(["local", "oidc"]);

export const AuthConfigSchema = z.object({
  auth_mode: AuthModeSchema.catch("local"),
  student_idp_only: z.boolean().catch(false),
  student_oidc_start_url: z.string().catch("/auth/start/student/"),
});

export const LoginResponseSchema = z.object({
  ok: z.boolean(),
  error: z.string().optional(),
});

export type AuthMode = z.infer<typeof AuthModeSchema>;
export type AuthConfig = z.infer<typeof AuthConfigSchema>;
export type LoginResponse = z.infer<typeof LoginResponseSchema>;
