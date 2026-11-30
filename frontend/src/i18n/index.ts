import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import ar from "./ar";
import en from "./en";

let lang = "en";
try {
  lang = localStorage.getItem("mb-lang") || "en";
} catch {
  /* ignore */
}

i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ar: { translation: ar } },
  lng: lang,
  fallbackLng: "en",
  interpolation: { escapeValue: false },
  returnObjects: true,
});

export function setLanguage(l: "en" | "ar") {
  i18n.changeLanguage(l);
  document.documentElement.lang = l;
  document.documentElement.dir = l === "ar" ? "rtl" : "ltr";
  try {
    localStorage.setItem("mb-lang", l);
  } catch {
    /* ignore */
  }
}

export default i18n;
