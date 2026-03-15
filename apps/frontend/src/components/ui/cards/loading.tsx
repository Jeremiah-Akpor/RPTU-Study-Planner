"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { GlowCard, GlowCardContent } from "./glowCard";
import type { ComponentProps } from "react";

type MaxWidth = ComponentProps<typeof GlowCard>["maxWidth"];

type Props = {
  /** Width of the outer GlowCard container */
  maxWidth?: MaxWidth;

  /** Height of the big content block. Examples: "45vh", "320px", "28rem" */
  contentHeight?: string;

  /** Show the shimmering sweep overlay */
  shimmer?: boolean;

  /** Override the default padding inside the card content */
  contentClassName?: string;

  /** Extra classes for the skeleton wrapper */
  className?: string;

  /** Optional: change the header line widths */
  headerLine1WidthClassName?: string;
  headerLine2WidthClassName?: string;

  /** Optional: change the button skeleton width */
  buttonWidthClassName?: string;

  /**  NEW: optional loading label */
  loadingText?: string;
  subText?: string;

  /** Where the loading text should appear */
  loadingTextPosition?: "top" | "bottom";
};

export function LoadingCard({
  maxWidth = "7xl",
  contentHeight = "45vh",
  shimmer = true,
  contentClassName,
  className,
  headerLine1WidthClassName = "w-56",
  headerLine2WidthClassName = "w-72",
  buttonWidthClassName = "w-40",
  loadingText,
  loadingTextPosition = "top",
  subText,
}: Props) {
  const LoadingLabel = loadingText ? (
    <motion.h1
      initial={{ opacity: 0 }}
      animate={{ opacity: [0.4, 0.9, 0.4] }}
      transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
      className="text-xs uppercase tracking-wider text-slate-300/80"
    >
      {loadingText}
    </motion.h1>
  ) : null;

  const LoadingSublabel = subText ? (
    <motion.h2
      initial={{ opacity: 0 }}
      animate={{ opacity: [0.4, 0.9, 0.4] }}
      transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
      className="text-xs uppercase tracking-wider text-slate-300/60"
    >
      {subText}
    </motion.h2>
  ) : null;

  return (
    <GlowCard maxWidth={maxWidth}>
      <GlowCardContent className={["space-y-6 py-6", contentClassName ?? ""].join(" ")}>
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 1 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
          className={["relative space-y-6", className ?? ""].join(" ")}
        >
          {loadingTextPosition === "top" && LoadingLabel}
          {loadingTextPosition === "top" && LoadingSublabel}

          {/* Header skeleton */}
          <div className="space-y-2">
            <motion.div
              className={`h-6 ${headerLine1WidthClassName} rounded bg-white/10`}
              animate={{ opacity: [0.45, 1, 0.45] }}
              transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
            />
            <motion.div
              className={`h-4 ${headerLine2WidthClassName} rounded bg-white/5`}
              animate={{ opacity: [0.35, 0.9, 0.35] }}
              transition={{
                duration: 1.2,
                repeat: Infinity,
                ease: "easeInOut",
                delay: 0.08,
              }}
            />
          </div>

          {/* Big content skeleton */}
          <motion.div
            style={{ height: contentHeight }}
            className="w-full rounded-xl border border-white/10 bg-white/5"
            animate={{ opacity: [0.35, 0.85, 0.35] }}
            transition={{
              duration: 1.35,
              repeat: Infinity,
              ease: "easeInOut",
              delay: 0.12,
            }}
          />

          {/* Button skeleton */}
          <motion.div
            className={`h-10 ${buttonWidthClassName} rounded bg-white/10`}
            animate={{ opacity: [0.45, 1, 0.45] }}
            transition={{
              duration: 1.2,
              repeat: Infinity,
              ease: "easeInOut",
              delay: 0.18,
            }}
          />

          {loadingTextPosition === "bottom" && LoadingLabel}
          {loadingTextPosition === "bottom" && LoadingSublabel}

          {/* Optional shimmer sweep */}
          {shimmer && (
            <motion.div aria-hidden className="pointer-events-none absolute inset-0">
              <motion.div
                className="absolute -inset-y-10 -left-1/2 w-1/3 rotate-12 bg-gradient-to-r from-transparent via-white/10 to-transparent"
                animate={{ x: ["-20%", "160%"] }}
                transition={{
                  duration: 1.8,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
              />
            </motion.div>
          )}
        </motion.div>
      </GlowCardContent>
    </GlowCard>
  );
}
