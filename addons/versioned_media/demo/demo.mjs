import {prepareVersionedMedia, activeWord} from './versioned-media.mjs';
const v=document.querySelector('video'), caption=document.querySelector('#caption'), status=document.querySelector('[role=status]');
const choices=[...document.querySelectorAll('button')];
let session=null;
const fill=()=>{
  const n=activeWord(session?.plan.words??[],v.currentTime);
  [...caption.children].forEach((b,i)=>b.setAttribute('aria-current',String(n===i)));
};
for(const e of ['timeupdate','seeked','playing'])v.addEventListener(e,fill);
async function open(version){
  for(const b of choices)b.disabled=true;
  session?.close();session=null;caption.replaceChildren();
  status.textContent='Checking and preparing video…';
  try{
    const m=await fetch('./'+version+'.json',{credentials:'omit',redirect:'error'});
    if(!m.ok)throw Error('Presentation unavailable');
    session=await prepareVersionedMedia(v,await m.json(),'./assets/');
    for(const w of session.plan.words){
      const b=document.createElement('button');
      b.type='button';b.textContent=w.text;b.onclick=()=>{v.currentTime=w.start;};
      caption.append(b);
    }
    status.textContent='Ready: '+session.plan.id;
    return session.plan;
  }catch(e){
    status.textContent='Versioned playback unavailable: '+e.message;
    throw e;
  }finally{for(const b of choices)b.disabled=false;}
}
choices[0].onclick=()=>open('v1').catch(()=>{});
choices[1].onclick=()=>open('v2').catch(()=>{});
if(new URL(location.href).searchParams.has('selftest')){
 const el=document.querySelector('#proof');el.hidden=false;
 const ok=(cond,msg)=>{if(!cond)throw Error(msg);};
 const wait=(test,limit=120)=>new Promise((good,bad)=>{
  const timer=setInterval(()=>{if(test()){clearInterval(timer);good();}else if(--limit<1){clearInterval(timer);bad(Error('Browser event timeout'));}},30);
 });
 const sample=()=>{const c=document.createElement('canvas');c.width=c.height=2;
  const x=c.getContext('2d');x.drawImage(v,0,0,2,2);return [...x.getImageData(0,0,1,1).data];};
 (async()=>{
  const old=await open('v1'), latest=await open('v2');
  ok(old.beats[1].audio.sha256===latest.beats[1].audio.sha256,'audio was not reused');
  ok(old.beats[1].video.sha256===latest.beats[1].video.sha256,'video was not reused');
  ok(old.beats[0].video.sha256!==latest.beats[0].video.sha256,'opening was not replaced');
  ok(Math.abs(v.duration-5.12)<.005,'bad duration');
  ok(v.buffered.length===1&&v.buffered.start(0)<.004&&v.buffered.end(0)>5.115,'buffer gap');
  v.muted=true;v.playbackRate=2;await v.play();
  await wait(()=>v.currentTime>.25&&v.readyState>=2);
  const before=sample();ok(before[1]>before[0]+35&&before[1]>before[2]+35,'did not decode revised green opening');
  await wait(()=>v.currentTime>2.73&&v.currentTime<4.8);
  const after=sample();ok(after[2]>after[0]+80&&after[2]>after[1]+80,'did not decode unchanged blue beat');
  v.pause();caption.children[1].click();
  await wait(()=>Math.abs(v.currentTime-3.06)<.02 && caption.children[1].getAttribute('aria-current')==='true');
  el.textContent='PASS: both versions pinned; unchanged audio/video hashes; one contiguous buffer; two decoded scenes; correct post-boundary word seek.';
 })().catch(err=>{el.textContent='FAIL: '+err.message;});
}
