import type { Metadata } from "next";
import { SiteBar, SiteFooter } from "./shell";
import "./style.css";

export const metadata: Metadata = {
  title: "Hadi Media Downloader",
  description: "Download and convert authorized video and audio.",
  icons: { icon: "/mark.svg" },
};

export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" suppressHydrationWarning>
    <body><SiteBar />{children}<SiteFooter /></body>
  </html>;
}
