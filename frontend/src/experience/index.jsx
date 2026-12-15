import React, { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Link, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";
import { ChevronDown, ChevronLeft, X, Share2, Copy, Check, Maximize, Minimize, Menu,
  GalleryHorizontalEnd, Play, Box, DraftingCompass, Footprints, Route as Trail, Scan, Download, Armchair, LayoutGrid } from "lucide-react";
import Home from "./Home";
import rooms from "./rooms.json";
import { base, media } from "./paths";
import "./centre.css";

const Room = lazy(() => import("./room"));
const Plan = lazy(() => import("./plan"));
const Spatial = lazy(() => import("./spatial"));
const Film = lazy(() => import("./film"));
const Album = lazy(() => import("./Album"));
const Downloads = lazy(() => import("./Downloads"));
const modes = [
  ["overview","Overview", "",LayoutGrid],["rooms","360° tour","/rooms/living",Scan],
  ["guided","Guided walk","/walk?auto=1",Trail],["walk","Free walk","/walk",Footprints],
  ["model","3D model","/model",Box],["plan","Floor plan","/plan",DraftingCompass],
  ["planner","Furniture planner","/planner",Armchair],["gallery","Gallery","/gallery",GalleryHorizontalEnd],
  ["film","Film","/film",Play],["downloads","Downloads","/downloads",Download]
];

function Panel({ title, children, onClose }) {
  const dialog=useRef(null);
  useEffect(()=>{
    const node=dialog.current;
    const opener=document.activeElement;
    node.showModal();
    return ()=>{ node.close(); if(opener?.isConnected) opener.focus?.(); };
  },[]);
  return <dialog ref={dialog} aria-label={title} className="vx-panel" onCancel={(e)=>{e.preventDefault();onClose()}}
    onClick={e=>{if(e.target===dialog.current) onClose()}}>
    <div className="vx-panel-content">
      <div className="vx-panel-head"><h2>{title}</h2><button className="vx-round" aria-label="Close" onClick={onClose}><X size={20}/></button></div>
      {children}
    </div>
  </dialog>;
}

function ShareSheet({url, close}) {
  const [copy,setCopy]=useState(''); const input=useRef(null);
  const doCopy=async()=>{
    try{await navigator.clipboard.writeText(url);setCopy('Copied')}
    catch{input.current?.select();setCopy("Press and hold the selected link to copy it.")}
  };
  const send=async()=>{try{await navigator.share({title:'Marine · VV Interio',url})}catch(e){if(e.name!=='AbortError') doCopy()}};
  return <Panel title="Share this view" onClose={close}>
    <p className="vx-small">Share this part of the tour. Furniture edits stay on your device.</p>
    <input aria-label="View address" ref={input} value={url} onFocus={e=>e.target.select()} readOnly className="vx-address"/>
    <div className="vx-buttons"><button onClick={doCopy} className="vx-solid">{copy==='Copied'?<Check size={17}/>:<Copy size={17}/>}Copy link</button>
    {navigator.share&&<button className="vx-quiet" onClick={send}><Share2 size={17}/>Share</button>}</div>
    <div className="vx-caption" role="status">{copy}</div>
  </Panel>;
}

function Brand() {
  return <Link to={base} aria-label="VV Interio, Marine overview" className="vx-brand">
    <span className="vx-wordmark">VV Interio</span>
    <span className="vx-studio">Experience Centre</span>
  </Link>;
}

function Notice({failure=false}){
  return <div className="vx-notice"><div>
    <h2>{failure?'This view is being prepared':'View unavailable'}</h2>
    <p className="vx-small">{failure?'Please check back soon.':'Choose a published room or return to the overview.'}</p>
    <div className="vx-buttons">{failure&&<button className="vx-solid" onClick={()=>window.location.reload()}>Retry</button>}
    <Link className="vx-quiet" to={base}>Marine overview</Link></div>
  </div></div>
}

class Guard extends React.Component {
  state = { failed: false };
  static getDerivedStateFromError(){return {failed:true}}
  render(){return this.state.failed?<Notice failure/>:this.props.children}
}

function Scene({mode,shareRef}){
  const {roomId}=useParams(), location=useLocation(),params=new URLSearchParams(location.search);
  const navigate=useNavigate();
  const requested=roomId||params.get('room');
  const valid=rooms.some(r=>r.slug===requested);
  const slug=valid?requested:'living';
  if(roomId&&!valid) return <Notice/>;
  const props={media,rooms,room:slug};
  const enter=(id)=>navigate(base+'/rooms/'+id);
  switch(mode){
    case "overview": return <Home rooms={rooms} media={media} shareRef={shareRef}/>;
    case "rooms": return <Room {...props} shareRef={shareRef}/>;
    case "model":
    case "walk": return <Spatial {...props} shareRef={shareRef} mode={mode} auto={params.get('auto')==='1'}
        onRoom={id=>navigate(base+'/'+mode+'?room='+id,{replace:true})} onPlan={()=>navigate(base+'/plan')} onEnter={enter}/>;
    case "plan":
    case "planner": return <Plan {...props} edit={mode==='planner'} onEnter={enter}/>;
    case "film": return <Film {...props} shareRef={shareRef}/>;
    case "gallery": return <Album {...props} selected={roomId}/>;
    case "downloads":return <Downloads media={media}/>;
    default:return <Notice/>;
  }
}

function Page({mode}){
  const {search,pathname,hash}=useLocation();
  const home=mode==='overview', params=new URLSearchParams(search);
  const here=mode==='walk'&&params.get('auto')==='1'?'guided':mode;
  const title=modes.find(m=>m[0]===here)?.[1]||"Marine";
  const room=rooms.find(r=>pathname.endsWith('/'+r.slug));
  const root=useRef(null),shareRef=useRef(null);
  const [menu,setMenu]=useState(false),[url,setUrl]=useState(""),[full,setFull]=useState(false);
  const [expanded,setExpanded]=useState(false);
  useEffect(()=>{
    const old=document.title;
    document.title=(room?room.name+' · ':'')+(home?'':title+' · ')+'Marine | VV Interio';
    return ()=>{document.title=old};
  },[home,title,room]);
  useEffect(()=>{
    const f=()=>setFull(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange',f);
    const escape=e=>{if(e.key==='Escape'&&!root.current?.querySelector('dialog[open]'))setExpanded(false)};
    document.addEventListener('keydown',escape);
    return ()=>{document.removeEventListener('fullscreenchange',f);document.removeEventListener('keydown',escape)};
  },[]);
  useEffect(()=>{setMenu(false);setUrl('')},[pathname,search,hash]);
  useEffect(()=>{
    if(home){
      const id=hash==='#rooms'?'vx-rooms':'vx-intro';
      const token=requestAnimationFrame(()=>root.current?.querySelector('#'+id)?.scrollIntoView({block:'start'}));
      return ()=>cancelAnimationFrame(token);
    }
    return undefined;
  },[home,hash]);
  async function fullscreen(){
    if(expanded){setExpanded(false);return}
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else if(root.current.requestFullscreen)await root.current.requestFullscreen();
      else setExpanded(true);
    }catch{setExpanded(v=>!v)}
  }
  function capture(){
    const target=new URL(pathname,window.location.origin);
    const selected=(shareRef.current&&shareRef.current())||{};
    const fields=['links','measure','style','light','detail','room','auto','part','file','slide','yaw','pitch','zoom'];
    for(const k of fields){
      const v=Object.prototype.hasOwnProperty.call(selected,k)?selected[k]:params.get(k);
      if(v!=null&&v!=='') target.searchParams.set(k,String(v))
    }
    if(home&&hash==='#rooms')target.hash='rooms';
    setUrl(target.href);
  }
  return <div className={'vx-root'+(home?' vx-home':'')+(expanded?' vx-expand':'')} ref={root}>
    <header className="vx-top">
    {home?<Brand/>:<Link to={base} className="vx-back" aria-label="Back to Marine overview"><ChevronLeft size={19}/><span>Marine</span></Link>}
    {home?<nav className="vx-wide-nav" aria-label="Marine navigation">
      <Link to={base} aria-current={hash!=='#rooms'?'page':undefined}>Overview</Link>
      <Link to={base+'#rooms'} aria-current={hash==='#rooms'?'page':undefined}>Rooms</Link>
      <Link to={base+'/gallery'}>Gallery</Link>
      <Link to={base+'/plan'}>Floor plan</Link>
      <Link to={base+'/downloads'}>Downloads</Link>
    </nav>:<button className="vx-selector" onClick={()=>setMenu(true)} aria-haspopup="dialog" title="Choose a view">{title}<ChevronDown size={16}/></button>}
    <div className="vx-tools">
      <button className="vx-share" aria-label="Share this view" aria-haspopup="dialog" onClick={capture}><Share2 size={16}/><span>Share</span></button>
      {home?<button className="vx-round vx-menu" aria-label="All experiences" onClick={()=>setMenu(true)}><Menu size={21}/></button>:
       <button className="vx-round" aria-label={full||expanded?'Exit full screen':'Full screen'} onClick={fullscreen}>{full||expanded?<Minimize size={18}/>:<Maximize size={18}/>}</button>}
    </div>
    </header>
    <main className="vx-stage">
      <Guard key={mode}><Suspense fallback={<div className="vx-notice" role="status">Opening {title}…</div>}>
        <Scene mode={mode} shareRef={shareRef}/>
      </Suspense></Guard>
    </main>
    {menu&&<Panel title="Explore Marine" onClose={()=>setMenu(false)}>
      <nav className="vx-switch">{modes.map(([id,name,to,Icon])=><Link key={id} to={base+to} aria-current={here===id?'page':undefined} onClick={()=>setMenu(false)}><Icon size={19}/>{name}</Link>)}</nav>
    </Panel>}
    {url&&<ShareSheet url={url} close={()=>setUrl('')}/>}
  </div>;
}

export function ExperienceRoutes({availability="off",unavailable=null}){
  if(!['marine','all'].includes(availability)) return unavailable;
  return <Routes>
    <Route index element={<Page mode="overview"/>}/>
    <Route path="marine">
      <Route index element={<Page mode="overview"/>}/>
      <Route path="rooms" element={<Page mode="rooms"/>}/>
      <Route path="rooms/:roomId" element={<Page mode="rooms"/>}/>
      <Route path="gallery" element={<Page mode="gallery"/>}/>
      <Route path="gallery/:roomId" element={<Page mode="gallery"/>}/>
      {['plan','planner','walk','model','film','downloads'].map(id=>
        <Route key={id} path={id} element={<Page mode={id}/>}/>)}
    </Route>
    <Route path="*" element={unavailable||<Page mode="missing"/>}/>
  </Routes>;
}
export default ExperienceRoutes;
