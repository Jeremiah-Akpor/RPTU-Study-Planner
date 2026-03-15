"use client";

import * as React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GlowCard, GlowCardContent } from "@/components/ui/cards/glowCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button/button";
import { Input } from "@/components/ui/input";
import {
  Calendar,
  CalendarCurrentDate,
  CalendarDayView,
  CalendarMonthView,
  CalendarNextTrigger,
  CalendarPrevTrigger,
  CalendarTodayTrigger,
  CalendarViewTrigger,
  CalendarWeekView,
  CalendarYearView,
  type CalendarEvent,
} from "@/components/ui/calander";
import {
  clearCalendarImports,
  getCalendarImports,
  uploadCalendarImport,
} from "@/lib/api/client/student";
import { usePlannerSettings } from "@/lib/hooks/usePlannerSettings";
import type { LanguageProps } from "@/app/i18n/types";
import type { StudentMe } from "@/lib/api/schemas/student";
import { ChevronLeft, ChevronRight } from "lucide-react";

type PlannerCalendarClientProps = LanguageProps & {
  initialMe: StudentMe;
  initialDate: string;
};

export function PlannerCalendarClient({
  dict,
  // lang,
  initialMe,
  initialDate,
}: PlannerCalendarClientProps) {
  const qc = useQueryClient();
  const { formatDate } = usePlannerSettings();
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [uploadError, setUploadError] = React.useState<string | null>(null);
  const [resetNotice, setResetNotice] = React.useState(false);

  const importsQuery = useQuery({
    queryKey: ["student.calendar"],
    queryFn: getCalendarImports,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadCalendarImport(file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["student.calendar"] });
      setSelectedFile(null);
      setUploadError(null);
    },
    onError: (err) => {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    },
  });

  const clearMutation = useMutation({
    mutationFn: clearCalendarImports,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["student.calendar"] });
      setResetNotice(true);
      setTimeout(() => setResetNotice(false), 2500);
    },
  });

  const latest = importsQuery.data?.items?.[0] ?? null;
  const events = React.useMemo(() => {
    if (!latest?.events?.length) return [];
    return latest.events
      .slice()
      .sort((a, b) =>
        (a.dtstart || "").localeCompare(b.dtstart || "")
      );
  }, [latest]);

  const calendarEvents = React.useMemo<CalendarEvent[]>(() => {
    const palette: CalendarEvent["color"][] = [
      "blue",
      "green",
      "pink",
      "purple",
      "default",
    ];
    return events
      .map((event, index) => {
        if (!event.dtstart) return null;
        const start = new Date(event.dtstart);
        if (Number.isNaN(start.getTime())) return null;
        const end = event.dtend ? new Date(event.dtend) : new Date(start);
        if (!event.dtend) {
          end.setHours(start.getHours() + 1);
        }
        return {
          id: event.uid || `${start.toISOString()}-${index}`,
          start,
          end,
          title:
            event.summary ||
            dict.planner?.calendarPage?.untitled ||
            "Untitled event",
          color: palette[index % palette.length],
        };
      })
      .filter(Boolean) as CalendarEvent[];
  }, [events, dict]);
  const baseDate = React.useMemo(() => new Date(initialDate), [initialDate]);

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploadError(null);
    await uploadMutation.mutateAsync(selectedFile);
  };

  const handleReset = async () => {
    setUploadError(null);
    setSelectedFile(null);
    setResetNotice(false);
    await clearMutation.mutateAsync();
  };

  return (
    <div className="space-y-8">
      <GlowCard maxWidth="7xl">
        <GlowCardContent className="p-6 md:p-10 space-y-6">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.32em] text-teal-200/70">
                {dict.planner?.calendarPage?.eyebrow ?? "Calendar"}
              </p>
              <h1 className="text-2xl md:text-3xl font-semibold text-white/90">
                {dict.planner?.calendarPage?.title ?? "Lecture calendar"}
              </h1>
              <p className="text-sm text-white/60 max-w-2xl">
                {dict.planner?.calendarPage?.subtitle ??
                  "Import your iCal file to see your semester schedule."}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge className="bg-white/10 text-white/80 border border-white/15">
                {initialMe?.profile?.po_code || "PO"}
              </Badge>
              {initialMe?.profile?.specialization_code ? (
                <Badge className="bg-teal-400/20 text-teal-100 border border-teal-300/40">
                  {initialMe.profile.specialization_code}
                </Badge>
              ) : null}
            </div>
          </div>

          <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.04] p-4 md:p-5">
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div>
                <div className="text-sm font-semibold text-white/90">
                  {dict.planner?.calendarPage?.uploadTitle ??
                    "Upload iCal (.ics)"}
                </div>
                <div className="text-xs text-white/50">
                  {dict.planner?.calendarPage?.uploadHint ??
                    "We’ll parse events and keep your latest import on file."}
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <Input
                  type="file"
                  accept=".ics,text/calendar"
                  onChange={(event) =>
                    setSelectedFile(event.target.files?.[0] ?? null)
                  }
                  className="w-full md:w-[260px] bg-black/30 border-white/10 text-white"
                />
                <Button
                  type="button"
                  onClick={handleUpload}
                  disabled={!selectedFile || uploadMutation.isPending}
                  className="bg-teal-400/20 text-teal-100 border border-teal-300/40 hover:bg-teal-400/30"
                >
                  {uploadMutation.isPending
                    ? dict.planner?.saving ?? "Saving…"
                    : dict.planner?.calendarPage?.uploadAction ?? "Upload"}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  onClick={handleReset}
                  disabled={clearMutation.isPending || !latest}
                  className="text-rose-200/80 hover:text-rose-100 hover:bg-rose-500/10"
                >
                  {dict.planner?.calendarPage?.resetAction ?? "Reset calendar"}
                </Button>
              </div>
            </div>
            {selectedFile ? (
              <div className="mt-2 text-xs text-white/60">
                {dict.planner?.calendarPage?.selectedFile ?? "Selected"}:{" "}
                {selectedFile.name}
              </div>
            ) : null}
            {uploadError ? (
              <div className="mt-2 text-xs text-rose-300">{uploadError}</div>
            ) : null}
            {resetNotice ? (
              <div className="mt-2 text-xs text-teal-200/80">
                {dict.planner?.calendarPage?.resetToast ??
                  "Calendar cleared."}
              </div>
            ) : null}
          </div>
        </GlowCardContent>
      </GlowCard>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)]">
        <Calendar events={calendarEvents} defaultDate={baseDate}>
          <div className="flex flex-col">
            <div className="flex flex-wrap items-center gap-2 mb-6 text-white/80">
              <CalendarViewTrigger
                className="aria-[current=true]:bg-white/10 text-white/80 aria-[current=true]:text-white"
                view="day"
              >
                {dict.planner?.calendarPage?.viewDay ?? "Day"}
              </CalendarViewTrigger>
              <CalendarViewTrigger
                view="week"
                className="aria-[current=true]:bg-white/10 text-white/80 aria-[current=true]:text-white"
              >
                {dict.planner?.calendarPage?.viewWeek ?? "Week"}
              </CalendarViewTrigger>
              <CalendarViewTrigger
                view="month"
                className="aria-[current=true]:bg-white/10 text-white/80 aria-[current=true]:text-white"
              >
                {dict.planner?.calendarPage?.viewMonth ?? "Month"}
              </CalendarViewTrigger>
              <CalendarViewTrigger
                view="year"
                className="aria-[current=true]:bg-white/10 text-white/80 aria-[current=true]:text-white"
              >
                {dict.planner?.calendarPage?.viewYear ?? "Year"}
              </CalendarViewTrigger>

              <span className="flex-1" />

              <div className="text-white/80">
                <CalendarCurrentDate />
              </div>

              <CalendarPrevTrigger>
                <ChevronLeft size={18} />
                <span className="sr-only">
                  {dict.planner?.calendarPage?.prev ?? "Previous"}
                </span>
              </CalendarPrevTrigger>

              <CalendarTodayTrigger>
                {dict.planner?.calendarPage?.today ?? "Today"}
              </CalendarTodayTrigger>

              <CalendarNextTrigger>
                <ChevronRight size={18} />
                <span className="sr-only">
                  {dict.planner?.calendarPage?.next ?? "Next"}
                </span>
              </CalendarNextTrigger>
            </div>

            <div className="h-[520px] overflow-auto relative rounded-xl border border-white/10 bg-black/20 text-white/80 [&_.text-muted-foreground]:text-white/60 [&_.text-foreground]:text-white/90 [&_.text-muted]:text-white/60 [&_button]:text-white/80 [&_button]:hover:text-white [&_button]:hover:bg-white/10 ">
              <CalendarDayView />
              <CalendarWeekView />
              <CalendarMonthView />
              <CalendarYearView />
            </div>
          </div>
        </Calendar>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#040915] p-6 md:p-8 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.05)] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-white/90">
              {dict.planner?.calendarPage?.eventsTitle ?? "Imported events"}
            </h2>
            <p className="text-sm text-white/50">
              {latest
                ? `${latest.filename} · ${formatDate(latest.created_at)}`
                : dict.planner?.calendarPage?.eventsHint ??
                  "No calendar import yet."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {latest ? (
              <Badge className="bg-white/10 text-white/80 border border-white/15">
                {dict.planner?.calendarPage?.eventsCount ?? "Events"}:{" "}
                {events.length}
              </Badge>
            ) : null}
            <Button
              type="button"
              variant="ghost"
              onClick={handleReset}
              disabled={clearMutation.isPending || !latest}
              className="text-rose-200/80 hover:text-rose-100 hover:bg-rose-500/10"
            >
              {dict.planner?.calendarPage?.resetAction ?? "Reset calendar"}
            </Button>
          </div>
        </div>

        {importsQuery.isLoading ? (
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4 text-sm text-white/60">
            {dict.planner?.calendarPage?.loading ?? "Loading calendar…"}
          </div>
        ) : events.length === 0 ? (
          <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4 text-sm text-white/60">
            {dict.planner?.calendarPage?.empty ??
              "Upload an .ics file to see your events here."}
          </div>
        ) : (
          <div className="space-y-3">
            {events.map((event, index) => (
              <div
                key={`${event.uid ?? "event"}-${index}`}
                className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-white/90">
                      {event.summary ||
                        dict.planner?.calendarPage?.untitled ||
                        "Untitled event"}
                    </div>
                    {event.dtstart ? (
                      <div className="text-xs text-white/50">
                        {formatDate(event.dtstart)}
                        {event.dtend ? ` → ${formatDate(event.dtend)}` : ""}
                      </div>
                    ) : null}
                  </div>
                  {event.location ? (
                    <Badge className="bg-white/10 text-white/80 border border-white/15">
                      {event.location}
                    </Badge>
                  ) : null}
                </div>
                {event.description ? (
                  <div className="mt-2 text-xs text-white/60">
                    {event.description}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
