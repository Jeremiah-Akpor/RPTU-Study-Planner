"use client";

import * as React from "react";

export type PlannerDateFormat = "locale" | "dd-mm" | "mm-dd";
export type PlannerCreditLabel = "cp" | "ects";

const DATE_FORMAT_KEY = "planner.settings.dateFormat";
const CREDIT_LABEL_KEY = "planner.settings.creditLabel";

function parseDateFormat(value: string | null): PlannerDateFormat {
  if (value === "dd-mm" || value === "mm-dd") return value;
  return "locale";
}

function parseCreditLabel(value: string | null): PlannerCreditLabel {
  if (value === "ects") return "ects";
  return "cp";
}

function pad2(value: number) {
  return String(value).padStart(2, "0");
}

export function usePlannerSettings() {
  const [dateFormat, setDateFormat] = React.useState<PlannerDateFormat>("locale");
  const [creditLabel, setCreditLabel] =
    React.useState<PlannerCreditLabel>("cp");

  React.useEffect(() => {
    if (typeof window === "undefined") return;
    const storedDate = window.localStorage.getItem(DATE_FORMAT_KEY);
    const storedCredit = window.localStorage.getItem(CREDIT_LABEL_KEY);
    setDateFormat(parseDateFormat(storedDate));
    setCreditLabel(parseCreditLabel(storedCredit));
  }, []);

  React.useEffect(() => {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(DATE_FORMAT_KEY, dateFormat);
  }, [dateFormat]);

  React.useEffect(() => {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(CREDIT_LABEL_KEY, creditLabel);
  }, [creditLabel]);

  const creditLabelText = creditLabel === "ects" ? "ECTS" : "CP";

  const formatDate = React.useCallback(
    (input: string | number | Date) => {
      const date = input instanceof Date ? input : new Date(input);
      if (Number.isNaN(date.getTime())) return "";
      if (dateFormat === "locale") {
        return date.toLocaleString();
      }
      const day = pad2(date.getDate());
      const month = pad2(date.getMonth() + 1);
      const year = date.getFullYear();
      const hours = pad2(date.getHours());
      const minutes = pad2(date.getMinutes());
      const datePart =
        dateFormat === "dd-mm"
          ? `${day}/${month}/${year}`
          : `${month}/${day}/${year}`;
      return `${datePart} ${hours}:${minutes}`;
    },
    [dateFormat]
  );

  return {
    dateFormat,
    setDateFormat,
    creditLabel,
    setCreditLabel,
    creditLabelText,
    formatDate,
  };
}
