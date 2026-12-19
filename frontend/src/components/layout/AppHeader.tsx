"use client";

import { useEffect } from "react";
import Link from "next/link";
import { AudioLines, CarFront, ChartColumn, CircleCheckBig, FlaskConical, MessagesSquare, Moon, PanelLeft, Sun } from "lucide-react";

const links = [
  { href: "/", label: "Studio", Icon: MessagesSquare },
  { href: "/drive", label: "Drive Lab", Icon: CarFront },
  { href: "/evaluation", label: "Evaluation", Icon: FlaskConical },
  { href: "/benchmarks", label: "Benchmarks", Icon: ChartColumn },
  { href: "/validation", label: "Validation", Icon: CircleCheckBig },
];

interface HeaderProps {
  page?: string;
  sidebarOpen?: boolean;
  onToggleSidebar?: () => void;
}

export default function AppHeader({ page = "/", sidebarOpen, onToggleSidebar }: HeaderProps) {
  useEffect(() => {
    try {
      if (localStorage.getItem("vox-theme") === "dark") document.documentElement.dataset.theme = "dark";
    } catch { /* Private browsing can disable storage. */ }
  }, []);

  function changeTheme() {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("vox-theme", root.dataset.theme); } catch { /* Session only. */ }
  }

  return (
    <header className="vox-header">
      <div className="vox-identity">
        <Link className="vox-brand" href="/" aria-label="VoxEval AI home">
          <span><AudioLines size={25} strokeWidth={2.4} /></span>VoxEval <b>AI</b>
        </Link>
        {onToggleSidebar && <button className="vox-tool" type="button" onClick={onToggleSidebar}
          aria-label="Toggle conversation sidebar" aria-expanded={sidebarOpen} aria-controls="conversation-sidebar">
          <PanelLeft size={19} />
        </button>}
      </div>
      <nav aria-label="Research laboratories" className="vox-tabs">
        {links.map(({ href, label, Icon }) => (
          <Link key={href} href={href} aria-current={page === href ? "page" : undefined}>
            <Icon size={16} aria-hidden="true" />{label}
          </Link>
        ))}
      </nav>
      <button className="vox-tool vox-theme" type="button" aria-label="Switch light and dark appearance" title="Switch appearance" onClick={changeTheme}>
        <Moon size={18} /><Sun size={19} />
      </button>
    </header>
  );
}
