"use client";

type Level = "subtle" | "medium" | "loud";

export default function AppBackdrop({ level = "subtle" }: { level?: Level }) {
  const blur = level === "loud" ? "blur-3xl" : level === "medium" ? "blur-2xl" : "blur-xl";
  const opacity =
    level === "loud" ? "opacity-70" : level === "medium" ? "opacity-55" : "opacity-40";

  return (
    <div className={`pointer-events-none fixed inset-0 -z-10 ${opacity}`}>
      {/* soft Thai red/blue blobs */}
      <div
        className={`absolute -top-28 -left-24 h-[46rem] w-[46rem] rounded-full ${blur}
        bg-[radial-gradient(circle_at_30%_30%,_var(--brand-red),_transparent_60%)]
        animate-bg-pan`}
      />
      <div
        className={`absolute -top-36 right-1/3 h-[54rem] w-[54rem] rounded-full ${blur}
        bg-[radial-gradient(circle_at_55%_45%,_var(--brand-blue),_transparent_55%)]
        animate-bg-pan`}
      />
      <div
        className={`absolute top-[35%] -right-24 h-[50rem] w-[50rem] rounded-full ${blur}
        bg-[radial-gradient(circle_at_70%_60%,_var(--brand-red),_transparent_60%)]
        animate-bg-pan`}
      />
      {/* faint grid overlay */}
      <div className="absolute inset-0 text-foreground/10 bg-grid mask-radial" />
    </div>
  );
}
