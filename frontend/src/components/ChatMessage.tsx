"use client";
import ReactMarkdown from "react-markdown";
import { AlertTriangle, Bot, FileText, Lock, User, AlertCircle } from "lucide-react";
import type { Message } from "@/types";

const ROUTE_COLORS: Record<string, string> = {
  finance_route:          "bg-emerald-50 text-emerald-700 border-emerald-200",
  engineering_route:      "bg-blue-50    text-blue-700    border-blue-200",
  marketing_route:        "bg-amber-50   text-amber-700   border-amber-200",
  hr_general_route:       "bg-rose-50    text-rose-700    border-rose-200",
  cross_department_route: "bg-violet-50  text-violet-700  border-violet-200",
};

const GUARDRAIL_META: Record<string, { label: string; color: string }> = {
  prompt_injection: { label: "Prompt Injection Detected",   color: "bg-red-50    border-red-200    text-red-800"    },
  off_topic:        { label: "Off-topic Query",             color: "bg-amber-50  border-amber-200  text-amber-800"  },
  pii:              { label: "Personal Data Detected",      color: "bg-orange-50 border-orange-200 text-orange-800" },
  rate_limit:       { label: "Session Rate Limit Reached",  color: "bg-red-50    border-red-200    text-red-800"    },
  output:           { label: "Output Warning",              color: "bg-amber-50  border-amber-200  text-amber-800"  },
  rbac:             { label: "Access Restricted",           color: "bg-slate-50  border-slate-200  text-slate-700"  },
};

interface Props { message: Message }

export default function ChatMessage({ message }: Props) {
  if (message.type === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[75%] flex flex-col items-end gap-1">
          <span className="text-xs text-slate-400 font-medium pr-9">You</span>
          <div className="flex items-end gap-2">
            <div className="bg-brand text-white px-4 py-2.5 rounded-2xl rounded-br-sm text-sm leading-relaxed">
              {message.content}
            </div>
            <div className="w-7 h-7 bg-slate-200 rounded-full flex items-center justify-center shrink-0 mb-0.5">
              <User className="w-3.5 h-3.5 text-slate-500" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  const r = message.response;

  /* Guardrail-blocked (input) */
  if (r?.guardrail_triggered && r.guardrail_type !== "output") {
    const meta = GUARDRAIL_META[r.guardrail_type ?? ""] ?? { label: "Guardrail Triggered", color: "bg-red-50 border-red-200 text-red-800" };
    const isRbac = r.guardrail_type === "rbac";
    const Icon   = isRbac ? Lock : AlertTriangle;

    return (
      <div className="flex items-start gap-3">
        <div className="w-7 h-7 bg-red-100 rounded-full flex items-center justify-center shrink-0 mt-0.5">
          <Icon className="w-3.5 h-3.5 text-red-500" />
        </div>
        <div className={`flex-1 border rounded-xl px-4 py-3 text-sm ${meta.color}`}>
          <p className="font-semibold mb-1 flex items-center gap-1.5">
            <Icon className="w-3.5 h-3.5" /> {meta.label}
          </p>
          <p>{r.answer}</p>
        </div>
      </div>
    );
  }

  /* Normal bot message */
  return (
    <div className="flex items-start gap-3">
      <div className="w-7 h-7 bg-brand rounded-full flex items-center justify-center shrink-0 mt-0.5">
        <Bot className="w-3.5 h-3.5 text-white" />
      </div>

      <div className="flex-1 min-w-0 space-y-2">
        {/* Route + collections meta */}
        {r && (
          <div className="flex flex-wrap items-center gap-2">
            {r.route && (
              <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${ROUTE_COLORS[r.route] ?? "bg-slate-100 text-slate-600 border-slate-200"}`}>
                {r.route.replace("_route", "").replace("_", " ")}
              </span>
            )}
            {r.collections_searched?.map(c => (
              <span key={c} className="text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full">
                {c}
              </span>
            ))}
          </div>
        )}

        {/* Output warnings */}
        {r?.output_warnings?.map((w, i) => (
          <div key={i} className="flex items-start gap-2 bg-amber-50 border border-amber-200 text-amber-800 rounded-lg px-3 py-2 text-xs">
            <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <span>{w}</span>
          </div>
        ))}

        {/* Answer */}
        <div className="bg-white border border-slate-200 rounded-xl rounded-tl-sm px-4 py-3 text-sm text-slate-800 leading-relaxed shadow-sm prose-finbot">
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>

        {/* Sources */}
        {r && r.sources.length > 0 && (
          <div className="space-y-1.5">
            <p className="text-xs text-slate-400 font-medium">Sources</p>
            <div className="flex flex-wrap gap-2">
              {r.sources.map((s, i) => (
                <div key={i} className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs text-slate-600 shadow-sm">
                  <FileText className="w-3 h-3 text-slate-400 shrink-0" />
                  <span className="font-medium truncate max-w-[160px]">{s.source_document}</span>
                  <span className="text-slate-400">· p.{s.page_number}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
