import type { NextConfig } from "next";

const rawOrigin =
  process.env.FRONTEND_URL ||
  process.env.NEXT_PUBLIC_BACKEND_URL ||
  "";

const allowedDevOrigins = rawOrigin
  ? [rawOrigin.replace(/\/+$/, "")]
  : [];

const nextConfig: NextConfig = {
  /* config options here */
  output: "standalone",
  allowedDevOrigins,
};

export default nextConfig;
