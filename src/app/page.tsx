// app/page.tsx
"use client";

import React from "react";
import Image from "next/image";

function Container({ children }: { children: React.ReactNode }) {
  return <div className="mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8">{children}</div>;
}

function Button({ href = "#", children }: { href?: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex items-center justify-center rounded-2xl px-5 py-3 text-sm font-semibold shadow-sm transition
                 hover:shadow-lg md:text-base
                 bg-[var(--brand-blue)] text-white hover:brightness-110"
    >
      {children}
    </a>
  );
}

function GhostButton({ href = "#", children }: { href?: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      className="inline-flex items-center justify-center rounded-2xl border px-5 py-3 text-sm font-semibold transition
                 md:text-base border-border hover:bg-[color:var(--brand-blue)]/10"
    >
      {children}
    </a>
  );
}

// --- How it works content ---
const HOW_STEPS = [
  {
    title: "Connect Strava",
    body: "Link Strava once. We auto-import your sessions with route and heart-rate data.",
  },
  {
    title: "Log or sync workouts",
    body: "Sync from Strava or add a quick manual session—type, time, distance, calories, notes. Edit anytime.",
  },
  {
    title: "See recovery & load",
    body: "Get a daily score that blends recent training vs your normal week and your check-in. See effort time from easy (1) to hard (5) and trends.",
  },
  {
    title: "Plan tomorrow",
    body: "The console uses your recovery and load scores to suggest tomorrow’s plan: push, focus on technique/controlled volume, or prioritize recovery.",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-screen">
      {/* ==== NAV ==== */}
      <header className="sticky top-0 z-40 backdrop-blur supports-[backdrop-filter]:bg-background/70 border-b border-border">
        <Container>
          <div className="flex h-16 items-center justify-between">
            <a href="/" className="flex items-center gap-3">
              <Image src="/FightIQ Icon.png" alt="FightIQ Logo" width={44} height={44} className="rounded-md" />
              <span className="text-lg font-bold tracking-tight">FightIQ</span>
            </a>
            <div className="flex items-center gap-3">
              <GhostButton href="/login">Sign in</GhostButton>
              <Button href="/signup">Sign up</Button>
            </div>
          </div>
        </Container>
      </header>

      {/* ==== HERO ==== */}
      <section className="relative overflow-hidden">
        {/* Thai flag glow (blurred, animated) */}
        <div className="pointer-events-none absolute inset-0 -z-10 opacity-[0.55]" aria-hidden>
          {/* red band */}
          <div
            className="absolute -top-24 -left-20 h-[48rem] w-[48rem] rounded-full blur-3xl
                       bg-[radial-gradient(circle_at_30%_30%,_var(--brand-red),_transparent_60%)] animate-bg-pan"
          />
          {/* blue core */}
          <div
            className="absolute -top-32 right-1/3 h-[56rem] w-[56rem] rounded-full blur-3xl
                       bg-[radial-gradient(circle_at_50%_40%,_var(--brand-blue),_transparent_55%)] animate-bg-pan"
          />
          {/* red band */}
          <div
            className="absolute top-[35%] -right-24 h-[52rem] w-[52rem] rounded-full blur-3xl
                       bg-[radial-gradient(circle_at_70%_60%,_var(--brand-red),_transparent_60%)] animate-bg-pan"
          />
        </div>

        {/* faint grid texture */}
        <div className="absolute inset-0 text-foreground/30 bg-grid mask-radial -z-10" />

        <Container>
          <div className="grid items-center gap-10 py-16 md:grid-cols-2 md:py-24">
            {/* Left column */}
            <div>
              <h1 className="text-5xl font-extrabold leading-tight text-left">
              Built in the gym. <span className="ml-2">🔥</span>
              <br />
              <span
                className="text-transparent bg-clip-text animate-bg-pan
                          bg-[linear-gradient(90deg,_var(--brand-red),_var(--brand-blue),_var(--brand-white),_var(--brand-red))]"
              >
                Proven in the ring.
              </span>
              <span className="ml-2">🥊</span>
            </h1>


              <p className="mt-5 text-lg text-black/70 dark:text-white/70 max-w-xl">
                Track the fightcamp grind and manage recovery so you perform when it matters. Join us and let&apos;s raise that FightIQ.
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <Button href="/signup">Create Account</Button>
                <GhostButton href="/login">Sign in</GhostButton>
              </div>

              <div className="mt-6 flex items-center gap-4 text-sm text-black/60 dark:text-white/60">
                <div className="flex -space-x-3">
                  <Image
                    src="/avatars/fighter1.jpg"
                    alt="Fighter 1"
                    width={32}
                    height={32}
                    className="h-8 w-8 rounded-full ring-2 ring-background object-cover"
                  />
                  <Image
                    src="/avatars/fighter2.jpg"
                    alt="Fighter 2"
                    width={32}
                    height={32}
                    className="h-8 w-8 rounded-full ring-2 ring-background object-cover"
                  />
                  <Image
                    src="/avatars/fighter3.jpg"
                    alt="Fighter 3"
                    width={32}
                    height={32}
                    className="h-8 w-8 rounded-full ring-2 ring-background object-cover"
                  />
                </div>
                <span>Trusted by fighters &amp; coaches</span>
              </div>
            </div>

            {/* Right column – floating screenshot with glow ring */}
            <div className="relative">
              <div
                className="absolute inset-0 -z-10 rounded-[2rem] blur-2xl opacity-70
                            bg-[conic-gradient(from_180deg_at_50%_50%,_var(--brand-blue),_var(--brand-red),_var(--brand-blue))]"
              />
              <div className="relative overflow-hidden rounded-3xl border border-border bg-card shadow-xl animate-float">
                <Image
                  src="/recovery-dashboard.png"
                  alt="FightIQ dashboard — recovery and loads"
                  width={1163}
                  height={552}
                  priority
                  className="w-full h-auto"
                />
              </div>
            </div>
          </div>
        </Container>
      </section>

      {/* ==== FEATURES ==== */}
      <section className="py-14 md:py-20">
        <Container>
          <div className="mb-8 text-center">
            <p className="mb-2 text-xs font-bold uppercase tracking-widest text-foreground/60">Features</p>
            <h2 className="text-2xl font-bold sm:text-3xl md:text-4xl">Everything you need to train on the edge — safely</h2>
            <p className="mt-3 text-foreground/70 max-w-2xl mx-auto">Built for fighters. Clean, actionable, and fast.</p>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { title: "Recovery Score", desc: "Daily score with condition tags like ‘High acute load’ or ‘Stress high’.", icon: "💠" },
              { title: "Load Cards", desc: "Today, Acute (3-day), Chronic (7-day), plus Base vs Mod.", icon: "📈" },
              { title: "Zone Mix", desc: "Yesterday’s Z1–Z5 minutes & percentages at a glance.", icon: "🫀" },
              { title: "Trends", desc: "28-day recovery trend + stacked zone time chart.", icon: "📊" },
              { title: "Streams", desc: "Route, HR, cadence visualized beautifully.", icon: "🗺️" },
              { title: "Manual + Strava", desc: "Mix synced and manual workouts seamlessly.", icon: "🔁" },
              { title: "Type Override", desc: "Lock the correct session type when needed.", icon: "🔒" },
              { title: "Fast UI", desc: "Optimized queries & lightweight charts.", icon: "⚡" },
            ].map((f) => (
              <div
                key={f.title}
                className="group relative overflow-hidden rounded-3xl border border-border bg-card p-6 shadow-sm
                           transition hover:shadow-lg"
              >
                {/* glow border on hover */}
                <div
                  className="pointer-events-none absolute inset-0 opacity-0 group-hover:opacity-100 transition
                              bg-[conic-gradient(from_180deg_at_50%_50%,_var(--brand-blue),_transparent_30%,_var(--brand-red),_transparent_60%)]"
                />
                <div className="relative">
                  <div
                    className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-2xl
                                bg-[var(--brand-blue)]/15 text-xl"
                  >
                    {f.icon}
                  </div>
                  <h3 className="text-lg font-semibold">{f.title}</h3>
                  <p className="mt-2 text-sm text-foreground/70">{f.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* ==== HOW IT WORKS ==== */}
      <section className="py-16 md:py-24 bg-secondary/40">
        <Container>
          <div className="mb-10 text-center">
            <h2 className="text-2xl font-bold sm:text-3xl md:text-4xl">How it works</h2>
            <p className="mt-3 text-foreground/70">Plug in, train, review, and adjust. Simple.</p>
          </div>

          <ol className="grid gap-6 md:grid-cols-4">
            {HOW_STEPS.map((step, i) => (
              <li key={step.title} className="rounded-3xl border border-border bg-card p-6">
                <div
                  className="mb-3 inline-flex h-9 w-9 items-center justify-center rounded-xl
                              bg-[var(--brand-blue)] text-white text-sm font-bold"
                >
                  {i + 1}
                </div>
                <h4 className="font-semibold">{step.title}</h4>
                <p className="mt-2 text-sm text-foreground/70">{step.body}</p>
              </li>
            ))}
          </ol>
        </Container>
      </section>

      {/* ==== FOOTER ==== */}
      <footer className="border-t border-border py-10">
        <Container>
          <div className="flex flex-col items-center justify-between gap-4 text-sm text-foreground/60 md:flex-row">
            <div className="flex items-center gap-2">
              <Image src="/FightIQ Icon.png" alt="FightIQ Logo" width={36} height={36} className="rounded" />
              <span className="font-semibold">FightIQ</span>
            </div>
            <p>© {new Date().getFullYear()} FightIQ. All rights reserved.</p>
          </div>
        </Container>
      </footer>
    </main>
  );
}
