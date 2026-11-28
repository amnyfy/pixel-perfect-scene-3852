import { useState, type ReactNode } from "react";
import { Link, useRouterState } from "@tanstack/react-router";
import {
  Activity, ArrowLeft, Bell, BriefcaseBusiness, CalendarDays, ChartNoAxesCombined,
  ChevronLeft, ChevronRight, CircleUserRound, ClipboardList, LayoutDashboard,
  LogOut, Menu, Settings, ShieldCheck, Sparkles, X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { cn } from "@/lib/utils";

const candidateNavigation = [
  { label: "Overview", to: "/dashboard", icon: LayoutDashboard },
  { label: "Schedule interview", to: "/schedule", icon: CalendarDays },
  { label: "My interviews", to: "/interviews", icon: BriefcaseBusiness },
  { label: "Interview history", to: "/history", icon: ClipboardList },
  { label: "Performance reports", to: "/history", icon: ChartNoAxesCombined },
  { label: "Profile", to: "/profile", icon: CircleUserRound },
  { label: "Settings", to: "/settings", icon: Settings },
] as const;

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, ready } = useAuth();
  if (!ready) return <div className="grid min-h-screen place-items-center bg-background"><div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-r-transparent" aria-label="Loading" /></div>;
  if (!user) {
    return (
      <main className="grid min-h-screen place-items-center bg-muted/40 px-5">
        <section className="w-full max-w-md border border-border bg-card p-8 text-center shadow-sm">
          <div className="mx-auto grid size-12 place-items-center rounded-lg bg-primary/10 text-primary"><ShieldCheck className="size-6" /></div>
          <h1 className="mt-5 text-2xl font-semibold tracking-normal">Sign in to continue</h1>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">Your interview workspace is ready when you are.</p>
          <Button asChild className="mt-6 w-full"><Link to="/login">Continue to sign in</Link></Button>
          <p className="mt-4 text-xs text-muted-foreground">Demonstration account · No real account is created</p>
        </section>
      </main>
    );
  }
  return <>{children}</>;
}

interface AppShellProps {
  children: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
  admin?: boolean;
}

