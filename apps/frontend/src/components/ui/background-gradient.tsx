import { cn } from "@/lib/utils";
import React from "react";
import { motion } from "motion/react";
import { Card } from "@/components/ui/card";

type Props = {
  children?: React.ReactNode;
  className?: string;
  containerClassName?: string;
  animate?: boolean;
  size?: "fit" | "full";

  /** Theme props (easy mode) */
  fromColor?: string; // e.g. "#7DD3FC"
  toColor?: string;   // e.g. "#A78BFA"
  baseColor?: string; // e.g. "#05070F" (the dark color used in the gradient)

  /** Advanced: fully override the gradient background classes */
  gradientClassName?: string;

  /** Glow tuning */
  glowOpacity?: number;         // default 0.6
  glowBlurClassName?: string;   // default "blur-xl"
};

export const BackgroundGradient = ({
  children,
  className,
  containerClassName,
  animate = true,
  size = "fit",

  fromColor = "#00f5ff",
  toColor = "#a855f7",
  baseColor = "#141316",
  gradientClassName,

  glowOpacity = 0.6,
  glowBlurClassName = "blur-xl",
}: Props) => {
  const variants = {
    initial: { backgroundPosition: "0% 50%" },
    animate: { backgroundPosition: ["0% 50%", "100% 50%"] },
  };

  const isFull = size === "full";

  // Build a CSS radial-gradient string dynamically (so colors are real props)
  const gradientStyle: React.CSSProperties = {
    backgroundImage: `radial-gradient(circle farthest-side at 0% 100%, ${fromColor}, ${baseColor}),
                      radial-gradient(circle farthest-side at 100% 0%, ${toColor}, ${baseColor})`,
    backgroundSize: animate ? "400% 400%" : undefined,
  };
  const baseBackgroundStyle = gradientClassName
    ? { backgroundSize: animate ? "400% 400%" : undefined }
    : gradientStyle;
  const glowStyle = {
    ...(gradientClassName ? baseBackgroundStyle : gradientStyle),
    opacity: glowOpacity,
  } satisfies React.CSSProperties;

  return (
    <Card
      className={cn(
        isFull ? "flex w-full h-fit" : "inline-flex w-fit h-fit",
        "gap-0 bg-transparent border-0 shadow-none p-0",
        containerClassName
      )}
    >
      <Card className={cn("relative rounded-3xl p-[2px] bg-transparent border-0 shadow-none gap-0", isFull && "w-full")}>
        {/* glow layer */}
        <motion.div
          variants={animate ? variants : undefined}
          initial={animate ? "initial" : undefined}
          animate={animate ? "animate" : undefined}
          transition={
            animate
              ? { duration: 5, repeat: Infinity, repeatType: "reverse" }
              : undefined
          }
          style={glowStyle}
          className={cn(
            "absolute inset-0 rounded-3xl z-[1] transition duration-500 will-change-transform",
            glowBlurClassName,
            gradientClassName ??
              "bg-[radial-gradient(circle_farthest-side_at_0_100%,#00f5ff,#141316),radial-gradient(circle_farthest-side_at_100%_0,#a855f7,#141316)]"
          )}
        />

        {/* sharp gradient layer */}
        <motion.div
          variants={animate ? variants : undefined}
          initial={animate ? "initial" : undefined}
          animate={animate ? "animate" : undefined}
          transition={
            animate
              ? { duration: 5, repeat: Infinity, repeatType: "reverse" }
              : undefined
          }
          style={baseBackgroundStyle}
          className={cn(
            "absolute inset-0 rounded-3xl z-[1] will-change-transform",
            gradientClassName ??
              "bg-[radial-gradient(circle_farthest-side_at_0_100%,#00f5ff,#141316),radial-gradient(circle_farthest-side_at_100%_0,#a855f7,#141316)]"
          )}
        />

        <div
          className={cn(
            "relative z-10 rounded-[22px] overflow-hidden py-1 px-1",
            isFull && "w-full min-w-0",
            className
          )}
        >
          {children}
        </div>
      </Card>
    </Card>
  );
};
