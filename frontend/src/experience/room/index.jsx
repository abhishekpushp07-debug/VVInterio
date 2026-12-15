import React, {useEffect, useMemo, useRef, useState} from "react";
import {Link, useNavigate, useSearchParams} from "react-router-dom";
import {
  Archive, ChevronLeft, ChevronRight, ChevronUp, Footprints, Grid2X2, Hand,
  Minus, Moon, PanelTop, Plus, RotateCcw, Sun, X
} from "lucide-react";
import {controller, poseFromLink} from "./camera";
import {doorways} from "./marine";
import {base, thumb, mediaReachable, mediaOn, roomMedia} from "../paths";
import "./room.css";

const pad = num => String(num).padStart(2,"0");
const lightQuery = night => night ? "?light=night" : "";
const target = (slug,night) => base + "/rooms/" + slug + lightQuery(night);

function SwipeRail({step}) {
  const anchor = useRef(null);
  const suppress = useRef(false);
  function start(e) {
    if (e.button!==0 || !e.isPrimary) return;
    suppress.current=false;
    anchor.current={x:e.clientX,y:e.clientY,id:e.pointerId};
    (e.target.closest("button") || e.currentTarget).setPointerCapture(e.pointerId);
  }
  function finish(e) {
    const p=anchor.current;
    if (!p || e.pointerId!==p.id) return;
    anchor.current=null;
    const x=e.clientX-p.x, y=e.clientY-p.y;
    suppress.current=Math.hypot(x,y)>10;
    if (Math.abs(x)>45 && Math.abs(x)>1.45*Math.abs(y)) step(x<0 ? 1 : -1);
  }
  function avoidDouble(e) {
    if (suppress.current && e.detail) {
      e.preventDefault();
      e.stopPropagation();
    }
  }
  return (
    <div className="vx-pn-pill vx-pn-rail" role="group" aria-label="Swipe here to change rooms"
      onPointerDown={start} onPointerUp={finish} onPointerCancel={()=>{anchor.current=null;}}
      onClickCapture={avoidDouble}>
      <button type="button" aria-label="Previous room" onClick={()=>step(-1)}><ChevronLeft /></button>
      <span>Swipe here</span>
      <button type="button" aria-label="Next room" onClick={()=>step(1)}><ChevronRight /></button>
    </div>
  );
}

function Details({detail,change,room,index,media}) {
  const isStorage = detail==="storage";
  const label = isStorage ? "Storage" : "False ceiling";
  const [missing,setMissing]=useState("");
  const url=media(roomMedia(room.slug,isStorage?"storage":"ceiling"));
  return (
    <div className="vx-pn-feature">
      {(!url || missing===url) ?
        <p role="status">This view is being prepared. Please check back soon. {url && <button type="button" onClick={()=>setMissing("")}>Retry</button>}</p> :
        <img key={url} alt={room.name+" · "+label} src={url} onError={()=>setMissing(url)} />}
      <div className="vx-pn-caption">
        <div>
          <h3>{label}</h3>
          <p>{room.notes[isStorage ? 1 : 0]}</p>
        </div>
        <button className="vx-pn-pill" type="button" onClick={()=>change(isStorage?"ceiling":"storage")}>
          {isStorage?<PanelTop/>:<Archive/>}{isStorage?"View ceiling":"View storage"}
        </button>
      </div>
    </div>
  );
}

function RoomMenu({rooms,index,night,onChoose}) {
  return (
    <div className="vx-pn-roomgrid">
      {rooms.map((r,i)=>(
        <Link key={r.slug} to={target(r.slug,night)} onClick={onChoose}
          aria-current={i===index?"page":undefined} className="vx-pn-tile">
          <img src={thumb(i)} alt=""/>
          <span className="vx-pn-cardName">{r.name}</span>
          <small>{r.dims} · {r.area} ft²</small>
        </Link>
      ))}
    </div>
  );
}

