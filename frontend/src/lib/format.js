const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 });

export const formatMoney = (value) => (value === null || value === undefined || value === "" ? "-" : money.format(Number(value)));

export const formatDate = (value) => {
  if (!value) return "-";
  const [y, m, d] = value.split("T")[0].split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
};

export const formatTime = (value) => (value ? value.slice(0, 5) : "-");

export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const monthName = (m) => MONTHS[m - 1] || "";

export const label = (value) => (value ? value.replace(/_/g, " ").toLowerCase().replace(/^\w/, (c) => c.toUpperCase()) : "-");
