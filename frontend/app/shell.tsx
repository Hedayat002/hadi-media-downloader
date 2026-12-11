"use client";

import { Code2, Download, Moon, Sun } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

export function SiteBar() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const previous = localStorage.getItem("hadi-theme");
    document.documentElement.dataset.theme = previous || "light";
  }, []);
  function changeTheme() {
    const next = document.documentElement.dataset.theme !== "dark";
    document.documentElement.dataset.theme = next ? "dark" : "light";
    localStorage.setItem("hadi-theme", next ? "dark" : "light");
    setDark(next);
  }
  return <header className="site-bar">
    <div className="shell bar-content">
      <Link className="brand" href="/"><span className="brand-icon"><Download size={19} aria-hidden /></span> Hadi Media <span className="brand-extra">Downloader</span></Link>
      <div className="bar-actions">
        <Link href="/help/" className="nav-help">Help</Link>
        <Link href="/open-source/" className="icon-button" aria-label="Open source" title="Open source"><Code2 size={18} /></Link>
        <button type="button" className="icon-button" aria-label="Toggle color theme" title="Toggle color theme" onClick={changeTheme}>{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
      </div>
    </div>
  </header>;
}

export function SiteFooter() {
  return <footer className="shell footer">
    <span>Hadi Media Downloader · v1.0.0</span>
    <nav aria-label="Site information">
      <Link href="/about/">About</Link><Link href="/privacy/">Privacy</Link><Link href="/terms/">Terms</Link><Link href="/copyright/">Copyright</Link><Link href="/open-source/">Open source</Link>
    </nav>
  </footer>;
}
