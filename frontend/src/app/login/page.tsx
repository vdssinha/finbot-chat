"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Bot, Zap, Shield, BookOpen } from "lucide-react";

const DEMO_ACCOUNTS = [
  { username: "alice",  password: "password123", role: "employee",    color: "bg-slate-100  text-slate-700   border-slate-200"  },
  { username: "bob",    password: "password123", role: "finance",     color: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  { username: "carol",  password: "password123", role: "engineering", color: "bg-blue-50    text-blue-700    border-blue-200"   },
  { username: "dave",   password: "password123", role: "marketing",   color: "bg-amber-50   text-amber-700   border-amber-200"  },
  { username: "frank",  password: "password123", role: "hr",          color: "bg-rose-50    text-rose-700    border-rose-200"   },
  { username: "eve",    password: "password123", role: "c_level",     color: "bg-violet-50  text-violet-700  border-violet-200" },
];

export default function LoginPage() {
  const router = useRouter();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { token, user } = await api.login(form.username, form.password);
      localStorage.setItem("finbot_token", token);
      localStorage.setItem("finbot_user", JSON.stringify(user));
      router.push("/chat");
    } catch {
      setError("Invalid username or password.");
    } finally {
      setLoading(false);
    }
  }

  function fillDemo(username: string, password: string) {
    setForm({ username, password });
    setError("");
  }

  return (
    <div className="min-h-screen flex">
      {/* Left panel */}
      <div className="hidden lg:flex lg:w-1/2 bg-sidebar flex-col justify-between p-12">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-brand rounded-lg flex items-center justify-center">
            <Bot className="w-5 h-5 text-white" />
          </div>
          <span className="text-white text-xl font-semibold tracking-tight">FinBot</span>
        </div>

        <div>
          <h1 className="text-4xl font-bold text-white leading-tight mb-4">
            Your intelligent<br />knowledge assistant
          </h1>
          <p className="text-slate-400 text-lg mb-12">
            Ask questions, get cited answers — with access controls that keep sensitive information safe.
          </p>

          <div className="space-y-5">
            {[
              { icon: Zap,      title: "Instant answers",    desc: "Natural language queries across all company documents" },
              { icon: Shield,   title: "Role-based access",  desc: "Strict RBAC ensures you only see what you're authorised for" },
              { icon: BookOpen, title: "Cited responses",    desc: "Every answer references the source document and page" },
            ].map(({ icon: Icon, title, desc }) => (
              <div key={title} className="flex gap-4">
                <div className="w-9 h-9 bg-white/10 rounded-lg flex items-center justify-center shrink-0">
                  <Icon className="w-4 h-4 text-brand" />
                </div>
                <div>
                  <p className="text-white font-medium text-sm">{title}</p>
                  <p className="text-slate-400 text-sm mt-0.5">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <p className="text-slate-600 text-sm">© 2025 FinSolve Technologies</p>
      </div>

      {/* Right panel */}
      <div className="flex-1 flex items-center justify-center p-8 bg-slate-50">
        <div className="w-full max-w-md">
          {/* Mobile logo */}
          <div className="flex items-center gap-2 mb-8 lg:hidden">
            <div className="w-8 h-8 bg-brand rounded-lg flex items-center justify-center">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <span className="text-slate-900 text-lg font-semibold">FinBot</span>
          </div>

          <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
            <h2 className="text-2xl font-bold text-slate-900 mb-1">Sign in</h2>
            <p className="text-slate-500 text-sm mb-8">Access your FinSolve knowledge base</p>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg px-4 py-3 mb-5">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Username</label>
                <input
                  type="text"
                  value={form.username}
                  onChange={e => setForm(f => ({ ...f, username: e.target.value }))}
                  placeholder="Enter your username"
                  required
                  className="w-full px-3.5 py-2.5 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Password</label>
                <input
                  type="password"
                  value={form.password}
                  onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                  placeholder="Enter your password"
                  required
                  className="w-full px-3.5 py-2.5 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-brand hover:bg-brand-dark text-white font-medium py-2.5 rounded-lg transition text-sm disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {loading ? "Signing in…" : "Sign in"}
              </button>
            </form>

            <div className="mt-7">
              <p className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-3">Quick access — demo accounts</p>
              <div className="flex flex-wrap gap-2">
                {DEMO_ACCOUNTS.map(({ username, password, role, color }) => (
                  <button
                    key={username}
                    onClick={() => fillDemo(username, password)}
                    className={`text-xs px-3 py-1.5 rounded-full border font-medium transition hover:opacity-80 ${color}`}
                  >
                    {username} <span className="opacity-60">· {role}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
