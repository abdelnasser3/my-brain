export type TxType = "income" | "expense" | "saving";
export type Priority = "low" | "medium" | "high";

export interface Category { id: number; name_en: string; name_ar: string; kind: TxType; icon: string; color: string }
export interface Transaction {
  id: number; type: TxType; amount: string; currency: string; category_id: number | null;
  category: Category | null; description: string; occurred_on: string; created_at: string;
}
export interface Totals { currency?: string; income: number; expense: number; saving: number; net: number; excluded_currencies?: string[] }
export interface CategoryTotal { category: string; category_ar: string; color: string; currency: string; total: number; count: number }
export interface DailyRow { date: string; income: number; expense: number; saving: number }
export interface FinanceSummary {
  start: string; end: string; transaction_count: number;
  totals_by_currency: Record<string, Totals>;
  total_in_main_currency: Totals & { currency: string; excluded_currencies: string[] };
  avg_daily_expense: number; expenses_by_category: CategoryTotal[]; daily: DailyRow[];
  largest_expenses: { id: number; amount: number; currency: string; description: string; date: string; category: string | null }[];
}

export type PlanStatus = "todo" | "in_progress" | "done" | "cancelled";
export interface Plan {
  id: number; parent_id: number | null; title: string; description: string; priority: Priority; status: PlanStatus;
  start_date: string | null; deadline: string | null; progress: number; completed_at: string | null; created_at: string;
  children: Plan[];
}

export interface Activity {
  id: number; title: string; date: string; start_time: string | null; end_time: string | null; category: string;
  status: "planned" | "done" | "skipped"; repeat: "none" | "daily" | "weekdays" | "weekly"; notes: string; plan_id: number | null;
}
export interface Slot { start: string; end: string; minutes: number }
export interface Availability { id?: number; weekday: number; start_time: string; end_time: string }

export interface Reminder {
  id: number; title: string; notes: string; remind_at: string; repeat: "none" | "daily" | "weekly" | "monthly";
  status: "pending" | "sent" | "done"; sent_at: string | null; created_at: string;
}
export interface Note { id: number; title: string; content: string; kind: "note" | "idea" | "thought"; tags: string[]; pinned: boolean; created_at: string; updated_at: string }
export interface WishItem { id: number; name: string; price: string | null; currency: string; url: string; priority: Priority; status: "wanted" | "bought" | "dropped"; notes: string; created_at: string }
export interface Course {
  id: number; title: string; provider: string; url: string; status: "planned" | "in_progress" | "completed"; progress: number;
  start_date: string | null; finish_date: string | null; notes: string; plan_id: number | null; created_at: string;
}

export interface ReportStats {
  period: { start: string; end: string; days: number };
  finance: {
    totals_by_currency: Record<string, Totals>; total_in_main_currency: Totals & { currency: string };
    avg_daily_expense: number; expenses_by_category: CategoryTotal[]; daily: DailyRow[];
    largest_expenses: FinanceSummary["largest_expenses"]; previous_period_expense: number; expense_change_pct: number | null;
    category_vs_previous: { category: string; total: number; previous: number }[];
  };
  productivity: {
    plans_completed: { id: number; title: string }[];
    active_plans: { id: number; title: string; progress: number; deadline: string | null }[];
    overdue_plans: { id: number; title: string; deadline: string }[];
    activities_scheduled: number; activities_done: number; planned_hours: number;
    reminders_total: number; reminders_done: number; notes_created: number;
    courses_in_progress: { id: number; title: string; progress: number }[];
    courses_completed: { id: number; title: string }[];
  };
}
export interface Report { id: number; period: "weekly" | "monthly"; period_start: string; period_end: string; stats: ReportStats; ai_summary: string; created_at: string }

export interface ChatAction { id?: number; tool: string; summary: string; entity_type: string; entity_ids: number[]; undoable: boolean; undone?: boolean }
export interface ChatMessage { id: number | string; role: "user" | "assistant"; content: string; actions: ChatAction[]; created_at: string; pending?: boolean; error?: boolean }
export interface Conversation { id: number; title: string; created_at: string; updated_at: string }
export interface MemoryFact { id: number; content: string; category: string; created_at: string }

export interface Dashboard {
  now: string; currency: string;
  finance: { month: Totals; last_month: Totals; by_category: CategoryTotal[]; daily: DailyRow[]; today_expense: number };
  today: Activity[]; free_slots: Slot[]; reminders: Reminder[];
  plans: { id: number; title: string; progress: number; status: PlanStatus; priority: Priority; deadline: string | null; overdue: boolean }[];
  courses: Course[]; counts: { notes: number; notes_this_week: number; wishlist: number };
  wishlist_total: { currency: string; total: number }[];
}

export interface AppSettings {
  default_currency: string; exchange_rates: Record<string, number>; report_language: "en" | "ar";
  default_day: { start: string; end: string }; display_name: string; timezone: string;
  push_channels: string[]; ntfy_topic: string; ntfy_server: string; ai_configured: boolean; ai_model: string;
}
