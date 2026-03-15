

// Setting up the correct base URL of the next.js app
// This is important for SSR and SSG, where relative URLs won't work.
// In production, this should be set to your actual domain.
// In development, it can be localhost or the Vercel preview URL.
// On Vercel, the VERCEL_URL environment variable is automatically set.
export function getAppBaseUrl() {
  // If you set this in Docker/production, it wins.
  if (process.env.NEXT_PUBLIC_BASE_URL) return process.env.NEXT_PUBLIC_BASE_URL;

  // When deployed on a host like Vercel or a server with a domain:
  if (process.env.VERCEL_URL) return `https://${process.env.VERCEL_URL}`;

  // Fallback for local dev
  return "http://localhost:3000";
}
