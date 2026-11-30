import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useTranslation } from "react-i18next";
import type { CategoryTotal, DailyRow } from "../lib/types";
import { fmtDate, money } from "../lib/utils";

const tooltipStyle = {
  backgroundColor: "rgb(var(--surface))", border: "1px solid rgb(var(--border))", borderRadius: 12, fontSize: 12, color: "rgb(var(--fg))",
};

export function DailyChart({ data, currency, height = 220 }: { data: DailyRow[]; currency: string; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="exp" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgb(var(--primary))" stopOpacity={0.35} />
            <stop offset="100%" stopColor="rgb(var(--primary))" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="rgb(var(--border))" strokeDasharray="3 3" />
        <XAxis dataKey="date" tickFormatter={(d) => fmtDate(d, { day: "numeric" })} tick={{ fontSize: 11, fill: "rgb(var(--subtle))" }} axisLine={false} tickLine={false} minTickGap={12} />
        <YAxis tick={{ fontSize: 11, fill: "rgb(var(--subtle))" }} axisLine={false} tickLine={false} width={48} tickFormatter={(v) => (v >= 1000 ? `${Math.round(v / 100) / 10}k` : String(v))} />
        <Tooltip contentStyle={tooltipStyle} labelFormatter={(d) => fmtDate(String(d), { weekday: "short", day: "numeric", month: "short" })} formatter={(v: number) => money(v, currency)} />
        <Area type="monotone" dataKey="expense" stroke="rgb(var(--primary))" strokeWidth={2} fill="url(#exp)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function CategoryDonut({ data, currency }: { data: CategoryTotal[]; currency: string }) {
  const { i18n } = useTranslation();
  const rows = data.filter((d) => d.currency === currency);
  const total = rows.reduce((s, r) => s + r.total, 0);
  const name = (r: CategoryTotal) => (i18n.language === "ar" && r.category_ar ? r.category_ar : r.category);
  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row">
      <div className="relative h-44 w-44 shrink-0">
        <ResponsiveContainer>
          <PieChart>
            <Pie data={rows} dataKey="total" nameKey="category" innerRadius={52} outerRadius={80} paddingAngle={2} stroke="none">
              {rows.map((r) => <Cell key={r.category} fill={r.color} />)}
            </Pie>
            <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => money(v, currency)} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-subtle">{currency}</span>
          <span className="text-sm font-semibold tabular-nums">{Math.round(total).toLocaleString()}</span>
        </div>
      </div>
      <ul className="w-full min-w-0 flex-1 space-y-1.5">
        {rows.slice(0, 7).map((r) => (
          <li key={r.category} className="flex min-w-0 items-center gap-2 text-sm">
            <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: r.color }} />
            <span className="flex-1 truncate">{name(r)}</span>
            <span className="shrink-0 tabular-nums text-subtle">{total ? Math.round((r.total / total) * 100) : 0}%</span>
            <span className="shrink-0 text-end font-medium tabular-nums">{money(r.total, currency)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function CompareBars({ data, currency }: { data: { category: string; total: number; previous: number }[]; currency: string }) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(160, data.length * 38)}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16 }}>
        <CartesianGrid horizontal={false} stroke="rgb(var(--border))" strokeDasharray="3 3" />
        <XAxis type="number" tick={{ fontSize: 11, fill: "rgb(var(--subtle))" }} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="category" width={90} tick={{ fontSize: 12, fill: "rgb(var(--fg))" }} axisLine={false} tickLine={false} />
        <Tooltip contentStyle={tooltipStyle} formatter={(v: number) => money(v, currency)} />
        <Bar dataKey="previous" fill="rgb(var(--border))" radius={[0, 4, 4, 0]} barSize={10} />
        <Bar dataKey="total" fill="rgb(var(--primary))" radius={[0, 4, 4, 0]} barSize={10} />
      </BarChart>
    </ResponsiveContainer>
  );
}
