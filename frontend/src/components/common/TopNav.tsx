"use client";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";

export default function TopNav() {
  const { logout } = useAuth();
  return (
    <header className="sticky top-0 z-40 border-b bg-background/80 backdrop-blur">
      <nav className="container mx-auto flex items-center justify-between py-3 px-4">
        <div className="flex items-center gap-4 text-sm">
          <Link href="/dashboard" className="font-semibold">FightIQ</Link>
          <Link href="/workouts" className="hover:underline">Workouts</Link>
          <Link href="/recovery" className="hover:underline">Recovery</Link>
          <Link href="/checkins" className="hover:underline">Check-ins</Link>
        </div>

        <div className="flex items-center gap-2">
          <Link href="/coach">
            <Button variant="default" size="sm">Coach Chat</Button>
          </Link>
          <Link href="/settings">
            <Button variant="outline" size="sm">Settings</Button>
          </Link>
          <Button variant="secondary" onClick={logout}>Logout</Button>
        </div>
      </nav>
    </header>
  );
}
