// app/page.tsx (SERVER)
import { headers } from "next/headers";
import { redirect } from "next/navigation";

function pickLang(acceptLanguage: string | null): "de" | "en" {
  if (!acceptLanguage) return "en";

  
  const lower = acceptLanguage.toLowerCase();

  if (lower.includes("de")) return "de";
  return "en";
}

export default async function RootPage() {
  const acceptLanguage = (await headers()).get("accept-language");
  const lang = pickLang(acceptLanguage);

  redirect(`/${lang}`);
}
