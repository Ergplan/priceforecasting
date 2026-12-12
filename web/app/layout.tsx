import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "IEX price forecast",
  description: "IEX DAM and GDAM price forecasts",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="top">
          <Link className="brand" href="/">IEX price forecast</Link>
          <nav>
            <Link href="/">Day ahead</Link>
            <Link href="/week">Week ahead</Link>
            <Link href="/long?horizon=month_ahead">Month ahead</Link>
            <Link href="/long?horizon=year_ahead">Year ahead</Link>
            <Link href="/accuracy">Accuracy</Link>
            <Link href="/health">Data and jobs</Link>
          </nav>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
