import { useSearchParams } from "react-router-dom";
import { PageHead, Segmented } from "../../components/glass";
import { useAuth } from "../../lib/auth";
import Boards from "../Boards";
import { WoaNav } from "../p6/Woa";
import { useOpenFamily } from "../p6/common";
import { BoardGallery } from "./BoardGallery";

const TABS = [{ value: "rooms", label: "Room boards" }, { value: "vibe", label: "Home vibe" }, { value: "colours", label: "Colours" }];
export const MOVERS = ["Owner", "Designer"];
export const REPORTERS = ["Consultant", "Front desk", "Estimator"];

export const HomeVibeSoon = () => (
  <div className="glass rounded-[26px] p-10 text-center" data-testid="insp-vibe-soon"><div className="eyebrow">Home vibe</div>
    <p className="mt-2 font-serif text-3xl text-ink">Coming soon</p><p className="mt-2 text-sm text-ink/60">Whole-home vibe boards are on their way.</p></div>
);

export default function InspirationBoards() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") || "rooms";
  const fam = useOpenFamily();
  const { user } = useAuth();
  return <div className="space-y-6 pb-24" data-testid="insp-page">
    <PageHead eyebrow="World of Aesthetics" title="Inspiration boards" testid="insp-title" />
    <WoaNav />
    <Segmented value={tab} onChange={(v) => setSp(v === "rooms" ? {} : { tab: v })} options={TABS} testid="insp-tabs" />
    {tab === "rooms" && <BoardGallery fam={fam} canMove={MOVERS.includes(user?.role)} canReport={REPORTERS.includes(user?.role)} showUsage={!fam && (["Owner", "Designer", "Front desk"].includes(user?.role) || !!user?.sales_manager)} />}
    {tab === "vibe" && <HomeVibeSoon />}
    {tab === "colours" && <div data-testid="insp-colours"><Boards /></div>}
  </div>;
}
