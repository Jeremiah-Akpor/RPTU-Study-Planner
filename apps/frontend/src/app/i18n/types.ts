import en from "@/app/i18n/dictionaries/en.json";

export type Lang = "de" | "en";
export type Dict = typeof en;
export const languages: { code: Lang; label: string }[] = [
    { code: "en", label: "English" },
    { code: "de", label: "Deutsch" }
]

export type LanguageProps = {
    lang: Lang;
    dict: Dict;
}