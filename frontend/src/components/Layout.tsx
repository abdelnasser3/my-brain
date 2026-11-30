import * as Dialog from "@radix-ui/react-dialog";
import {
  BarChart3, Bell, BookOpen, Brain, CalendarDays, Gift, LayoutDashboard, Lightbulb, LogOut, Menu, Moon,
  Settings, Sparkles, Sun, Target, Wallet, X,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { setLanguage } from "../i18n";
import { setToken } from "../lib/api";
import { useTheme } from "../lib/hooks";
import { cn } from "../lib/utils";
import ChatPanel from "./ChatPanel";

export const NAV = [
  { to: "/", key: "dashboard", icon: LayoutDashboard },
  { to: "/assistant", key: "assistant", icon: Sparkles },
  { to: "/finance", key: "finance", icon: Wallet },
  { to: "/plans", key: "plans", icon: Target },
  { to: "/schedule", key: "schedule", icon: CalendarDays },
  { to: "/reminders", key: "reminders", icon: Bell },
  { to: "/notes", key: "notes", icon: Lightbulb },
  { to: "/wishlist", key: "wishlist", icon: Gift },
  { to: "/courses", key: "courses", icon: BookOpen },
  { to: "/reports", key: "reports", icon: BarChart3 },
  { to: "/settings", key: "settings", icon: Settings },
] as const;

const MOBILE_TABS = ["/", "/finance", "/assistant", "/plans"];

function NavItem({ to, icon: Icon, label, onClick }: { to: string; icon: typeof Brain; label: string; onClick?: () => void }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      onClick={onClick}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors",
          isActive ? "bg-primary-soft text-primary" : "text-subtle hover:bg-muted hover:text-fg",
        )
      }
    >
      <Icon className="h-[18px] w-[18px]" />
      {label}
    </NavLink>
  );
}

function Toggles() {
  const { t, i18n } = useTranslation();
  const theme = useTheme();
  const [, force] = useState(0);
  return (
    <div className="flex items-center gap-1">
      <button
        className="rounded-lg px-2 py-1.5 text-xs font-semibold text-subtle hover:bg-muted hover:text-fg"
        onClick={() => setLanguage(i18n.language === "ar" ? "en" : "ar")}
        aria-label={t("settings.language")}
      >
        {i18n.language === "ar" ? "EN" : "عربي"}
      </button>
      <button className="rounded-lg p-1.5 text-subtle hover:bg-muted hover:text-fg" onClick={() => { theme.toggle(); force((x) => x + 1); }} aria-label={t("settings.theme")}>
        {theme.isDark() ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      </button>
    </div>
  );
}

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-primary-fg shadow-sm"><Brain className="h-5 w-5" /></span>
      <span className="text-base font-semibold tracking-tight">My Brain</span>
    </div>
  );
}

function SideNav({ onNavigate }: { onNavigate?: () => void }): ReactNode {
  const { t } = useTranslation();
  const logout = () => { setToken(null); window.dispatchEvent(new Event("mb-logout")); };
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between px-4 py-4"><Logo /><Toggles /></div>
      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 scrollbar-thin">
        {NAV.map((n) => <NavItem key={n.to} to={n.to} icon={n.icon} label={t(`nav.${n.key}`)} onClick={onNavigate} />)}
      </nav>
      <div className="border-t border-border p-3">
        <button onClick={logout} className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-subtle hover:bg-muted hover:text-fg">
          <LogOut className="h-[18px] w-[18px] rtl:rotate-180" />{t("common.logout")}
        </button>
      </div>
    </div>
  );
}

export default function Layout() {
  const { t } = useTranslation();
  const loc = useLocation();
  const [menu, setMenu] = useState(false);
  const [chat, setChat] = useState(false);
  const onAssistant = loc.pathname === "/assistant";

  return (
    <div className="flex h-full">
      <aside className="hidden w-64 shrink-0 border-e border-border bg-surface lg:block"><SideNav /></aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border bg-surface/80 px-4 py-3 backdrop-blur lg:hidden">
          <Logo />
          <Toggles />
        </header>
        <main className={cn("flex-1 overflow-y-auto scrollbar-thin", onAssistant ? "" : "px-4 py-5 sm:px-6 lg:px-8 lg:py-8")}>
          <div className={cn(onAssistant ? "h-full" : "mx-auto max-w-6xl pb-24 lg:pb-6")}>
            <Outlet />
          </div>
        </main>

        {/* Mobile bottom nav */}
        <nav className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-border bg-surface/95 pb-safe backdrop-blur lg:hidden">
          {MOBILE_TABS.map((to) => {
            const n = NAV.find((x) => x.to === to)!;
            const Icon = n.icon;
            const center = to === "/assistant";
            return (
              <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => cn("flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium", isActive ? "text-primary" : "text-subtle")}>
                {center ? (
                  <span className="-mt-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary text-primary-fg shadow-lg"><Icon className="h-6 w-6" /></span>
                ) : (
                  <Icon className="h-5 w-5" />
                )}
                <span className="truncate">{t(`nav.${n.key}`)}</span>
              </NavLink>
            );
          })}
          <button onClick={() => setMenu(true)} className="flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium text-subtle">
            <Menu className="h-5 w-5" />{t("nav.more")}
          </button>
        </nav>
      </div>

      {/* Mobile drawer */}
      <Dialog.Root open={menu} onOpenChange={setMenu}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40 lg:hidden" />
          <Dialog.Content aria-describedby={undefined} className="fixed inset-y-0 start-0 z-50 w-72 bg-surface shadow-xl lg:hidden">
            <Dialog.Title className="sr-only">Menu</Dialog.Title>
            <SideNav onNavigate={() => setMenu(false)} />
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {/* Desktop floating assistant */}
      {!onAssistant && (
        <>
          <button
            onClick={() => setChat(true)}
            className="fixed bottom-6 end-6 z-30 hidden h-14 w-14 items-center justify-center rounded-2xl bg-primary text-primary-fg shadow-lg transition hover:scale-105 lg:flex"
            aria-label={t("common.askAI")}
          >
            <Sparkles className="h-6 w-6" />
          </button>
          <Dialog.Root open={chat} onOpenChange={setChat}>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-black/20" />
              <Dialog.Content aria-describedby={undefined} className="fixed inset-y-0 end-0 z-50 flex w-full max-w-md flex-col bg-surface shadow-2xl">
                <Dialog.Title className="sr-only">{t("assistant.title")}</Dialog.Title>
                <Dialog.Close className="absolute end-3 top-2.5 z-10 hidden rounded-lg p-1.5 text-subtle hover:bg-muted" aria-label="Close"><X className="h-4 w-4" /></Dialog.Close>
                <ChatPanel compact />
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </>
      )}
    </div>
  );
}
