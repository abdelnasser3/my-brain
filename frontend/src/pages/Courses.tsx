import { useQuery } from "@tanstack/react-query";
import { BookOpen, ExternalLink, Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Badge, Button, Card, EmptyState, Field, Input, Loading, Modal, PageHeader, Progress, Select, Textarea } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Course } from "../lib/types";
import { fmtDate } from "../lib/utils";

interface Form { id?: number; title: string; provider: string; url: string; status: Course["status"]; progress: number; notes: string }
const COLS: Course["status"][] = ["in_progress", "planned", "completed"];
const colColor = { in_progress: "primary", planned: "gray", completed: "green" } as const;

export default function Courses() {
  const { t } = useTranslation();
  const [form, setForm] = useState<Form | null>(null);
  const q = useQuery({ queryKey: ["courses"], queryFn: () => api.get<Course[]>("/api/courses") });
  const create = useSave("post", ["courses"]);
  const patch = useSave("patch", ["courses"]);
  const del = useSave("del", ["courses"]);

  const submit = () => {
    if (!form) return;
    const body = { title: form.title, provider: form.provider, url: form.url, status: form.status, progress: form.progress, notes: form.notes };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/courses/${form.id}`, body }, done);
    else create.mutate({ path: "/api/courses", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("courses.title")} actions={<Button onClick={() => setForm({ title: "", provider: "", url: "", status: "planned", progress: 0, notes: "" })}><Plus className="h-4 w-4" />{t("courses.add")}</Button>} />
      {q.isLoading ? <Loading /> : !q.data?.length ? <Card><EmptyState icon={<BookOpen className="h-6 w-6" />} title={t("common.empty")} /></Card> : (
        <div className="grid gap-5 lg:grid-cols-3">
          {COLS.map((col) => {
            const items = q.data!.filter((c) => c.status === col);
            return (
              <div key={col}>
                <div className="mb-3 flex items-center gap-2"><Badge color={colColor[col]}>{t(`courses.status.${col}`)}</Badge><span className="text-xs text-subtle">{items.length}</span></div>
                <div className="space-y-3">
                  {items.map((c) => (
                    <Card key={c.id} className="group p-4">
                      <div className="flex items-start gap-2">
                        <div className="min-w-0 flex-1">
                          <h3 className="font-semibold" dir="auto">{c.title}</h3>
                          <p className="text-xs text-subtle">{[c.provider, c.start_date && fmtDate(c.start_date), c.finish_date && `→ ${fmtDate(c.finish_date)}`].filter(Boolean).join(" · ")}</p>
                        </div>
                        {c.url && <a href={c.url} target="_blank" rel="noreferrer" className="text-subtle hover:text-primary"><ExternalLink className="h-4 w-4" /></a>}
                      </div>
                      {col !== "planned" && (
                        <div className="mt-3 flex items-center gap-2">
                          <Progress value={c.progress} className="flex-1" color={col === "completed" ? "bg-success" : undefined} />
                          <span className="text-xs tabular-nums">{c.progress}%</span>
                        </div>
                      )}
                      {col === "in_progress" && (
                        <input key={c.progress} type="range" min={0} max={100} step={5} defaultValue={c.progress} aria-label={t("common.progress")}
                          onPointerUp={(e) => patch.mutate({ path: `/api/courses/${c.id}`, body: { progress: Number(e.currentTarget.value) } })}
                          onKeyUp={(e) => patch.mutate({ path: `/api/courses/${c.id}`, body: { progress: Number(e.currentTarget.value) } })}
                          className="mt-2 w-full accent-[rgb(var(--primary))]" />
                      )}
                      {c.notes && <p className="mt-2 text-sm text-subtle" dir="auto">{c.notes}</p>}
                      <div className="mt-2 flex justify-end gap-1 opacity-100 sm:opacity-0 sm:group-hover:opacity-100">
                        {col === "planned" && <Button size="sm" variant="secondary" onClick={() => patch.mutate({ path: `/api/courses/${c.id}`, body: { status: "in_progress" } })}>{t("courses.status.in_progress")}</Button>}
                        <Button variant="ghost" size="icon" onClick={() => setForm({ id: c.id, title: c.title, provider: c.provider, url: c.url, status: c.status, progress: c.progress, notes: c.notes })}><Pencil className="h-4 w-4" /></Button>
                        <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/courses/${c.id}` })}><Trash2 className="h-4 w-4" /></Button>
                      </div>
                    </Card>
                  ))}
                  {items.length === 0 && <p className="rounded-2xl border border-dashed border-border p-4 text-center text-xs text-subtle">—</p>}
                </div>
              </div>
            );
          })}
        </div>
      )}
      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("courses.add")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.title.trim()}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label={t("common.title")}><Input dir="auto" autoFocus value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("courses.provider")}><Input value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })} /></Field>
              <Field label={t("common.status")}><Select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as Course["status"] })}>{COLS.map((s) => <option key={s} value={s}>{t(`courses.status.${s}`)}</option>)}</Select></Field>
            </div>
            <Field label={t("common.url")}><Input type="url" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} /></Field>
            <Field label={`${t("common.progress")}: ${form.progress}%`}><input type="range" min={0} max={100} step={5} value={form.progress} onChange={(e) => setForm({ ...form, progress: Number(e.target.value) })} className="w-full accent-[rgb(var(--primary))]" /></Field>
            <Field label={t("common.notes")}><Textarea dir="auto" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
