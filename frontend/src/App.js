import "@/App.css";
import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Toaster } from "./components/ui/sonner";
import { LgDefs } from "./lib/lg";
import { AuthProvider, useAuth } from "./lib/auth";
import SignIn from "./pages/SignIn";
import SiteShell from "./site/SiteShell";
import SiteHome from "./site/Home";
import { ViewerProvider } from "./components/viewer/Viewer";

const StaffRoutes = lazy(() => import("./StaffRoutes"));
const SharePage = lazy(() => import("./pages/SharePage"));
const QuotePage = lazy(() => import("./pages/QuotePage"));
const page = (name) => lazy(() => import("./site/Pages").then((m) => ({ default: m[name] })));
const Homes = page("Homes");
const Society = page("Society");
const FlatPage = lazy(() => import("./site/Flat"));
const BookVisit = lazy(() => import("./site/BookVisit"));
const WhyVV = lazy(() => import("./site/WhyVV"));
const FamilyPage = lazy(() => import("./site/FamilyPage"));
const Portfolio = page("Portfolio");
const Process = page("Process");
const Visit = page("Visit");
const Inspiration = page("Inspiration");
const InspirationBoard = lazy(() => import("./site/InspirationBoard"));
const PublicDesign = lazy(() => import("./site/PublicDesign"));
const PublicFilms = page("PublicFilms");
const Privacy = page("Privacy");
const Terms = page("Terms");
const Health = page("Health");
const ExperienceGate = lazy(() => import("./site/ExperienceGate"));  // EXP1: Marine Experience Centre (Owner setting; default Off)
const Wait = () => <div className="min-h-[50vh]" aria-busy="true" />;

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
          <Route path="homes" element={<Homes />} />
          <Route path="homes/:society" element={<Society />} />
          <Route path="homes/:society/:tower/:number" element={<FlatPage />} />
          <Route path="portfolio" element={<Portfolio />} />
          <Route path="process" element={<Process />} />
          <Route path="visit" element={<Visit />} />
          <Route path="book-visit" element={<BookVisit />} />
          <Route path="why-vv" element={<WhyVV />} />
          <Route path="f/:token" element={<FamilyPage />} />
          <Route path="inspiration" element={<Inspiration />} />
          <Route path="inspiration/:slug" element={<InspirationBoard />} />
          <Route path="designs/:code" element={<PublicDesign />} />
          {!user && !loading && <Route path="films" element={<PublicFilms />} />}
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
      <Toaster position="bottom-center" toastOptions={{ className: "font-sans" }} />
    </AuthProvider>
  );
}
