"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bot, MessageSquare, Settings, LogOut } from "lucide-react";
import type { User } from "@/types";

const ROLE_COLORS: Record<string, string> = {
  employee:    "bg-slate-500",
  finance:     "bg-emerald-500",
  engineering: "bg-blue-500",
  marketing:   "bg-amber-500",
  hr:          "bg-rose-500",
  c_level:     "bg-violet-500",
};

interface Props { user: User | null }

export default function Sidebar({ user }: Props) {
  const path     = usePathname();
  const router   = useRouter();
  const initials = user ? user.username.slice(0, 2).toUpperCase() : "??";

  function logout() {
    localStorage.removeItem("finbot_token");
    localStorage.removeItem("finbot_user");
    router.push("/login");
  }

  const navItems = [
    { href: "/chat",  label: "Chat",  icon: MessageSquare },
    ...(user?.role === "c_level" ? [{ href: "/admin", label: "Admin", icon: Settings }] : []),
  ];

  return (
    <aside className="w-60 shrink-0 bg-sidebar flex flex-col h-screen sticky top-0">
      {/* Logo */}
      <div className="px-5 py-5 flex items-center gap-3 border-b border-white/5">
        <div className="w-8 h-8 bg-brand rounded-lg flex items-center justify-center">
          <Bot className="w-4 h-4 text-white" />
        </div>
        <span className="text-white font-semibold text-base tracking-tight">FinBot</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {navItems.map(({ href, label, icon: Icon }) => {
          const active = path === href;
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? "bg-brand/20 text-white"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              {label}
            </Link>
          );
        })}
      </nav>

      {/* User info */}
      {user && (
        <div className="border-t border-white/5 px-3 py-3 space-y-1">
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg">
            <div className={`w-8 h-8 rounded-full ${ROLE_COLORS[user.role] ?? "bg-slate-500"} flex items-center justify-center shrink-0`}>
              <span className="text-xs font-semibold text-white">{initials}</span>
            </div>
            <div className="min-w-0">
              <p className="text-white text-sm font-medium truncate">{user.username}</p>
              <p className="text-slate-500 text-xs capitalize">{user.role.replace("_", " ")}</p>
            </div>
          </div>

          <div className="px-3 pb-1">
            <p className="text-slate-600 text-xs mb-1.5 font-medium">Collections</p>
            <div className="flex flex-wrap gap-1">
              {user.accessible_collections.map(c => (
                <span key={c} className="text-xs bg-white/8 text-slate-400 px-1.5 py-0.5 rounded">
                  {c}
                </span>
              ))}
            </div>
          </div>

          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-slate-400 hover:bg-white/5 hover:text-red-400 text-sm transition-colors"
          >
            <LogOut className="w-4 h-4" />
            Sign out
          </button>
        </div>
      )}
    </aside>
  );
}
