export const SERVICE_TYPES = [
  { value: "standard", labelKey: "serviceStandard", workersAllowed: [1, 2] },
  { value: "takelazh", labelKey: "serviceTakelazh", workersAllowed: [2] },
  { value: "truck_unload", labelKey: "serviceTruckUnload", workersAllowed: [1, 2] },
  { value: "evening", labelKey: "serviceEvening", workersAllowed: [1, 2] },
];

export const EXTRAS = [
  { key: "extra_transport", labelKey: "extraTransport", price: 112000 },
  { key: "extra_rohlya", labelKey: "extraRohlya", price: 75000 },
  { key: "extra_telezhka", labelKey: "extraTelezhka", price: 50000 },
];

export const STATUS_KEYS = {
  new: "statusNew",
  matching: "statusMatching",
  accepted: "statusAccepted",
  in_progress: "statusInProgress",
  done: "statusDone",
  cancelled: "statusCancelled",
};

export const STATUS_COLORS = {
  new: "bg-gray-700 text-gray-200",
  matching: "bg-yellow-900 text-yellow-300",
  accepted: "bg-blue-900 text-blue-300",
  in_progress: "bg-indigo-900 text-indigo-300",
  done: "bg-green-900 text-green-300",
  cancelled: "bg-red-900 text-red-300",
};

export const dateLocale = (lang) => (lang === "uz" ? "uz-UZ" : "ru-RU");

export const fmt = (n) => Number(n).toLocaleString("ru-RU");