function Viewer({rooms,index,media,shareRef}) {
  const [params,setParams]=useSearchParams();
  const navigate=useNavigate();
  const room=rooms[index];
  const night=params.get("light")==="night";
  const detail=["storage","ceiling"].includes(params.get("detail")) ? params.get("detail") : null;
  const [menu,setMenu]=useState(false);
  const overlay=menu || !!detail;
  const [version,retry]=useState(0);
  const [phase,setPhase]=useState("loading");
  const [hint,setHint]=useState(true);
  const view=useRef(null);
  const panel=useRef(null);
  const camera=useRef(null);
  const closeButton=useRef(null);
  const underlay=useRef(null);
  const homes=useMemo(()=>({yaw:room.yaw,pitch:room.lat,zoom:index===0 ? 0.925 : 1}),[index,room.yaw,room.lat]);
  const [initial]=useState(()=>poseFromLink(homes,params));
  const pins=useMemo(()=>doorways(index,rooms),[index,rooms]);
  const poster=thumb(index);
  const src=media(roomMedia(room.slug,night?"night":"day"));

  useEffect(()=>{
    const stage=view.current;
    const pinNodes=stage.querySelectorAll(".vx-pn-pin");
    const onFailure=()=>setPhase("failed");
    let renderer;
    try {
      renderer=controller({
        view:stage,panel:panel.current,home:homes,initial,onFailure,
        pins:pins.map((p,i)=>({...p,pin:pinNodes[i]}))
      });
    } catch { onFailure(); return undefined; }
    camera.current=renderer;
    if (shareRef) shareRef.current=renderer.share;
    return ()=>{
      renderer.dispose();
      camera.current=null;
      if (shareRef?.current===renderer.share) shareRef.current=null;
    };
  },[homes,initial,pins,shareRef,version]);

  useEffect(()=>{
    if (!camera.current) return;
    if (!src) { setPhase("failed"); return undefined; }
    setPhase("loading");
    camera.current.show(src,()=>setPhase("ready"));
    let live=true;
    mediaReachable().then(ok=>{ if(!ok&&live) setPhase("failed"); });
    return ()=>{ live=false; };
  },[src,version,homes,pins,shareRef]);

  useEffect(()=>{
    if (!hint || phase!=="ready" || overlay) return undefined;
    const t=setTimeout(()=>setHint(false),3900);
    return ()=>clearTimeout(t);
  },[hint,phase,overlay]);

  useEffect(()=>{
    if (!overlay) return undefined;
    const el=underlay.current;
    const saved=document.activeElement;
    el.setAttribute("inert","");
    closeButton.current?.focus({preventScroll:true});
    return ()=>{
      el.removeAttribute("inert");
      if (saved && el.contains(saved)) saved.focus({preventScroll:true});
    };
  },[overlay]);

  function update(key,value) {
    const next=new URLSearchParams(params);
    if (value) next.set(key,value);
    else next.delete(key);
    setParams(next,{replace:true,preventScrollReset:true});
  }
  const openDetail=key=>update("detail",key);
  const close=()=>{ if (menu) setMenu(false); else openDetail(null); };
  function step(direction) {
    const next=rooms[(index+direction+rooms.length)%rooms.length];
    navigate(target(next.slug,night),{replace:true,preventScrollReset:true});
  }
  const home=()=>camera.current?.reset();
  const zoom=factor=>camera.current?.zoom(factor);

  return (
    <div className="vx-pn-scene">
      <div ref={underlay} className="vx-pn-underlay">
        <div className="vx-pn-view" ref={view} role="group" tabIndex={0}
          aria-label={room.name+" panorama. Drag or use the arrow keys to look around. Pinch or use the plus and minus keys to zoom."}
          onPointerDown={()=>setHint(false)} onKeyDown={()=>setHint(false)}>
          <img alt="" onError={e=>{e.currentTarget.style.visibility="hidden";}} src={phase==="failed" && mediaOn() ? media(roomMedia(room.slug,"poster")) : poster}
            draggable="false" className="vx-pn-poster"/>
          <div ref={panel} className="vx-pn-surface" style={{opacity:phase==="failed" ? 0 : 1}}/>
          {pins.map(({destination:r})=>(
            <Link hidden key={r.slug} to={target(r.slug,night)} className="vx-pn-pin"
              aria-label={"Enter "+r.name} draggable="false"><ChevronUp/>{r.short}</Link>
          ))}
        </div>

        <div className="vx-pn-top">
          <div className="vx-pn-pill vx-pn-light" role="group" aria-label="Lighting">
            <button type="button" aria-label="Daylight" title="Daylight" aria-pressed={!night}
              onClick={()=>update("light",null)}><Sun/><span>Day</span></button>
            <button type="button" aria-label="Evening light" title="Evening light" aria-pressed={night}
              onClick={()=>update("light","night")}><Moon/><span>Evening</span></button>
          </div>
          <div className="vx-pn-pill vx-pn-details">
            <button type="button" onClick={()=>openDetail("ceiling")}><PanelTop/>Ceiling</button>
            <button type="button" onClick={()=>openDetail("storage")}><Archive/>Storage</button>
          </div>
        </div>

        {phase==="failed" ? (
          <div className="vx-pn-pill vx-pn-error" role="status">
            <span>This view is being prepared. Please check back soon.</span>
            {mediaOn() && <button type="button" onClick={()=>retry(n=>n+1)}><RotateCcw/>Retry</button>}
          </div>
        ) : (
          <>
            <div className="vx-pn-pill vx-pn-tools">
              <button type="button" onClick={()=>zoom(1.2)} title="Zoom in" aria-label="Zoom in"><Plus/></button>
              <button type="button" onClick={home} title="Reset view" aria-label="Reset view"><RotateCcw/></button>
              <button type="button" onClick={()=>zoom(1/1.2)} title="Zoom out" aria-label="Zoom out"><Minus/></button>
            </div>
            {phase==="loading" ? <div className="vx-pn-pill vx-pn-loading" role="status">Opening 360°</div> :
              hint && <div className="vx-pn-pill vx-pn-hint"><Hand/>Drag to look around</div>}
          </>
        )}

        <div className="vx-pn-bottom">
          <div className="vx-pn-info" aria-live="polite" aria-atomic="true">
            <div><span>{pad(index+1)} / {pad(rooms.length)}</span> <h2>{room.name}</h2></div>
            <p>{room.dims} <em>·</em> {room.area} ft²</p>
          </div>
          <SwipeRail step={step}/>
          <div className="vx-pn-pill vx-pn-jump">
            <button type="button" onClick={()=>setMenu(true)} aria-label="All rooms"><Grid2X2/>Rooms</button>
            <Link to={base+"/walk?room="+room.slug}><Footprints/>Walk</Link>
          </div>
        </div>
      </div>
      {overlay && (
        <section className="vx-pn-overlay" aria-label={menu ? "All rooms" : "Room detail"}
          onKeyDown={e=>{if(e.key==="Escape"){e.stopPropagation();close();}}}>
          <div className="vx-pn-captionTop">
            <h2>{menu ? "All rooms" : room.name}</h2>
            <button type="button" aria-label="Close" ref={closeButton} onClick={close}><X/></button>
          </div>
          {menu ? <RoomMenu rooms={rooms} index={index} night={night} onChoose={()=>setMenu(false)}/> :
            <Details room={room} index={index} media={media} detail={detail} change={openDetail}/>}
        </section>
      )}
    </div>
  );
}

export default function Room({room,rooms,media,shareRef}) {
  const index=Math.max(0,rooms.findIndex(r=>r.slug===room));
  return <Viewer key={rooms[index].slug} index={index} rooms={rooms} media={media} shareRef={shareRef}/>;
}

