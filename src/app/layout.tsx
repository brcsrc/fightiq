// app/layout.tsx
import type { Metadata } from "next";
import "./globals.css";
import QueryProvider from "@/providers/query-provider";
import { ThemeProvider } from "@/components/theme-provider";
import { AuthProvider } from "@/hooks/use-auth";
import { Toaster } from "@/components/ui/sonner";
import AppBackdrop from "@/components/common/AppBackDrop";
import KillDevBadge from "@/app/kill-dev-badge";

export const metadata: Metadata = {
  title: "FightIQ",
  description: "Muay Thai training analytics",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-background text-foreground">
        {/* Global animated background on every page (sits behind content) */}
        <AppBackdrop level="subtle" />

        <ThemeProvider>
          <QueryProvider>
            <AuthProvider>
              {children}
              <Toaster />
            </AuthProvider>
          </QueryProvider>
        </ThemeProvider>

        {/* Remove bottom-left Next/Vercel dev badge */}
        <KillDevBadge />
      </body>
    </html>
  );
}
