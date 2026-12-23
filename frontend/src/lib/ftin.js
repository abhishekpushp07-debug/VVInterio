// MEAS1: lengths are stored as decimal feet and typed / shown as feet + inches
export const FT_PER_M = 1 / 0.3048;
export const split = (x) => { let ft = Math.floor(x || 0); let inch = Math.round(((x || 0) - ft) * 12); if (inch === 12) { ft += 1; inch = 0; } return [ft || "", inch || ""]; };
export const join = (ft, inch) => (Number(ft) || 0) + (Number(inch) || 0) / 12;
export const ftin = (x) => { if (!x) return "—"; const [f, i] = split(x); return `${f || 0}′${i ? ` ${i}″` : ""}`; };
export const asFt = (v, unit) => (v == null || v === "" ? v : unit === "m" ? Number(v) * FT_PER_M : Number(v));
