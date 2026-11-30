import { useQuery } from "@tanstack/react-query";
import { BarChart3, CheckCircle2, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CategoryDonut, CompareBars, DailyChart } from "../components/charts";
import { Badge, Button, Card, CardHeader, EmptyState, Loading, PageHeader, Segmented, Stat } from "../components/ui";
import { api } from "../lib/api";
import { useSave } from "../lib/hooks";
import type { Report } from "../lib/types";
import { cn, fmtDate, money } from "../lib/utils";

export default function Reports() {
  const { t, i18n } = useTranslation();
  const [period, setPeriod] = useState<"weekly" | "monthly">("weekly");
  const [selected, setSelected] = useState<number | null>(null);
  const list = useQuery({ queryKey: ["reports", period], queryFn: () => api.get<Report[]>("/api/reports", { period }) });
  const gen = useSave("post", ["reports"]);

  useEffect(() => setSelected(null), [period]);
  const rep = list.data?.find((r) => r.id === selected) ?? list.data?.[0];

  const generate = (which: "current" | "previous") =>
    gen.mutate({ path: `/api/reports/generate?period=${period}&which=${which}&language=${i18n.language}` }, { onSuccess: (r) => setSelected((r as Report).id) });

  return (
    <div className="space-y-5">
      <PageHeader title={t("reports.title")} actions={<>
        <Button variant="outline" onClick={() => generate("previous")} loading={gen.isPending}>{t("reports.previous")}</Button>
        <Button onClick={() => generate("current")} loading={gen.isPending}><Sparkles className="h-4 w-4" />{t("reports.current")}</Button>
      </>} />
      <Segmented value={period} onChange={setPeriod} options={[{ value: "weekly", label: t("reports.weekly") }, { value: "monthly", label: t("reports.monthly") }]} />

      {list.isLoading ? <Loading /> : !rep ? <Card><EmptyState icon={<BarChart3 className="h-6 w-6" />} title={t("reports.noReports")} /></Card> : (
        <>
          <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-thin">
            {list.data!.map((r) => (
              <button key={r.id} onClick={() => setSelected(r.id)} className={cn("shrink-0 rounded-xl border px-3 py-1.5 text-xs font-medium", r.id === rep.id ? "border-primary bg-primary-soft text-primary" : "border-border bg-surface text-subtle")}>
                {fmtDate(r.period_start)} – {fmtDate(r.period_end)}
              </button>
            ))}
          </div>
          <ReportView rep={rep} />
        </>
      )}
    </div>
  );
}

function ReportView({ rep }: { rep: Report }) {
  const { t } = useTranslation();
  const f = rep.stats.finance;
  const p = rep.stats.productivity;
  const cur = f.total_in_main_currency.currency;
  const ch = f.expense_change_pct;
  return (
    <div className="space-y-5">
      {rep.ai_summary && (
        <Card className="border-primary/30 bg-primary-soft/40">
          <CardHeader title={t("reports.aiSummary")} icon={<Sparkles className="h-4 w-4" />} />
          <div className="prose-chat px-4 pb-4 text-sm leading-relaxed" dir="auto"><ReactMarkdown remarkPlugins={[remarkGfm]}>{rep.ai_summary}</ReactMarkdown></div>
        </Card>
      )}

      <h2 className="text-sm font-semibold text-subtle">{t("reports.money")}</h2>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label={t("finance.expense")} value={money(f.total_in_main_currency.expense, cur)} tone="red"
          sub={ch !== null && <span className={ch > 0 ? "text-danger" : "text-success"}>{ch > 0 ? "+" : ""}{ch}% {t("reports.change")}</span>} />
        <Stat label={t("finance.income")} value={money(f.total_in_main_currency.income, cur)} tone="green" />
        <Stat label={t("finance.saving")} value={money(f.total_in_main_currency.saving, cur)} />
        <Stat label={t("finance.avgDaily")} value={money(f.avg_daily_expense, cur)} tone="amber" />
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card><CardHeader title={t("finance.trend")} /><div className="px-2 pb-3"><DailyChart data={f.daily} currency={cur} height={200} /></div></Card>
        <Card><CardHeader title={t("finance.byCategory")} /><div className="px-4 pb-4">{f.expenses_by_category.length ? <CategoryDonut data={f.expenses_by_category} currency={cur} /> : <EmptyState title={t("common.empty")} />}</div></Card>
      </div>
      {f.category_vs_previous.length > 0 && (
        <Card><CardHeader title={t("reports.change")} /><div className="px-2 pb-3"><CompareBars data={f.category_vs_previous} currency={cur} /></div></Card>
      )}

      <h2 className="text-sm font-semibold text-subtle">{t("reports.productivity")}</h2>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label={t("reports.plansDone")} value={p.plans_completed.length} tone="green" />
        <Stat label={t("reports.activitiesDone")} value={`${p.activities_done}/${p.activities_scheduled}`} />
        <Stat label={t("reports.planned")} value={p.planned_hours} tone="amber" />
        <Stat label={t("reports.notesCreated")} value={p.notes_created} />
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title={t("reports.plansDone")} />
          <ul className="space-y-1.5 px-4 pb-4">
            {p.plans_completed.length === 0 && <li className="text-sm text-subtle">—</li>}
            {p.plans_completed.map((x) => <li key={x.id} className="flex items-center gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-success" />{x.title}</li>)}
          </ul>
        </Card>
        <Card>
          <CardHeader title={t("reports.overdue")} />
          <ul className="space-y-1.5 px-4 pb-4">
            {p.overdue_plans.length === 0 && <li className="text-sm text-subtle">—</li>}
            {p.overdue_plans.map((x) => <li key={x.id} className="flex items-center justify-between text-sm"><span>{x.title}</span><Badge color="red">{fmtDate(x.deadline)}</Badge></li>)}
          </ul>
        </Card>
      </div>
    </div>
  );
}
