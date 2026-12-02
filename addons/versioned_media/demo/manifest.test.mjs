import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {planPresentation, activeWord} from '../common/assets/versioned-media.mjs';
const m=process.argv[2]?JSON.parse(readFileSync(process.argv[2],'utf8')):fixture();
const changed=fn=>{const d=structuredClone(m);fn(d);return d;};
test('integer sample times rebase caption seeks exactly and leave gaps inactive',()=>{
 const p=planPresentation(m);
 assert.equal(p.seconds,5.12);
 assert.equal(p.words[1].start,3.06);
 assert.equal(activeWord(p.words,2.56),-1);
 assert.equal(activeWord(p.words,3.06),1);
 assert.equal(activeWord(p.words,4.06),-1);
});
test('noncanonical digests, invalid IDs, and traversal are rejected',()=>{
 for(const mutation of [
   a=>{a.beats[0].audio.sha256='../other-origin';},
   a=>{a.beats[0].id=1;},
   a=>{a.id=null;},
   a=>{a.tracks.video.mime='video/mp4; unexpected=1';}
 ]) assert.throws(()=>planPresentation(changed(mutation)));
});
test('duplicates, overlap, fragment misalignment, and byte conflicts fail closed',()=>{
 for(const mutation of [
   a=>{a.beats[1].id=a.beats[0].id;},
   a=>{a.beats[0].words.push({start:24000,end:25000,text:'overlap'});},
   a=>{a.beats[0].samples--;},
   a=>{a.beats[1].audio={...a.beats[0].audio,bytes:a.beats[0].audio.bytes+1};},
   a=>{a.beats[1].audio.bytes=12*1024*1024;}
 ]) assert.throws(()=>planPresentation(changed(mutation)));
});

function fixture(){
 const asset=n=>({sha256:n.repeat(64),bytes:3});
 const beat=(id,a,v)=>({id,samples:122880,audio:asset(a),video:asset(v),
  words:[{start:24000,end:72000,text:id}]});
 return {schema:1,id:'v2',timescale:48000,tracks:{
  audio:{mime:'audio/mp4; codecs="mp4a.40.2"',init:asset('1')},
  video:{mime:'video/mp4; codecs="avc1.42c01e"',init:asset('2')}},
  beats:[beat('revised','3','4'),beat('shared','5','6')]};
}
