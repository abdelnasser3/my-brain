const en = {
  app: { name: "My Brain", tagline: "Your personal AI life manager" },
  nav: {
    dashboard: "Dashboard", assistant: "Assistant", finance: "Finance", plans: "Plans & Goals", schedule: "Schedule",
    reminders: "Reminders", notes: "Notes & Ideas", wishlist: "Wishlist", courses: "Courses", reports: "Reports",
    settings: "Settings", more: "More",
  },
  common: {
    add: "Add", save: "Save", cancel: "Cancel", delete: "Delete", edit: "Edit", close: "Close", search: "Search…",
    all: "All", none: "None", loading: "Loading…", empty: "Nothing here yet", confirmDelete: "Delete this item?",
    saved: "Saved", deleted: "Deleted", error: "Something went wrong", title: "Title", description: "Description",
    date: "Date", time: "Time", notes: "Notes", status: "Status", priority: "Priority", amount: "Amount",
    currency: "Currency", category: "Category", progress: "Progress", deadline: "Deadline", startDate: "Start date",
    url: "Link", today: "Today", tomorrow: "Tomorrow", yesterday: "Yesterday", logout: "Log out", viewAll: "View all",
    askAI: "Ask My Brain", optional: "optional", daysLeft: "{{count}} days left", overdue: "Overdue", dueToday: "Due today",
    retry: "Retry", markDone: "Mark done", undo: "Undo", undone: "Undone",
  },
  priority: { low: "Low", medium: "Medium", high: "High" },
  login: { title: "Welcome back", subtitle: "Enter your password to open My Brain", password: "Password", submit: "Unlock", wrong: "Wrong password", waking: "Connecting to the server… the first load can take up to a minute." },
  dashboard: {
    greeting_morning: "Good morning", greeting_afternoon: "Good afternoon", greeting_evening: "Good evening",
    spentMonth: "Spent this month", incomeMonth: "Income this month", savedMonth: "Saved this month", net: "Net balance",
    vsLastMonth: "vs last month", todaySchedule: "Today's schedule", freeTime: "Free time", upcoming: "Upcoming reminders",
    activePlans: "Active plans", learning: "Learning", spendingByCategory: "Spending by category", dailySpending: "Daily spending",
    noActivities: "No activities today", quickAsk: "Tell me anything… e.g. “I spent 350 EGP on Uber”", spentToday: "Spent today",
  },
  finance: {
    title: "Finance", addTx: "Add transaction", income: "Income", expense: "Expense", saving: "Saving", net: "Net",
    transactions: "Transactions", byCategory: "By category", trend: "Daily trend", largest: "Largest expenses",
    period: { this_week: "This week", last_week: "Last week", this_month: "This month", last_month: "Last month", last_30_days: "Last 30 days", this_year: "This year" },
    excluded: "Not converted (set a rate in Settings): {{list}}", avgDaily: "Avg. daily expense",
  },
  plans: {
    title: "Plans & Goals", addPlan: "New plan", addSub: "Add sub-plan", subPlans: "sub-plans", status: { todo: "To do", in_progress: "In progress", done: "Done", cancelled: "Cancelled" },
    filter: { active: "Active", done: "Done", all: "All" }, breakDown: "Ask AI to break it down", empty: "No plans yet. Create a big goal and break it into steps.",
  },
  schedule: {
    title: "Schedule", addActivity: "Add activity", start: "Start", end: "End", repeat: "Repeat", free: "Free",
    repeatOpts: { none: "Once", daily: "Every day", weekdays: "Work days (Sun–Thu)", weekly: "Every week" },
    status: { planned: "Planned", done: "Done", skipped: "Skipped" }, organize: "Organize my day with AI",
    availability: "Available hours", allDay: "Any time",
  },
  reminders: { title: "Reminders", add: "New reminder", when: "When", repeat: "Repeat", upcoming: "Upcoming", sent: "Sent", done: "Done",
    repeatOpts: { none: "Once", daily: "Daily", weekly: "Weekly", monthly: "Monthly" } },
  notes: { title: "Notes & Ideas", add: "New note", kinds: { note: "Note", idea: "Idea", thought: "Thought" }, tags: "Tags (comma separated)", pinned: "Pinned", pin: "Pin", content: "Write anything…" },
  wishlist: { title: "Wishlist", add: "Add item", name: "Item", price: "Price", total: "Total wanted", status: { wanted: "Wanted", bought: "Bought", dropped: "Dropped" }, markBought: "Bought it" },
  courses: { title: "Courses", add: "Add course", provider: "Provider", status: { planned: "Want to take", in_progress: "Studying", completed: "Completed" } },
  reports: {
    title: "Reports", weekly: "Weekly", monthly: "Monthly", generate: "Generate now", current: "This period so far", previous: "Last full period",
    aiSummary: "AI insights", noReports: "No reports yet. Generate one, or wait for the automatic weekly report (Friday 9 PM).",
    money: "Money", productivity: "Productivity", plansDone: "Plans completed", activitiesDone: "Activities done", planned: "Planned hours",
    remindersDone: "Reminders done", notesCreated: "Notes created", change: "Change vs previous", overdue: "Overdue plans",
  },
  assistant: {
    title: "Assistant", placeholder: "Message My Brain…", newChat: "New chat", history: "History", thinking: "Thinking…",
    hello: "Hi! I'm your brain's assistant.", helloSub: "Tell me what you spent, what to remember, or what you want to plan.",
    examples: ["I spent 350 EGP on Uber today", "Remind me to study Odoo tomorrow at 8 PM", "How much did I spend this month?", "Organize my schedule for today", "Create a big plan for learning AI automation", "Add a new laptop to my wishlist"],
  },
  settings: {
    title: "Settings", language: "Language", theme: "Theme", light: "Light", dark: "Dark", name: "Your name",
    currency: "Main currency", rates: "Exchange rates (1 unit = ? main currency)", addRate: "Add rate", reportLang: "Report language",
    day: "Default available hours", memory: "What the assistant remembers", addMemory: "Add a fact about you",
    data: "Data", export: "Download backup (JSON)", import: "Restore from backup", importWarn: "This REPLACES all current data. Continue?",
    status: "Connections", ai: "AI (Groq)", pushover: "Push notifications", ntfyHow: "On your phone: install the ntfy app → tap + → subscribe to this topic:", ntfySecret: "Keep this topic name private: anyone who knows it can read your notifications.", testPush: "Send test notification", connected: "Connected", notConnected: "Not configured",
    availability: "Weekly availability", weekdays: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
  },
};
export default en;
export type Dict = typeof en;
