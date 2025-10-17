"use client";
import { useEffect } from "react";

export default function KillDevBadge() {
  useEffect(() => {
    const zap = () => {
      document
        .querySelectorAll(
          '.fixed.bottom-4.left-4,.vercel-toolbar,[data-vercel-toolbar],.__next-devtools-badge,[data-next-dev-overlay],nextjs-portal,#nextjs-portal'
        )
        .forEach((n) => n.remove());
    };
    zap();
    const mo = new MutationObserver(zap);
    mo.observe(document.body, { childList: true, subtree: true });
    return () => mo.disconnect();
  }, []);
  return null;
}
