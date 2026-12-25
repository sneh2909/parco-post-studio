/* PARCO Post Studio — what to say about each part, so that no two posts or reels sound the same.
   Every part has questions a machine owner or mechanic actually asks (the problem), not claims about the product. Facts still come only from the post.
   k: what the product name looks like · line: short English lines for the post · hi / en: opening questions, in turn. Loaded after series.js, before reels.js. */
'use strict';
const R_PARTS=[
  {id:'enginewater',k:/water pump/i,when:'overhaul',line:['Keeps the engine cool','Steady flow, cool engine'],hi:['Engine बार-बार गरम हो रहा है?','Coolant टपक रहा है? Water Pump देख लीजिए।','Engine गरम, तो काम ठंडा?'],en:['Engine running hot again?','Coolant dripping? Check the water pump.']},
  {id:'mixerwater',k:/water pump|impeller/i,line:['Steady water. Steady work.','Built to keep mixers moving','Right water, right mix'],hi:['Mixer में पानी ठीक से नहीं आ रहा?','पानी बंद, तो concrete बंद?','Water Pump से पानी टपक रहा है?','पानी कम, और site पर काम रुका?'],en:['Mixer not getting enough water?','No water, no concrete?','Water pump leaking on site?']},
  {id:'roller',k:/roller/i,line:['Keeps the drum turning','Smooth turns, every load'],hi:['Drum घूमते समय आवाज़ कर रहा है?','Drum roller घिस गया क्या?','Drum अटक-अटक के घूम रहा है?'],en:['Is your drum noisy when it turns?','Drum roller worn out?']},
  {id:'pinbush',k:/pin|bush/i,line:['Tight joints. Steady arm.','Takes the play out of the arm'],hi:['Loading arm में play आ गया है?','Bucket हिल रही है?','Pin और bush घिस गए क्या?'],en:['Play in the loading arm?','Pins and bushes worn out?']},
  {id:'hydpump',k:/hyd.*pump|gear pump|steering pump|dowty/i,line:['Power in every turn','Smooth flow. Steady pressure.'],hi:['Hydraulic pressure नहीं बन रहा?','Bucket धीरे उठ रही है?','Machine है, पर ताकत नहीं लग रही?','Oil गरम, और hydraulic कमज़ोर?'],en:['Hydraulic pressure dropping?','Bucket lifting slowly?']},
  {id:'ballvalve',k:/ball valve|coupler|camlock/i,line:['Tight fit, clean flow','No leaks on the line'],hi:['पानी की line leak कर रही है?','हर बार pipe जोड़ने में झंझट?'],en:['Water line leaking?']},
  {id:'valve',k:/valve|solenoid|coil/i,line:['Quick to respond','Control you can feel'],hi:['Lever दबाया, पर machine ने सुना नहीं?','Hydraulic valve अटक रहा है?'],en:['You move the lever, the machine does not?']},
  {id:'seal',k:/seal|o.?ring/i,line:['Stops the leak','Small part, big save'],hi:['Cylinder से oil टपक रहा है?','रोज़ oil top-up करना पड़ रहा है?'],en:['Cylinder leaking oil?']},
  {id:'filter',k:/filter/i,line:['Clean in, long life','Keeps the dirt out'],hi:['Filter आखिरी बार कब बदला था?','धूल अंदर, तो machine बाहर?'],en:['When did you last change the filter?']},
  {id:'cable',k:/cable|lever box/i,line:['Smooth pull, every time'],hi:['Cable अटक रही है?','Lever भारी चल रहा है?'],en:['Cable sticking?']},
  {id:'coupling',k:/coupling|hub/i,line:['Smooth drive, no jerks'],hi:['Coupling से झटके आ रहे हैं?','Engine चल रहा है, पर pump नहीं?'],en:['Jerks from the coupling?']},
  {id:'jack',k:/jack/i,line:['Power in every lift'],hi:['Jack load नहीं उठा रहा?','Jack ऊपर जाकर टिकता नहीं?'],en:['Jack not holding the load?']},
  {id:'plate',k:/plate|clutch|transmission/i,line:['Full grip, full power'],hi:['Gear डाला, पर machine ज़ोर नहीं ले रही?','चढ़ाई पर machine दम तोड़ देती है?'],en:['In gear, but no pull?']},
  {id:'liner',k:/liner|piston|ring kit/i,line:['Precision in every stroke','Built for heavy work'],hi:['Engine धुआँ दे रहा है?','Engine oil पी रहा है?','Overhaul का समय आ गया?'],en:['Engine smoking?','Engine burning oil?','Time for an overhaul?']},
  {id:'gasket',k:/gasket/i,line:['Seals right the first time'],hi:['Engine से oil टपक रहा है?','Engine खोल रहे हैं? Gasket नया लगाइए।'],en:['Oil leaking from the engine?']},
  {id:'injector',k:/injector|nozzle/i,line:['Clean spray, strong pull'],hi:['Engine missing कर रहा है?','Diesel ज़्यादा लग रहा है?'],en:['Engine missing?','Using more diesel than before?']},
  {id:'bearing',k:/bearing/i,line:['Runs quiet. Runs long.'],hi:['Engine से खट-खट की आवाज़ आ रही है?'],en:['Knocking sound from the engine?']},
  {id:'cooler',k:/cooler|radiator/i,line:['Keeps the heat down'],hi:['Oil ज़्यादा गरम हो रहा है?','दोपहर होते ही machine गरम?'],en:['Oil running too hot?']},
  {id:'feed',k:/feed pump|fuel pump/i,line:['Starts right, every morning'],hi:['सुबह engine start होने में देर लगती है?'],en:['Slow to start in the morning?']},
  {id:'head',k:/cylinder head|head\b/i,line:['Holds the pressure'],hi:['Engine में दम नहीं रहा?'],en:['Engine losing power?']},
  {id:'any',k:/./,line:['The right part, on time'],hi:['एक छोटा part, और पूरी machine खड़ी?','Machine खड़ी है? काम रुका है?','सही part नहीं मिल रहा?'],en:['One small part, and the whole machine is down?','Cannot find the right part?']}];
