import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUp, Check, History, Plus, Sparkles, Trash2, Undo2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { toast } from "sonner";
import { api } from "../lib/api";
import type { ChatAction, ChatMessage, Conversation } from "../lib/types";
import { cn } from "../lib/utils";
import { Button } from "./ui";

const CONV_KEY = "mb-conversation";

const INVALIDATE: Record<string, string[]> = {
  transaction: ["transactions", "finance-summary"], reminder: ["reminders"], plan: ["plans"], activity: ["schedule"],
  note: ["notes"], wishlist: ["wishlist"], course: ["courses"], memory: ["memory"], report: ["reports"],
};

function storedConv(): number | null {
  try {
    const v = localStorage.getItem(CONV_KEY);
    return v ? Number(v) : null;
  } catch {
    return null;
  }
}

export default function ChatPanel({ compact, initialMessage, onConsumedInitial }: { compact?: boolean; initialMessage?: string; onConsumedInitial?: () => void }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [convId, setConvId] = useState<number | null>(storedConv);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const sentInitial = useRef(false);

  const convs = useQuery({ queryKey: ["conversations"], queryFn: () => api.get<Conversation[]>("/api/conversations"), enabled: showHistory });

  useEffect(() => {
    try {
      if (convId) localStorage.setItem(CONV_KEY, String(convId));
      else localStorage.removeItem(CONV_KEY);
    } catch {
      /* ignore */
    }
    if (!convId) {
      setMessages([]);
      return;
    }
    api.get<ChatMessage[]>(`/api/conversations/${convId}/messages`).then(setMessages).catch(() => setConvId(null));
  }, [convId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  useEffect(() => {
    if (initialMessage && !sentInitial.current) {
      sentInitial.current = true;
      send(initialMessage);
      onConsumedInitial?.();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialMessage]);

  async function send(text?: string) {
    const msg = (text ?? input).trim();
    if (!msg || busy) return;
    setInput("");
    const now = new Date().toISOString();
    setMessages((m) => [...m, { id: `u-${now}`, role: "user", content: msg, actions: [], created_at: now }]);
    setBusy(true);
    try {
      const res = await api.post<{ conversation_id: number; reply: string; actions: ChatAction[] }>("/api/chat", {
        message: msg, conversation_id: convId, language: i18n.language,
      });
      setMessages((m) => [...m, { id: `a-${Date.now()}`, role: "assistant", content: res.reply, actions: res.actions, created_at: new Date().toISOString() }]);
      if (res.conversation_id !== convId) setConvId(res.conversation_id);
      const keys = new Set<string>(["dashboard"]);
      res.actions.forEach((a) => (INVALIDATE[a.entity_type] ?? []).forEach((k) => keys.add(k)));
      keys.forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
    } catch (e) {
      setMessages((m) => [...m, { id: `e-${Date.now()}`, role: "assistant", content: (e as Error).message, actions: [], created_at: new Date().toISOString(), error: true }]);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  async function undo(a: ChatAction) {
    if (!a.id) return;
    try {
      await api.post(`/api/actions/${a.id}/undo`);
      setMessages((ms) => ms.map((m) => ({ ...m, actions: m.actions.map((x) => (x.id === a.id ? { ...x, undone: true } : x)) })));
      (INVALIDATE[a.entity_type] ?? []).concat("dashboard").forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      toast.success(t("common.undone"));
    } catch (e) {
      toast.error((e as Error).message);
    }
  }

  async function deleteConv(id: number) {
    await api.del(`/api/conversations/${id}`);
    if (id === convId) setConvId(null);
    convs.refetch();
  }

  const examples = t("assistant.examples", { returnObjects: true }) as string[];

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex items-center justify-between gap-2 border-b border-border px-3 py-2">
        <div className="flex items-center gap-2 text-sm font-semibold">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary text-primary-fg"><Sparkles className="h-4 w-4" /></span>
          {t("assistant.title")}
        </div>
        <div className="flex gap-1">
          <Button variant="ghost" size="icon" onClick={() => setShowHistory((s) => !s)} title={t("assistant.history")}><History className="h-4 w-4" /></Button>
          <Button variant="ghost" size="icon" onClick={() => { setConvId(null); setShowHistory(false); }} title={t("assistant.newChat")}><Plus className="h-4 w-4" /></Button>
        </div>
      </div>

      {showHistory ? (
        <div className="flex-1 overflow-y-auto p-2 scrollbar-thin">
          {(convs.data ?? []).map((c) => (
            <div key={c.id} className={cn("group flex items-center gap-2 rounded-xl px-3 py-2 hover:bg-muted", c.id === convId && "bg-muted")}>
              <button className="flex-1 truncate text-start text-sm" onClick={() => { setConvId(c.id); setShowHistory(false); }}>{c.title}</button>
              <button className="text-subtle opacity-60 hover:text-danger group-hover:opacity-100" onClick={() => deleteConv(c.id)} aria-label={t("common.delete")}><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          {convs.data?.length === 0 && <p className="p-4 text-center text-sm text-subtle">{t("common.empty")}</p>}
        </div>
      ) : (
        <div className="flex-1 space-y-4 overflow-y-auto px-3 py-4 scrollbar-thin">
          {messages.length === 0 && !busy && (
            <div className={cn("mx-auto max-w-xl text-center", compact ? "pt-4" : "pt-10")}>
              <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-soft text-primary"><Sparkles className="h-6 w-6" /></div>
              <p className="font-semibold">{t("assistant.hello")}</p>
              <p className="mt-1 text-sm text-subtle">{t("assistant.helloSub")}</p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {examples.slice(0, compact ? 4 : 6).map((ex) => (
                  <button key={ex} onClick={() => send(ex)} className="rounded-full border border-border bg-surface px-3 py-1.5 text-xs text-subtle hover:border-primary/50 hover:text-fg">{ex}</button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")}>
              <div className={cn("max-w-[88%] space-y-2", m.role === "user" && "items-end")}>
                <div
                  dir="auto"
                  className={cn(
                    "rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed",
                    m.role === "user" ? "bg-primary text-primary-fg rounded-ee-md whitespace-pre-wrap" : "bg-muted rounded-es-md prose-chat",
                    m.error && "bg-danger/10 text-danger",
                  )}
                >
                  {m.role === "assistant" ? <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown> : m.content}
                </div>
                {m.actions?.map((a, i) => (
                  <div key={a.id ?? i} className={cn("flex items-center gap-2 rounded-xl border border-border bg-surface px-3 py-2 text-xs", a.undone && "opacity-50 line-through")}>
                    <Check className="h-4 w-4 shrink-0 text-success" />
                    <span className="flex-1" dir="auto">{a.summary}</span>
                    {a.undoable && !a.undone && (
                      <button onClick={() => undo(a)} className="flex items-center gap-1 text-subtle hover:text-fg no-underline"><Undo2 className="h-3.5 w-3.5" />{t("common.undo")}</button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
          {busy && (
            <div className="flex justify-start">
              <div className="flex items-center gap-1.5 rounded-2xl bg-muted px-4 py-3">
                <span className="h-2 w-2 animate-bounce rounded-full bg-subtle [animation-delay:-0.3s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-subtle [animation-delay:-0.15s]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-subtle" />
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>
      )}

      <form className="border-t border-border p-3 pb-safe" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <div className="flex items-end gap-2 rounded-2xl border border-border bg-surface p-1.5 focus-within:ring-2 focus-within:ring-primary/40">
          <textarea
            ref={inputRef}
            dir="auto"
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            placeholder={t("assistant.placeholder")}
            className="max-h-36 min-h-[40px] flex-1 resize-none bg-transparent px-2 py-2 text-sm focus:outline-none"
          />
          <Button type="submit" size="icon" disabled={!input.trim() || busy} className="h-10 w-10 shrink-0 rounded-xl" aria-label="Send"><ArrowUp className="h-5 w-5" /></Button>
        </div>
      </form>
    </div>
  );
}
