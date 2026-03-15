"use client";

import { useRouter } from "next/navigation";
import { LanguageSwitcher } from "@/components/ui/language-switcher";
import type { Lang } from "@/app/i18n/types";



type LangSwitcherProps={
  lang : Lang;
  languages: { code: Lang; label: string }[];
  useCustomPath?: boolean;
  customPath?: string;

}

export function LangSwitcher({ lang, languages, useCustomPath, customPath }: LangSwitcherProps) {
  const router = useRouter();


  function handleChange(nextLang: string) {
    if (nextLang === lang) return;
    if (useCustomPath && customPath) {
      const normalized = customPath.replace(/^\/+/, "");
      router.push(`/${nextLang}/${normalized}`);
      
    } else {
      router.push(`/${nextLang}`);
    }
  }

  return (
    <LanguageSwitcher
      languages={languages}
      value={lang}
      onChange={handleChange}
      variant="outline"
      align="start"
      className="bg-teal-500/80 text-white hover:bg-teal-500"
    />
  );
}

export default LangSwitcher;
