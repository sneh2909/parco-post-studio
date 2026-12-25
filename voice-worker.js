/* Built-in Hindi/English voice: Kokoro-82M (Apache-2.0) on this computer, in a worker so the page stays smooth.
   Downloads once (about 92 MB model + 18 MB pronunciation data) and then runs from the browser cache. No key, no cost, nothing is sent anywhere. */
const ORT='https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/', ESPEAK='https://cdn.jsdelivr.net/npm/espeak-ng@1.0.2/dist/espeak-ng.js';
const MODEL='https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx/model_quantized.onnx';
/* phoneme → id, from Kokoro's config.json */
const VOCAB={";":1,":":2,",":3,".":4,"!":5,"?":6,"—":9,"…":10,"\"":11,"(":12,")":13,"“":14,"”":15," ":16,"̃":17,"ʣ":18,"ʥ":19,"ʦ":20,"ʨ":21,"ᵝ":22,"ꭧ":23,"A":24,"I":25,"O":31,"Q":33,"S":35,"T":36,"W":39,"Y":41,"ᵊ":42,"a":43,"b":44,"c":45,"d":46,"e":47,"f":48,"h":50,"i":51,"j":52,"k":53,"l":54,"m":55,"n":56,"o":57,"p":58,"q":59,"r":60,"s":61,"t":62,"u":63,"v":64,"w":65,"x":66,"y":67,"z":68,"ɑ":69,"ɐ":70,"ɒ":71,"æ":72,"β":75,"ɔ":76,"ɕ":77,"ç":78,"ɖ":80,"ð":81,"ʤ":82,"ə":83,"ɚ":85,"ɛ":86,"ɜ":87,"ɟ":90,"ɡ":92,"ɥ":99,"ɨ":101,"ɪ":102,"ʝ":103,"ɯ":110,"ɰ":111,"ŋ":112,"ɳ":113,"ɲ":114,"ɴ":115,"ø":116,"ɸ":118,"θ":119,"œ":120,"ɹ":123,"ɾ":125,"ɻ":126,"ʁ":128,"ɽ":129,"ʂ":130,"ʃ":131,"ʈ":132,"ʧ":133,"ʊ":135,"ʋ":136,"ʌ":138,"ɣ":139,"ɤ":140,"χ":142,"ʎ":143,"ʒ":147,"ʔ":148,"ˈ":156,"ˌ":157,"ː":158,"ʰ":162,"ʲ":164,"↓":169,"→":171,"↗":172,"↘":173,"ᵻ":177};
let ort=null, sess=null, espeak=null; const voices={};
const say=(id,m,p)=>postMessage({id,progress:m,p});
async function bytes(url,id,label){ let c=null; try{ c=await caches.open('parco-voice-v1'); const hit=await c.match(url); if(hit) return new Uint8Array(await hit.arrayBuffer()); }catch{}
  const r=await fetch(url); if(!r.ok) throw new Error(`${label} could not be downloaded (${r.status})`); const total=+r.headers.get('content-length')||0, rd=r.body.getReader(), parts=[]; let n=0, last=0;
  for(;;){ const {done,value}=await rd.read(); if(done) break; parts.push(value); n+=value.length; if(total&&n-last>total/50){ last=n; say(id,`Downloading the voice (first time only): ${Math.round(n/total*100)}%`,n/total); } }
  const out=new Uint8Array(n); let o=0; for(const p of parts){ out.set(p,o); o+=p.length; } if(c){ try{ await c.put(url,new Response(out)); }catch{} } return out; }
async function load(id,voice,cfg){ const root=new URL('.',self.location.href).href;
  if(!ort){ ort=await import((cfg.ort||ORT)+'ort.wasm.min.mjs'); ort.env.wasm.wasmPaths={mjs:(cfg.ort||ORT)+'ort-wasm-simd-threaded.mjs',wasm:root+'ortw/ort-wasm-simd-threaded.wasm'}; ort.env.wasm.numThreads=self.crossOriginIsolated?Math.min(4,navigator.hardwareConcurrency||1):1; }
  if(!espeak) espeak=(await import(cfg.espeak||ESPEAK)).default;
  if(!sess){ say(id,'Loading the voice…',0); sess=await ort.InferenceSession.create(await bytes(cfg.model||MODEL,id,'The voice model'),{executionProviders:['wasm'],graphOptimizationLevel:'all'}); }
  if(!voices[voice]){ const r=await fetch(root+`models/kokoro-${voice}.bin`); if(!r.ok) throw new Error('Voice file missing'); voices[voice]=new Float32Array(await r.arrayBuffer()); } }
async function phon(text,lang){ const m=await espeak({print:()=>{},printErr:()=>{},arguments:['--phonout','g','-q','-b','1','--ipa=3','-v',lang,text]}); return m.FS.readFile('g',{encoding:'utf8'}).replace(/[\u200c\u200d]/g,'').replace(/\([a-z-]+\)/g,'').trim().replace(/\s*\n\s*/g,', '); }
let chain=Promise.resolve();
onmessage=e=>{ const q=e.data; chain=chain.then(async()=>{ try{ await load(q.id,q.voice,q.cfg||{}); let p=await phon(q.text,q.lang||'hi'); if(/[?？]\s*$/.test(q.text)) p+='?'; else p+='.'; const t=[...p].map(c=>VOCAB[c]).filter(v=>v!==undefined).slice(0,508);
    const ids=BigInt64Array.from([0,...t,0].map(BigInt)), st=voices[q.voice].slice(t.length*256,t.length*256+256), n=sess.inputNames, feed={}; feed[n.includes('input_ids')?'input_ids':'tokens']=new ort.Tensor('int64',ids,[1,ids.length]); feed.style=new ort.Tensor('float32',st,[1,256]); feed.speed=new ort.Tensor('float32',new Float32Array([q.speed||1]),[1]);
    const out=await sess.run(feed), a=out[sess.outputNames[0]].data; const pcm=new Float32Array(a); postMessage({id:q.id,pcm,rate:24000,ph:p},[pcm.buffer]); }
  catch(err){ postMessage({id:q.id,error:String(err&&err.message||err)}); } }); };
