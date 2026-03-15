"use client";

import * as React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { motion, AnimatePresence } from "framer-motion";

import { useAcceptMyTerms, useMyTerms } from "@/lib/queries/student/terms";
import { Button } from "@/components/ui/button/button";
import TextTypeAnimated from "@/components/text_animation/TextTypeAnimated";

import { GlowCard, GlowCardContent, GlowCardHeader, GlowCardTitle, GlowCardDescription } from "@/components/ui/cards/glowCard";

import { LoadingCard } from "@/components/ui/cards/loading";
import { LanguageProps } from "@/app/i18n/types";




// Use numeric easing tuple to satisfy framer-motion Transition typing.
const easeOutCurve: [number, number, number, number] = [0.16, 1, 0.3, 1];

const container = {
  hidden: { opacity: 0, y: 10 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.45, ease: easeOutCurve, staggerChildren: 0.06 },
  },
};

const item = {
  hidden: { opacity: 0, y: 10, filter: "blur(6px)" },
  show: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)",
    transition: { duration: 0.4, ease: easeOutCurve },
  },
};

const errorPop = {
  hidden: { opacity: 0, y: 6 },
  show: { opacity: 1, y: 0, transition: { duration: 0.25 } },
  exit: { opacity: 0, y: 6, transition: { duration: 0.2 } },
};

export function TermsStep({ dict, lang }: LanguageProps) {
  const { data, isLoading, isError, error, refetch } = useMyTerms(lang);
  const accept = useAcceptMyTerms();
  const [checked, setChecked] = React.useState(false);
  
  if (isLoading) {
    return (

    <LoadingCard />


        

    );
  }

  if (isError || !data ) {
    const errorMessage =
      error instanceof Error
        ? error.message
        : typeof error === "string"
        ? error
        : "terms_load_failed";

    return (
      <div className="w-full px-4 py-10">
        <div className="mx-auto w-full max-w-4xl">
          <GlowCard>
            <GlowCardContent className="p-8 md:p-10">
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, ease: "easeOut" }}
                className="space-y-4"
              >
                <div className="text-white/90 text-lg font-semibold">
                  {dict.planner.onboarding.terms.error}
                </div>
                <div className="text-sm text-slate-300">{errorMessage}</div>

                <div className="pt-2">
                  <motion.div whileHover={{ y: -1 }} whileTap={{ scale: 0.98 }}>
                    <Button
                      onClick={() => refetch()}
                      className="bg-white/10 hover:bg-white/15 text-teal-50"
                    >
                      Retry
                    </Button>
                  </motion.div>
                </div>
              </motion.div>
            </GlowCardContent>
          </GlowCard>
        </div>
      </div>
    );
  }

  return (
    // <div className="w-full px-4 py-10">
    //   <div className="mx-auto w-full max-w-4xl">
        <GlowCard maxWidth="full" theme={{ glowOpacity: 0.6 }}>
          <GlowCardHeader className="px-8 pt-8">
             <div className="text-xs uppercase tracking-wider text-white/60">
                  RPTU{" "}
                  <TextTypeAnimated
                    text="Study Planner"
                    className="inline-block text-teal-300"
                  />
                </div>
            <GlowCardTitle className="text-white/90">
              {dict.planner.onboarding.terms.title}
            </GlowCardTitle>
            <GlowCardDescription className="text-slate-300">
              {dict.planner.onboarding.terms.review}
            </GlowCardDescription>
            <span className="inline-flex items-center gap-2 text-xs text-slate-200/80">
                    <motion.span
                      initial={{ opacity: 0, scale: 0.98 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ duration: 0.35, ease: "easeOut" }}
                      className="rounded-full border border-white/10 bg-white/5 px-3 py-1"
                    >
                      Version: {data.terms_version}
                    </motion.span>
                  </span>
          </GlowCardHeader>
          <GlowCardContent className="p-8 md:p-10">
            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="space-y-8"
            >
              

              {/* Markdown box */}
              <motion.div
                variants={item}
                className="relative max-h-[52vh] overflow-auto rounded-2xl border border-white/10 bg-black/30 p-5 md:p-6 shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)]"
              >

                {/* <article className="text-[15px] leading-relaxed text-slate-100/90"> */}
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      h1: ({ ...props }) => (
                        <h1
                          className="mt-6 mb-3 text-2xl font-semibold tracking-tight text-white"
                          {...props}
                        />
                      ),
                      h2: ({ ...props }) => (
                        <h2
                          className="mt-5 mb-2 text-xl font-semibold tracking-tight text-white/95"
                          {...props}
                        />
                      ),
                      h3: ({ ...props }) => (
                        <h3
                          className="mt-4 mb-2 text-lg font-semibold tracking-tight text-white/90"
                          {...props}
                        />
                      ),
                      p: ({ ...props }) => (
                        <p className="my-2 text-slate-100/90" {...props} />
                      ),
                      li: ({ ...props }) => (
                        <li className="my-1 text-slate-100/90" {...props} />
                      ),
                      a: ({ ...props }) => (
                        <a
                          className="text-teal-300 hover:underline"
                          {...props}
                        />
                      ),
                      hr: ({ ...props }) => (
                        <hr className="my-6 border-white/10" {...props} />
                      ),
                      blockquote: ({ ...props }) => (
                        <blockquote
                          className="my-4 border-l-2 border-white/15 pl-4 text-slate-100/85"
                          {...props}
                        />
                      ),
                      code: ({ className, ...props }) => (
                        <code
                          className={`rounded bg-white/5 px-1.5 py-0.5 text-teal-200 ${
                            className ?? ""
                          }`}
                          {...props}
                        />
                      ),
                      pre: ({ ...props }) => (
                        <pre
                          className="my-4 overflow-auto rounded-lg border border-white/10 bg-black/40 p-3"
                          {...props}
                        />
                      ),
                    }}
                  >
                    {data.terms_content}
                  </ReactMarkdown>
                  {/* </article> */}
                </motion.div>

              {/* Accept + CTA */}
              <motion.div
                variants={item}
                className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <motion.label
                  whileHover={{ x: 2 }}
                  className="flex items-center gap-3 text-sm text-slate-100/90 cursor-pointer select-none"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={(e) => setChecked(e.target.checked)}
                    className="h-4 w-4 rounded border border-white/25 bg-white/10 accent-teal-400"
                  />
                  <span>{dict.planner.onboarding.terms.acceptButton}</span>
                </motion.label>

                <motion.div
                  whileHover={
                    checked && !accept.isPending ? { y: -1 } : undefined
                  }
                  whileTap={
                    checked && !accept.isPending ? { scale: 0.98 } : undefined
                  }
                >
                  <Button
                    disabled={!checked || accept.isPending}
                    onClick={() => accept.mutate()}
                    className="
                      w-full sm:w-auto
                      bg-teal-500/15 hover:bg-teal-500/20
                      border border-teal-400/20
                      text-teal-50
                      disabled:opacity-50
                    "
                  >
                    {accept.isPending ? "Saving…" : "Continue"}
                  </Button>
                </motion.div>
              </motion.div>

              <AnimatePresence>
                {accept.isError && (
                  <motion.div
                    variants={errorPop}
                    initial="hidden"
                    animate="show"
                    exit="exit"
                    className="text-sm text-red-400"
                  >
                    {(accept.error as Error).message}
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          </GlowCardContent>
        </GlowCard>
    //   </div>
    // </div>
  );
}
