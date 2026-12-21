import { useRef, useState } from "react";
import { BrandLogo } from "../components/BrandLogo";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import { useAuth } from "../lib/auth";
import { errMsg, errWithRef } from "../lib/api";
import { PrimaryButton } from "../components/glass";

const Field = ({ label, children }) => (
  <label className="block">
    <span className="mb-2 block text-[12px] font-semibold uppercase tracking-[0.14em] text-forest/60">{label}</span>
    {children}
  </label>
);
const inputCls = "glass h-12 w-full rounded-2xl px-4 ring-1 ring-forest/10 text-[15px] text-ink outline-none transition-[box-shadow] focus:shadow-[0_8px_30px_rgba(90,180,229,0.16)]";

export default function SignIn() {
  const { user, login } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const inFlight = useRef(false);
  if (user) return <Navigate to="/studio/home" replace />;

  const submit = async (e) => {
    e.preventDefault();
    if (inFlight.current) return;  // LIVE2: a double tap never sends a second login
    inFlight.current = true;
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      const to = loc.state?.from || "/studio/home";
      sessionStorage.setItem("vv_after_signin", to.split("?")[0]);  // Live setup may open once, only on this first landing
      nav(to, { replace: true });
    } catch (er) {
      setError(er?.response?.status === 401 || er?.response?.status === 422 ? errMsg(er, "Email or password is incorrect") : errWithRef(er, "Couldn't sign in"));
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-paper lg:grid-cols-[1.1fr_1fr]">
      <section className="relative hidden overflow-hidden bg-forest lg:block">
        <div className="absolute inset-0 opacity-[0.16]" style={{ backgroundImage: "repeating-linear-gradient(90deg, #5AB4E5 0 1px, transparent 1px 72px), repeating-linear-gradient(0deg, #5AB4E5 0 1px, transparent 1px 72px)" }} />
        <div className="absolute -bottom-40 -left-24 h-[520px] w-[520px] rounded-full border border-brass-300/30" />
        <div className="absolute -bottom-24 -left-8 h-[360px] w-[360px] rounded-full border border-brass-300/20" />
        <div className="relative flex h-full flex-col justify-between p-14 text-paper">
          <div className="text-[11px] font-semibold uppercase tracking-[0.28em] text-brass-300">Private studio</div>
          <div className="max-w-md animate-rise">
            <h1 className="font-serif text-6xl font-normal leading-[1.02] tracking-tight">Every room, <em className="text-brass-300">considered.</em></h1>
            <p className="mt-6 text-base leading-relaxed text-paper/70">The VV Interio studio holds the catalogue, references and records your team uses to walk a family through their home — room by room.</p>
          </div>
          <div className="text-xs text-paper/45">Staff access only · Asia/Kolkata</div>
        </div>
      </section>
      <section className="paper-grain flex items-center justify-center px-5 py-14 sm:px-10">
        <form onSubmit={submit} className="w-full max-w-[420px] animate-rise" data-testid="signin-form">
          <BrandLogo variant="dark" className="h-28 sm:h-32" testid="signin-logo" />
          <div className="eyebrow mt-3">Studio sign-in</div>
          <p className="mt-8 text-[15px] leading-relaxed text-ink/70">Sign in with the email and password the studio owner gave you.</p>
          <div className="mt-8 space-y-5">
            <Field label="Email">
              <input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} data-testid="signin-email-input" />
            </Field>
            <Field label="Password">
              <div className="relative">
                <input type={show ? "text" : "password"} autoComplete="current-password" required value={password}
                  onChange={(e) => setPassword(e.target.value)} className={`${inputCls} pr-14`} data-testid="signin-password-input" />
                <button type="button" onClick={() => setShow(!show)} aria-label={show ? "Hide password" : "Show password"} data-testid="signin-toggle-password"
                  className="absolute right-1 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-xl text-forest/60 hover:bg-white/60">
                  {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </Field>
          </div>
          {error && <div role="alert" data-testid="signin-error" className="mt-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">{error}</div>}
          <PrimaryButton type="submit" loading={busy} className="mt-8 w-full" data-testid="signin-submit-btn">Enter the studio</PrimaryButton>
        </form>
      </section>
    </div>
  );
}
