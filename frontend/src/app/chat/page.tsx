"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Send, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import ChatMessage from "@/components/ChatMessage";
import type { Message, User } from "@/types";

const SUGGESTIONS = [
  "What is FinSolve's system architecture?",
  "How many days of annual leave do I get?",
  "What was Q3 revenue?",
  "How do I deploy to staging?",
  "What are the brand guidelines?",
];

export default function ChatPage() {
  const router = useRouter();
  const [user,     setUser]     = useState<User | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input,    setInput]    = useState("");
  const [loading,  setLoading]  = useState(false);
  const bottomRef  = useRef<HTMLDivElement>(null);
  const inputRef   = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const token = localStorage.getItem("finbot_token");
    if (!token) { router.push("/login"); return; }

    const cached = localStorage.getItem("finbot_user");
    if (cached) setUser(JSON.parse(cached));

    api.me().then(setUser).catch(() => {
      localStorage.removeItem("finbot_token");
      router.push("/login");
    });
  }, [router]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const send = useCallback(async (text: string) => {
    const q = text.trim();
    if (!q || loading) return;
    setInput("");

    const userMsg: Message = { id: crypto.randomUUID(), type: "user", content: q, timestamp: new Date() };
    setMessages(m => [...m, userMsg]);
    setLoading(true);

    try {
      const response = await api.query(q);
      const botMsg: Message = {
        id:       crypto.randomUUID(),
        type:     "bot",
        content:  response.answer,
        response,
        timestamp: new Date(),
      };
      setMessages(m => [...m, botMsg]);
    } catch (e: unknown) {
      const botMsg: Message = {
        id:       crypto.randomUUID(),
        type:     "bot",
        content:  e instanceof Error ? e.message : "Something went wrong. Please try again.",
        timestamp: new Date(),
      };
      setMessages(m => [...m, botMsg]);
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [loading]);

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); }
  }

  return (
    <div className="flex h-screen bg-slate-100">
      <Sidebar user={user} />

      <main className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="h-14 bg-white border-b border-slate-200 flex items-center px-6 gap-4 shrink-0">
          <h1 className="font-semibold text-slate-900 text-sm">Chat</h1>
          {user && (
            <div className="flex items-center gap-2 ml-auto">
              <span className="text-xs text-slate-400">Signed in as</span>
              <span className="text-xs font-medium text-slate-700 bg-slate-100 px-2 py-0.5 rounded-full capitalize">
                {user.role.replace("_", " ")}
              </span>
            </div>
          )}
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto scrollbar-thin px-6 py-6 space-y-5">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center max-w-lg mx-auto">
              <div className="w-14 h-14 bg-brand/10 rounded-2xl flex items-center justify-center mb-4">
                <Sparkles className="w-7 h-7 text-brand" />
              </div>
              <h2 className="text-lg font-semibold text-slate-900 mb-2">How can I help you today?</h2>
              <p className="text-sm text-slate-500 mb-8">
                Ask anything about FinSolve&apos;s policies, financials, engineering systems, or marketing — based on your access level.
              </p>
              <div className="flex flex-wrap gap-2 justify-center">
                {SUGGESTIONS.map(s => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="text-xs text-slate-600 bg-white border border-slate-200 rounded-lg px-3 py-2 hover:border-brand hover:text-brand transition-colors shadow-sm"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map(m => <ChatMessage key={m.id} message={m} />)}

          {loading && (
            <div className="flex items-center gap-3">
              <div className="w-7 h-7 bg-brand rounded-full flex items-center justify-center">
                <span className="text-white text-xs font-bold">F</span>
              </div>
              <div className="bg-white border border-slate-200 rounded-xl rounded-tl-sm px-4 py-3 shadow-sm">
                <div className="flex gap-1 items-center h-4">
                  {[0, 1, 2].map(i => (
                    <span
                      key={i}
                      className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"
                      style={{ animationDelay: `${i * 0.15}s` }}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div className="shrink-0 bg-white border-t border-slate-200 px-6 py-4">
          <div className="flex items-end gap-3 bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 focus-within:border-brand focus-within:ring-2 focus-within:ring-brand/20 transition">
            <textarea
              ref={inputRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question… (Enter to send, Shift+Enter for newline)"
              rows={1}
              className="flex-1 bg-transparent resize-none text-sm text-slate-900 placeholder-slate-400 focus:outline-none min-h-[24px] max-h-40 overflow-y-auto leading-6"
              style={{ height: "auto" }}
              onInput={e => {
                const t = e.currentTarget;
                t.style.height = "auto";
                t.style.height = `${t.scrollHeight}px`;
              }}
            />
            <button
              onClick={() => send(input)}
              disabled={!input.trim() || loading}
              className="w-8 h-8 bg-brand hover:bg-brand-dark disabled:opacity-40 disabled:cursor-not-allowed rounded-lg flex items-center justify-center transition shrink-0"
            >
              <Send className="w-3.5 h-3.5 text-white" />
            </button>
          </div>
          <p className="text-xs text-slate-400 mt-2 text-center">
            Responses are based on documents you&apos;re authorised to access.
          </p>
        </div>
      </main>
    </div>
  );
}
