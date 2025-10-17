"use client";
import React from "react";
export default function RingCard({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`relative ${className}`}>
      <span className="pointer-events-none absolute -top-6 -left-6 h-24 w-24 rounded-full blur-2xl opacity-20"
            style={{ background: "radial-gradient(60% 60% at 50% 50%, #A51931 0%, rgba(165,25,49,0) 70%)" }} />
      <span className="pointer-events-none absolute -bottom-6 -right-6 h-24 w-24 rounded-full blur-2xl opacity-20"
            style={{ background: "radial-gradient(60% 60% at 50% 50%, #2D2A4A 0%, rgba(45,42,74,0) 70%)" }} />
      {children}
    </div>
  );
}
