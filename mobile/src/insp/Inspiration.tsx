import { useCallback, useEffect, useState } from "react";
import { Text, View } from "react-native";

import { api } from "@/src/api";
import { makeStyles } from "@/src/theme";
import { useToast } from "@/src/toast";
import { F, Loading, Seg } from "@/src/ui";
import { HEART_FAIL, heartSpecific, loadHeartKeys, type Fam } from "./hearts";
import { BoardGallery, PoolTab } from "./Pool";
import { SpecificTab } from "./SpecificTab";

const TABS = [{ value: "specific", label: "Specific" }, { value: "inspirational", label: "Inspirational" }, { value: "woa", label: "World of Aesthetics" }];

// pages/insp2/InspirationChapter.jsx — Specific (this flat's pictures) · Inspirational (pool) · World of Aesthetics (boards by room). No prices.
export function InspirationChapter({ fam, flatRooms }: { fam: Fam; flatRooms: { name: string }[] }) {
  const s = useStyles();
  const toast = useToast();
  const [res, setRes] = useState<any>(null);
  const [tab, setTab] = useState<string | null>(null);
  const [hearts, setHearts] = useState<Set<string>>(new Set());
  useEffect(() => {
    (fam.unit_id ? api(`/spec/flats/${fam.unit_id}/resolved`) : Promise.resolve({ count: 0, groups: [] }))
      .catch(() => ({ count: 0, groups: [] })).then((d: any) => { setRes(d); setTab((t) => t || (d.count ? "specific" : "inspirational")); });
  }, [fam.unit_id]);
  const reload = useCallback(() => loadHeartKeys(fam).then(setHearts), [fam]);
  useEffect(() => { reload(); }, [reload, tab]);
  const heart = async (x: any, on: boolean) => {
    try {
      await heartSpecific(fam, x, on);
      setHearts((p) => { const n = new Set(p); if (on) n.add(`specific:${x.id}`); else n.delete(`specific:${x.id}`); return n; });
      toast(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`);
      return true;
    } catch { toast(HEART_FAIL, "error"); return false; }  // REQ-1507: the heart stays empty
  };
  return (
    <View style={{ gap: 16 }} testID="chapter-inspiration">
      <View><Text style={s.eyebrow}>Inspiration · {fam.name}</Text><Text style={s.hero}>Pictures for your home</Text></View>
      <Seg value={tab || ""} onChange={setTab} testID="insp2-tab" options={TABS.map((t) => (t.value === "specific" && res ? { ...t, label: `Specific ${res.count}` } : t))} />
      {!res || !tab ? <Loading testID="insp2-loading" />
        : tab === "specific" ? <SpecificTab resolved={res} flatRooms={flatRooms} hearts={hearts} onHeart={heart} onEmpty={() => setTab("inspirational")} />
          : tab === "inspirational" ? <PoolTab fam={fam} />
            : <BoardGallery fam={fam.unit_id ? fam : null} testID="insp2-woa" />}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  hero: { fontFamily: F.serif, fontSize: 36, lineHeight: 40, color: c.onSurface },
}));
