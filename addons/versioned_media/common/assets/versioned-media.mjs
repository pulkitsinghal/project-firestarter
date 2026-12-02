// A pinned, short-form, same-origin, content-addressed MSE presentation.
const TIMESCALE = 48000;
const MAX_BYTES = 12 * 1024 * 1024;
const SAFE = /^[a-z0-9][a-z0-9-]{0,63}$/;
const DIGEST = /^[a-f0-9]{64}$/;
const MIME = /^video\/mp4; codecs="avc1\.[a-fA-F0-9]{6}"$/;
const boundedInteger = (n, min, max) => Number.isSafeInteger(n) && n >= min && n <= max;
const sameKeys = (v, keys) => v && Object.getPrototypeOf(v) === Object.prototype &&
  Object.keys(v).length === keys.length && keys.every(k => Object.hasOwn(v, k));
const fail = message => { throw new Error(message); };
const div = n => n / TIMESCALE;

export function planPresentation(m) {
  if (!sameKeys(m, ['schema','id','timescale','tracks','beats']) || m.schema !== 1 ||
    typeof m.id!=="string" || !SAFE.test(m.id) || m.timescale !== TIMESCALE || !Array.isArray(m.beats) ||
    !boundedInteger(m.beats.length, 2, 32) || !sameKeys(m.tracks,['audio','video'])) {
    fail('Invalid presentation');
  }
  const files = new Map();
  const asset = (a, extension) => {
    if (!sameKeys(a,['sha256','bytes']) || typeof a.sha256!=="string" || !DIGEST.test(a.sha256) ||
      !boundedInteger(a.bytes,1,MAX_BYTES)) fail('Invalid media asset');
    const name = a.sha256 + extension;
    if (files.has(name) && files.get(name).bytes!==a.bytes) fail('Asset length conflict');
    const out = Object.freeze({...a, name});
    files.set(name,out);
    return out;
  };
  const tracks = Object.fromEntries(['video','audio'].map(name=>{
    const t=m.tracks[name];
    if (!sameKeys(t,['mime','init']) || typeof t.mime!=='string' || (name==='audio' ? t.mime!=='audio/mp4; codecs="mp4a.40.2"' : !MIME.test(t.mime))) {
      fail('Unsupported track profile');
    }
    return [name,Object.freeze({mime:t.mime,init:asset(t.init,'.mp4')})];
  }));
  let position=0;
  const ids=new Set(), words=[];
  const beats=m.beats.map(b=>{
    if (!sameKeys(b,['id','samples','audio','video','words']) || typeof b.id!=="string" || !SAFE.test(b.id) ||
      ids.has(b.id) || !boundedInteger(b.samples,1,TIMESCALE*20) || b.samples%1024!==0 ||
      !Array.isArray(b.words) || b.words.length>160) fail('Invalid beat');
    ids.add(b.id);
    const end=position+b.samples;
    let last=0;
    for(const w of b.words){
      if (!sameKeys(w,['start','end','text']) || !boundedInteger(w.start,last,b.samples-1) ||
        !boundedInteger(w.end,w.start+1,b.samples) || typeof w.text!=='string' ||
        !w.text.trim() || w.text.length>100) fail('Invalid word range');
      words.push(Object.freeze({beat:b.id,start:div(position+w.start),end:div(position+w.end),text:w.text}));
      last=w.end;
    }
    const result=Object.freeze({id:b.id,start:div(position),end:div(end),audio:asset(b.audio,'.m4s'),video:asset(b.video,'.m4s')});
    position=end;
    return result;
  });
  if(position>TIMESCALE*180 || [...files.values()].reduce((n,v)=>n+v.bytes,0)>MAX_BYTES) fail('Presentation budget exceeded');
  return Object.freeze({id:m.id,seconds:div(position),tracks:Object.freeze(tracks),beats:Object.freeze(beats),words:Object.freeze(words)});
}

