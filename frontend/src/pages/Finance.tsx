import { useQuery } from "@tanstack/react-query";
import { Pencil, PiggyBank, Plus, Scale, Search, Trash2, TrendingDown, TrendingUp, Wallet } from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { CategoryDonut, DailyChart } from "../components/charts";
import { Badge, Button, Card, CardHeader, EmptyState, Field, Input, Loading, Modal, PageHeader, Segmented, Select, Stat } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Category, FinanceSummary, Transaction, TxType } from "../lib/types";
import { cn, fmtDate, money, todayISO } from "../lib/utils";

const PERIODS = ["this_week", "this_month", "last_month", "last_30_days", "this_year"] as const;
type Period = (typeof PERIODS)[number];

const RANGES: Record<Period, () => [string, string]> = {
  this_week: () => {
    const today = new Date(todayISO() + "T00:00:00Z");
    const back = (today.getUTCDay() - 6 + 7) % 7; // Saturday start
    const s = new Date(today.getTime() - back * 86400000);
    return [s.toISOString().slice(0, 10), new Date(s.getTime() + 6 * 86400000).toISOString().slice(0, 10)];
  },
  this_month: () => { const t = todayISO(); const [y, m] = t.split("-").map(Number); return [`${t.slice(0, 8)}01`, new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10)]; },
  last_month: () => { const [y, m] = todayISO().split("-").map(Number); return [new Date(Date.UTC(y, m - 2, 1)).toISOString().slice(0, 10), new Date(Date.UTC(y, m - 1, 0)).toISOString().slice(0, 10)]; },
  last_30_days: () => [todayISO(-29), todayISO()],
  this_year: () => [`${todayISO().slice(0, 4)}-01-01`, `${todayISO().slice(0, 4)}-12-31`],
};

interface Form { id?: number; type: TxType; amount: string; currency: string; category_id: string; description: string; occurred_on: string }

