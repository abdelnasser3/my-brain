import { useQuery } from "@tanstack/react-query";
import { Bell, Check, Pencil, Plus, Repeat, RotateCcw, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Badge, Button, Card, EmptyState, Field, Input, Loading, Modal, PageHeader, Segmented, Select, Textarea } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Reminder } from "../lib/types";
import { cn, fmtDateTime, toCairoInput, todayISO } from "../lib/utils";

interface Form { id?: number; title: string; notes: string; remind_at: string; repeat: Reminder["repeat"] }

export default function Reminders() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<"upcoming" | "sent" | "done">("upcoming");
  const [form, setForm] = useState<Form | null>(null);
  const q = useQuery({ queryKey: ["reminders", tab], queryFn: () => api.get<Reminder[]>("/api/reminders", { status: tab }) });
  const create = useSave("post", ["reminders"]);
  const patch = useSave("patch", ["reminders"]);
  const del = useSave("del", ["reminders"]);

  const rows = tab === "upcoming" ? q.data : [...(q.data ?? [])].reverse();
  const submit = () => {
    if (!form) return;
    const body = { title: form.title, notes: form.notes, remind_at: form.remind_at, repeat: form.repeat };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/reminders/${form.id}`, body }, done);
    else create.mutate({ path: "/api/reminders", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("reminders.title")} actions={<Button onClick={() => setForm({ title: "", notes: "", remind_at: `${todayISO(1)}T09:00`, repeat: "none" })}><Plus className="h-4 w-4" />{t("reminders.add")}</Button>} />
      <Segmented value={tab} onChange={setTab} options={(["upcoming", "sent", "done"] as const).map((v) => ({ value: v, label: t(`reminders.${v}`) }))} />
      <Card>
        {q.isLoading ? <Loading /> : !rows?.length ? <EmptyState icon={<Bell className="h-6 w-6" />} title={t("common.empty")} /> : (
          <ul className="divide-y divide-border">
            {rows.map((r) => {
              const past = new Date(r.remind_at).getTime() < Date.now();
              return (
                <li key={r.id} className="group flex items-center gap-3 px-4 py-3">
                  <span className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-xl", r.status === "done" ? "bg-success/10 text-success" : "bg-primary-soft text-primary")}><Bell className="h-4 w-4" /></span>
                  <div className="min-w-0 flex-1">
                    <p className={cn("text-sm font-medium", r.status === "done" && "text-subtle line-through")} dir="auto">{r.title}</p>
                    <p className={cn("text-xs", past && r.status === "pending" ? "text-warning" : "text-subtle")}>{fmtDateTime(r.remind_at)}</p>
                    {r.notes && <p className="mt-0.5 text-xs text-subtle" dir="auto">{r.notes}</p>}
                  </div>
                  {r.repeat !== "none" && <Badge color="primary"><Repeat className="h-3 w-3" />{t(`reminders.repeatOpts.${r.repeat}`)}</Badge>}
                  <div className="flex opacity-100 sm:opacity-0 sm:group-hover:opacity-100">
                    {r.status !== "done" ? (
                      <Button variant="ghost" size="icon" title={t("common.markDone")} onClick={() => patch.mutate({ path: `/api/reminders/${r.id}`, body: { status: "done" } })}><Check className="h-4 w-4" /></Button>
                    ) : (
                      <Button variant="ghost" size="icon" onClick={() => patch.mutate({ path: `/api/reminders/${r.id}`, body: { status: "pending" } })}><RotateCcw className="h-4 w-4" /></Button>
                    )}
                    <Button variant="ghost" size="icon" onClick={() => setForm({ id: r.id, title: r.title, notes: r.notes, remind_at: toCairoInput(r.remind_at), repeat: r.repeat })}><Pencil className="h-4 w-4" /></Button>
                    <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/reminders/${r.id}` })}><Trash2 className="h-4 w-4" /></Button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </Card>

      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("reminders.add")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.title.trim() || !form?.remind_at}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label={t("common.title")}><Input dir="auto" autoFocus value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("reminders.when")} hint="Africa/Cairo"><Input type="datetime-local" value={form.remind_at} onChange={(e) => setForm({ ...form, remind_at: e.target.value })} /></Field>
              <Field label={t("reminders.repeat")}><Select value={form.repeat} onChange={(e) => setForm({ ...form, repeat: e.target.value as Form["repeat"] })}>{(["none", "daily", "weekly", "monthly"] as const).map((r) => <option key={r} value={r}>{t(`reminders.repeatOpts.${r}`)}</option>)}</Select></Field>
            </div>
            <Field label={t("common.notes")}><Textarea dir="auto" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
