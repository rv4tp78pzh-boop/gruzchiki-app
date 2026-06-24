import axios from "axios";

import { getInitData } from "../telegram";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const initData = getInitData();
  if (initData) {
    config.headers["X-Telegram-Init-Data"] = initData;
  }
  return config;
});

export async function calcPrice({
  service_type,
  workers_count,
  hours,
  extra_transport,
  extra_rohlya,
  extra_telezhka,
}) {
  const { data } = await api.post("/orders/price", {
    service_type,
    workers_count,
    hours,
    extra_transport,
    extra_rohlya,
    extra_telezhka,
  });
  return data;
}

export async function createOrder(payload) {
  const { data } = await api.post("/orders", payload);
  return data;
}

export async function getMyOrders(tgId) {
  const { data } = await api.get("/orders", { params: { tg_id: tgId } });
  return data;
}

export async function cancelOrder(orderId, tgId) {
  const { data } = await api.post(`/orders/${orderId}/cancel`, null, { params: { tg_id: tgId } });
  return data;
}

export async function rematchOrder(orderId) {
  const { data } = await api.post(`/orders/${orderId}/rematch`);
  return data;
}

export default api;
