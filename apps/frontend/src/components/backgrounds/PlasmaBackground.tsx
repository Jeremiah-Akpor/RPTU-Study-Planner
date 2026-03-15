"use client";

import * as React from "react";
import { cn } from "@/lib/utils";
import { Plasma } from "./Plasma";

type Props = {
  children: React.ReactNode;

  // Plasma tuning
  color?: string;
  speed?: number;
  direction?: "forward" | "reverse" | "pingpong";
  scale?: number;
  opacity?: number;
  mouseInteractive?: boolean;
  paused?: boolean;

  // NEW: base + overlay controls
  baseClassName?: string;     // sets real page background color
  overlayClassName?: string;  // darken/soften plasma
  blurClassName?: string;     // blur intensity
  disableOnMobile?: boolean;  // hide plasma layer on small screens
  mobileBackdropClassName?: string; // fallback background on mobile
  disablePlasma?: boolean;

  className?: string;
};

export function PlasmaBackground({
  children,
  className,
  color = "#00f5ff",
  speed = 1,
  direction = "forward",
  scale = 1,
  opacity = 0.85,
  mouseInteractive = true,
  paused = false,

  //  defaults that match your theme
  baseClassName = "bg-[#050b16]",     // nice deep navy
  overlayClassName = "bg-black/70",   // ensures text stays readable
  blurClassName = "blur-2xl",
  disableOnMobile = false,
  mobileBackdropClassName = "bg-[radial-gradient(120%_120%_at_50%_0%,#0f1d2d_0%,#050b16_55%,#04060c_100%)]",
  disablePlasma = false,
}: Props) {
  return (
    <div className={cn("relative min-h-screen w-full overflow-hidden", baseClassName, className)}>
      {/* If plasma is fully disabled show the fallback backdrop for all sizes.
          If only `disableOnMobile` is set, show the mobile backdrop only on small screens. */}
      {disablePlasma ? (
        <div className={cn("absolute inset-0", mobileBackdropClassName)} />
      ) : disableOnMobile ? (
        <div className={cn("absolute inset-0 md:hidden", mobileBackdropClassName)} />
      ) : null}
      {/* Plasma layer */}
      <div
        className={cn(
          "absolute inset-0",
          blurClassName,
          // hide completely when disablePlasma, otherwise only hide on small screens
          disablePlasma ? "hidden" : disableOnMobile ? "hidden md:block" : undefined
        )}
      >
        <Plasma
          color={color}
          speed={speed}
          direction={direction}
          scale={scale}
          opacity={opacity}
          mouseInteractive={mouseInteractive}
          paused={paused}
        />
      </div>

      {/* Overlay to keep it dark + readable. Hide overlay when plasma is disabled so
          the fallback backdrop (mobileBackdropClassName) remains visible. */}
      <div
        className={cn(
          "absolute inset-0",
          !disablePlasma && overlayClassName,
          disableOnMobile && "hidden md:block"
        )}
      />

      {/* Content */}
      <div className="relative z-10">{children}</div>
    </div>
  );
}
