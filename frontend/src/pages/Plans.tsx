import { useQuery } from "@tanstack/react-query";
import { CalendarClock, ChevronDown, Pencil, Plus, Sparkles, Target, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { Badge, Button, Card, EmptyState, Field, Input, Loading, Modal, PageHeader, Progress, Segmented, Select, Textarea, priorityColor } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Plan, PlanStatus, Priority } from "../lib/types";
import { cn, fmtDate, relativeDays } from "../lib/utils";

interface Form { id?: number; parent_id: number | null; title: string; description: string; priority: Priority; status: PlanStatus; start_date: string; deadline: string; progress: number; hasChildren?: boolean }

const statusColor: Record<PlanStatus, string> = { todo: "gray", in_progress: "primary", done: "green", cancelled: "red" };

function Deadline({ plan }: { plan: Plan }) {
  const { t } = useTranslation();
  const days = relativeDays(plan.deadline);
  if (days === null) return null;
  const late = days < 0 && plan.status !== "done";
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs", late ? "text-danger" : "text-subtle")}>
      <CalendarClock className="h-3.5 w-3.5" />
      {fmtDate(plan.deadline)} · {plan.status === "done" ? "" : late ? t("common.overdue") : days === 0 ? t("common.dueToday") : t("common.daysLeft", { count: days })}
    </span>
  );
}

function PlanNode({ plan, depth, onEdit, onAdd, onToggle, onDelete }: {
  plan: Plan; depth: number; onEdit: (p: Plan) => void; onAdd: (p: Plan) => void; onToggle: (p: Plan) => void; onDelete: (p: Plan) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className={cn(depth > 0 && "border-s-2 border-border ps-3 ms-2")}>
      <div className="group flex items-start gap-3 rounded-xl px-2 py-2 hover:bg-muted/60">
        <input type="checkbox" checked={plan.status === "done"} onChange={() => onToggle(plan)} className="mt-1 h-4 w-4 shrink-0 accent-[rgb(var(--primary))]" aria-label={t("common.markDone")} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className={cn("text-sm font-medium", plan.status === "done" && "text-subtle line-through")} dir="auto">{plan.title}</span>
            {plan.priority === "high" && <Badge color="red">{t("priority.high")}</Badge>}
            {plan.status === "in_progress" && <Badge color="primary">{plan.progress}%</Badge>}
          </div>
          <Deadline plan={plan} />
        </div>
        <div className="flex opacity-100 transition sm:opacity-0 sm:group-hover:opacity-100">
          {depth < 2 && <Button variant="ghost" size="icon" onClick={() => onAdd(plan)} title={t("plans.addSub")}><Plus className="h-4 w-4" /></Button>}
          <Button variant="ghost" size="icon" onClick={() => onEdit(plan)} title={t("common.edit")}><Pencil className="h-4 w-4" /></Button>
          <Button variant="ghost" size="icon" onClick={() => onDelete(plan)} title={t("common.delete")}><Trash2 className="h-4 w-4" /></Button>
        </div>
      </div>
      {plan.children.map((c) => <PlanNode key={c.id} plan={c} depth={depth + 1} onEdit={onEdit} onAdd={onAdd} onToggle={onToggle} onDelete={onDelete} />)}
    </div>
  );
}