export default function Finance() {
  const { t, i18n } = useTranslation();
  const [period, setPeriod] = useState<Period>("this_month");
  const [type, setType] = useState<"" | TxType>("");
  const [q, setQ] = useState("");
  const [form, setForm] = useState<Form | null>(null);
  const [start, end] = useMemo(() => RANGES[period](), [period]);

  const summary = useQuery({ queryKey: ["finance-summary", period], queryFn: () => api.get<FinanceSummary>("/api/finance/summary", { period }) });
  const txs = useQuery({ queryKey: ["transactions", start, end, type, q], queryFn: () => api.get<Transaction[]>("/api/finance/transactions", { start, end, type, q, limit: 500 }) });
  const cats = useQuery({ queryKey: ["categories"], queryFn: () => api.get<Category[]>("/api/finance/categories"), staleTime: Infinity });
  const save = useSave<Partial<Form>>("post", ["transactions", "finance-summary"]);
  const patch = useSave<Partial<Form>>("patch", ["transactions", "finance-summary"]);
  const del = useSave("del", ["transactions", "finance-summary"]);

  const s = summary.data;
  const main = s?.total_in_main_currency;
  const cur = main?.currency ?? "EGP";
  const catName = (c: Category | null) => (c ? (i18n.language === "ar" && c.name_ar ? c.name_ar : c.name_en) : "—");

  const openNew = () => setForm({ type: "expense", amount: "", currency: cur, category_id: "", description: "", occurred_on: todayISO() });
  const openEdit = (tx: Transaction) => setForm({ id: tx.id, type: tx.type, amount: String(Number(tx.amount)), currency: tx.currency, category_id: tx.category_id ? String(tx.category_id) : "", description: tx.description, occurred_on: tx.occurred_on });

  const submit = () => {
    if (!form) return;
    const body = { type: form.type, amount: form.amount, currency: form.currency.toUpperCase(), category_id: form.category_id ? Number(form.category_id) : null, description: form.description, occurred_on: form.occurred_on } as unknown as Partial<Form>;
    const done = { onSuccess: () => setForm(null) };
    if (form.id) patch.mutate({ path: `/api/finance/transactions/${form.id}`, body }, done);
    else save.mutate({ path: "/api/finance/transactions", body }, done);
  };

  return (
    <div className="space-y-5">
      <PageHeader title={t("finance.title")} actions={<Button onClick={openNew}><Plus className="h-4 w-4" />{t("finance.addTx")}</Button>} />
      <Segmented value={period} onChange={setPeriod} options={PERIODS.map((p) => ({ value: p, label: t(`finance.period.${p}`) }))} />

      {summary.isLoading || !main ? <Loading /> : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label={t("finance.expense")} value={money(main.expense, cur)} icon={<TrendingDown className="h-4 w-4" />} tone="red" sub={`${t("finance.avgDaily")}: ${money(s!.avg_daily_expense, cur)}`} />
            <Stat label={t("finance.income")} value={money(main.income, cur)} icon={<TrendingUp className="h-4 w-4" />} tone="green" />
            <Stat label={t("finance.saving")} value={money(main.saving, cur)} icon={<PiggyBank className="h-4 w-4" />} />
            <Stat label={t("finance.net")} value={money(main.net, cur)} icon={<Scale className="h-4 w-4" />} tone={main.net < 0 ? "red" : "amber"} />
          </div>
          {main.excluded_currencies.length > 0 && <p className="text-xs text-warning">{t("finance.excluded", { list: main.excluded_currencies.join(", ") })}</p>}
          <div className="grid gap-5 lg:grid-cols-5">
            <Card className="min-w-0 lg:col-span-3">
              <CardHeader title={t("finance.trend")} />
              <div className="px-2 pb-3">{s!.daily.length ? <DailyChart data={s!.daily} currency={cur} /> : <EmptyState title={t("common.empty")} />}</div>
            </Card>
            <Card className="min-w-0 lg:col-span-2">
              <CardHeader title={t("finance.byCategory")} />
              <div className="px-4 pb-4">{s!.expenses_by_category.length ? <CategoryDonut data={s!.expenses_by_category} currency={cur} /> : <EmptyState title={t("common.empty")} />}</div>
            </Card>
          </div>
        </>
      )}

      <Card>
        <div className="flex flex-wrap items-center gap-2 border-b border-border p-3">
          <h3 className="me-auto ps-1 text-sm font-semibold">{t("finance.transactions")}</h3>
          <div className="relative">
            <Search className="pointer-events-none absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-subtle" />
            <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("common.search")} className="h-9 w-44 ps-9" />
          </div>
          <Segmented value={type} onChange={setType} options={[{ value: "", label: t("common.all") }, { value: "expense", label: t("finance.expense") }, { value: "income", label: t("finance.income") }, { value: "saving", label: t("finance.saving") }]} />
        </div>
        {txs.isLoading ? <Loading /> : txs.data?.length === 0 ? <EmptyState icon={<Wallet className="h-6 w-6" />} title={t("common.empty")} /> : (
          <ul className="divide-y divide-border">
            {txs.data?.map((tx) => (
              <li key={tx.id} className="group flex items-center gap-3 px-4 py-3">
                <span className="h-9 w-9 shrink-0 rounded-xl" style={{ background: `${tx.category?.color ?? "#64748b"}22`, border: `2px solid ${tx.category?.color ?? "#64748b"}` }} />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium" dir="auto">{tx.description || catName(tx.category)}</p>
                  <p className="text-xs text-subtle">{catName(tx.category)} · {fmtDate(tx.occurred_on, { weekday: "short", day: "numeric", month: "short" })}</p>
                </div>
                <span className={cn("text-sm font-semibold tabular-nums", tx.type === "income" ? "text-success" : tx.type === "saving" ? "text-primary" : "text-fg")}>
                  {tx.type === "income" ? "+" : tx.type === "expense" ? "−" : ""}{money(tx.amount, tx.currency)}
                </span>
                {tx.type === "saving" && <Badge color="primary">{t("finance.saving")}</Badge>}
                <div className="flex opacity-100 transition sm:opacity-0 sm:group-hover:opacity-100">
                  <Button variant="ghost" size="icon" onClick={() => openEdit(tx)} aria-label={t("common.edit")}><Pencil className="h-4 w-4" /></Button>
                  <Button variant="ghost" size="icon" onClick={() => confirm(t("common.confirmDelete")) && del.mutate({ path: `/api/finance/transactions/${tx.id}` })} aria-label={t("common.delete")}><Trash2 className="h-4 w-4" /></Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Modal open={!!form} onOpenChange={(o) => !o && setForm(null)} title={form?.id ? t("common.edit") : t("finance.addTx")}
        footer={<><Button variant="ghost" onClick={() => setForm(null)}>{t("common.cancel")}</Button><Button onClick={submit} loading={save.isPending || patch.isPending} disabled={!form?.amount}>{t("common.save")}</Button></>}>
        {form && (
          <div className="space-y-4">
            <Segmented value={form.type} onChange={(v) => setForm({ ...form, type: v, category_id: "" })} options={(["expense", "income", "saving"] as TxType[]).map((x) => ({ value: x, label: t(`finance.${x}`) }))} />
            <div className="grid grid-cols-3 gap-3">
              <Field label={t("common.amount")} className="col-span-2"><Input type="number" inputMode="decimal" min="0" step="0.01" autoFocus value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} /></Field>
              <Field label={t("common.currency")}><Input value={form.currency} maxLength={3} onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })} /></Field>
            </div>
            <Field label={t("common.description")}><Input dir="auto" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t("common.category")}>
                <Select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                  <option value="">—</option>
                  {cats.data?.filter((c) => c.kind === form.type).map((c) => <option key={c.id} value={c.id}>{catName(c)}</option>)}
                </Select>
              </Field>
              <Field label={t("common.date")}><Input type="date" value={form.occurred_on} onChange={(e) => setForm({ ...form, occurred_on: e.target.value })} /></Field>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
