"use client";
import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  ClipboardCheck,
  ClipboardList,
  CalendarDays,
  TrendingUp,
  Settings,
  Layers,
  Grid2X2,
  ListChecks,
  UserCircle2,
} from "lucide-react";
import type { Dict, Lang } from "@/app/i18n/types";
import {
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuItem,
  SidebarMenuButton,
  SidebarTrigger,
  Sidebar,
} from "@/components/ui/sidebar/sidebar";
import { IconInnerShadowTop, IconLogout } from "@tabler/icons-react";
import { logoutClient } from "@/lib/api/client/auth.client";


type PlannerSidebarProps = {
  dict: Dict;
  lang: Lang;
};

export function PlannerSidebar({ dict, lang, ...props }: PlannerSidebarProps & React.ComponentProps<typeof Sidebar>) {
  const pathname = usePathname();
  const router = useRouter();
  const [isLoggingOut, setIsLoggingOut] = React.useState(false);
  const items = [
    { key: "dashboard", href: `/${lang}/planner/dashboard`, icon: LayoutDashboard },
    { key: "planner", href: `/${lang}/planner/plan`, icon: ClipboardList },
    { key: "specialization", href: `/${lang}/planner/specialization`, icon: Layers },
    { key: "supplementary", href: `/${lang}/planner/supplementary`, icon: Grid2X2 },
    { key: "compulsory", href: `/${lang}/planner/compulsory`, icon: ListChecks },
    { key: "progress", href: `/${lang}/planner/progress`, icon: TrendingUp },
    { key: "calendar", href: `/${lang}/planner/calendar`, icon: CalendarDays },
    { key: "exams", href: `/${lang}/planner/exams`, icon: ClipboardCheck },
    { key: "settings", href: `/${lang}/planner/settings`, icon: Settings },
    { key: "profile", href: `/${lang}/planner/profile`, icon: UserCircle2 },
  ] as const;

  const handleLogout = React.useCallback(async () => {
    if (isLoggingOut) return;
    setIsLoggingOut(true);
    try {
      await logoutClient();
    } finally {
      router.replace(`/${lang}/login`);
    }
  }, [isLoggingOut, lang, router]);

  return (
    <Sidebar variant="floating" collapsible="icon" className="dark" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              asChild
              className="data-[slot=sidebar-menu-button]:!p-1.5"
            >
              <a href={`/${lang}/planner/dashboard`}>
                <IconInnerShadowTop className="!size-5" />
                <span className="text-base font-semibold">
                  {dict.planner.title}
                </span>
              </a>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>{dict.planner.sidebar.title}</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {items.map((item) => {
                const isActive = pathname === item.href;
                const Icon = item.icon;
                return (
                  <SidebarMenuItem key={item.key}>
                    <SidebarMenuButton
                      asChild
                      isActive={isActive}
                      tooltip={dict.planner.sidebar.items[item.key]}
                    >
                      <Link href={item.href}>
                        <Icon className="size-4" />
                        {dict.planner.sidebar.items[item.key]}
                      </Link>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              type="button"
              onClick={handleLogout}
              disabled={isLoggingOut}
              tooltip={dict.planner.sidebar.logout}
            >
              <IconLogout />
              <span>{dict.planner.sidebar.logout}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </Sidebar>
  );
}