export default function Plans() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [filter, setFilter] = useState<"active" | "done" | "all">("active");
  const [form, setForm] = useState<Form | null>(null);
  const [collapsed, setCollapsed] = useState<Record<number, boolean>>({});
  const q = useQuery({ queryKey: ["plans", filter], queryFn: () => api.get<Plan[]>("/api/plans", { status: filter === "all" ? undefined : filter }) });
  const create = useSave("post", ["plans"]);
  const patch = useSave("patch", ["plans"]);
  const del = useSave("del", ["plans"]);

  const blank = (parent: Plan | null = null): Form => ({ parent_id: parent?.id ?? null, title: "", description: "", priority: "medium", status: "todo", start_date: "", deadline: "", progress: 0 });
  const edit = (p: Plan) => setForm({ id: p.id, parent_id: p.parent_id, title: p.title, description: p.description, priority: p.priority, status: p.status, start_date: p.start_date ?? "", deadline: p.deadline ?? "", progress: p.progress, hasChildren: p.children.length > 0 });
  const toggle = (p: Plan) => patch.mutate({ path: `/api/plans/${p.id}`, body: { status: p.status === "done" ? "in_progress" : "done", ...(p.status === "done" ? { progress: 0 } : {}) } }, {});
  const remove = (p: Plan) => confirm(`${t("common.confirmDelete")}\n${p.title}`) && del.mutate({ path: `/api/plans/${p.id}` });

  const submit = () => {
    if (!form) return;
    const body = { title: form.title, description: form.description, priority: form.priority, status: form.status, start_date: form.start_date || null, deadline: form.deadline || null, ...(form.hasChildren ? {} : { progress: form.progress }) };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/plans/${form.id}`, body }, done);
    else create.mutate({ path: "/api/plans", body: { ...body, parent_id: form.parent_id } }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("plans.title")} actions={<Button onClick={() => setForm(blank())}><Plus className="h-4 w-4" />{t("plans.addPlan")}</Button>} />
      <Segmented value={filter} onChange={setFilter} options={(["active", "done", "all"] as const).map((v) => ({ value: v, label: t(`plans.filter.${v}`) }))} />

      {q.isLoading ? <Loading /> : !q.data?.length ? (
        <Card><EmptyState icon={<Target className="h-6 w-6" />} title={t("plans.empty")}>
          <Button variant="secondary" onClick={() => nav("/assistant", { state: { message: (t("assistant.examples", { returnObjects: true }) as string[])[4] } })}><Sparkles className="h-4 w-4" />{t("plans.breakDown")}</Button>
        </EmptyState></Card>
      ) : (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          {q.data.map((p) => (
            <Card key={p.id} className="p-4">
              <div className="flex items-start gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold" dir="auto">{p.title}</h3>
                    <Badge color={statusColor[p.status]}>{t(`plans.status.${p.status}`)}</Badge>
                    <Badge color={priorityColor(p.priority)}>{t(`priority.${p.priority}`)}</Badge>
                  </div>
                  {p.description && <p className="mt-1 text-sm text-subtle" dir="auto">{p.description}</p>}
                  <div className="mt-1"><Deadline plan={p} /></div>
                </div>
                <div className="flex">
                  <Button variant="ghost" size="icon" onClick={() => edit(p)}><Pencil className="h-4 w-4" /></Button>
                  <Button variant="ghost" size="icon" onClick={() => remove(p)}><Trash2 className="h-4 w-4" /></Button>
                </div>
              </div>
              <div className="mt-3 flex items-center gap-3">
                <Progress value={p.progress} className="flex-1" />
                <span className="text-sm font-semibold tabular-nums">{p.progress}%</span>
              </div>
              {p.children.length > 0 && (
                <div className="mt-3">
                  <button className="mb-1 flex items-center gap-1 text-xs font-medium text-subtle hover:text-fg" onClick={() => setCollapsed((c) => ({ ...c, [p.id]: !c[p.id] }))}>
                    <ChevronDown className={cn("h-4 w-4 transition", collapsed[p.id] && "-rotate-90 rtl:rotate-90")} />
                    {p.children.filter((c) => c.status === "done").length}/{p.children.length} {t("plans.subPlans")}
                  </button>
                  {!collapsed[p.id] && p.children.map((c) => <PlanNode key={c.id} plan={c} depth={1} onEdit={edit} onAdd={(x) => setForm(blank(x))} onToggle={toggle} onDelete={remove} />)}
                </div>
              )}
              <div className="mt-3 flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => setForm(blank(p))}><Plus className="h-3.5 w-3.5" />{t("plans.addSub")}</Button>
                {p.children.length === 0 && (
                  <Button size="sm" variant="secondary" onClick={() => nav("/assistant", { state: { message: `Break down my plan "${p.title}" (plan id ${p.id}) into smaller sub-plans with deadlines.` } })}>
                    <Sparkles className="h-3.5 w-3.5" />{t("plans.breakDown")}
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : form?.parent_id ? t("plans.addSub") : t("plans.addPlan")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.title.trim()}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label={t("common.title")}><Input dir="auto" autoFocus value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label={t("common.description")}><Textarea dir="auto" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("common.priority")}>
                <Select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value as Priority })}>
                  {(["low", "medium", "high"] as const).map((p) => <option key={p} value={p}>{t(`priority.${p}`)}</option>)}
                </Select>
              </Field>
              <Field label={t("common.status")}>
                <Select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as PlanStatus })}>
                  {(["todo", "in_progress", "done", "cancelled"] as const).map((s) => <option key={s} value={s}>{t(`plans.status.${s}`)}</option>)}
                </Select>
              </Field>
              <Field label={t("common.startDate")}><Input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></Field>
              <Field label={t("common.deadline")}><Input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} /></Field>
            </div>
            {!form.hasChildren && (
              <Field label={`${t("common.progress")}: ${form.progress}%`}>
                <input type="range" min={0} max={100} step={5} value={form.progress} onChange={(e) => setForm({ ...form, progress: Number(e.target.value) })} className="w-full accent-[rgb(var(--primary))]" />
              </Field>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
