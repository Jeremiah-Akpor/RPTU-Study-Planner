"use client";
import { LangSwitcher } from "@/components/ui/language-switcher/langSwitcher";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Badge } from "@/components/ui/badge";
import { languages, type Lang, type Dict } from "@/app/i18n/types";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";

type SettingsLanguageBlockProps = {
  dict: Dict;
  lang: Lang;
};

export function SettingsLanguageBlock({ dict, lang }: SettingsLanguageBlockProps) {
  const { dateFormat, setDateFormat, creditLabel, setCreditLabel } =
    usePlannerSettings();

  return (
    <div className="rounded-2xl border border-white/10 bg-[#050b18] p-5 md:p-6">
      <h2 className="text-base font-semibold text-white/90">
        {dict.planner?.settings?.languageTitle ?? "Language & formats"}
      </h2>
      <p className="mt-2 text-sm text-white/60">
        {dict.planner?.settings?.languageHint ??
          "Choose how the planner renders titles and time formats."}
      </p>

      <div className="mt-5 space-y-5 text-sm text-white/80">
        <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-3">
          <div className="flex items-center justify-between">
            <span>
              {dict.planner?.settings?.languagePrimary ??
                "Primary module language"}
            </span>
            <Badge className="bg-white/10 text-white/70 border border-white/15 text-[11px] uppercase tracking-[0.2em]">
              {lang}
            </Badge>
          </div>
          <LangSwitcher
            lang={lang}
            languages={languages}
            useCustomPath
            customPath="planner/settings"
          />
        </div>

        <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-3">
          <div className="flex items-center justify-between">
            <span>{dict.planner?.settings?.dateFormat ?? "Date format"}</span>
            <span className="text-xs text-white/50">
              {dict.planner?.settings?.dateFormatHint ?? "Preview: 01/2026"}
            </span>
          </div>
          <ToggleGroup
            type="single"
            value={dateFormat}
            onValueChange={(value) => value && setDateFormat(value as "locale" | "dd-mm" | "mm-dd")}
            variant="outline"
            size="sm"
            spacing={0}
            className="w-full justify-start"
          >
            <ToggleGroupItem value="locale">Locale</ToggleGroupItem>
            <ToggleGroupItem value="dd-mm">DD/MM</ToggleGroupItem>
            <ToggleGroupItem value="mm-dd">MM/DD</ToggleGroupItem>
          </ToggleGroup>
        </div>

        <div className="flex flex-col gap-3 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-3">
          <div className="flex items-center justify-between">
            <span>{dict.planner?.settings?.creditLabel ?? "Credit label"}</span>
            <span className="text-xs text-white/50">4 CP / 4 ECTS</span>
          </div>
          <ToggleGroup
            type="single"
            value={creditLabel}
            onValueChange={(value: string) => setCreditLabel(value as "cp" | "ects")}
            variant="outline"
            size="sm"
            spacing={0}
            className="w-full justify-start"
          >
            <ToggleGroupItem value="cp">CP</ToggleGroupItem>
            <ToggleGroupItem value="ects">ECTS</ToggleGroupItem>
          </ToggleGroup>
        </div>
      </div>
    </div>
  );
}
