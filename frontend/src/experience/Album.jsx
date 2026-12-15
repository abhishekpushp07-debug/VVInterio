import React,{useRef,useState,useEffect} from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Scan, ChevronLeft, ChevronRight, Grid2X2, Download, ZoomIn, ZoomOut } from 'lucide-react';
import {base,thumb,mediaOn,roomMedia} from './paths';
import './extras.css';

function Concept({r,media,full=false}){
  const [failed,setFailed]=useState(false);
  const src=media(roomMedia(r.slug,'gallery'));
  if(failed||!src)return <div className="vx-alt" role="status">This view is being prepared. Please check back soon. {src&&<button onClick={()=>setFailed(false)}>Retry</button>}</div>;
  return <img loading={full?'eager':'lazy'} src={src} alt={r.description} onError={()=>setFailed(true)}/>;
}

export default function Album({media,rooms,selected}){
  const navigate=useNavigate(),touch=useRef(null);
  const idx=rooms.findIndex(r=>r.slug===selected), r=rooms[idx];
  const [zoom,setZoom]=useState(false);
  const prev=rooms[(idx-1+rooms.length)%rooms.length],next=rooms[(idx+1)%rooms.length];
  const path=base+'/gallery';
  const frame=useRef(null);
  useEffect(()=>{setZoom(false)},[selected]);
  useEffect(()=>{
    const target=frame.current;
    if(target)target.scrollLeft=zoom?(target.scrollWidth-target.clientWidth)/2:0;
  },[zoom]);
  useEffect(()=>{
    if(!selected)return;
    function key(e){
      if(e.altKey||e.ctrlKey||e.metaKey||document.querySelector('dialog[open]'))return;
      if(e.key==='Escape'){if(zoom)setZoom(false);else navigate(path);return}
      if(!zoom&&['ArrowRight','ArrowLeft'].includes(e.key))navigate(path+'/'+(e.key==='ArrowRight'?next:prev).slug,{replace:true});
    }
    document.addEventListener('keydown',key);
    return ()=>document.removeEventListener('keydown',key);
  },[selected,navigate,zoom,prev,next,path]);
  if(!r)return <div className="vx-scroll vx-extras">
    <span className="vx-kicker">Marine &nbsp; / &nbsp; 08 spaces</span><h1>Interior gallery</h1>
    <p className="vx-small">These concept images show the intended finishes. Open the 360° tour for the modelled room layout.</p>
    <div className="vx-album">{rooms.map(o=><div key={o.slug}>
      <Link to={path+'/'+o.slug} className="vx-photo"><Concept media={media} r={o}/><span>{o.name}</span></Link>
      <div className="vx-row"><span>{o.palette}</span><Link className="vx-line-link" to={base+'/rooms/'+o.slug} aria-label={'Tour '+o.name}><Scan size={16}/>360°</Link></div>
    </div>)}</div>
  </div>;
  function nextPhoto(e){
    if(!touch.current||zoom||e.touches.length)return;
    const t=touch.current; touch.current=null;
    const dx=e.changedTouches[0].clientX-t.clientX,dy=e.changedTouches[0].clientY-t.clientY;
    if(Math.abs(dx)>60&&Math.abs(dy)<Math.abs(dx)*0.6)navigate(path+'/'+(dx<0?next:prev).slug,{replace:true});
  }
  return <div className="vx-photo-view">
    <div className="vx-image-wrap">
      <div className={'vx-photo-focus'+(zoom?' vx-photo-larger':'')} ref={frame} onTouchStart={e=>{touch.current=e.touches.length===1?e.touches[0]:null}} onTouchEnd={nextPhoto}>
        <Concept key={r.slug} media={media} r={r} full/>
      </div>
      <button aria-label={zoom?'Fit photo':'Zoom photo'} className="vx-round vx-zoom-photo" onClick={()=>setZoom(v=>!v)}>{zoom?<ZoomOut size={19}/>:<ZoomIn size={19}/>}</button>
      {!zoom&&<><Link replace className="vx-round vx-prev-photo" to={path+'/'+prev.slug} aria-label="Previous room image"><ChevronLeft/></Link>
      <Link replace className="vx-round vx-next-photo" to={path+'/'+next.slug} aria-label="Next room image"><ChevronRight/></Link></>}
    </div>
    <div className="vx-legend">
      <div className="vx-row"><Link to={path} className="vx-line-link"><Grid2X2 size={16}/>Gallery</Link><span>0{idx+1} / 08</span></div>
      <div aria-live="polite"><h1>{r.name}</h1><span className="vx-kicker">{r.palette}</span>
      <p className="vx-small">{r.description}</p></div>
      <div className="vx-buttons"><Link to={base+'/rooms/'+r.slug} className="vx-solid"><Scan size={17}/>Enter 360°</Link>
      {mediaOn()?<a className="vx-round" href={media(roomMedia(r.slug,'gallery'))} download={'Marine-'+r.slug+'.jpg'} aria-label="Download room image"><Download size={18}/></a>:<span className="vx-round" aria-disabled="true" title="This view is being prepared. Please check back soon." aria-label="Download available soon"><Download size={18}/></span>}</div>
      <div className="vx-filmstrip">{rooms.map(o=><Link replace to={path+'/'+o.slug} key={o.slug} aria-current={o===r?'page':undefined}><img src={thumb(o.index)} alt={o.name}/></Link>)}</div>
      <span className="vx-caption">Concept image · See 360° for the modelled layout.</span>
    </div>
  </div>
}
