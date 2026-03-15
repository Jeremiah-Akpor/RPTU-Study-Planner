"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { glowThemes, GlowThemeName } from "./glow-themes";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

type MaxWidth =
  | "sm"
  | "md"
  | "lg"
  | "xl"
  | "2xl"
  | "3xl"
  | "4xl"
  | "5xl"
  | "6xl"
  | "7xl"
  | "8xl"
  | "full";

type GlowThemeOverride = Partial<(typeof glowThemes)[GlowThemeName]>;

type Props = {
  children: React.ReactNode;
  maxWidth?: MaxWidth;
  className?: string;
  scrollable?: boolean;

  /** New: named theme preset */
  preset?: GlowThemeName;

  /** Optional: override parts of the preset */
  theme?: GlowThemeOverride;

  /** Inner card background */
  cardBgClassName?: string;
};

const widthClass: Record<MaxWidth, string> = {
  sm: "max-w-sm",
  md: "max-w-md",
  lg: "max-w-lg",
  xl: "max-w-xl",
  "2xl": "max-w-2xl",
  "3xl": "max-w-3xl",
  "4xl": "max-w-4xl",
  "5xl": "max-w-5xl",
  "6xl": "max-w-6xl",
  "7xl": "max-w-7xl",
  "8xl": "max-w-[90rem]",
  full: "max-w-full",
};

export function GlowCard({
  children,
  maxWidth = "5xl",
  className,
  scrollable = false,
  preset = "tealViolet",
  theme,
  cardBgClassName = "bg-[#0b1220]",
}: Props) {
  const resolvedTheme = {
    ...glowThemes[preset],
    ...theme, // overrides preset values
  };

  return (
    <div className="w-full px-4 py-6 sm:px-6 md:py-10">
      <motion.div
        initial={{ opacity: 0, y: 12, backgroundPosition: "0% 50%" }}
        animate={{ opacity: 1, y: 0, backgroundPosition: ["0% 50%", "100% 50%"] }}
        transition={{
          opacity: { duration: 0.4, ease: "easeOut" },
          y: { duration: 0.4, ease: "easeOut" },
          backgroundPosition: {
            duration: 6,
            repeat: Infinity,
            repeatType: "reverse",
            ease: "easeInOut",
          },
        }}
        className={[
          "mx-auto w-full rounded-[26px] p-[2px]",
          widthClass[maxWidth],
        ].join(" ")}
        style={{
          backgroundImage: `linear-gradient(120deg, ${resolvedTheme.fromColor}, ${resolvedTheme.toColor}, ${resolvedTheme.fromColor})`,
          backgroundSize: "200% 200%",
        }}
      >
        <Card
          className={[
            "rounded-[22px] border border-white/10 shadow-none py-0 gap-0",
            scrollable
              ? "max-h-[calc(100vh-6rem)] overflow-y-auto sm:max-h-none sm:overflow-visible"
              : "",
            cardBgClassName,
            className ?? "",
          ].join(" ")}
        >
          {children}
        </Card>
      </motion.div>
    </div>
  );
}

export const GlowCardHeader = CardHeader;
export const GlowCardContent = CardContent;
export const GlowCardFooter = CardFooter;
export const GlowCardTitle = CardTitle;
export const GlowCardDescription = CardDescription;
export const GlowCardAction = CardAction;
