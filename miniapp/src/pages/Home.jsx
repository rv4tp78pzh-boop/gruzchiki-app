import { useNavigate } from "react-router-dom";

import { useLanguage } from "../LanguageContext";

export default function Home() {
  const navigate = useNavigate();
  const { t } = useLanguage();

  return (
    <div className="min-h-screen bg-app p-4 flex flex-col gap-4">
      <header className="text-center mt-10 mb-2">
        <h1 className="text-2xl font-bold text-white">🚚 {t("appTitle")}</h1>
        <p className="text-muted mt-1">{t("appSubtitle")}</p>
      </header>

      <button
        onClick={() => navigate("/create")}
        className="bg-primary text-white rounded-xl py-4 text-lg font-semibold shadow-lg active:scale-[0.98] transition-transform"
      >
        ➕ {t("orderButton")}
      </button>

      <button
        onClick={() => navigate("/orders")}
        className="bg-surface border border-border text-white rounded-xl py-4 text-lg font-semibold active:scale-[0.98] transition-transform"
      >
        📦 {t("myOrders")}
      </button>
    </div>
  );
}
