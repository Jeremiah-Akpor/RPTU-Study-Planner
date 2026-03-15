"use client";

import * as React from "react";
import { Button } from "@/components/ui/button/button";
import { Badge } from "@/components/ui/badge";
import type { Dict } from "@/app/i18n/types";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";

type ModuleItemProps = {
  title: string;
  code: string;
  semester: number;
  creditPoints: number;
  status: "passed" | "failed" | "planned";
  dict: Dict;
  url?: string | null;
  attempts?: number;
  maxAttempts?: number | null;
  offeredIn?: string | null;
  moduleType?: string | null;
  isCustom?: boolean;
  onClick?: () => void;
};

function statusStyles(status: ModuleItemProps["status"]) {
  if (status === "passed") {
    return "border-emerald-400/30 bg-emerald-500/10";
  }
  if (status === "failed") {
    return "border-rose-400/30 bg-rose-500/10";
  }
  return "border-white/10 bg-white/[0.03]";
}

export function ModuleItem({
  title,
  code,
  semester,
  creditPoints,
  status,
  dict,
  url,
  attempts,
  maxAttempts,
  offeredIn,
  moduleType,
  isCustom,
  onClick,
}: ModuleItemProps) {
  const attemptLabel =
    typeof attempts === "number"
      ? `${attempts}${maxAttempts ? ` / ${maxAttempts}` : ""}`
      : null;

  const isInteractive = Boolean(onClick);
  const labels = dict.planner.dashboard.moduleLabels;
  const { creditLabelText } = usePlannerSettings();
  const action = url ? (
    <Button
      asChild
      variant="ghost"
      className="text-slate-200/80 hover:text-black hover:bg-teal-300"
    >
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        onClick={(event) => event.stopPropagation()}
      >
        {labels.view}
      </a>
    </Button>
  ) : onClick ? (
    <Button
      type="button"
      variant="ghost"
      onClick={(event) => {
        event.stopPropagation();
        onClick();
      }}
      className="text-slate-200/80 hover:text-black hover:bg-teal-300"
    >
      {labels.view}
    </Button>
  ) : null;

  return (
    <div
      role={isInteractive ? "button" : undefined}
      tabIndex={isInteractive ? 0 : undefined}
      onClick={onClick}
      onKeyDown={
        isInteractive
          ? (event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onClick?.();
              }
            }
          : undefined
      }
      className={[
        "flex items-center justify-between rounded-xl border px-4 py-3",
        statusStyles(status),
        isInteractive
          ? "cursor-pointer transition hover:border-teal-300/40 hover:bg-teal-400/10"
          : "",
      ].join(" ")}
    >
      <div>
        <div className="text-white/90 font-medium">{title}</div>
        <div className="text-xs text-white/50 font-mono">{code}</div>
        <div className="mt-2 flex flex-wrap gap-2 text-xs text-white/70">
          <Badge className="bg-white/10 text-white/80 border border-white/15">
            {labels.semester} {semester}
          </Badge>
          <Badge className="bg-white/10 text-white/80 border border-white/15">
            {creditPoints} {creditLabelText}
          </Badge>
          <Badge className="bg-white/10 text-white/80 border border-white/15">
            Status: {dict.planner.dashboard.statusOptions[status]}
          </Badge>
          {attemptLabel ? (
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {labels.attempts} {attemptLabel}
            </Badge>
          ) : null}
          {offeredIn ? (
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {dict.planner?.plan?.offeredIn ?? "Offered in"} {offeredIn}
            </Badge>
          ) : null}
          {moduleType ? (
            <Badge className="bg-white/10 text-white/80 border border-white/15">
              {moduleType}
            </Badge>
          ) : null}
          {isCustom ? (
            <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
              {dict.planner?.plan?.customTag ?? "Custom"}
            </Badge>
          ) : null}
        </div>
      </div>
      {action}
    </div>
  );
}
