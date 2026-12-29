import { Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { TourPanel } from "./components/nav/Tour";
import DemoData from "./pages/p10_5/DemoData";
import Curation from "./pages/id1/Curation";
import Coverage from "./pages/id1/Coverage";
import Vault from "./pages/id1/Vault";
import PosterStudio from "./pages/mb1/PosterStudio";
import BoardLibrary from "./pages/mb23/BoardLibrary";
import Designs from "./pages/id2/Designs";
import DesignPage from "./pages/id2/DesignPage";
import { SiteFrame } from "./site/SiteShell";
import { NotFound } from "./site/Pages";
import { PATH_FLOW } from "./lib/calc";
import { useAuth } from "./lib/auth";
import Shell from "./components/Shell";
import Home from "./pages/Home";
import { LiveSetup, MissingPictures } from "./pages/studio/LiveSetup";
import Library from "./pages/Library";
import ItemDetail from "./pages/ItemDetail";
import Starter from "./pages/Starter";
import InspirationBoards from "./pages/insp1/InspirationBoards";
import TagsStudio from "./pages/cat1/TagsStudio";
import ImageLibrary from "./pages/lib1/ImageLibrary";
import VibeSearch from "./pages/lib1/VibeSearch";
import HomeJewels from "./pages/hj1/HomeJewels";
import AiSettings from "./pages/studio/AiSettings";
import Downloads from "./pages/studio/Downloads";
import ErrorLog from "./pages/studio/ErrorLog";
import FreshStart from "./pages/studio/FreshStart";
import LibraryImport from "./pages/studio/LibraryImport";
import VibeSources from "./pages/studio/VibeSources";
import Guides from "./pages/Guides";
import People from "./pages/People";
import ChangePassword from "./pages/ChangePassword";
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
import HomeSites from "./pages/studio/HomeSites";
import Eng0Proof from "./pages/Eng0Proof";
import FitOptions from "./pages/FitOptions";
import RenderSession from "./pages/fm2b/RenderSession";
import FlatForm from "./pages/sim/FlatForm";
import UnusedPictures from "./pages/pool1/UnusedPictures";
import AssetLibrary from "./pages/asset1/AssetLibrary";
import Quotations, { QuotationPage } from "./pages/cus/Quotations";
import VeenaVatika from "./pages/vv/VeenaVatika";
import VvTower from "./pages/vv/VvTower";
import VvModel from "./pages/vv/VvModel";
import VvPdf from "./pages/vv/VvPdf";
import VvCoverage from "./pages/vv/VvCoverage";
import VvCopyHistory from "./pages/vv/VvCopyHistory";
import VvCustomers from "./pages/vv/VvCustomers";
import VvCustomer from "./pages/vv/VvCustomer";
import VvMeet from "./pages/vv/VvMeet";
import FocusProject from "./pages/vv/FocusProject";
import { Societies as SimSocieties, Society as SimSociety, Tower as SimTower } from "./pages/sim/Places";
import FlatPlans from "./pages/cus/FlatPlans";
import MoneySettings from "./pages/cus/MoneySettings";
import Collections from "./pages/cus/Collections";
import PictureCoverage from "./pages/cus/PictureCoverage";
import FitSpend from "./pages/fm2b/Spend";
import { Families, FamilyProfile } from "./pages/p5/Families";
import Pricing from "./pages/p5/Pricing";
import FlatTypeLibrary from "./pages/p4b/FlatTypeLibrary";
import RecentlyDeleted from "./pages/p4b/RecentlyDeleted";
import Present from "./pages/p5/Present";
import Tv from "./pages/p5/Tv";
import Films from "./pages/p5/Films";
import MediaHub from "./pages/fm1/MediaHub";
import { WoaHome, WoaItem, WoaReport } from "./pages/p6/Woa";
import { Favourites, SharedFavourites } from "./pages/p6/Favourites";
import Bands from "./pages/p7/Bands";
import Brand from "./pages/p8/Brand";
import EditorialAdmin from "./pages/p8/EditorialAdmin";
import SourceUsage from "./pages/p9/SourceUsage";
import Growth from "./pages/p9/Growth";
import Rights from "./pages/p10/Rights";
import WebsiteAdmin from "./pages/p10/WebsiteAdmin";
import AssetSync from "./pages/studio/AssetSync";
import BoardsAdmin from "./pages/p7/BoardsAdmin";
import { LeadDetail, LeadsInbox } from "./pages/p10_2/Leads";
import { FrontDesk, StaffBook, Utilisation, VisitCalendar } from "./pages/p10_2/Visits";
import Branches from "./pages/p10_2/Branches";
import PitchSettingsPage from "./components/PitchTools";
import WhyVVAdmin from "./pages/p10_3/WhyVVAdmin";
import TestimonialsAdmin from "./pages/p10_3/TestimonialsAdmin";
import OffersAdmin from "./pages/p10_3/Offers";
import StyleQuiz from "./pages/p10_3/StyleQuiz";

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


export default function StaffRoutes() {
  return (
    <Routes>
                <Route path="/tv" element={<Tv />} />
      <Route path="/share/favourites/:token" element={<SharedFavourites />} />
      <Route path="/present/:sid" element={<Private><Present /><TourPanel /></Private>} />
      <Route path="/vv/meet/:sid" element={<Private><VvMeet /><TourPanel /></Private>} />
      <Route element={<PublicShell />}>
        <Route path="/price-calculator" element={<Hub />} />
        <Route path="/price-calculator/:flow" element={<FlowRoute />} />
        <Route path="/estimate/:token" element={<SharedEstimate />} />
      </Route>
      <Route element={<Private><Shell /></Private>}>
        <Route path="studio/home" element={<Home />} />
        <Route path="library" element={<Library />} />
        <Route path="library/item/:key" element={<ItemDetail />} />
        <Route path="starter" element={<Starter />} />
        <Route path="boards" element={<InspirationBoards />} />
        <Route path="guides" element={<Guides />} />
        <Route path="people" element={<People />} />
        <Route path="account/password" element={<ChangePassword />} />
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
        <Route path="leads" element={<LeadsInbox />} />
        <Route path="leads/:id" element={<LeadDetail />} />
        <Route path="visits/book" element={<StaffBook />} />
        <Route path="visits/today" element={<FrontDesk />} />
        <Route path="visits/calendar" element={<VisitCalendar />} />
        <Route path="visits/utilisation" element={<Utilisation />} />
        <Route path="studio/branches" element={<Branches />} />
        <Route path="studio/pitch" element={<PitchSettingsPage />} />
        <Route path="studio/why-vv" element={<WhyVVAdmin />} />
        <Route path="studio/testimonials" element={<TestimonialsAdmin />} />
        <Route path="studio/offers" element={<OffersAdmin />} />
        <Route path="families/:id/quiz" element={<StyleQuiz />} />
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
        <Route path="studio/home-sites" element={<HomeSites />} />
        <Route path="studio/eng0" element={<Eng0Proof />} />
        <Route path="studio/fit" element={<FitOptions />} />
        <Route path="studio/fit/:lid" element={<FitOptions />} />
        <Route path="studio/fit/:lid/session" element={<RenderSession />} />
        <Route path="studio/fit-spend" element={<FitSpend />} />
        <Route path="vv" element={<VeenaVatika />} />
        <Route path="vv/towers/:tid" element={<VvTower />} />
        <Route path="vv/models/:mid" element={<VvModel />} />
        <Route path="vv/pdfs/:jid" element={<VvPdf />} />
        <Route path="vv/coverage" element={<VvCoverage />} />
        <Route path="vv/copy-history" element={<VvCopyHistory />} />
        <Route path="vv/customers" element={<VvCustomers />} />
        <Route path="vv/customers/:fid" element={<VvCustomer />} />
        <Route path="settings/focus-project" element={<FocusProject />} />
        <Route path="add/societies" element={<SimSocieties />} />
        <Route path="add/plans" element={<FlatPlans />} />
        <Route path="settings/payments" element={<MoneySettings />} />
        <Route path="add/societies/:sid" element={<SimSociety />} />
        <Route path="add/towers/:tid" element={<SimTower />} />
        <Route path="add/towers/:tid/flats/new" element={<FlatForm />} />
        <Route path="add/flats/:fid" element={<FlatForm />} />
        <Route path="masters" element={<MastersHome />} />
        <Route path="masters/flat-types" element={<FlatTypeLibrary />} />
        <Route path="recently-deleted" element={<RecentlyDeleted />} />
        <Route path="masters/:id" element={<ProjectMaster />} />
        <Route path="societies/:id" element={<ProjectMaster />} />
        <Route path="societies/:id/looks" element={<SocietyMatrix />} />
        <Route path="societies/:id/flats/:label" element={<FlatLooks />} />
        <Route path="flat-types/:id" element={<FlatTypePage />} />
        <Route path="indesign" element={<InDesign />} />
        <Route path="families" element={<Families />} />
        <Route path="families/:id" element={<FamilyProfile />} />
        <Route path="collections" element={<Collections />} />
        <Route path="settings/picture-coverage" element={<PictureCoverage />} />
        <Route path="families/:id/pricing" element={<Pricing />} />
        <Route path="films" element={<Films />} />
        <Route path="films-walkthroughs" element={<MediaHub />} />
        <Route path="woa" element={<WoaHome by="rooms" />} />
        <Route path="woa/rooms/:code" element={<WoaHome by="rooms" />} />
        <Route path="woa/categories" element={<WoaHome by="categories" />} />
        <Route path="woa/categories/:code" element={<WoaHome by="categories" />} />
        <Route path="woa/item/:key" element={<WoaItem />} />
        <Route path="woa/favourites" element={<Favourites />} />
        <Route path="woa/report" element={<WoaReport />} />
        <Route path="studio/bands" element={<Bands />} />
        <Route path="studio/brand" element={<Brand />} />
        <Route path="studio/editorial" element={<EditorialAdmin />} />
        <Route path="studio/source-usage" element={<SourceUsage />} />
        <Route path="studio/growth" element={<Growth />} />
        <Route path="studio/rights" element={<Rights />} />
            <Route path="studio/website" element={<WebsiteAdmin />} />
            <Route path="studio/asset-sync" element={<AssetSync />} />
        <Route path="studio/moodboards" element={<BoardsAdmin />} />
        <Route path="studio/tags" element={<TagsStudio />} />
        <Route path="studio/image-library" element={<ImageLibrary />} />
        <Route path="studio/vibe-search" element={<VibeSearch />} />
        <Route path="studio/home-jewels" element={<HomeJewels />} />
        <Route path="studio/ai" element={<AiSettings />} />
        <Route path="studio/downloads" element={<OwnerDownloads />} />
        <Route path="studio/error-log" element={<OwnerOnly><ErrorLog /></OwnerOnly>} />
        <Route path="studio/fresh-start" element={<FreshStart />} />
        <Route path="studio/library-import" element={<LibraryImport />} />
        <Route path="studio/live-setup" element={<LiveSetup />} />
        <Route path="studio/missing-pictures" element={<MissingPictures />} />
        <Route path="studio/vibe-sources" element={<VibeSources />} />
        <Route path="studio/unused" element={<UnusedPictures />} />
        <Route path="studio/demo" element={<DemoData />} />
        <Route path="studio/pictures" element={<Curation />} />
        <Route path="studio/pictures/coverage" element={<Coverage />} />
        <Route path="studio/assets" element={<AssetLibrary />} />
        <Route path="studio/quotations" element={<Quotations />} />
        <Route path="studio/quotations/:qid" element={<QuotationPage />} />
        <Route path="studio/pictures/vault" element={<Vault />} />
        <Route path="studio/posters" element={<PosterStudio />} />
        <Route path="studio/board-library" element={<BoardLibrary />} />
        <Route path="studio/designs" element={<Designs />} />
        <Route path="studio/designs/:code" element={<DesignPage />} />
        <Route path="indesign/recipes/:id" element={<RecipeEditor />} />
      </Route>
      <Route path="*" element={<SiteFrame><NotFound /></SiteFrame>} />
    </Routes>
  );
}

function OwnerDownloads() {
  const { user } = useAuth();
  return user?.role === "Owner" ? <Downloads /> : <p data-testid="studio-downloads-forbidden" className="p-10 text-sm text-muted-foreground">This page is for the Owner only.</p>;
}

function OwnerOnly({ children }) {
  const { user } = useAuth();
  return user?.role === "Owner" ? children : <p data-testid="owner-only-forbidden" className="p-10 text-sm text-muted-foreground">This page is for the Owner only.</p>;
}
