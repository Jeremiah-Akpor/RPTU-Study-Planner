"use client";
import { useRouter } from "next/navigation";

export function RetryButton({  label }: { label?: string }) {
  const router = useRouter();
  return (
    <button
      onClick={() => router.refresh()}
      className="inline-flex items-center justify-center px-4 py-2 rounded-lg border border-white/20 bg-white/10 text-white font-semibold"
    >
        {label || "Retry"}
    </button>
  );
}
