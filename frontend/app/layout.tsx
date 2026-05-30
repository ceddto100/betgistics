import type { Metadata } from "next";
import "./globals.css";
import { Nav } from "@/components/Nav";

export const metadata: Metadata = {
  title: "Betgistics — Calculated, not guessed",
  description:
    "Stat-based sports projection and betting intelligence. Compare model projections to sportsbook lines, track bets, and manage bankroll with discipline.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen">
          <Nav />
          <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
          <footer className="mx-auto max-w-6xl px-4 pb-10 pt-4 text-xs text-slate-500">
            Betgistics provides model projections for educational purposes. It never
            promises guaranteed wins — risk always exists. Bet responsibly.
          </footer>
        </div>
      </body>
    </html>
  );
}
