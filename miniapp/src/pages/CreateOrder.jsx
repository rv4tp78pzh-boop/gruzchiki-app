import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { calcPrice, createOrder } from "../api/client";
import { dateLocale, EXTRAS, fmt, SERVICE_TYPES } from "../constants";
import { useLanguage } from "../LanguageContext";
import { getTelegramUser } from "../telegram";

const HOURS_OPTIONS = [1, 2, 3, 4, 5, 6, 7, 8];

export default function CreateOrder() {
  const navigate = useNavigate();
  const { t, lang } = useLanguage();
  const tgUser = getTelegramUser();

  const [step, setStep] = useState("form"); // "form" | "confirm"

  const [fromAddress, setFromAddress] = useState("");
  const [toAddress, setToAddress] = useState("");
  const [scheduledAt, setScheduledAt] = useState("");
  const [serviceType, setServiceType] = useState("standard");
  const [workersCount, setWorkersCount] = useState(2);
  const [hours, setHours] = useState(2);
  const [extras, setExtras] = useState({ extra_transport: false, extra_rohlya: false, extra_telezhka: false });
  const [comment, setComment] = useState("");

  const [price, setPrice] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const currentService = SERVICE_TYPES.find((s) => s.value === serviceType);

  function handleServiceChange(value) {
    setServiceType(value);
    const allowed = SERVICE_TYPES.find((s) => s.value === value).workersAllowed;
    if (!allowed.includes(workersCount)) {
      setWorkersCount(allowed[allowed.length - 1]);
    }
  }

  function toggleExtra(key) {
    setExtras((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  async function handleCalcPrice() {
    if (!fromAddress.trim() || !toAddress.trim() || !scheduledAt) {
      setError(t("fillRequiredError"));
      return;
    }
    setError("");
    setLoading(true);
    try {
      const result = await calcPrice({ service_type: serviceType, workers_count: workersCount, hours, ...extras });
      setPrice(result);
      setStep("confirm");
    } catch {
      setError(t("calcPriceError"));
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm() {
    if (!tgUser) {
      setError(t("noTelegramUserError"));
      return;
    }
    setLoading(true);
    setError("");
    try {
      await createOrder({
        tg_id: tgUser.id,
        client_name: `${tgUser.first_name ?? ""} ${tgUser.last_name ?? ""}`.trim() || "Клиент",
        from_address: fromAddress,
        to_address: toAddress,
        service_type: serviceType,
        workers_count: workersCount,
        hours,
        ...extras,
        comment: comment || null,
        scheduled_at: new Date(scheduledAt).toISOString(),
      });
      navigate("/orders", { state: { justCreated: true } });
    } catch {
      setError(t("createOrderError"));
    } finally {
      setLoading(false);
    }
  }

  if (step === "confirm" && price) {
    const activeExtras = EXTRAS.filter((e) => extras[e.key]);
    return (
      <div className="p-4 pb-8 bg-app min-h-screen">
        <h1 className="text-xl font-bold text-white mb-4">{t("confirmTitle")}</h1>

        <div className="rounded-xl bg-surface border border-border p-4 mb-4 space-y-2 text-sm">
          <p className="text-muted">
            📍 {t("summaryFrom")}: <span className="text-white">{fromAddress}</span>
          </p>
          <p className="text-muted">
            🏁 {t("summaryTo")}: <span className="text-white">{toAddress}</span>
          </p>
          <p className="text-muted">
            🕐 {t("summaryWhen")}: <span className="text-white">{new Date(scheduledAt).toLocaleString(dateLocale(lang))}</span>
          </p>
          <p className="text-muted">
            🛠 {t("summaryService")}: <span className="text-white">{t(currentService.labelKey)}</span>
          </p>
          <p className="text-muted">
            👷 {t("summaryWorkers")}: <span className="text-white">{workersCount}</span> · {t("summaryHours")}:{" "}
            <span className="text-white">{hours}</span>
          </p>
          {activeExtras.length > 0 && (
            <p className="text-muted">
              ➕ {t("summaryExtras")}: <span className="text-white">{activeExtras.map((e) => t(e.labelKey)).join(", ")}</span>
            </p>
          )}
          {comment && (
            <p className="text-muted">
              💬 {t("summaryComment")}: <span className="text-white">{comment}</span>
            </p>
          )}
        </div>

        <div className="rounded-xl bg-surface border border-border p-4 mb-4">
          <h3 className="font-semibold text-white mb-2">{t("priceBreakdownTitle")}</h3>
          <div className="flex justify-between text-sm text-muted">
            <span>{t("baseCost")}</span>
            <span>{fmt(price.base)} UZS</span>
          </div>
          {price.hours_cost > 0 && (
            <div className="flex justify-between text-sm text-muted">
              <span>{t("hoursCost")}</span>
              <span>{fmt(price.hours_cost)} UZS</span>
            </div>
          )}
          {price.extras_cost > 0 && (
            <div className="flex justify-between text-sm text-muted">
              <span>{t("extrasCost")}</span>
              <span>{fmt(price.extras_cost)} UZS</span>
            </div>
          )}
          <div className="flex justify-between text-lg font-bold text-white mt-2 pt-2 border-t border-border">
            <span>{t("total")}</span>
            <span>{fmt(price.total)} UZS</span>
          </div>
        </div>

        {error && <p className="text-red-400 text-sm mb-3">{error}</p>}

        <div className="flex gap-3">
          <button
            onClick={() => setStep("form")}
            className="flex-1 bg-surface border border-border text-white rounded-lg py-3 font-semibold"
          >
            {t("back")}
          </button>
          <button
            onClick={handleConfirm}
            disabled={loading}
            className="flex-1 bg-primary text-white rounded-lg py-3 font-semibold disabled:opacity-50"
          >
            {loading ? t("creating") : t("confirmOrderButton")}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="p-4 pb-8 bg-app min-h-screen">
      <h1 className="text-xl font-bold text-white mb-4">{t("newOrder")}</h1>

      <div className="mb-3">
        <label className="block text-sm font-medium text-muted mb-1">{t("fromAddress")}</label>
        <input
          type="text"
          value={fromAddress}
          onChange={(e) => setFromAddress(e.target.value)}
          placeholder={t("fromPlaceholder")}
          className="w-full rounded-lg bg-surface border border-border px-3 py-2 text-sm text-white placeholder:text-muted"
        />
      </div>

      <div className="mb-3">
        <label className="block text-sm font-medium text-muted mb-1">{t("toAddress")}</label>
        <input
          type="text"
          value={toAddress}
          onChange={(e) => setToAddress(e.target.value)}
          placeholder={t("toPlaceholder")}
          className="w-full rounded-lg bg-surface border border-border px-3 py-2 text-sm text-white placeholder:text-muted"
        />
      </div>

      <div className="mb-3">
        <label className="block text-sm font-medium text-muted mb-1">{t("dateTime")}</label>
        <input
          type="datetime-local"
          value={scheduledAt}
          onChange={(e) => setScheduledAt(e.target.value)}
          className="w-full rounded-lg bg-surface border border-border px-3 py-2 text-sm text-white"
        />
      </div>

      <div className="mb-3">
        <label className="block text-sm font-medium text-muted mb-1">{t("serviceType")}</label>
        <div className="grid grid-cols-2 gap-2">
          {SERVICE_TYPES.map((s) => (
            <button
              key={s.value}
              onClick={() => handleServiceChange(s.value)}
              className={`rounded-lg py-2 text-sm font-semibold border ${
                serviceType === s.value ? "bg-primary text-white border-primary" : "bg-surface text-muted border-border"
              }`}
            >
              {t(s.labelKey)}
            </button>
          ))}
        </div>
      </div>

      <div className="mb-3">
        <label className="block text-sm font-medium text-muted mb-1">{t("workersCount")}</label>
        <div className="flex gap-2">
          {[1, 2].map((n) => {
            const allowed = currentService.workersAllowed.includes(n);
            return (
              <button
                key={n}
                disabled={!allowed}
                onClick={() => setWorkersCount(n)}
                className={`flex-1 rounded-lg py-2 text-sm font-semibold border ${
                  workersCount === n
                    ? "bg-primary text-white border-primary"
                    : allowed
                    ? "bg-surface text-white border-border"
                    : "bg-surface text-muted/40 border-border cursor-not-allowed"
                }`}
              >
                {n}
              </button>
            );
          })}
        </div>
        {serviceType === "takelazh" && <p className="text-xs text-muted mt-1">{t("takelazhHint")}</p>}
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-muted mb-1">{t("hoursCount")}</label>
        <div className="flex gap-2 overflow-x-auto pb-1">
          {HOURS_OPTIONS.map((h) => (
            <button
              key={h}
              onClick={() => setHours(h)}
              className={`shrink-0 w-10 h-10 rounded-lg text-sm font-semibold border ${
                hours === h ? "bg-primary text-white border-primary" : "bg-surface text-white border-border"
              }`}
            >
              {h}
            </button>
          ))}
        </div>
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-muted mb-2">{t("extrasTitle")}</label>
        <div className="space-y-2">
          {EXTRAS.map((e) => (
            <button
              key={e.key}
              onClick={() => toggleExtra(e.key)}
              className={`w-full flex items-center justify-between rounded-lg border px-3 py-2 text-sm ${
                extras[e.key] ? "bg-primary/10 border-primary text-white" : "bg-surface border-border text-muted"
              }`}
            >
              <span className="flex items-center gap-2">
                <span
                  className={`w-4 h-4 rounded border flex items-center justify-center ${
                    extras[e.key] ? "bg-primary border-primary" : "border-border"
                  }`}
                >
                  {extras[e.key] && "✓"}
                </span>
                {t(e.labelKey)}
              </span>
              <span>{fmt(e.price)} UZS</span>
            </button>
          ))}
        </div>
      </div>

      <div className="mb-4">
        <label className="block text-sm font-medium text-muted mb-1">{t("comment")}</label>
        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          rows={3}
          placeholder={t("commentPlaceholder")}
          className="w-full rounded-lg bg-surface border border-border px-3 py-2 text-sm text-white placeholder:text-muted"
        />
      </div>

      {error && <p className="text-red-400 text-sm mb-3">{error}</p>}

      <button
        onClick={handleCalcPrice}
        disabled={loading}
        className="w-full bg-primary text-white rounded-lg py-3 font-semibold disabled:opacity-50"
      >
        {loading ? t("calculating") : t("calcPriceButton")}
      </button>
    </div>
  );
}
