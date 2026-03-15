export async function GET() {
  const url = process.env.BACKEND_URL ?? "http://backend:8000";
  const res = await fetch(`${url}/api/health/`, { cache: "no-store" });
  const data = await res.json();
  return new Response(JSON.stringify(data), {
    status: res.status,
    headers: { "Content-Type": "application/json" },
  });
}
