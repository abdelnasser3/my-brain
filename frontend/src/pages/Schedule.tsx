import { useQuery } from "@tanstack/react-query";
import { CalendarDays, Check, ChevronLeft, ChevronRight, Pencil, Plus, Repeat, Sparkles, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Card, CardHeader, EmptyState, Field, Input, Loading, Modal, PageHeader, Select, Textarea } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Activity, Slot } from "../lib/types";
import { cn, fmtDate, fmtTime, todayISO } from "../lib/utils";

const addDays = (iso: string, n: number) => new Date(new Date(iso + "T00:00:00Z").getTime() + n * 86400000).toISOString().slice(0, 10);
const weekStart = (iso: string) => addDays(iso, -((new Date(iso + "T00:00:00Z").getUTCDay() + 1) % 7)); // Saturday

interface Form { id?: number; title: string; date: string; start_time: string; end_time: string; category: string; repeat: Activity["repeat"]; notes: string }
const CATS = ["general", "work", "study", "health", "family", "personal", "errand"];

export default function Schedule() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [day, setDay] = useState(todayISO());
  const [form, setForm] = useState<Form | null>(null);
  const ws = weekStart(day);
  const days = useMemo(() => Array.from({ length: 7 }, (_, i) => addDays(ws, i)), [ws]);

  const week = useQuery({ queryKey: ["schedule", ws], queryFn: () => api.get<Record<string, Activity[]>>("/api/schedule/activities", { start: ws, end: addDays(ws, 6) }) });
  const slots = useQuery({ queryKey: ["schedule", "slots", day], queryFn: () => api.get<Slot[]>("/api/schedule/free-slots", { day }) });
  const create = useSave("post", ["schedule"]);
  const patch = useSave("patch", ["schedule"], false);
  const del = useSave("del", ["schedule"]);

  const acts = week.data?.[day] ?? [];
  const blank = (): Form => ({ title: "", date: day, start_time: "", end_time: "", category: "general", repeat: "none", notes: "" });
  const submit = () => {
    if (!form) return;
    const body = { title: form.title, date: form.date, start_time: form.start_time || null, end_time: form.end_time || null, category: form.category, repeat: form.repeat, notes: form.notes };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/schedule/activities/${form.id}`, body }, done);
    else create.mutate({ path: "/api/schedule/activities", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("schedule.title")} actions={<>
        <Button variant="secondary" onClick={() => nav("/assistant", { state: { message: day === todayISO() ? (t("assistant.examples", { returnObjects: true }) as string[])[3] : `Organize my schedule for ${day}` } })}><Sparkles className="h-4 w-4" />{t("schedule.organize")}</Button>
        <Button onClick={() => setForm(blank())}><Plus className="h-4 w-4" />{t("schedule.addActivity")}</Button>
      </>} />

      <Card className="p-3">
        <div className="mb-3 flex items-center justify-between">
          <Button variant="ghost" size="icon" onClick={() => setDay(addDays(day, -7))}><ChevronLeft className="h-5 w-5 rtl:rotate-180" /></Button>
          <button className="text-sm font-semibold" onClick={() => setDay(todayISO())}>{fmtDate(ws, { day: "numeric", month: "short" })} – {fmtDate(addDays(ws, 6), { day: "numeric", month: "short", year: "numeric" })}</button>
          <Button variant="ghost" size="icon" onClick={() => setDay(addDays(day, 7))}><ChevronRight className="h-5 w-5 rtl:rotate-180" /></Button>
        </div>
        <div className="grid grid-cols-7 gap-1">
          {days.map((d) => {
            const n = week.data?.[d]?.length ?? 0;
            return (
              <button key={d} onClick={() => setDay(d)} className={cn("flex flex-col items-center rounded-xl py-2 transition", d === day ? "bg-primary text-primary-fg" : "hover:bg-muted", d === todayISO() && d !== day && "ring-1 ring-primary")}>
                <span className="text-[11px] opacity-80">{fmtDate(d, { weekday: "short" })}</span>
                <span className="text-base font-semibold">{Number(d.slice(8))}</span>
                <span className={cn("mt-0.5 h-1.5 w-1.5 rounded-full", n ? (d === day ? "bg-primary-fg" : "bg-primary") : "bg-transparent")} />
              </button>
            );
          })}
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card className="min-w-0 lg:col-span-2">
          <CardHeader title={fmtDate(day, { weekday: "long", day: "numeric", month: "long" })} icon={<CalendarDays className="h-4 w-4" />} />
          {week.isLoading ? <Loading /> : acts.length === 0 ? <EmptyState title={t("dashboard.noActivities")} /> : (
            <ul className="space-y-2 px-4 pb-4">
              {acts.map((a) => (
                <li key={a.id} className="group flex items-center gap-3 rounded-xl border border-border px-3 py-2.5">
                  <button
                    onClick={() => patch.mutate({ path: `/api/schedule/activities/${a.id}`, body: { status: a.status === "done" ? "planned" : "done" } })}
                    className={cn("flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2", a.status === "done" ? "border-success bg-success text-white" : "border-border")}
                    aria-label={t("common.markDone")}
                  >{a.status === "done" && <Check className="h-3.5 w-3.5" />}</button>
                  <div className="w-16 shrink-0 text-xs font-medium tabular-nums text-subtle sm:w-24">{a.start_time ? `${fmtTime(a.start_time)}${a.end_time ? `–${fmtTime(a.end_time)}` : ""}` : t("schedule.allDay")}</div>
                  <div className="min-w-0 flex-1">
                    <p className={cn("truncate text-sm font-medium", a.status === "done" && "text-subtle line-through")} dir="auto">{a.title}</p>
                    <div className="flex gap-1.5">
                      <Badge>{a.category}</Badge>
                      {a.repeat !== "none" && <Badge color="primary"><Repeat className="h-3 w-3" />{t(`schedule.repeatOpts.${a.repeat}`)}</Badge>}
                    </div>
                  </div>
                  <div className="flex opacity-100 sm:opacity-0 sm:group-hover:opacity-100">
                    <Button variant="ghost" size="icon" onClick={() => setForm({ id: a.id, title: a.title, date: a.date, start_time: fmtTime(a.start_time), end_time: fmtTime(a.end_time), category: a.category, repeat: a.repeat, notes: a.notes })}><Pencil className="h-4 w-4" /></Button>
                    <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/schedule/activities/${a.id}` })}><Trash2 className="h-4 w-4" /></Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <CardHeader title={t("dashboard.freeTime")} />
          <div className="space-y-2 px-4 pb-4">
            {slots.data?.length === 0 && <p className="text-sm text-subtle">—</p>}
            {slots.data?.map((s) => (
              <div key={s.start} className="flex items-center justify-between rounded-xl bg-success/10 px-3 py-2 text-sm">
                <span className="font-medium tabular-nums text-success">{s.start} – {s.end}</span>
                <span className="text-xs text-subtle">{Math.floor(s.minutes / 60) ? `${Math.floor(s.minutes / 60)}h ` : ""}{s.minutes % 60 ? `${s.minutes % 60}m` : ""}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("schedule.addActivity")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.title.trim()}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label={t("common.title")}><Input dir="auto" autoFocus value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label={t("common.date")}><Input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></Field>
              <Field label={t("schedule.start")}><Input type="time" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} /></Field>
              <Field label={t("schedule.end")}><Input type="time" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} /></Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("common.category")}><Select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{CATS.map((c) => <option key={c}>{c}</option>)}</Select></Field>
              <Field label={t("schedule.repeat")}><Select value={form.repeat} onChange={(e) => setForm({ ...form, repeat: e.target.value as Form["repeat"] })}>{(["none", "daily", "weekdays", "weekly"] as const).map((r) => <option key={r} value={r}>{t(`schedule.repeatOpts.${r}`)}</option>)}</Select></Field>
            </div>
            <Field label={t("common.notes")}><Textarea dir="auto" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
