import { useEffect, useState } from "react";
import { Text, View } from "react-native";

import { ftin } from "@/src/format";
import { api, errMsg, mediaUrl } from "@/src/api";
import { AuthImage } from "@/src/AuthImage";
import { fromYourFlat, MediaList, type MediaCard } from "@/src/MediaList";
import { makeStyles } from "@/src/theme";
import { Banner, Card, Eyebrow, F, Loading, Pill } from "@/src/ui";

// pages/p5/Stage.jsx + YourFlat.jsx + p7/ColoursChapter.jsx + p6/CustomiseChapter.jsx + p7/ReviewChapter.jsx, light and price-free
function useGet(path: string | null, params?: Record<string, unknown>) {
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const key = JSON.stringify(params || {});
  useEffect(() => { if (path) { setD(null); api(path, { params }).then(setD).catch((e) => setErr(errMsg(e))); } }, [path, key]); // eslint-disable-line react-hooks/exhaustive-deps
  return { d, err };
}

const NoFlat = ({ ch }: { ch: string }) => <Banner tone="amber" testID={`chapter-${ch}-no-flat`} text="This chapter builds on the family's flat. Bring it from our records on the web, and everything chosen so far stays." />;

export function Welcome({ f, flat, film }: { f: any; flat: any; film: any }) {
  const s = useStyles();
  const cards: MediaCard[] = film ? [{ key: `welcome-${film.id}`, title: film.title, meta: "Welcome film", thumb: film.thumbnail, play: { kind: "film", title: film.title, video_id: film.video_id, film_id: film.id } }] : [];
  return (
    <View style={{ gap: 16 }} testID="chapter-welcome">
      <Text style={s.brand}>VV Interio</Text>
      <Text style={s.hero}>{f.guest ? "Welcome" : `Welcome, ${f.name}`}</Text>
      {flat && <Text style={s.lead} testID="welcome-flat-line">{[flat.project?.name, flat.label && `Flat ${flat.label}`, flat.flat_type?.bhk].filter(Boolean).join(" · ")}</Text>}
      {cards.length ? <MediaList cards={cards} testID="welcome-film" /> : <Text style={s.lead}>Every room, considered.</Text>}
    </View>
  );
}

export function YourHome({ f, flat }: { f: any; flat: any }) {
  const s = useStyles();
  const { d } = useGet(`/families/${f.id}/your-flat`, { unit_id: flat?.unit_id });
  const ft = flat?.flat_type;
  return (
    <View style={{ gap: 16 }} testID="chapter-flat">
      <Text style={s.hero}>{flat ? `Flat ${flat.label}` : "Your flat"}</Text>
      {flat && <Text style={s.lead} testID="flat-line">{[flat.project?.name, ft?.bhk, ft?.carpet_sqft && `${Number(ft.carpet_sqft).toLocaleString("en-IN")} sq ft carpet`].filter(Boolean).join(" · ")}</Text>}
      {!d ? <Loading /> : fromYourFlat(d).length > 0 && <><Eyebrow>Your home films & walkthroughs</Eyebrow><MediaList cards={fromYourFlat(d)} testID="home-films" /></>}
      <Eyebrow>Rooms</Eyebrow>
      <View style={s.rooms}>
        {(flat?.rooms || []).filter((r: any) => r.scope !== "out").map((r: any, i: number) => (
          <View key={r.room_id} style={[s.room, r.scope === "deferred" && s.roomLater]} testID={`stage-room-${i}`}>
            <View style={s.row}><Text style={s.roomName}>{r.name}</Text>{r.scope === "deferred" && <Pill label="Later" tone="neutral" testID={`stage-room-later-${i}`} />}</View>
            <Text style={s.muted}>{ftin(r.L)} × {ftin(r.W)} · {Math.round(r.L * r.W)} sq ft</Text>
            {r.retained ? <Text style={s.muted}>Yours (retained): {r.retained}</Text> : null}
          </View>
        ))}
      </View>
    </View>
  );
}

const Swatches = ({ colours, big }: { colours: { hex: string; name: string }[]; big?: boolean }) => {
  const s = useStyles();
  return <View style={[s.strip, big && { height: 48 }]}>{colours.map((c) => <View key={c.hex} style={{ flex: 1, backgroundColor: c.hex }} />)}</View>;
};

export function Colours({ fid, unitId }: { fid: string; unitId?: string }) {
  const s = useStyles();
  const { d, err } = useGet(unitId ? `/families/${fid}/colours` : null, { unit_id: unitId });
  if (!unitId) return <NoFlat ch="moodboards" />;
  if (err) return <Banner tone="red" text={err} testID="colours-error" />;
  if (!d) return <Loading />;
  return (
    <View style={{ gap: 16 }} testID="chapter-colours">
      <Text style={s.hero}>Colours for your home</Text>
      <Pill label={d.label} tone="pink" testID="colours-label" />
      {!d.rooms.length && <Text style={s.muted} testID="colours-no-rooms">No rooms are in scope yet. Mark rooms “Now” in Your flat.</Text>}
      {d.rooms.map((r: any) => (
        <Card key={r.room_id} testID={`colours-room-${r.room_id}`}>
          <Text style={s.roomName}>{r.room}</Text>
          {r.palette ? <><Swatches colours={r.palette.colours} big /><Text style={s.muted} testID={`colours-picked-${r.room_id}`}>From {r.palette.board_name} · {r.palette.colours.map((c: any) => c.name).join(" · ")}</Text></>
            : <Text style={s.muted}>No colours picked yet.</Text>}
          {r.boards.slice(0, 4).map((b: any) => (
            <View key={b.code} style={{ gap: 4 }} testID={`colours-board-${r.room_id}-${b.code}`}><Text style={s.small}>{b.name}</Text><Swatches colours={b.colours} /></View>
          ))}
        </Card>
      ))}
    </View>
  );
}

