import "@/App.css";
import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { LgDefs } from "./lib/lg";
import { AuthProvider, useAuth } from "./lib/auth";
import SiteShell from "./site/SiteShell";
import SiteHome from "./site/Home";
import { ViewerProvider } from "./components/viewer/Viewer";

const StaffRoutes = lazy(() => import("./StaffRoutes"));
const Toaster = lazy(() => import("./components/ui/sonner").then((m) => ({ default: m.Toaster })));  // WEB2: off the home page critical path
const SignIn = lazy(() => import("./pages/SignIn"));  // WEB2: not in the home page bundle
const SharePage = lazy(() => import("./pages/SharePage"));
const QuotePage = lazy(() => import("./pages/QuotePage"));
const page = (name) => lazy(() => import("./site/Pages").then((m) => ({ default: m[name] })));
const BookVisit = lazy(() => import("./site/BookVisit"));
const WhyVV = lazy(() => import("./site/WhyVV"));
const FamilyPage = lazy(() => import("./site/FamilyPage"));
const Process = page("Process");
const Visit = page("Visit");
const Privacy = page("Privacy");
const Terms = page("Terms");
const Health = page("Health");
const ExperienceGate = lazy(() => import("./site/ExperienceGate"));  // EXP1: Marine Experience Centre (Owner setting; default Off)
const Wait = () => <div className="min-h-[50vh]" aria-busy="true" />;

// WEB2: closed public pages open the home page (no design, product, flat or society data)
const CLOSED = ["homes", "homes/:society", "homes/:society/:tower/:number", "portfolio", "inspiration", "inspiration/:slug", "designs/:code"];

function AppRoutes() {
  const { user, loading } = useAuth();
  return (
    <Suspense fallback={<Wait />}>
      <Routes>
        <Route path="/signin" element={<SignIn />} />
        <Route path="/s/:token" element={<SharePage />} />
        <Route path="/q/:token" element={<QuotePage />} />
        <Route path="/experience/*" element={<ExperienceGate />} />
        <Route element={<SiteShell />}>
          <Route index element={<SiteHome />} />
          {CLOSED.map((p) => <Route key={p} path={p} element={<Navigate to="/" replace />} />)}
          <Route path="process" element={<Process />} />
          <Route path="visit" element={<Visit />} />
          <Route path="book-visit" element={<BookVisit />} />
          <Route path="why-vv" element={<WhyVV />} />
          <Route path="f/:token" element={<FamilyPage />} />
          {!user && !loading && <Route path="films" element={<Navigate to="/" replace />} />}
          <Route path="privacy" element={<Privacy />} />
          <Route path="terms" element={<Terms />} />
          <Route path="health" element={<Health />} />
        </Route>
        <Route path="*" element={<StaffRoutes />} />
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <ViewerProvider>
          <AppRoutes />
        </ViewerProvider>
      </BrowserRouter>
      <LgDefs />
      <Suspense fallback={null}><Toaster position="bottom-center" toastOptions={{ className: "font-sans" }} /></Suspense>
    </AuthProvider>
  );
}
