"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { signIn, signOut, useSession } from "next-auth/react";
import {
  Binary,
  Download,
  History,
  LayoutDashboard,
  Settings,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import { riskScore, type ScanResponse, type TimelineEvent } from "@/lib/api";
import { useScan } from "@/components/console/scan-provider";

const navItems = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/reports", label: "Reports", icon: Download },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function ConsoleShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { stagedFile, result } = useScan();
  const { data: session, status } = useSession();
  return (
    <main className="min-h-screen p-4 lg:p-6">
      <div className="mx-auto grid max-w-[1540px] min-w-0 gap-4 lg:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="hud-panel rounded-lg p-4 lg:sticky lg:top-6 lg:h-[calc(100vh-3rem)]">
          <div className="mb-5 border-b border-cyan-300/15 pb-4">
            <Badge variant="outline" className="mb-3 font-mono text-cyan-100">PIOMDF</Badge>
            <div className="text-2xl font-black text-cyan-50">Analysis Console</div>
            <div className="mt-1 font-mono text-[11px] uppercase text-cyan-100/45">malware review workspace</div>
          </div>
          <nav className="space-y-2">
            {navItems.map(({ href, label, icon: Icon }) => {
              const active = pathname === href;
              return (
                <Link
                  key={href}
                  href={href}
                  className={cn(
                    "group flex w-full items-center gap-3 rounded-md border border-cyan-300/10 bg-cyan-950/10 px-3 py-3 text-left font-mono text-xs uppercase text-cyan-100/70 transition hover:border-cyan-200/40 hover:bg-cyan-400/10 hover:text-cyan-50",
                    active && "border-cyan-200/50 bg-cyan-300/15 text-cyan-50 shadow-[0_0_24px_rgba(34,211,238,.10)]",
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
          </nav>
          <div className="mt-5 rounded-lg border border-cyan-300/10 bg-black/30 p-3">
            <div className="hud-title">current file</div>
            <div className="text-safe mt-2 font-mono text-xs leading-5 text-cyan-100/70">{result?.scan.filename || stagedFile?.name || "none selected"}</div>
          </div>
          <div className="mt-3 rounded-lg border border-cyan-300/10 bg-black/30 p-3">
            <div className="hud-title">operator</div>
            <div className="text-safe mt-2 font-mono text-xs leading-5 text-cyan-100/70">
              {session?.user?.email || session?.user?.name || (status === "loading" ? "checking session" : "not signed in")}
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="mt-3 w-full font-mono text-[10px] uppercase"
              onClick={() => (session ? signOut({ callbackUrl: "/signin" }) : signIn("github"))}
            >
              {session ? "Sign Out" : "Sign In"}
            </Button>
          </div>
        </aside>
        <section className="min-w-0 space-y-4">{children}</section>
      </div>
    </main>
  );
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: React.ReactNode }) {
  return (
    <header className="hud-panel overflow-hidden rounded-lg p-5 grid-shell">
      <div className="scanline" />
      <div className="relative z-10 flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div>
          <div className="font-mono text-xs uppercase text-cyan-100/60">Malware analysis workspace</div>
          <h1 className="mt-2 text-4xl font-black text-cyan-50 xl:text-6xl">{title}</h1>
          <p className="mt-3 max-w-3xl text-sm text-cyan-100/60">{subtitle}</p>
        </div>
        {action}
      </div>
    </header>
  );
}

export function HudPanel({ title, action, className, children }: { title: string; action?: string; className?: string; children: React.ReactNode }) {
  return (
    <section className={cn("hud-panel rounded-lg p-4", className)}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="hud-title">{title}</div>
        {action ? <Badge variant="outline" className="font-mono text-[10px] text-cyan-100">{action}</Badge> : null}
      </div>
      {children}
    </section>
  );
}

export function MetricTile({ label, value, tone = "cyan" }: { label: string; value: string; tone?: "cyan" | "red" | "amber" | "violet" }) {
  const toneClass = {
    cyan: "text-cyan-100",
    red: "text-rose-200",
    amber: "text-amber-100",
    violet: "text-violet-100",
  }[tone];
  return (
    <div className="hud-panel min-w-0 rounded-lg p-3">
      <div className="font-mono text-[10px] uppercase text-cyan-100/55">{label}</div>
      <div className={cn("text-safe mt-2 text-2xl font-black leading-tight", toneClass)}>{value}</div>
    </div>
  );
}

export function SignalBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between font-mono text-xs text-cyan-100/70">
        <span>{label}</span>
        <span>{Math.round(value)}%</span>
      </div>
      <Progress value={value} className="h-2 bg-cyan-950/70" />
    </div>
  );
}

export function MiniChart({ values }: { values: number[] }) {
  const points = values.map((value, index) => `${(index / Math.max(values.length - 1, 1)) * 100},${100 - value}`).join(" ");
  return (
    <svg viewBox="0 0 100 100" className="h-24 w-full overflow-visible">
      <polyline fill="none" stroke="rgba(125,249,219,.28)" strokeWidth="1" points="0,80 100,80" />
      <polyline fill="none" stroke="#67e8f9" strokeWidth="2.4" points={points} />
      {values.map((value, index) => (
        <circle key={`${value}-${index}`} cx={(index / Math.max(values.length - 1, 1)) * 100} cy={100 - value} r="2" fill="#facc15" />
      ))}
    </svg>
  );
}

export function Timeline({ events }: { events: TimelineEvent[] }) {
  const stateClass = {
    ok: {
      node: "border-cyan-200/80 bg-cyan-300/15 text-cyan-50",
      card: "border-cyan-300/20",
      pulse: "bg-cyan-200",
    },
    warn: {
      node: "border-amber-200/85 bg-amber-300/15 text-amber-50",
      card: "border-amber-300/35",
      pulse: "bg-amber-200",
    },
    fail: {
      node: "border-rose-200/85 bg-rose-400/15 text-rose-50",
      card: "border-rose-300/40",
      pulse: "bg-rose-200",
    },
  } as const;

  return (
    <div className="timeline-rail space-y-4">
      {events.map((event, index) => {
        const tone = stateClass[event.state];
        return (
          <div key={`${event.title}-${index}`} className="relative grid min-w-0 grid-cols-[2rem_1fr] gap-3 md:grid-cols-[7rem_2.5rem_1fr] md:gap-4">
            <div className="hidden pt-2 text-right font-mono text-[10px] uppercase tracking-[0.18em] text-cyan-100/45 md:block">
              <div>{String(index + 1).padStart(2, "0")}</div>
              <div className="mt-1 text-cyan-100/65">{event.status}</div>
            </div>
            <div className="relative z-10 flex justify-center pt-1">
              <div className={cn("timeline-node flex h-8 w-8 items-center justify-center rounded-full border font-mono text-[10px] font-bold", tone.node)}>
                <span className={cn("absolute h-2 w-2 animate-ping rounded-full opacity-50", tone.pulse)} />
                <span className="relative">{String(index + 1).padStart(2, "0")}</span>
              </div>
            </div>
            <div className={cn("hud-panel min-w-0 overflow-hidden rounded-lg p-4", tone.card)}>
              <div className="flex min-w-0 flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0">
                  <div className="md:hidden font-mono text-[10px] uppercase tracking-[0.16em] text-cyan-100/55">
                    {String(index + 1).padStart(2, "0")} // {event.status}
                  </div>
                  <h3 className="text-safe text-base font-black text-cyan-50">{event.title}</h3>
                </div>
                <Badge variant={event.state === "warn" ? "warning" : event.state === "fail" ? "danger" : "outline"} className="w-fit shrink-0 font-mono text-[10px]">
                  {event.channel}
                </Badge>
              </div>
              <p className="text-safe mt-3 text-xs leading-5 text-cyan-100/62">{event.detail}</p>
              <div className="mt-4 h-px bg-gradient-to-r from-cyan-200/40 via-cyan-200/5 to-transparent" />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function RadialCore({ result }: { result: ScanResponse | null }) {
  return (
    <div className="relative mx-auto flex aspect-square max-h-[360px] min-h-[280px] items-center justify-center rounded-full">
      <div className="absolute inset-7 rounded-full radial-hud opacity-90" />
      <div className="absolute inset-16 rounded-full border border-cyan-200/20" />
      <div className="absolute inset-24 rounded-full border border-amber-200/20" />
      <div className="absolute h-[72%] w-px rotate-45 bg-cyan-200/20" />
      <div className="absolute h-[72%] w-px -rotate-45 bg-cyan-200/20" />
      <div className="relative z-10 rounded-full border border-cyan-200/35 bg-black/80 px-7 py-6 text-center shadow-[0_0_60px_rgba(34,211,238,.20)]">
        <div className="font-mono text-[10px] uppercase text-cyan-100/60">sync</div>
        <div className="text-4xl font-black text-cyan-50">{riskScore(result)}</div>
        <div className="font-mono text-[10px] uppercase text-amber-100/75">risk index</div>
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon = Binary, title, detail }: { icon?: React.ElementType; title: string; detail: string }) {
  return (
    <Card className="min-h-[320px] border-cyan-400/20 bg-black/35 grid-shell">
      <CardContent className="flex min-h-[320px] items-center justify-center p-8 text-center">
        <div>
          <Icon className="mx-auto mb-4 h-16 w-16 text-cyan-200/70" />
          <h2 className="text-2xl font-black text-cyan-50">{title}</h2>
          <p className="mt-2 max-w-xl text-sm text-cyan-100/50">{detail}</p>
        </div>
      </CardContent>
    </Card>
  );
}
