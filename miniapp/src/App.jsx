import { useEffect } from "react";
import { Route, Routes, useLocation, useNavigate } from "react-router-dom";

import CreateOrder from "./pages/CreateOrder";
import Home from "./pages/Home";
import LanguageSelect from "./pages/LanguageSelect";
import MyOrders from "./pages/MyOrders";
import { useLanguage } from "./LanguageContext";
import { initTelegram } from "./telegram";

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const { lang } = useLanguage();

  useEffect(() => {
    const tg = initTelegram();
    tg?.BackButton.onClick(() => navigate(-1));
  }, [navigate]);

  useEffect(() => {
    const tg = window.Telegram?.WebApp;
    if (!tg) return;
    if (location.pathname === "/") {
      tg.BackButton.hide();
    } else {
      tg.BackButton.show();
    }
  }, [location]);

  if (!lang) {
    return <LanguageSelect />;
  }

  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/create" element={<CreateOrder />} />
      <Route path="/orders" element={<MyOrders />} />
    </Routes>
  );
}
