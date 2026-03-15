"use client";

import * as React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

let clientSingleton: QueryClient | null = null;

function makeClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        refetchOnWindowFocus: false,
        retry: 0,
        staleTime: 30_000,
      },
      mutations: { retry: 0 },
    },
  });
}

export function Providers({ children }: { children: React.ReactNode }) {
  if (typeof window !== "undefined" && !clientSingleton) {
    clientSingleton = makeClient();
  }

  const client = typeof window === "undefined" ? makeClient() : clientSingleton!;

  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