export function AppShell({ children, title, description, action, admin = false }: AppShellProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const currentPath = useRouterState({ select: (router) => router.location.pathname });
  const { user, logout } = useAuth();
  const navigation = admin
    ? [
        { label: "Overview", to: "/admin", icon: LayoutDashboard },
        { label: "Candidate view", to: "/dashboard", icon: ArrowLeft },
      ] as const
    : candidateNavigation;

  const sidebar = (
    <aside className={cn("flex h-full flex-col border-r border-border bg-sidebar text-sidebar-foreground transition-[width] duration-200", collapsed ? "w-[76px]" : "w-[248px]", mobileOpen && "w-[264px]")}>
      <div className={cn("flex h-[72px] items-center border-b border-sidebar-border px-5", collapsed && !mobileOpen && "justify-center px-2")}>
        <Link to="/" className="flex min-w-0 items-center gap-3" aria-label="InterviewAI home">
          <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-primary text-primary-foreground"><Sparkles className="size-[18px]" /></span>
          {(!collapsed || mobileOpen) && <span className="truncate text-[15px] font-semibold tracking-normal">Interview<span className="text-primary">AI</span></span>}
        </Link>
        <Button type="button" variant="ghost" size="icon" className="ml-auto hidden size-8 text-muted-foreground lg:inline-flex" onClick={() => setCollapsed((value) => !value)} title={collapsed ? "Expand navigation" : "Collapse navigation"} aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}>
          {collapsed ? <ChevronRight className="size-4" /> : <ChevronLeft className="size-4" />}
        </Button>
        {mobileOpen && <Button type="button" variant="ghost" size="icon" className="ml-auto size-8 lg:hidden" onClick={() => setMobileOpen(false)} aria-label="Close navigation"><X className="size-4" /></Button>}
      </div>
      <div className="px-3 pt-6">
        {(!collapsed || mobileOpen) && <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.12em] text-muted-foreground">Workspace</p>}
        <nav aria-label="Main navigation" className="space-y-1">
          {navigation.map(({ label, to, icon: Icon }) => {
            const active = (label !== "Performance reports" && currentPath === to) || (label === "Performance reports" && currentPath.startsWith("/reports/"));
            return (
              <Link key={label} to={to} onClick={() => setMobileOpen(false)} title={collapsed && !mobileOpen ? label : undefined} className={cn("flex h-10 items-center gap-3 rounded-md px-3 text-[13px] font-medium transition-colors", active ? "bg-sidebar-accent text-sidebar-accent-foreground" : "text-muted-foreground hover:bg-sidebar-accent/70 hover:text-foreground", collapsed && !mobileOpen && "justify-center px-0")}>
                <Icon className="size-[17px] shrink-0" />
                {(!collapsed || mobileOpen) && <span className="truncate">{label}</span>}
                {active && <span className="ml-auto h-5 w-0.5 rounded-full bg-primary" />}
              </Link>
            );
          })}
        </nav>
      </div>
      {!admin && <div className="mt-auto px-3 pb-4">
        {(!collapsed || mobileOpen) && <div className="mb-4 border border-sidebar-border bg-sidebar-accent/50 p-3">
          <div className="flex items-center gap-2 text-xs font-semibold"><Activity className="size-3.5 text-success" /> Demo workspace</div>
          <p className="mt-1.5 text-[11px] leading-4 text-muted-foreground">Practice freely with sample interviews and reports.</p>
        </div>}
        <div className={cn("flex items-center gap-3 border-t border-sidebar-border px-2 pt-4", collapsed && !mobileOpen && "justify-center px-0")}>
          <div className="grid size-9 shrink-0 place-items-center rounded-full bg-secondary text-xs font-semibold text-secondary-foreground">{user?.name.split(" ").map((part) => part[0]).slice(0, 2).join("") || "AM"}</div>
          {(!collapsed || mobileOpen) && <>
            <div className="min-w-0 flex-1"><p className="truncate text-xs font-semibold">{user?.name ?? "Candidate"}</p><p className="truncate text-[11px] text-muted-foreground">Candidate account</p></div>
            <Button variant="ghost" size="icon" className="size-8 text-muted-foreground" onClick={logout} title="Sign out" aria-label="Sign out"><LogOut className="size-4" /></Button>
          </>}
        </div>
      </div>}
    </aside>
  );

  return (
    <RequireAuth>
      <div className="min-h-screen bg-background text-foreground">
        <div className="fixed inset-y-0 left-0 z-30 hidden lg:block">{sidebar}</div>
        {mobileOpen && <div className="fixed inset-0 z-40 bg-foreground/20 lg:hidden" onClick={() => setMobileOpen(false)} aria-hidden="true"><div className="h-full w-[264px]" onClick={(event) => event.stopPropagation()}>{sidebar}</div></div>}
        <div className={cn("min-h-screen transition-[margin] duration-200", collapsed ? "lg:ml-[76px]" : "lg:ml-[248px]")}>
          <header className="sticky top-0 z-20 flex h-[64px] items-center justify-between border-b border-border bg-background/95 px-4 backdrop-blur-sm sm:px-7">
            <div className="flex min-w-0 items-center gap-3">
              <Button variant="ghost" size="icon" className="size-9 lg:hidden" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu className="size-5" /></Button>
              <div className="min-w-0"><p className="truncate text-sm font-semibold">{title}</p>{description && <p className="hidden truncate text-xs text-muted-foreground sm:block">{description}</p>}</div>
            </div>
            <div className="flex items-center gap-2">
              {action}
              <Button variant="ghost" size="icon" className="size-9" aria-label="Notifications" title="Notifications"><Bell className="size-[17px]" /></Button>
              <div className="ml-1 hidden size-8 place-items-center rounded-full bg-secondary text-[11px] font-semibold text-secondary-foreground sm:grid">{user?.name.split(" ").map((part) => part[0]).slice(0, 2).join("") || "AM"}</div>
            </div>
          </header>
          <main className="mx-auto w-full max-w-[1440px] px-4 py-7 sm:px-7 sm:py-8">{children}</main>
        </div>
      </div>
    </RequireAuth>
  );
}

export function PageTitle({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div><h1 className="text-2xl font-semibold tracking-normal sm:text-[28px]">{title}</h1>{description && <p className="mt-1.5 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p>}</div>{action}</div>;
}