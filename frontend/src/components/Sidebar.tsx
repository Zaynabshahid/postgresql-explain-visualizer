"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Database,
  FileJson,
  HardDrive,
  LayoutDashboard,
  Plug,
  Zap,
  Settings,
  Table,
} from "lucide-react";

const menuItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/health", label: "Health Monitor", icon: Activity },
  { href: "/plans", label: "Plan Manager", icon: FileJson },
  { href: "/cache", label: "Cache Manager", icon: Zap },
  { href: "/connectors", label: "DB Connectors", icon: Plug },
  { href: "/schema", label: "Schema Browser", icon: Table },
  { href: "/explain", label: "Query Explain", icon: Database },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 bg-gray-900 text-white flex flex-col">
      {/* Logo */}
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
            <Database className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-lg">PG Explain</h1>
            <p className="text-xs text-gray-400">Visualizer v2.0</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4">
        <ul className="space-y-2">
          {menuItems.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-gray-400 hover:bg-gray-800 hover:text-white"
                  }`}
                >
                  <Icon className="w-5 h-5" />
                  <span>{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-gray-800">
        <div className="flex items-center gap-2 text-gray-400 text-sm">
          <HardDrive className="w-4 h-4" />
          <span>Backend: localhost:8000</span>
        </div>
      </div>
    </aside>
  );
}
