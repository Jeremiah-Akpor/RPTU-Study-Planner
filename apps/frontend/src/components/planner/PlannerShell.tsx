"use client";
import React from "react";
import { usePathname } from "next/navigation";
import { PlasmaBackground } from "@/components/backgrounds/PlasmaBackground";
import { LangSwitcher } from "@/components/ui/language-switcher/langSwitcher";
import { PlannerSidebar } from "@/components/planner/PlannerSidebar";
import type { Dict, Lang } from "@/app/i18n/types";
import { languages } from "@/app/i18n/types";
import { PanelLeftIcon } from "lucide-react";
import {
  SidebarInset,
  SidebarProvider,
  useSidebar,
} from "@/components/ui/sidebar/sidebar";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { useIsMobile } from "@/hooks/use-mobile";

type PlannerShellProps = {
  dict: Dict;
  lang: Lang;
  children: React.ReactNode;
  usePlasma?: boolean;
};

export function PlannerShell({
  dict,
  lang,
  children,
  usePlasma = true,
}: PlannerShellProps) {
  const pathname = usePathname() ?? `/${lang}/planner/dashboard`;
  const customPath = pathname.replace(/^\/(en|de)\//, "");
  const rawPageKey = customPath.startsWith("planner/")
    ? customPath.split("/")[1]
    : "dashboard";
  const pageKey =
    {
      plan: "planner",
      dashboard: "dashboard",
      specialization: "specialization",
      supplementary: "supplementary",
      compulsory: "compulsory",
      progress: "progress",
      calendar: "calendar",
      exams: "exams",
      settings: "settings",
      profile: "profile",
    }[rawPageKey] ?? "dashboard";
  const pageLabel =
    dict.planner.sidebar.items[
      pageKey as keyof typeof dict.planner.sidebar.items
    ] ?? dict.planner.title;
  const isMobile = useIsMobile();
  const [open, setOpen] = React.useState(false);


  const content = (
    <SidebarProvider
      defaultOpen={false}
      open={open}
      onOpenChange={setOpen}
      className="dark"
    >
      <PlannerSidebar dict={dict} lang={lang} className="flex" />
      <SidebarInset className=" dark bg-transparent md:shadow-none">
        <header className="relative flex h-16 shrink-0 items-center transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-12">
          <div className="mx-auto flex w-full max-w-[72rem] items-center gap-2 px-4">
            <SidebarToggleButton
              dict={dict}
              className="-ml-1 bg-black/40 text-white/90 hover:bg-black/55 md:peer-data-[state=collapsed]:absolute md:peer-data-[state=collapsed]:left-1 md:peer-data-[state=collapsed]:top-1/2 md:peer-data-[state=collapsed]:-translate-y-1/2 md:peer-data-[state=collapsed]:bg-black/70 md:peer-data-[state=collapsed]:shadow-md"
            />
            <Separator
              orientation="vertical"
              className="mr-2 data-[orientation=vertical]:h-4"
            />
            <Breadcrumb>
              <BreadcrumbList>
                <BreadcrumbItem className="hidden md:block">
                  <BreadcrumbLink href={`/${lang}/planner/dashboard`}>
                    {dict.planner.title}
                  </BreadcrumbLink>
                </BreadcrumbItem>
                <BreadcrumbSeparator className="hidden md:block" />
                <BreadcrumbItem>
                  <BreadcrumbPage>{pageLabel}</BreadcrumbPage>
                </BreadcrumbItem>
              </BreadcrumbList>
            </Breadcrumb>
          </div>
          <div className="absolute right-4">
            <LangSwitcher
              lang={lang}
              languages={languages}
              useCustomPath={true}
              customPath={customPath}
            />
          </div>
        </header>
        <div className="flex items-center justify-center px-4 pb-10">
          <div className="w-full max-w-[72rem]">{children}</div>
        </div>
      </SidebarInset>
    </SidebarProvider>
  );

  if (!usePlasma || isMobile) {
    return (
      <div className="relative min-h-screen bg-background">
        <div
          className={`fixed inset-0 ${
            isMobile
              ? "bg-[radial-gradient(120%_120%_at_50%_0%,#0f1d2d_0%,#050b16_55%,#04060c_100%)]"
              : "bg-[url('/suit.webp')] bg-cover bg-center blur-sm scale-105"
          }`}
        />
        <div className="fixed inset-0 bg-black/55" />
        <div className="relative">{content}</div>
      </div>
    );
  }

  return <PlasmaBackground disableOnMobile>{content}</PlasmaBackground>;
}

function SidebarToggleButton({
  className,
  dict,
}: {
  className?: string;
  dict: Dict;
}) {
  const { open, toggleSidebar } = useSidebar();
  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      onClick={toggleSidebar}
      className={`gap-2 ${className ?? ""}`}
    >
      <PanelLeftIcon className="size-4" />
      <span className="hidden md:inline">
        {open
          ? dict.planner.sidebar.triggerClose
          : dict.planner.sidebar.triggerOpen}
      </span>
    </Button>
  );
}
