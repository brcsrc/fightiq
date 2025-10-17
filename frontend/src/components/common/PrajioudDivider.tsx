"use client";
import React from "react";
export default function PrajioudDivider({ className = "" }: { className?: string }) {
  return (
    <div
      className={`h-[6px] w-32 rounded-full ${className}`}
      style={{
        background:
          "linear-gradient(90deg,#A51931 0 25%,#FFFFFF 25% 40%,#2D2A4A 40% 60%,#FFFFFF 60% 75%,#A51931 75% 100%)",
      }}
    />
  );
}

