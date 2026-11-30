import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Gift, Pencil, Plus, ShoppingBag, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Badge, Button, Card, EmptyState, Field, Input, Loading, Modal, PageHeader, Segmented, Select, Textarea, priorityColor } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Priority, WishItem } from "../lib/types";
import { cn, money } from "../lib/utils";

interface Form { id?: number; name: string; price: string; currency: string; url: string; priority: Priority; status: WishItem["status"]; notes: string }

export default function Wishlist() {
  const { t } = useTranslation();
  const [status, setStatus] = useState<WishItem["status"]>("wanted");
  const [form, setForm] = useState<Form | null>(null);
  const q = useQuery({ queryKey: ["wishlist", status], queryFn: () => api.get<WishItem[]>("/api/wishlist", { status }) });
  const create = useSave("post", ["wishlist"]);
  const patch = useSave("patch", ["wishlist"]);
  const del = useSave("del", ["wishlist"]);

  const totals = (q.data ?? []).reduce<Record<string, number>>((acc, w) => {
    if (w.price !== null) acc[w.currency] = (acc[w.currency] ?? 0) + Number(w.price);
    return acc;
  }, {});

  const submit = () => {
    if (!form) return;
    const body = { name: form.name, price: form.price === "" ? null : form.price, currency: form.currency || null, url: form.url, priority: form.priority, status: form.status, notes: form.notes };
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/wishlist/${form.id}`, body }, done);
    else create.mutate({ path: "/api/wishlist", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("wishlist.title")}
        subtitle={Object.keys(totals).length > 0 && `${t("wishlist.total")}: ${Object.entries(totals).map(([c, v]) => money(v, c)).join(" + ")}`}
        actions={<Button onClick={() => setForm({ name: "", price: "", currency: "EGP", url: "", priority: "medium", status: "wanted", notes: "" })}><Plus className="h-4 w-4" />{t("wishlist.add")}</Button>} />
      <Segmented value={status} onChange={setStatus} options={(["wanted", "bought", "dropped"] as const).map((s) => ({ value: s, label: t(`wishlist.status.${s}`) }))} />
      {q.isLoading ? <Loading /> : !q.data?.length ? <Card><EmptyState icon={<Gift className="h-6 w-6" />} title={t("common.empty")} /></Card> : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {q.data.map((w) => (
            <Card key={w.id} className="group flex flex-col p-4">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary-soft text-primary"><ShoppingBag className="h-5 w-5" /></span>
                <div className="min-w-0 flex-1">
                  <h3 className={cn("font-semibold", w.status === "bought" && "line-through text-subtle")} dir="auto">{w.name}</h3>
                  <p className="text-lg font-semibold tabular-nums">{w.price !== null ? money(w.price, w.currency) : "—"}</p>
                </div>
                <Badge color={priorityColor(w.priority)}>{t(`priority.${w.priority}`)}</Badge>
              </div>
              {w.notes && <p className="mt-2 text-sm text-subtle" dir="auto">{w.notes}</p>}
              <div className="mt-auto flex items-center gap-1 pt-3">
                {w.url && <a href={w.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-primary"><ExternalLink className="h-3.5 w-3.5" />{t("common.url")}</a>}
                <div className="ms-auto flex">
                  {w.status === "wanted" && <Button size="sm" variant="secondary" onClick={() => patch.mutate({ path: `/api/wishlist/${w.id}`, body: { status: "bought" } })}>{t("wishlist.markBought")}</Button>}
                  <Button variant="ghost" size="icon" onClick={() => setForm({ id: w.id, name: w.name, price: w.price === null ? "" : String(Number(w.price)), currency: w.currency, url: w.url, priority: w.priority, status: w.status, notes: w.notes })}><Pencil className="h-4 w-4" /></Button>
                  <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/wishlist/${w.id}` })}><Trash2 className="h-4 w-4" /></Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("wishlist.add")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={create.isPending || patch.isPending} disabled={!form?.name.trim()}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label={t("wishlist.name")}><Input dir="auto" autoFocus value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label={t("wishlist.price")} className="col-span-2"><Input type="number" inputMode="decimal" min="0" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></Field>
              <Field label={t("common.currency")}><Input maxLength={3} value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })} /></Field>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("common.priority")}><Select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value as Priority })}>{(["low", "medium", "high"] as const).map((p) => <option key={p} value={p}>{t(`priority.${p}`)}</option>)}</Select></Field>
              <Field label={t("common.status")}><Select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as WishItem["status"] })}>{(["wanted", "bought", "dropped"] as const).map((s) => <option key={s} value={s}>{t(`wishlist.status.${s}`)}</option>)}</Select></Field>
            </div>
            <Field label={t("common.url")}><Input type="url" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} /></Field>
            <Field label={t("common.notes")}><Textarea dir="auto" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </div>
  );
}
