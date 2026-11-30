import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, Download, Plus, Send, Trash2, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Badge, Button, Card, CardHeader, Field, Input, Loading, PageHeader, Segmented, Select } from "../components/ui";
import { setLanguage } from "../i18n";
import { api } from "../lib/api";
import { useSave, useTheme } from "../lib/hooks";
import type { AppSettings, Availability, MemoryFact } from "../lib/types";

export default function SettingsPage() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const theme = useTheme();
  const [dark, setDark] = useState(theme.isDark());
  const s = useQuery({ queryKey: ["settings"], queryFn: () => api.get<AppSettings>("/api/settings") });
  const facts = useQuery({ queryKey: ["memory"], queryFn: () => api.get<MemoryFact[]>("/api/memory") });
  const avail = useQuery({ queryKey: ["availability"], queryFn: () => api.get<Availability[]>("/api/schedule/availability") });
  const patch = useSave("patch", ["settings"]);
  const addFact = useSave("post", ["memory"]);
  const delFact = useSave("del", ["memory"]);
  const saveAvail = useSave("put", ["availability", "schedule"]);
  const [draft, setDraft] = useState<AppSettings | null>(null);
  const [rows, setRows] = useState<Availability[]>([]);
  const [fact, setFact] = useState("");
  const [rate, setRate] = useState({ code: "", value: "" });
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => { if (s.data) setDraft(s.data); }, [s.data]);
  useEffect(() => { if (avail.data) setRows(avail.data); }, [avail.data]);

  if (s.isLoading || !draft) return <Loading />;
  const weekdays = t("settings.weekdays", { returnObjects: true }) as string[];

  const saveGeneral = () => patch.mutate({ path: "/api/settings", body: { display_name: draft.display_name, default_currency: draft.default_currency, report_language: draft.report_language, default_day: draft.default_day, exchange_rates: draft.exchange_rates } });

  const exportData = async () => {
    const data = await api.get("/api/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `my-brain-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const importData = async (file: File) => {
    if (!confirm(t("settings.importWarn"))) return;
    try {
      const data = JSON.parse(await file.text());
      await api.post("/api/import", data);
      qc.invalidateQueries();
      toast.success(t("common.saved"));
    } catch (e) {
      toast.error((e as Error).message);
    }
  };

  const testPush = async () => {
    const r = await api.post<{ ok: boolean; configured: boolean }>("/api/notify/test");
    if (r.ok) toast.success("✓");
    else toast.error(r.configured ? t("common.error") : t("settings.notConnected"));
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("settings.title")} />

      <Card>
        <CardHeader title={t("settings.status")} />
        <div className="grid gap-3 px-4 pb-4 sm:grid-cols-2">
          <div className="flex items-center justify-between rounded-xl bg-muted/60 px-3 py-2.5 text-sm">
            <span>{t("settings.ai")}</span>
            <Badge color={draft.ai_configured ? "green" : "red"}>{draft.ai_configured ? `${t("settings.connected")} · ${draft.ai_model}` : t("settings.notConnected")}</Badge>
          </div>
          <div className="flex items-center justify-between gap-2 rounded-xl bg-muted/60 px-3 py-2.5 text-sm">
            <span>{t("settings.pushover")}</span>
            <div className="flex items-center gap-2">
              <Badge color={draft.push_channels.length ? "green" : "red"}>{draft.push_channels.length ? `${t("settings.connected")} · ${draft.push_channels.join(", ")}` : t("settings.notConnected")}</Badge>
              <Button size="sm" variant="outline" onClick={testPush}><Send className="h-3.5 w-3.5" />{t("settings.testPush")}</Button>
            </div>
          </div>
          {draft.ntfy_topic && (
            <div className="rounded-xl border border-border px-3 py-2.5 text-sm sm:col-span-2">
              <p className="text-subtle">{t("settings.ntfyHow")}</p>
              <div className="mt-1.5 flex flex-wrap items-center gap-2">
                <code className="rounded-lg bg-muted px-2 py-1 font-mono text-xs" dir="ltr">{draft.ntfy_topic}</code>
                <Button size="sm" variant="ghost" onClick={() => { navigator.clipboard?.writeText(draft.ntfy_topic); toast.success("✓"); }}>Copy</Button>
                {draft.ntfy_server !== "https://ntfy.sh" && <span className="text-xs text-subtle" dir="ltr">server: {draft.ntfy_server}</span>}
              </div>
              <p className="mt-1.5 text-xs text-warning">{t("settings.ntfySecret")}</p>
            </div>
          )}
        </div>
      </Card>

      <Card>
        <CardHeader title={t("settings.title")} />
        <div className="grid gap-4 px-4 pb-4 sm:grid-cols-2">
          <Field label={t("settings.language")}>
            <Segmented value={i18n.language as "en" | "ar"} onChange={(l) => setLanguage(l)} options={[{ value: "en", label: "English" }, { value: "ar", label: "العربية" }]} />
          </Field>
          <Field label={t("settings.theme")}>
            <Segmented value={dark ? "dark" : "light"} onChange={(v) => { if ((v === "dark") !== theme.isDark()) theme.toggle(); setDark(v === "dark"); }} options={[{ value: "light", label: t("settings.light") }, { value: "dark", label: t("settings.dark") }]} />
          </Field>
          <Field label={t("settings.name")}><Input dir="auto" value={draft.display_name} onChange={(e) => setDraft({ ...draft, display_name: e.target.value })} /></Field>
          <Field label={t("settings.currency")}><Input maxLength={3} value={draft.default_currency} onChange={(e) => setDraft({ ...draft, default_currency: e.target.value.toUpperCase() })} /></Field>
          <Field label={t("settings.reportLang")}>
            <Select value={draft.report_language} onChange={(e) => setDraft({ ...draft, report_language: e.target.value as "en" | "ar" })}><option value="en">English</option><option value="ar">العربية (مصري)</option></Select>
          </Field>
          <Field label={t("settings.day")}>
            <div className="flex items-center gap-2">
              <Input type="time" value={draft.default_day.start} onChange={(e) => setDraft({ ...draft, default_day: { ...draft.default_day, start: e.target.value } })} />
              <span className="text-subtle">–</span>
              <Input type="time" value={draft.default_day.end} onChange={(e) => setDraft({ ...draft, default_day: { ...draft.default_day, end: e.target.value } })} />
            </div>
          </Field>
          <Field label={t("settings.rates")} className="sm:col-span-2">
            <div className="flex flex-wrap items-center gap-2">
              {Object.entries(draft.exchange_rates).map(([c, v]) => (
                <Badge key={c} color="primary" className="py-1">1 {c} = {v} {draft.default_currency}
                  <button onClick={() => { const r = { ...draft.exchange_rates }; delete r[c]; setDraft({ ...draft, exchange_rates: r }); }}><Trash2 className="h-3 w-3" /></button>
                </Badge>
              ))}
              <Input placeholder="USD" maxLength={3} className="h-9 w-20" value={rate.code} onChange={(e) => setRate({ ...rate, code: e.target.value.toUpperCase() })} />
              <Input placeholder="50" type="number" className="h-9 w-24" value={rate.value} onChange={(e) => setRate({ ...rate, value: e.target.value })} />
              <Button size="sm" variant="outline" disabled={rate.code.length !== 3 || !rate.value} onClick={() => { setDraft({ ...draft, exchange_rates: { ...draft.exchange_rates, [rate.code]: Number(rate.value) } }); setRate({ code: "", value: "" }); }}><Plus className="h-3.5 w-3.5" />{t("settings.addRate")}</Button>
            </div>
          </Field>
          <div className="sm:col-span-2"><Button onClick={saveGeneral} loading={patch.isPending}>{t("common.save")}</Button></div>
        </div>
      </Card>

      <Card>
        <CardHeader title={t("settings.availability")} />
        <div className="space-y-2 px-4 pb-4">
          {rows.map((r, i) => (
            <div key={i} className="flex flex-wrap items-center gap-2">
              <Select className="w-32" value={r.weekday} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, weekday: Number(e.target.value) } : x)))}>
                {weekdays.map((w, idx) => <option key={idx} value={idx}>{w}</option>)}
              </Select>
              <Input type="time" className="w-32" value={r.start_time.slice(0, 5)} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, start_time: e.target.value } : x)))} />
              <Input type="time" className="w-32" value={r.end_time.slice(0, 5)} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, end_time: e.target.value } : x)))} />
              <Button variant="ghost" size="icon" onClick={() => setRows(rows.filter((_, j) => j !== i))}><Trash2 className="h-4 w-4" /></Button>
            </div>
          ))}
          <div className="flex gap-2 pt-1">
            <Button size="sm" variant="outline" onClick={() => setRows([...rows, { weekday: 5, start_time: "09:00", end_time: "23:00" }])}><Plus className="h-3.5 w-3.5" />{t("common.add")}</Button>
            <Button size="sm" onClick={() => saveAvail.mutate({ path: "/api/schedule/availability", body: rows.map(({ weekday, start_time, end_time }) => ({ weekday, start_time, end_time })) })} loading={saveAvail.isPending}>{t("common.save")}</Button>
          </div>
        </div>
      </Card>

      <Card>
        <CardHeader title={t("settings.memory")} icon={<Brain className="h-4 w-4" />} />
        <div className="space-y-2 px-4 pb-4">
          {facts.data?.map((f) => (
            <div key={f.id} className="flex items-center gap-2 rounded-xl bg-muted/60 px-3 py-2 text-sm">
              <span className="flex-1" dir="auto">{f.content}</span>
              <Badge>{f.category}</Badge>
              <button className="text-subtle hover:text-danger" onClick={() => delFact.mutate({ path: `/api/memory/${f.id}` })}><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          <form className="flex gap-2 pt-1" onSubmit={(e) => { e.preventDefault(); if (fact.trim()) addFact.mutate({ path: "/api/memory", body: { content: fact.trim() } }, { onSuccess: () => setFact("") }); }}>
            <Input dir="auto" value={fact} onChange={(e) => setFact(e.target.value)} placeholder={t("settings.addMemory")} />
            <Button type="submit" disabled={!fact.trim()}><Plus className="h-4 w-4" /></Button>
          </form>
        </div>
      </Card>

      <Card>
        <CardHeader title={t("settings.data")} />
        <div className="flex flex-wrap gap-2 px-4 pb-4">
          <Button variant="outline" onClick={exportData}><Download className="h-4 w-4" />{t("settings.export")}</Button>
          <Button variant="outline" onClick={() => fileRef.current?.click()}><Upload className="h-4 w-4" />{t("settings.import")}</Button>
          <input ref={fileRef} type="file" accept="application/json" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) importData(f); e.target.value = ""; }} />
        </div>
      </Card>
    </div>
  );
}
