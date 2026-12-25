"""Series templates: every layout fits every size and look, keeps its pieces selectable and on the canvas, and Auto style never repeats itself."""
from conftest import FORMATS, set_format, shot

SETUP = """async () => { await document.fonts.ready;
  state.text.headline='Liner Piston Ring Kit'; state.text.sub='Precision in every bore.'; state.text.compat='Volvo 290 | EC 210'; state.text.series='Overhaul Monday';
  state.specs=[{k:'Engine',v:'Caterpillar 3116'},{k:'Make',v:'KMP UK'},{k:'Part No.',v:'1P 3036A'},{k:'Bore',v:'105 mm'}];
  state.badges=[{icon:'box',label:'Ready Stock'},{icon:'truck',label:'Pan-India Supply'},{icon:'shield',label:'Superior Quality'}];
  for(const sp of SAMPLE_PH){ if(state.photos.length>=4) break; if(!state.photos.includes(sp)) state.photos.push(sp); } }"""

FITS = """([heads,brand]) => { const out=[], all=state.photos.slice(), K=Object.keys(SERIES_TPL);
  for(const t of K) for(const f of Object.keys(FORMATS)) for(const n of TEMPLATES[t].adapt||[TEMPLATES[t].n]) for(const lk of ['classic','night','site']) for(const h of heads){
    const F=FORMATS[f], c=document.createElement('canvas'), x=c.getContext('2d'); c.width=F.w; c.height=F.h;
    const sv=S, sl=LOOK, ss=SZ, sc2=CUR_CTX; S={...state,template:t,format:f,look:lk,brandLogo:brand,photos:all.slice(0,n),text:{...state.text,headline:h}}; LOOK=lk; SZ={head:1,text:1,foot:1,logo:1,brand:1,photo:1}; setFamilies({head:TEMPLATES[t].head,body:'Barlow'});
    let ok=false; for(const sc of [1,.93,.86,.79,.72,.65,.58,.52]) if(TPL[t](x,F.w,F.h,sc).ok){ ok=true; break; }
    S=sv; LOOK=sl; SZ=ss; if(!ok) out.push([t,f,n,lk,h]); }
  return out; }"""


def test_every_layout_fits_every_size(page):
    page.evaluate(SETUP)
    assert page.evaluate(FITS, [["Jack", "Liner Piston Ring Kit", "Hydraulic Steering Pump Assembly For Backhoe Loader"], "nasco"]) == []


def test_pieces_are_items_and_stay_on_the_canvas(page):
    page.evaluate(SETUP)
    for tpl in page.evaluate("() => Object.keys(SERIES_TPL)"):
        for fmt in FORMATS:
            set_format(page, fmt)
            page.evaluate("t => { const T=TEMPLATES[t]; Object.assign(state,{template:t,look:T.look,theme:T.theme,colors:{...THEMES[T.theme]}}); state.fonts.head=T.head; render(); }", tpl)
            page.wait_for_timeout(120)
            r = page.evaluate("() => ({ids:hitRects.map(h=>h.id),off:hitRects.filter(h=>h.r.x<-14||h.r.y<-14||h.r.x+h.r.w>cv.width+14||h.r.y+h.r.h>cv.height+14).map(h=>h.id)})")
            base = {i.split("_")[0] for i in r["ids"]}
            assert {"logo", "headline", "photo0", "contact", "phones", "email", "web", "address", "tagline"} <= base, (tpl, fmt)
            assert "feat" in base or "features" in base, (tpl, fmt)
            assert r["off"] == [], (tpl, fmt, r["off"])
            shot(page, f"series_{tpl}_{fmt}")


