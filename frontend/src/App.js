import "@/App.css";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { PATH_FLOW } from "./lib/calc";
import { Toaster } from "./components/ui/sonner";
import { AuthProvider, useAuth } from "./lib/auth";
import Shell from "./components/Shell";
import SignIn from "./pages/SignIn";
import Home from "./pages/Home";
import Library from "./pages/Library";
import ItemDetail from "./pages/ItemDetail";
import Starter from "./pages/Starter";
import Boards from "./pages/Boards";
import Guides from "./pages/Guides";
import People from "./pages/People";
import Studio from "./pages/Studio";
import Imports from "./pages/Imports";
import Ledger from "./pages/Ledger";
import Outbox from "./pages/Outbox";
import DesignStudio from "./pages/DesignStudio";
import Flow from "./pages/calc/Flow";
import { NewProject, SiteDetail, Sites } from "./pages/p4/Sites";
import { LayoutDetail, Layouts } from "./pages/p4/Layouts";
import { PackageEditor, PackageGrid } from "./pages/p4/Packages";
import { ProjectPage } from "./pages/p4/Project";
import { Hub, PublicShell, SharedEstimate } from "./pages/calc/Public";
import { Enquiries, EstimateDetail, Estimates, RateBook } from "./pages/calc/Staff";
import CategoryPage from "./pages/CategoryPage";
import DesignEditor from "./pages/DesignEditor";
import { MastersHome, ProjectMaster } from "./pages/p4b/Masters";
import { FlatLooks, FlatTypePage, SocietyMatrix } from "./pages/p4b/Looks";
import { InDesign, RecipeEditor } from "./pages/p4b/InDesign";
import DesignKit from "./pages/DesignKit";
import { Families, FamilyProfile } from "./pages/p5/Families";
import Present from "./pages/p5/Present";
import Tv from "./pages/p5/Tv";
import Films from "./pages/p5/Films";
import { WoaHome, WoaItem, WoaReport } from "./pages/p6/Woa";
import { Favourites, SharedFavourites } from "./pages/p6/Favourites";
import Bands from "./pages/p7/Bands";
import BoardsAdmin from "./pages/p7/BoardsAdmin";

function FlowRoute({ staff }) {
  const { flow } = useParams();
  return PATH_FLOW[flow] ? <Flow key={flow} staff={staff} /> : <Navigate to={staff ? "/calculator" : "/price-calculator"} replace />;
}

function Private({ children }) {
  const { loading, user } = useAuth();
  const loc = useLocation();
  if (loading) return <div className="flex min-h-screen items-center justify-center bg-paper font-serif text-2xl text-forest/60">VV Interio</div>;
  if (!user) return <Navigate to="/signin" replace state={{ from: loc.pathname + loc.search }} />;
  return children;
}


export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/signin" element={<SignIn />} />
          <Route path="/tv" element={<Tv />} />
          <Route path="/share/favourites/:token" element={<SharedFavourites />} />
          <Route path="/present/:sid" element={<Private><Present /></Private>} />
          <Route element={<PublicShell />}>
            <Route path="/price-calculator" element={<Hub />} />
            <Route path="/price-calculator/:flow" element={<FlowRoute />} />
            <Route path="/estimate/:token" element={<SharedEstimate />} />
          </Route>
          <Route element={<Private><Shell /></Private>}>
            <Route index element={<Home />} />
            <Route path="library" element={<Library />} />
            <Route path="library/item/:key" element={<ItemDetail />} />
            <Route path="starter" element={<Starter />} />
            <Route path="boards" element={<Boards />} />
            <Route path="guides" element={<Guides />} />
            <Route path="people" element={<People />} />
            <Route path="studio" element={<Studio />} />
            <Route path="import" element={<Imports />} />
            <Route path="ledger" element={<Ledger />} />
            <Route path="outbox" element={<Outbox />} />
            <Route path="design-studio" element={<DesignStudio />} />
            <Route path="design-studio/category/:id" element={<CategoryPage />} />
            <Route path="design-studio/design/:key" element={<DesignEditor />} />
            <Route path="calculator" element={<Hub staff />} />
            <Route path="calculator/:flow" element={<FlowRoute staff />} />
            <Route path="estimates" element={<Estimates />} />
            <Route path="estimates/:id" element={<EstimateDetail />} />
            <Route path="enquiries" element={<Enquiries />} />
            <Route path="rate-book" element={<RateBook />} />
            <Route path="sites" element={<Sites />} />
            <Route path="sites/:id" element={<SiteDetail />} />
            <Route path="layouts" element={<Layouts />} />
            <Route path="layouts/:key" element={<LayoutDetail />} />
            <Route path="packages" element={<PackageGrid />} />
            <Route path="packages/:id" element={<PackageEditor />} />
            <Route path="projects" element={<NewProject />} />
            <Route path="projects/:id" element={<ProjectPage />} />
            <Route path="studio/design-kit" element={<DesignKit />} />
            <Route path="masters" element={<MastersHome />} />
            <Route path="masters/:id" element={<ProjectMaster />} />
            <Route path="societies/:id" element={<ProjectMaster />} />
            <Route path="societies/:id/looks" element={<SocietyMatrix />} />
            <Route path="societies/:id/flats/:label" element={<FlatLooks />} />
            <Route path="flat-types/:id" element={<FlatTypePage />} />
            <Route path="indesign" element={<InDesign />} />
            <Route path="families" element={<Families />} />
            <Route path="families/:id" element={<FamilyProfile />} />
            <Route path="films" element={<Films />} />
            <Route path="woa" element={<WoaHome by="rooms" />} />
            <Route path="woa/rooms/:code" element={<WoaHome by="rooms" />} />
            <Route path="woa/categories" element={<WoaHome by="categories" />} />
            <Route path="woa/categories/:code" element={<WoaHome by="categories" />} />
            <Route path="woa/item/:key" element={<WoaItem />} />
            <Route path="woa/favourites" element={<Favourites />} />
            <Route path="woa/report" element={<WoaReport />} />
            <Route path="studio/bands" element={<Bands />} />
            <Route path="studio/moodboards" element={<BoardsAdmin />} />
            <Route path="indesign/recipes/:id" element={<RecipeEditor />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
      <Toaster position="bottom-center" toastOptions={{ className: "font-sans" }} />
    </AuthProvider>
  );
}
