import { createContext, useContext, useState } from "react";

import { getStoredLang, setStoredLang, translations } from "./i18n";

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(() => getStoredLang());

  function setLang(code) {
    setStoredLang(code);
    setLangState(code);
  }

  function t(key) {
    return translations[lang]?.[key] ?? translations.ru[key] ?? key;
  }

  return <LanguageContext.Provider value={{ lang, setLang, t }}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLanguage must be used within LanguageProvider");
  return ctx;
}
