import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { api } from "./api";

/** Mutation that refreshes the given query keys and shows a toast. */
export function useSave<TBody = unknown>(method: "post" | "patch" | "put" | "del", invalidate: string[] = [], successMsg?: string | false) {
  const qc = useQueryClient();
  const { t } = useTranslation();
  return useMutation({
    mutationFn: ({ path, body }: { path: string; body?: TBody }) =>
      method === "del" ? api.del(path) : method === "post" ? api.post(path, body) : api[method](path, body),
    onSuccess: () => {
      invalidate.forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      if (successMsg !== false) toast.success(successMsg ?? (method === "del" ? t("common.deleted") : t("common.saved")));
    },
    onError: (e: Error) => toast.error(e.message || t("common.error")),
  });
}

export function useTheme() {
  const isDark = () => document.documentElement.classList.contains("dark");
  const toggle = () => {
    const dark = !isDark();
    document.documentElement.classList.toggle("dark", dark);
    try {
      localStorage.setItem("mb-theme", dark ? "dark" : "light");
    } catch {
      /* ignore */
    }
  };
  return { isDark, toggle };
}