function event(target,name,signal){
  return new Promise((resolve,reject)=>{
    if(signal.aborted){reject(signal.reason);return;}
    const settle=(handler,value)=>{target.removeEventListener(name,ok);target.removeEventListener('error',bad);signal.removeEventListener('abort',abort);handler(value);};
    const ok=()=>settle(resolve);
    const bad=()=>settle(reject,new Error('Media decoding failed'));
    const abort=()=>settle(reject,signal.reason);
    target.addEventListener(name,ok);
    target.addEventListener('error',bad);
    signal.addEventListener('abort',abort);
  });
}
async function fetchAsset(base,spec,signal){
  const response=await fetch(new URL(spec.name,base),{signal,redirect:'error',credentials:'omit'});
  if(!response.ok||!response.body)fail('Media asset unavailable');
  const reader=response.body.getReader(), result=new Uint8Array(spec.bytes);
  let offset=0;
  try{
    for(;;){
      const {value,done}=await reader.read();
      if(done)break;
      if(offset+value.length>spec.bytes)fail('Media length mismatch');
      result.set(value,offset);offset+=value.length;
    }
    if(offset!==spec.bytes)fail('Media length mismatch');
  }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',result))].map(x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==spec.sha256)fail('Media digest mismatch');
  return result;
}
function covered(buffered,start,end){
  for(let i=0;i<buffered.length;i++)if(buffered.start(i)<=start+.003&&buffered.end(i)>=end-.003)return true;
  return false;
}
export function activeWord(words,time){
  let lo=0,hi=words.length;
  while(lo<hi){const mid=(lo+hi)>>1;if(words[mid].start<=time)lo=mid+1;else hi=mid;}
  return lo&&time<words[lo-1].end ? lo-1:-1;
}
// Caller owns visible status, error notices, caption presentation and an explicit play gesture.
// This pilot buffers a bounded whole presentation before playback. It never changes a manifest mid-play.
export async function prepareVersionedMedia(video, manifest, assetBase, {timeout=15000}={}){
  const plan=planPresentation(manifest);
  const base=new URL(assetBase,location.href);
  if(base.origin!==location.origin || base.username || base.password || base.search ||
      base.hash || !base.pathname.endsWith('/'))fail('Expected same-origin asset directory');
  if(!globalThis.MediaSource||!globalThis.crypto?.subtle||
    Object.values(plan.tracks).some(x=>!MediaSource.isTypeSupported(x.mime)))fail('Use the standard video on this browser');
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(new Error('Media preparation timed out')),timeout);
  const signal=controller.signal, source=new MediaSource(), url=URL.createObjectURL(source);
  const cache=new Map();
  const load=spec=>{
    if(!cache.has(spec.name))cache.set(spec.name,fetchAsset(base,spec,signal));
    return cache.get(spec.name);
  };
  const close=()=>{
    controller.abort();
    if (video.getAttribute('src')===url) {video.removeAttribute('src');video.load();}
    URL.revokeObjectURL(url);
  };
  try{
    const opened=event(source,'sourceopen',signal);
    video.src=url;
    await opened;
    async function append(b,buf,offset=0){
      b.timestampOffset=offset;
      b.appendBuffer(buf);
      await event(b,'updateend',signal);
    }
    const tracks=Object.keys(plan.tracks).map(name=>({name,buffer:source.addSourceBuffer(plan.tracks[name].mime)}));
    await Promise.all(tracks.map(async ({name,buffer})=>{
      buffer.mode='segments';
      try{await append(buffer,await load(plan.tracks[name].init));}catch(e){fail(name+" init: "+e.message);}
      for(const beat of plan.beats){try{await append(buffer,await load(beat[name]),beat.start);}catch(e){fail(name+" fragment "+beat.id+": "+e.message);}}
      if(!covered(buffer.buffered,0,plan.seconds))fail('Media contains a gap; use the standard video');
    }));
    source.duration=plan.seconds;
    source.endOfStream();
    cache.clear();
    return Object.freeze({plan,close});
  }catch(error){close();throw error;}finally{clearTimeout(timer);}
}
