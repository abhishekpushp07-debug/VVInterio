import React, { useState, useEffect, useRef } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Box, CalendarDays, ChevronLeft, ChevronRight, DraftingCompass, Footprints, Image, Play, Route, Scan, Armchair } from 'lucide-react';
import {base,thumb,roomMedia} from './paths';

const access=[
  ['/walk?auto=1',Route,'Guided walk'],['/walk',Footprints,'Free walk'],
  ['/model',Box,'3D model'],['/plan',DraftingCompass,'Floor plan'],['/planner',Armchair,'Furniture planner']
];
const fmt=n=>String(n).padStart(2,'0');

function Hero({rooms,media,shareRef}){
  const {search}=useLocation();
  const start=rooms.findIndex(r=>r.slug===new URLSearchParams(search).get('slide'));
  const [index,setIndex]=useState(Math.max(0,start));
  const [failed,setFailed]=useState(false);
  const photo=rooms[index];
  const touch=useRef(null);
  useEffect(()=>{setIndex(Math.max(0,start))},[start]);
  useEffect(()=>{
    shareRef.current=()=>({slide:index===0?'':photo.slug});
    return ()=>{shareRef.current=null};
  },[index,photo.slug,shareRef]);
  function move(delta){setIndex(i=>(i+delta+rooms.length)%rooms.length);setFailed(false)}
  function swipe(event){
    if(!touch.current)return;
    const [x,y]=touch.current;touch.current=null;
    const dx=event.changedTouches[0].clientX-x, dy=event.changedTouches[0].clientY-y;
    if(Math.abs(dx)>65&&Math.abs(dx)>Math.abs(dy)*2)move(dx<0?1:-1)
  }
  return <section id="vx-intro" className="vx-hero" aria-label="Marine interiors"
     onTouchStart={e=>{touch.current=e.touches.length===1?[e.touches[0].clientX,e.touches[0].clientY]:null}}
     onTouchEnd={swipe}>
    <img className="vx-hero-img" src={failed||!media(roomMedia(photo.slug,'gallery'))?thumb(index):media(roomMedia(photo.slug,'gallery'))}
       alt={photo.description} fetchPriority="high" onError={()=>setFailed(true)} />
    <div className="vx-hero-text">
      <span className="vx-overline">Residence &nbsp; 01</span>
      <h1>Marine</h1>
      <div className="vx-stats"><span>2 bedrooms</span><i/><span>2 baths</span><i/><span>581.36 sq ft</span></div>
      <div className="vx-buttons">
        <Link className="vx-start" to={base+'/rooms/'+photo.slug}><Scan size={20}/>Start 360° tour</Link>
        <Link className="vx-play" to={base+'/film'}><Play fill="currentColor" strokeWidth={1.3} size={15}/>Watch film<span>3:00</span></Link>
      </div>
    </div>
    <div className="vx-slides">
      <Link to={base+'/gallery/'+photo.slug} className="vx-current" aria-live="polite">{photo.name}</Link>
      <span className="vx-count">{fmt(index+1)}<i/><span>{fmt(rooms.length)}</span></span>
      <button onClick={()=>move(-1)} aria-label="Previous interior"><ChevronLeft size={20}/></button>
      <button onClick={()=>move(1)} aria-label="Next interior"><ChevronRight size={20}/></button>
    </div>
  </section>
}

export default function Home({rooms,media,shareRef}){
  return <div className="vx-scroll vx-overview">
    <Hero rooms={rooms} media={media} shareRef={shareRef}/>
    <nav className="vx-quick" aria-label="Ways to explore">
      {access.map(([path,Icon,label])=><Link key={path} to={base+path}><Icon strokeWidth={1.45}/><span>{label}</span></Link>)}
    </nav>
    <section id="vx-rooms" className="vx-rooms">
      <div className="vx-row"><h2>Explore by room</h2><Link className="vx-line-link" to={base+'/gallery'}><Image size={17}/>View gallery</Link></div>
      <div className="vx-room-grid">
        {rooms.map(r=><Link key={r.slug} to={base+'/rooms/'+r.slug} className="vx-room-card">
          <div><img src={thumb(r.index)} alt="" loading="lazy" width="310" height="174"/><span>360°</span></div>
          <div className="vx-room-label"><h3>{r.name}</h3><small>{r.area} sq ft</small></div>
        </Link>)}
      </div>
      <p className="vx-footnote">Total area includes the 33.91 sq ft balcony. Room sizes follow the supplied drawing. Check site dimensions before installation.</p>
    </section>
    <section className="vx-final">
      <div><h2>Make it yours</h2><p className="vx-small">Try your furniture layout or arrange a visit with VV Interio.</p></div>
      <div className="vx-buttons"><Link to={base+'/planner'} className="vx-quiet">Open planner</Link>
        <a href="/book-visit" className="vx-solid"><CalendarDays size={17}/>Book a visit</a></div>
    </section>
  </div>;
}
