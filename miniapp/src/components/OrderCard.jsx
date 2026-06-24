import { dateLocale, EXTRAS, fmt, SERVICE_TYPES, STATUS_COLORS, STATUS_KEYS } from "../constants";
import { useLanguage } from "../LanguageContext";

export default function OrderCard({ order, onCancel }) {
  const { t, lang } = useLanguage();
  const statusColor = STATUS_COLORS[order.status] ?? "bg-gray-700 text-gray-200";
  const statusText = STATUS_KEYS[order.status] ? t(STATUS_KEYS[order.status]) : order.status;
  const canCancel = ["new", "matching", "accepted"].includes(order.status);
  const activeExtras = EXTRAS.filter((e) => order[e.key]);
  const serviceLabel = SERVICE_TYPES.find((s) => s.value === order.service_type);

  return (
    <div className="rounded-xl bg-surface border border-border p-4 mb-3">
      <div className="flex justify-between items-start mb-2">
        <span className="font-semibold text-white">
          {t("orderHash")} #{order.id}
        </span>
        <span className={`text-xs px-2 py-1 rounded-full ${statusColor}`}>{statusText}</span>
      </div>
      <p className="text-sm text-muted">📍 {order.from_address}</p>
      <p className="text-sm text-muted">🏁 {order.to_address}</p>
      <p className="text-sm text-muted mt-1">
        🛠 {serviceLabel ? t(serviceLabel.labelKey) : order.service_type} · 👷 {order.workers_count} · {order.hours} ч
      </p>
      <p className="text-sm text-muted">{new Date(order.scheduled_at).toLocaleString(dateLocale(lang))}</p>
      {activeExtras.length > 0 && (
        <p className="text-sm text-muted mt-1">➕ {activeExtras.map((e) => t(e.labelKey)).join(", ")}</p>
      )}
      <p className="text-base font-bold text-white mt-2">{fmt(order.price)} UZS</p>
      {canCancel && (
        <button onClick={() => onCancel(order.id)} className="mt-2 text-sm text-red-400 font-medium">
          {t("cancelOrder")}
        </button>
      )}
    </div>
  );
}
