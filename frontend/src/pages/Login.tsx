import { Brain } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, Card, Input } from "../components/ui";
import { setLanguage } from "../i18n";
import { ApiError, api, setToken } from "../lib/api";

export default function Login({ onLogin }: { onLogin: () => void }) {
  const { t, i18n } = useTranslation();
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [slow, setSlow] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const timer = setTimeout(() => setSlow(true), 3000);
    try {
      const { token } = await api.post<{ token: string }>("/api/auth/login", { password });
      setToken(token);
      onLogin();
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? t("login.wrong") : (err as Error).message);
    } finally {
      clearTimeout(timer);
      setSlow(false);
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center bg-bg p-4">
      <Card className="w-full max-w-sm p-7">
        <div className="mb-6 flex flex-col items-center text-center">
          <span className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary text-primary-fg shadow-lg"><Brain className="h-7 w-7" /></span>
          <h1 className="text-xl font-semibold">{t("login.title")}</h1>
          <p className="mt-1 text-sm text-subtle">{t("login.subtitle")}</p>
        </div>
        <form onSubmit={submit} className="space-y-3">
          <Input type="password" autoFocus placeholder={t("login.password")} value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p className="text-sm text-danger">{error}</p>}
          {slow && <p className="text-xs text-subtle">{t("login.waking")}</p>}
          <Button type="submit" className="w-full" loading={loading} disabled={!password}>{t("login.submit")}</Button>
        </form>
        <button className="mx-auto mt-5 block text-xs text-subtle hover:text-fg" onClick={() => setLanguage(i18n.language === "ar" ? "en" : "ar")}>
          {i18n.language === "ar" ? "English" : "العربية"}
        </button>
      </Card>
    </div>
  );
}