/* four ways to close, matched to why people write: work has stopped, not sure of the part, wants a source he can trust, ready to ask */
const R_CLOSE={Hindi:['तो आज ही WhatsApp कीजिए। PARCO Engineering, अहमदाबाद।','पुराने part की photo WhatsApp कीजिए। PARCO, अहमदाबाद।','काम रुकने मत दीजिए, अभी call कीजिए। PARCO, अहमदाबाद।','उन्नीस सौ इकहत्तर से आपके साथ। PARCO Engineering, अहमदाबाद।'],
  English:['WhatsApp us today. PARCO Engineering, Ahmedabad.','Send a photo of your old part on WhatsApp. PARCO, Ahmedabad.','Do not let the work stop. Call PARCO, Ahmedabad.','With you since 1971. PARCO Engineering, Ahmedabad.']};
const R_CAPCTA=['Call or WhatsApp','Send a photo of your old part on WhatsApp','Machine down? Call or WhatsApp','Ask us which one fits your machine'];
function partOf(st){ const n=[st.text&&st.text.headline,st.product].filter(Boolean).join(' '), key=seriesKeyOf(st.text&&st.text.series)||seriesFor(st); return R_PARTS.find(p=>p.k.test(n)&&(!p.when||p.when===key))||R_PARTS[R_PARTS.length-1]; }
/* the next message for this kind of part; counted on this computer, so the same line does not come back until the others were used */
function msgTurn(kind,id){ let m={}; try{ m=JSON.parse(localStorage.getItem('parco-msg-log')||'{}'); }catch{} const k=kind+':'+id, n=m[k]||0; m[k]=n+1; try{ localStorage.setItem('parco-msg-log',JSON.stringify(m)); }catch{} return n; }
