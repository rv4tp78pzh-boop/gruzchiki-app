import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import { cancelOrder, getMyOrders } from "../api/client";
import OrderCard from "../components/OrderCard";
import { useLanguage } from "../LanguageContext";
import { getTelegramUser } from "../telegram";

export default function MyOrders() {
  const location = useLocation();
  const { t } = useLanguage();
  const tgUser = getTelegramUser();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreatedBanner, setShowCreatedBanner] = useState(Boolean(location.state?.justCreated));

  async function load() {
    if (!tgUser) {
      setLoading(false);
      return;
    }
    const data = await getMyOrders(tgUser.id);
    setOrders(data);
    setLoading(false);
  }

  useEffect(() => {
    load();
    const interval = setInterval(load, 10000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (!showCreatedBanner) return;
    const timeout = setTimeout(() => setShowCreatedBanner(false), 4000);
    return () => clearTimeout(timeout);
  }, [showCreatedBanner]);

  async function handleCancel(orderId) {
    await cancelOrder(orderId, tgUser.id);
    load();
  }

  if (loading) {
    return <p className="p-4 text-muted bg-app min-h-screen">{t("loading")}</p>;
  }

  if (!tgUser) {
    return <p className="p-4 text-muted bg-app min-h-screen">{t("openViaBot")}</p>;
  }

  return (
    <div className="p-4 bg-app min-h-screen">
      {showCreatedBanner && (
        <div className="mb-4 rounded-lg bg-primary/10 border border-primary text-primary text-sm px-3 py-2">
          ✅ {t("orderCreatedBanner")}
        </div>
      )}
      <h1 className="text-xl font-bold text-white mb-4">{t("myOrders")}</h1>
      {orders.length === 0 && <p className="text-muted">{t("noOrders")}</p>}
      {orders.map((order) => (
        <OrderCard key={order.id} order={order} onCancel={handleCancel} />
      ))}
    </div>
  );
}
