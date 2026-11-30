import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, Bell, BookOpen, CalendarDays, PiggyBank, Scale, Send, Sparkles, Target, TrendingDown, TrendingUp } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { CategoryDonut, DailyChart } from "../components/charts";
import { Badge, Button, Card, CardHeader, EmptyState, Loading, Progress, Stat } from "../components/ui";
import { api } from "../lib/api";
import type { Dashboard as D } from "../lib/types";
import { fmtDate, fmtDateTime, fmtTime, money, relativeDays } from "../lib/utils";

export default function Dashboard() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [ask, setAsk] = useState("");
  const q = useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<D>("/api/dashboard"), refetchInterval: 60_000 });

  if (q.isLoading) return <Loading />;
  if (q.error || !q.data) return <EmptyState title={(q.error as Error)?.message || t("common.error")}><Button variant="outline" onClick={() => q.refetch()}>{t("common.retry")}</Button></EmptyState>;
  const d = q.data;
  const cur = d.currency;
  const hour = Number(d.now.slice(11, 13));
  const greeting = hour < 12 ? t("dashboard.greeting_morning") : hour < 17 ? t("dashboard.greeting_afternoon") : t("dashboard.greeting_evening");
  const change = d.finance.last_month.expense ? ((d.finance.month.expense - d.finance.last_month.expense) / d.finance.last_month.expense) * 100 : null;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (ask.trim()) nav("/assistant", { state: { message: ask.trim() } });
  };

  return (
    <div className="space-y-5">
      <div>
        <p className="text-sm text-subtle">{fmtDate(d.now.slice(0, 10), { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="mt-0.5 text-2xl font-semibold tracking-tight">{greeting} 👋</h1>
      </div>

      <form onSubmit={submit}>
        <Card className="flex items-center gap-2 p-2 ps-4">
          <Sparkles className="h-5 w-5 shrink-0 text-primary" />
          <input dir="auto" value={ask} onChange={(e) => setAsk(e.target.value)} placeholder={t("dashboard.quickAsk")} className="h-10 min-w-0 flex-1 bg-transparent text-sm focus:outline-none" />
          <Button type="submit" disabled={!ask.trim()} className="px-3 sm:px-4"><Send className="h-4 w-4 rtl:-scale-x-100 sm:hidden" /><span className="hidden sm:inline">{t("common.askAI")}</span></Button>
        </Card>
      </form>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label={t("dashboard.spentMonth")} value={money(d.finance.month.expense, cur)} icon={<TrendingDown className="h-4 w-4" />} tone="red"
          sub={change !== null && (
            <span className={change > 0 ? "text-danger" : "text-success"}>
              {change > 0 ? <ArrowUpRight className="inline h-3 w-3" /> : <ArrowDownRight className="inline h-3 w-3" />}
              {Math.abs(change).toFixed(0)}% {t("dashboard.vsLastMonth")}
            </span>
          )} />
        <Stat label={t("dashboard.incomeMonth")} value={money(d.finance.month.income, cur)} icon={<TrendingUp className="h-4 w-4" />} tone="green" />
        <Stat label={t("dashboard.savedMonth")} value={money(d.finance.month.saving, cur)} icon={<PiggyBank className="h-4 w-4" />} tone="primary" />
        <Stat label={t("dashboard.net")} value={money(d.finance.month.net, cur)} icon={<Scale className="h-4 w-4" />} tone={d.finance.month.net < 0 ? "red" : "amber"}
          sub={`${t("dashboard.spentToday")}: ${money(d.finance.today_expense, cur)}`} />
      </div>

      <div className="grid gap-5 lg:grid-cols-5">
        <Card className="min-w-0 lg:col-span-3">
          <CardHeader title={t("dashboard.dailySpending")} action={<Link to="/finance" className="text-xs text-primary">{t("common.viewAll")}</Link>} />
          <div className="px-2 pb-3"><DailyChart data={d.finance.daily} currency={cur} /></div>
        </Card>
        <Card className="min-w-0 lg:col-span-2">
          <CardHeader title={t("dashboard.spendingByCategory")} />
          <div className="px-4 pb-4">
            {d.finance.by_category.length ? <CategoryDonut data={d.finance.by_category} currency={cur} /> : <EmptyState title={t("common.empty")} />}
          </div>
        </Card>
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card>
          <CardHeader title={t("dashboard.todaySchedule")} icon={<CalendarDays className="h-4 w-4" />} action={<Link to="/schedule" className="text-xs text-primary">{t("common.viewAll")}</Link>} />
          <div className="space-y-2 px-4 pb-4">
            {d.today.length === 0 && <p className="py-3 text-sm text-subtle">{t("dashboard.noActivities")}</p>}
            {d.today.map((a) => (
              <div key={a.id} className="flex items-center gap-3 rounded-xl bg-muted/60 px-3 py-2">
                <span className="w-12 text-xs font-medium tabular-nums text-subtle">{fmtTime(a.start_time) || "—"}</span>
                <span className={a.status === "done" ? "flex-1 text-sm text-subtle line-through" : "flex-1 text-sm"}>{a.title}</span>
              </div>
            ))}
            {d.free_slots.length > 0 && (
              <div className="pt-1">
                <p className="mb-1.5 text-xs font-medium text-subtle">{t("dashboard.freeTime")}</p>
                <div className="flex flex-wrap gap-1.5">
                  {d.free_slots.map((s) => <Badge key={s.start} color="green">{s.start}–{s.end}</Badge>)}
                </div>
              </div>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title={t("dashboard.upcoming")} icon={<Bell className="h-4 w-4" />} action={<Link to="/reminders" className="text-xs text-primary">{t("common.viewAll")}</Link>} />
          <div className="space-y-2 px-4 pb-4">
            {d.reminders.length === 0 && <p className="py-3 text-sm text-subtle">{t("common.empty")}</p>}
            {d.reminders.map((r) => (
              <div key={r.id} className="rounded-xl bg-muted/60 px-3 py-2">
                <p className="text-sm" dir="auto">{r.title}</p>
                <p className="text-xs text-subtle">{fmtDateTime(r.remind_at)}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <CardHeader title={t("dashboard.activePlans")} icon={<Target className="h-4 w-4" />} action={<Link to="/plans" className="text-xs text-primary">{t("common.viewAll")}</Link>} />
          <div className="space-y-3 px-4 pb-4">
            {d.plans.length === 0 && <p className="py-3 text-sm text-subtle">{t("common.empty")}</p>}
            {d.plans.map((p) => {
              const days = relativeDays(p.deadline);
              return (
                <div key={p.id}>
                  <div className="mb-1 flex items-center justify-between gap-2 text-sm">
                    <span className="truncate" dir="auto">{p.title}</span>
                    <span className="text-xs tabular-nums text-subtle">{p.progress}%</span>
                  </div>
                  <Progress value={p.progress} />
                  {days !== null && (
                    <p className={`mt-1 text-xs ${p.overdue ? "text-danger" : "text-subtle"}`}>
                      {p.overdue ? t("common.overdue") : days === 0 ? t("common.dueToday") : t("common.daysLeft", { count: days })}
                    </p>
                  )}
                </div>
              );
            })}
            {d.courses.length > 0 && (
              <div className="border-t border-border pt-3">
                <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-subtle"><BookOpen className="h-3.5 w-3.5" />{t("dashboard.learning")}</p>
                {d.courses.map((c) => (
                  <div key={c.id} className="mb-2">
                    <div className="mb-1 flex justify-between text-sm"><span className="truncate">{c.title}</span><span className="text-xs text-subtle">{c.progress}%</span></div>
                    <Progress value={c.progress} color="bg-success" />
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
