import type { Lang } from "./types";


export async function getDictionary(lang: "de" | "en") {
  if (lang === "de") return (await import("./dictionaries/de.json")).default;
  return (await import("./dictionaries/en.json")).default;
}

export function pickLang(
  lang: Lang,
  de?: string | null,
  en?: string | null
): string {
  const value = lang === "de" ? de : en;
  return (value ?? "").trim();
}