def test_nothing_typed_is_lost(page):
    """every product detail appears somewhere on the post"""
    page.evaluate(SETUP)
    missing = page.evaluate("""() => { const out=[]; for(const t of Object.keys(SERIES_TPL)){ const T=TEMPLATES[t]; const F=FORMATS.portrait, c=document.createElement('canvas'); c.width=F.w; c.height=F.h; TXT_SEEN={};
        const words=[]; const p=CanvasRenderingContext2D.prototype, f=p.fillText; p.fillText=function(s,...a){ words.push(String(s).toUpperCase()); return f.call(this,s,...a); };
        try{ renderPost(c.getContext('2d'),F.w,F.h,{...state,template:t,format:'portrait',look:T.look,photos:state.photos.slice(0,T.n)},false); } finally{ p.fillText=f; }
        const all=words.join(' '); for(const r of state.specs) if(!all.includes(r.v.toUpperCase())) out.push([t,r.k]); for(const m of ['VOLVO 290','EC 210']) if(!all.includes(m)) out.push([t,m]); } return out; }""")
    assert missing == []


def test_series_is_detected_from_the_product(page):
    got = page.evaluate("""() => [['Dowty hydraulic pump for JCB'],['Drum roller for Schwing Stetter'],['Liner piston ring kit Cummins'],['Hydraulic jack for transit mixer']].map(([p])=>seriesFor({product:p,writeup:'',text:{headline:'',category:'',compat:''},specs:[]}))""")
    assert got == ["pumpup", "drumroll", "overhaul", "drumroll"]


def test_auto_style_changes_every_time_and_undo_works(page):
    page.evaluate(SETUP)
    page.evaluate("() => { state.photos=state.photos.slice(0,1); state.text.series=''; state.product='Liner kit'; state.writeup=''; state.text.compat=''; }")
    before = page.evaluate("() => state.template")
    page.click("[data-tab=style]")
    seen = []
    for _ in range(6):
        page.click("#autoStyle")
        page.wait_for_timeout(150)
        seen.append(page.evaluate("() => state.template+'|'+state.look+'|'+state.theme"))
    assert len(set(seen)) == 6 and all(a.split("|")[0] != b.split("|")[0] for a, b in zip(seen, seen[1:]))
    assert page.evaluate("() => state.text.series") == "Overhaul Monday"
    for _ in range(6):
        page.click("#undoBtn")
    assert page.evaluate("() => state.template") == before


def test_series_name_is_saved_with_the_post(page):
    page.evaluate(SETUP)
    page.click("[data-tab=style]")
    page.click("[data-series=pumpup]")
    page.wait_for_timeout(200)
    page.click("#save")
    page.wait_for_timeout(600)
    page.evaluate("() => { state.text.series=''; render(); }")
    page.locator("[data-open]").first.click()
    page.wait_for_function("() => state.text.series==='Pump Up Wednesday'")
    assert page.evaluate("() => TEMPLATES[state.template].group") == "series"


def test_every_machine_on_the_suitable_list_is_drawn(page):
    """'Greaves CIFA | Conmat' without an engine row: no design may drop the second machine."""
    bad = page.evaluate("""() => { const bad=[], F=CanvasRenderingContext2D.prototype.fillText; Object.assign(state,{specs:[{k:'Make',v:'CGP'}]}); state.text.headline='Water Pump'; state.text.sub='Built to last'; state.text.compat='Greaves CIFA | Conmat'; state.text.series='Overhaul Monday'; const one=SAMPLE_PH[0];
      for(const k of Object.keys(TEMPLATES).filter(k=>TEMPLATES[k].group==='series')) for(const n of [1,2,3,4]) for(const f of ['square','portrait','story']){ if(!tplFits(TEMPLATES[k],n)) continue; const T=TEMPLATES[k], st={...state,template:k,look:T.look,theme:T.theme,colors:{...THEMES[T.theme]},fonts:{...state.fonts,head:T.head},offsets:{},photos:Array.from({length:n},()=>one),format:f}; let s=''; CanvasRenderingContext2D.prototype.fillText=function(t,...a){ s+=t; return F.call(this,t,...a); };
        const c=document.createElement('canvas'); c.width=FORMATS[f].w; c.height=FORMATS[f].h; try{ renderPost(c.getContext('2d'),c.width,c.height,st,false); } finally{ CanvasRenderingContext2D.prototype.fillText=F; } const u=s.replace(/\\s/g,'').toUpperCase(); for(const w of ['GREAVESCIFA','CONMAT','CGP','WATERPUMP']) if(!u.includes(w)) bad.push([k,n,f,w].join(' ')); } return bad; }""")
    assert not bad, bad
