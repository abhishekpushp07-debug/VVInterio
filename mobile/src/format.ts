// components/sim/RoomsEditor.jsx split / join / ftin and components/cus/Money.jsx inr
export const split = (x?: number | null): [number | "", number | ""] => {
  let ft = Math.floor(x || 0);
  let inch = Math.round(((x || 0) - ft) * 12);
  if (inch === 12) {
    ft += 1;
    inch = 0;
  }
  return [ft || "", inch || ""];
};
export const join = (ft: string | number, inch: string | number) => (Number(ft) || 0) + (Number(inch) || 0) / 12;
export const ftin = (x?: number | null) => {
  if (!x) return "—";
  const [f, i] = split(x);
  return `${f || 0}′${i ? ` ${i}″` : ""}`;
};

export const inr = (p?: number | null) => {
  const n = Math.round(p || 0);
  const neg = n < 0;
  const a = Math.abs(n);
  const r = Math.floor(a / 100);
  const ps = a % 100;
  let s = String(r);
  if (s.length > 3) s = `${s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${s.slice(-3)}`;
  return `${neg ? "−" : ""}₹${s}${ps ? `.${String(ps).padStart(2, "0")}` : ""}`;
};

// Belt and braces for REQ-1174: the backend already drops money lines from the Timeline for
// Designer / Front desk; the app also never shows a line with ₹, a receipt number or a quotation.
const MONEY = /₹|\bVV-R-\d|receipt|quotation|\bQ-\d{4}-\d|\bpayments?\b|\bdeal\b|\bGST\b/i;
export const moneyFree = (text: string) => !MONEY.test(text || "");

export const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