export function ChooseItems({ fid, unitId }: { fid: string; unitId?: string }) {
  const s = useStyles();
  const { d, err } = useGet(unitId ? `/families/${fid}/customise` : null, { unit_id: unitId });
  if (!unitId) return <NoFlat ch="customise" />;
  if (err) return <Banner tone="red" text={err} testID="customise-error" />;
  if (!d) return <Loading />;
  if (!d.chosen) return <Text style={s.hero} testID="customise-no-style">Choose a design first</Text>;
  return (
    <View style={{ gap: 16 }} testID="chapter-customise">
      {d.rooms.map((r: any) => (
        <View key={r.room_id} style={{ gap: 10 }} testID={`customise-room-${r.room_id}`}>
          <Text style={s.title}>{r.name} <Text style={s.muted}>{ftin(r.L)} × {ftin(r.W)}</Text></Text>
          {r.lines.map((l: any) => (
            <View key={l.key} style={[s.line, l.off && { opacity: 0.45 }]} testID={`customise-line-${l.key}`}>
              <AuthImage uri={mediaUrl(l.item?.hero_asset, "thumb")} style={s.thumb} alt={l.item?.title} />
              <View style={{ flex: 1 }}>
                <Text style={s.small}>{l.slot}</Text>
                <Text style={s.roomName}>{l.retained ? `Yours (retained): ${r.retained}` : l.item?.title}</Text>
                {l.off ? <Text style={s.small}>Not taking</Text> : l.changed ? <Pill label="Changed" tone="amber" /> : null}
              </View>
            </View>
          ))}
        </View>
      ))}
    </View>
  );
}

export function Summary({ fid, unitId }: { fid: string; unitId?: string }) {
  const s = useStyles();
  const { d, err } = useGet(unitId ? `/families/${fid}/review` : null, { unit_id: unitId });
  if (!unitId) return <NoFlat ch="review" />;
  if (err) return <Banner tone="red" text={err} testID="review-error" />;
  if (!d) return <Loading />;
  if (!d.style) return <Text style={s.hero} testID="review-no-style">Choose a design first</Text>;
  return (
    <View style={{ gap: 16 }} testID="chapter-review">
      {d.next_step && <Banner tone="blue" text={`${d.versions.at(-1)?.ref} confirmed · ${d.next_step}`} testID="review-next-step" />}
      <View testID="review-flat"><Eyebrow>Your flat</Eyebrow><Text style={s.title}>{d.flat.label} · {d.flat.flat_type}</Text><Text style={s.muted}>{d.flat.project} · {d.flat.bhk} · {d.flat.carpet?.toLocaleString("en-IN")} sq ft carpet</Text></View>
      <View testID="review-style"><Eyebrow>Your design</Eyebrow><Text style={s.title}>{d.style.name} <Text style={s.muted}>· {d.style.category}</Text></Text></View>
      {d.rooms.map((r: any) => (
        <Card key={r.room} testID={`review-room-${r.room}`}>
          <Text style={s.roomName}>{r.room} <Text style={s.muted}>{r.size}</Text></Text>
          {r.palette && <Swatches colours={r.palette.colours} />}
          {(r.cards || []).map((c: any, i: number) => <Text key={i} style={s.item}>· {c.title} <Text style={s.muted}>({c.category})</Text></Text>)}
        </Card>
      ))}
      {!!d.loved_designs?.length && <View style={{ gap: 6 }} testID="review-loved"><Eyebrow>Designs you loved</Eyebrow><View style={s.wrap}>{d.loved_designs.map((x: any) => <Pill key={x.style_id} label={x.name} tone="pink" />)}</View></View>}
      {!!d.hearts?.length && <Text style={s.muted} testID="review-hearts">{d.hearts.length} picture{d.hearts.length > 1 ? "s" : ""} hearted</Text>}
      {d.versions.length > 0 && <View style={{ gap: 6 }} testID="review-versions"><Eyebrow>Confirmed versions</Eyebrow>{[...d.versions].reverse().map((v: any) => <Text key={v.ref} style={s.item}>{v.ref} · {v.ist}</Text>)}</View>}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  brand: { fontFamily: F.bold, fontSize: 12, letterSpacing: 2.4, textTransform: "uppercase", color: c.brassText },
  hero: { fontFamily: F.serif, fontSize: 40, lineHeight: 44, color: c.onSurface },
  lead: { fontFamily: F.sans, fontSize: 16, color: c.muted },
  title: { fontFamily: F.serif, fontSize: 26, color: c.onSurface },
  muted: { fontFamily: F.sans, fontSize: 13, color: c.muted },
  small: { fontFamily: F.semi, fontSize: 12, color: c.muted },
  item: { fontFamily: F.sans, fontSize: 14, color: c.onSurfaceSecondary },
  rooms: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  room: { flexGrow: 1, minWidth: 150, padding: 14, borderRadius: 20, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, gap: 4 },
  roomLater: { borderStyle: "dashed", borderColor: c.borderStrong, backgroundColor: c.surface },
  row: { flexDirection: "row", alignItems: "center", gap: 8, justifyContent: "space-between" },
  roomName: { fontFamily: F.semi, fontSize: 15, color: c.onSurface },
  strip: { flexDirection: "row", height: 20, borderRadius: 10, overflow: "hidden" },
  line: { flexDirection: "row", gap: 12, alignItems: "center", padding: 8, borderRadius: 16, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  thumb: { width: 64, height: 56, borderRadius: 10, backgroundColor: c.surfaceTertiary },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
}));
