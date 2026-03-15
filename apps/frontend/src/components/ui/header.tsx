"use client";

import TextTypeAnimated from "@/components/text_animation/TextTypeAnimated";

type Props = {
  title: string;
  subtitle?: string;
};

export function Header({ title, subtitle }: Props) {
  return (
    <div className="space-y-2">
      <div className="text-xs uppercase tracking-wider text-white/60">
        RPTU{" "}
        <TextTypeAnimated text="Study Planner" className="inline-block text-teal-300" />
      </div>

      <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-white/90">
        {title}
      </h2>

      {subtitle ? (
        <p className="text-sm text-slate-300 max-w-3xl">{subtitle}</p>
      ) : null}
    </div>
  );
}
