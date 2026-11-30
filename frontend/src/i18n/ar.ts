import type { Dict } from "./en";

const ar: Dict = {
  app: { name: "My Brain", tagline: "مساعدك الشخصي لتنظيم حياتك" },
  nav: {
    dashboard: "الرئيسية", assistant: "المساعد", finance: "الفلوس", plans: "الخطط والأهداف", schedule: "الجدول",
    reminders: "التذكيرات", notes: "ملاحظات وأفكار", wishlist: "عايز أشتري", courses: "الكورسات", reports: "التقارير",
    settings: "الإعدادات", more: "المزيد",
  },
  common: {
    add: "إضافة", save: "حفظ", cancel: "إلغاء", delete: "حذف", edit: "تعديل", close: "إغلاق", search: "دوّر…",
    all: "الكل", none: "لا شيء", loading: "بيحمّل…", empty: "مفيش حاجة لسه", confirmDelete: "تمسح العنصر ده؟",
    saved: "اتحفظ", deleted: "اتمسح", error: "حصلت مشكلة", title: "العنوان", description: "الوصف",
    date: "التاريخ", time: "الوقت", notes: "ملاحظات", status: "الحالة", priority: "الأولوية", amount: "المبلغ",
    currency: "العملة", category: "التصنيف", progress: "التقدم", deadline: "آخر ميعاد", startDate: "تاريخ البداية",
    url: "لينك", today: "النهارده", tomorrow: "بكرة", yesterday: "امبارح", logout: "خروج", viewAll: "عرض الكل",
    askAI: "اسأل My Brain", optional: "اختياري", daysLeft: "فاضل {{count}} يوم", overdue: "متأخر", dueToday: "النهارده آخر ميعاد",
    retry: "حاول تاني", markDone: "خلصت", undo: "تراجع", undone: "اتلغى",
  },
  priority: { low: "منخفضة", medium: "متوسطة", high: "عالية" },
  login: { title: "أهلاً بيك", subtitle: "اكتب الباسورد عشان تفتح My Brain", password: "الباسورد", submit: "دخول", wrong: "الباسورد غلط", waking: "بنوصل للسيرفر… أول مرة ممكن تاخد لحد دقيقة." },
  dashboard: {
    greeting_morning: "صباح الخير", greeting_afternoon: "مساء الخير", greeting_evening: "مساء النور",
    spentMonth: "صرفت الشهر ده", incomeMonth: "دخل الشهر ده", savedMonth: "حوّشت الشهر ده", net: "الصافي",
    vsLastMonth: "مقارنة بالشهر اللي فات", todaySchedule: "جدول النهارده", freeTime: "وقت فاضي", upcoming: "التذكيرات الجاية",
    activePlans: "خطط شغالة", learning: "بتتعلم", spendingByCategory: "المصاريف حسب التصنيف", dailySpending: "المصاريف اليومية",
    noActivities: "مفيش أنشطة النهارده", quickAsk: "قولّي أي حاجة… مثلاً «صرفت 350 جنيه على أوبر»", spentToday: "صرفت النهارده",
  },
  finance: {
    title: "الفلوس", addTx: "إضافة عملية", income: "دخل", expense: "مصروف", saving: "ادخار", net: "الصافي",
    transactions: "العمليات", byCategory: "حسب التصنيف", trend: "يوم بيوم", largest: "أكبر المصاريف",
    period: { this_week: "الأسبوع ده", last_week: "الأسبوع اللي فات", this_month: "الشهر ده", last_month: "الشهر اللي فات", last_30_days: "آخر 30 يوم", this_year: "السنة دي" },
    excluded: "مش متحولة (حط سعر الصرف من الإعدادات): {{list}}", avgDaily: "متوسط المصروف اليومي",
  },
  plans: {
    title: "الخطط والأهداف", addPlan: "خطة جديدة", addSub: "خطوة فرعية", subPlans: "خطوات", status: { todo: "لسه", in_progress: "شغال عليها", done: "خلصت", cancelled: "اتلغت" },
    filter: { active: "شغالة", done: "خلصت", all: "الكل" }, breakDown: "خلّي الـ AI يقسّمها", empty: "مفيش خطط لسه. اعمل هدف كبير وقسّمه لخطوات.",
  },
  schedule: {
    title: "الجدول", addActivity: "إضافة نشاط", start: "من", end: "لحد", repeat: "التكرار", free: "فاضي",
    repeatOpts: { none: "مرة واحدة", daily: "كل يوم", weekdays: "أيام الشغل (حد–خميس)", weekly: "كل أسبوع" },
    status: { planned: "متخطط", done: "خلص", skipped: "اتلغى" }, organize: "نظّم يومي بالـ AI",
    availability: "ساعات الفراغ", allDay: "أي وقت",
  },
  reminders: { title: "التذكيرات", add: "تذكير جديد", when: "إمتى", repeat: "التكرار", upcoming: "الجاية", sent: "اتبعتت", done: "خلصت",
    repeatOpts: { none: "مرة واحدة", daily: "يومي", weekly: "أسبوعي", monthly: "شهري" } },
  notes: { title: "ملاحظات وأفكار", add: "ملاحظة جديدة", kinds: { note: "ملاحظة", idea: "فكرة", thought: "خاطرة" }, tags: "تاجات (افصل بفاصلة)", pinned: "مثبتة", pin: "تثبيت", content: "اكتب أي حاجة…" },
  wishlist: { title: "عايز أشتري", add: "إضافة حاجة", name: "الحاجة", price: "السعر", total: "إجمالي المطلوب", status: { wanted: "عايزها", bought: "اشتريتها", dropped: "اتلغت" }, markBought: "اشتريتها" },
  courses: { title: "الكورسات", add: "إضافة كورس", provider: "المنصة", status: { planned: "عايز آخده", in_progress: "بذاكره", completed: "خلصته" } },
  reports: {
    title: "التقارير", weekly: "أسبوعي", monthly: "شهري", generate: "اعمل تقرير دلوقتي", current: "الفترة الحالية لحد دلوقتي", previous: "آخر فترة كاملة",
    aiSummary: "تحليل الـ AI", noReports: "مفيش تقارير لسه. اعمل واحد، أو استنى التقرير الأسبوعي (الجمعة 9 بالليل).",
    money: "الفلوس", productivity: "الإنتاجية", plansDone: "خطط خلصت", activitiesDone: "أنشطة خلصت", planned: "ساعات متخططة",
    remindersDone: "تذكيرات خلصت", notesCreated: "ملاحظات جديدة", change: "التغيير عن اللي قبلها", overdue: "خطط متأخرة",
  },
  assistant: {
    title: "المساعد", placeholder: "اكتب لـ My Brain…", newChat: "محادثة جديدة", history: "المحادثات", thinking: "بفكّر…",
    hello: "أهلاً! أنا مساعدك الشخصي.", helloSub: "قولّي صرفت إيه، عايز تفتكر إيه، أو ناوي تخطط لإيه.",
    examples: ["صرفت 350 جنيه على أوبر النهارده", "فكّرني أذاكر Odoo بكرة الساعة 8 بالليل", "صرفت كام الشهر ده؟", "نظّملي جدول النهارده", "اعملي خطة كبيرة لتعلم AI automation", "ضيف لابتوب جديد لقائمة المشتريات"],
  },
  settings: {
    title: "الإعدادات", language: "اللغة", theme: "المظهر", light: "فاتح", dark: "غامق", name: "اسمك",
    currency: "العملة الأساسية", rates: "أسعار الصرف (الوحدة = كام بالعملة الأساسية)", addRate: "إضافة عملة", reportLang: "لغة التقارير",
    day: "ساعات الفراغ الافتراضية", memory: "اللي المساعد فاكره عنك", addMemory: "ضيف معلومة عنك",
    data: "البيانات", export: "نزّل نسخة احتياطية (JSON)", import: "استرجع من نسخة احتياطية", importWarn: "ده هيمسح كل البيانات الحالية ويحط النسخة مكانها. تكمل؟",
    status: "الاتصالات", ai: "الذكاء الاصطناعي (Groq)", pushover: "الإشعارات", ntfyHow: "على الموبايل: نزّل تطبيق ntfy ← دوس + ← اشترك في التوبيك ده:", ntfySecret: "خلّي اسم التوبيك سر: أي حد يعرفه يقدر يقرا إشعاراتك.", testPush: "ابعت إشعار تجربة", connected: "متوصل", notConnected: "مش متظبط",
    availability: "مواعيد الفراغ الأسبوعية", weekdays: ["اتنين", "تلات", "أربع", "خميس", "جمعة", "سبت", "حد"],
  },
};
export default ar;
