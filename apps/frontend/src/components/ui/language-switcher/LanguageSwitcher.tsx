"use client";

import * as React from "react";
import { Globe } from "lucide-react";


import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

import { Button } from "@/components/ui/button/button";

export type Language = { code: string; label: string };

export type LanguageSwitcherProps = {
  languages: Language[];
  value: string;
  onChange?: (next: string) => void;
  align?: "start" | "end";
  variant?: "ghost" | "outline" | "default";
  className?: string;
};

export function LanguageSwitcher({
  languages = [],
  value,
  onChange,
  align = "end",
  variant = "outline",
  className,
}: LanguageSwitcherProps) {
  // Svelte version: if value === '' pick first language
  const safeValue = value || (languages[0]?.code ?? "");
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <Button
        variant={variant}
        size="icon"
        className={className}
        aria-label="Change language"
      >
        <Globe className="h-4 w-4" />
        <span className="sr-only">Change language</span>
      </Button>
    );
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant={variant}
          size="icon"
          className={className}
          aria-label="Change language"
        >
          <Globe className="h-4 w-4" />
          <span className="sr-only">Change language</span>
        </Button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align={align}>
        <DropdownMenuRadioGroup
          value={safeValue}
          onValueChange={(next: string) => onChange?.(next)}
        >
          {languages.map((language) => (
            <DropdownMenuRadioItem key={language.code} value={language.code}>
              {language.label}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
