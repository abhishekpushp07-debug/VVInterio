import React, {useEffect, useState} from 'react';
import {Link,useLocation} from 'react-router-dom';
import {Play, Film, FileText, Download, BookOpen} from 'lucide-react';
import files from './downloads.json';
import {base, thumb, mediaReachable, mediaOn, roomMedia} from './paths';
import './extras.css';

function size(n){return n>1000000?(n/1000000).toFixed(1)+' MB':Math.ceil(n/1000)+' KB'}
export default function Downloads({media}){
  const pick=new URLSearchParams(useLocation().search).get('file');
  const chosen=files.find(f=>f.file===pick);
  const list=chosen?[chosen,...files.filter(f=>f!==chosen)]:files;
  const [ok,setOk]=useState();
  const off=!mediaOn();
  const [note,setNote]=useState(false);
  const href=f=>off?undefined:media(f);
  const dis=off?'true':undefined;
  useEffect(()=>{let live=true; mediaReachable().then(v=>live&&setOk(v)); return ()=>{live=false};},[]);
  const guard=e=>{
    const a=e.target.closest('a[download],a[target="_blank"]');
    if(!a||ok)return;
    if(off){e.preventDefault(); setNote(true); return;}
    e.preventDefault();
    mediaReachable().then(v=>{setOk(v); if(v) window.open(a.href,'_blank','noopener'); else setNote(true);});
  };
  return <div className="vx-scroll vx-extras" onClickCapture={guard}>
    <span className="vx-kicker">VV Interio &nbsp; / &nbsp; Marine</span><h1>Downloads</h1>
    {(off||note)&&<p role="status" className="vx-caption" data-testid="experience-download-notice">This view is being prepared. Please check back soon. Downloads will be available here soon.</p>}
    <div className="vx-download-layout">
      <section className="vx-document-list">
        <h2>Plans & guides</h2>
        {list.filter(f=>f.pages).map(f=><div key={f.file} className={'vx-doc'+(chosen===f?' vx-picked':'')}>
          {f.pages>1?<BookOpen size={23}/>:<FileText size={22}/>}
          <a href={href(f.file)} aria-disabled={dis} target="_blank" rel="noopener noreferrer"><strong>{f.title}</strong>
            <span>{f.description}</span><small>PDF &nbsp; · &nbsp; {f.pages} {f.pages===1?'page':'pages'} &nbsp; · &nbsp; {size(f.bytes)}</small></a>
          <a aria-label={'Download '+f.title} href={href(f.file)} aria-disabled={dis} download={f.file} className="vx-round"><Download size={17}/></a>
        </div>)}
      </section>
      <aside className="vx-film-card">
        <h2>The film</h2>
        <Link to={base+'/film'} aria-label="Watch Marine film" className="vx-watch"><img src={off?thumb(0):media(roomMedia('living','gallery'))} alt="" onError={e=>{e.currentTarget.style.visibility='hidden';}}/><span><Play size={15} fill="currentColor"/>Play · 3:00</span></Link>
        {files.filter(f=>f.quality).map(f=><a className={'vx-doc'+(chosen===f?' vx-picked':'')} key={f.file} href={href(f.file)} aria-disabled={dis} download={f.file}>
          <Film size={21}/><div><strong>{f.title}</strong><small>MP4 &nbsp; · &nbsp; {f.quality}p &nbsp; · &nbsp; {size(f.bytes)}</small></div><span className="vx-round"><Download size={17}/></span></a>)}
        <p className="vx-caption">If your in-app browser plays the film instead, open this page in Chrome or Safari to save it.</p>
      </aside>
    </div>
  </div>;
}
