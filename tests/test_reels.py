"""Reel engine: wording, timing, safe cut-outs, frames and the MP4 itself. The voice is faked, so nothing is downloaded."""
import base64

import pytest

POST = """async () => { await document.fonts.ready; Object.assign(state,{template:'srDrum',look:'sash',theme:'gold',colors:{...THEMES.gold}}); state.fonts.head='Anton';
  Object.assign(state.text,{headline:'Water Pump',sub:'Built to keep mixers moving',compat:'Greaves CIFA | Conmat',series:'Drum Roll Friday'}); state.specs=[{k:'Make',v:'CGP'},{k:'Part No.',v:'NS-107S'}];
  state.badges=[{icon:'box',label:'Ready Stock'},{icon:'truck',label:'Pan-India Supply'},{icon:'shield',label:'Superior Quality'}];
  aiProbability=async()=>{ throw new Error('no model in tests'); };
  speak=async(t)=>{ const b=rAC().createBuffer(1,48000*2,48000), d=b.getChannelData(0); for(let i=0;i<d.length;i++) d[i]=Math.sin(i/20)*.2; return b; }; }"""


@pytest.fixture
def gl(page):
    if not page.evaluate("() => !!document.createElement('canvas').getContext('webgl2')"):
        pytest.skip("no WebGL2 in this browser")
    page.evaluate(POST)
    return page


def test_numbers_are_spoken_like_the_trade(page):
    said = page.evaluate("() => ['3116','WD615','1P 3036A','NS-107S','CVPK','KMP UK','PARCO Engineering','JCB 3DX','Volvo D7D','250 mm OD','HYD PUMP','6000'].map(rSay)")
    assert said == ["thirty one sixteen", "W D six fifteen", "one P thirty thirty six A", "N S one zero seven S", "C V P K", "K M P U K",
                    "PARCO Engineering".replace("PARCO", "Parco"), "J C B three D X", "Volvo D seven D", "two fifty millimetre O D", "hydraulic Pump", "six thousand"]


def test_script_uses_only_facts_on_the_post(page):
    page.evaluate(POST)
    for lang in ("Hindi", "English", "Gujarati"):
        for seed in range(4):
            s = page.evaluate("([l,n]) => reelScript(state,l,n)", [lang, seed])
            assert set(s) == {"hook", "reveal", "detail", "feats", "cta"} and all(s.values())
            text = " ".join(s.values())
            assert "Water Pump" in text and "CGP" in text and "NS-107S" in text
            assert not page.evaluate("t => PRICE_RE.test(t)", text)
    page.evaluate("() => { state.specs=[]; state.badges=[]; state.text.compat=''; state.brandLogo='none'; }")
    bare = " ".join(page.evaluate("() => reelScript(state,'Hindi',0)").values())
    assert "CGP" not in bare and "ready stock" not in bare.lower() and "undefined" not in bare


def test_timeline_leaves_room_for_every_line(gl):
    t = gl.evaluate("""() => { const b=n=>({duration:n}), s=reelScript(state,'Hindi',0), T=reelTimeline(state,s,{hook:b(4.4),reveal:b(3.1),detail:b(6.2),feats:b(1),cta:b(5)},'dhol',2); return {dur:T.dur,sc:T.sc,order:T.order,vox:T.vox.map(v=>[v.id,v.t,v.t+v.b.duration])}; }""")
    assert t["order"] == ["hook", "reveal", "detail", "feats", "cta"]
    for k, a, b in t["vox"]:
        assert t["sc"][k]["t0"] <= a and b <= t["sc"][k]["t1"] + 0.01
    for a, b in zip(t["order"], t["order"][1:]):
        assert abs(t["sc"][a]["t1"] - t["sc"][b]["t0"]) < 1e-9


def test_risky_cutout_becomes_a_card(page):
    """bright steel that melts into a white background must never lose pieces: the photo is shown whole"""
    r = page.evaluate("""() => { const w=300,h=300, mk=()=>{ const c=rCv(w,h),x=c.getContext('2d'); x.fillStyle='#fff'; x.fillRect(0,0,w,h); return [c,x]; };
      const [,a]=mk(); const g=a.createLinearGradient(0,40,0,260); g.addColorStop(0,'#ffffff'); g.addColorStop(.5,'#b4b4b4'); g.addColorStop(1,'#ffffff'); a.fillStyle=g; a.fillRect(0,40,200,220); a.fillStyle='#222'; a.fillRect(200,40,50,220);
      const [,b]=mk(); b.fillStyle='#333'; b.beginPath(); b.arc(150,150,100,0,7); b.fill(); b.fillStyle='#fff'; b.beginPath(); b.arc(150,150,40,0,7); b.fill();
      const run=x=>{ const I=x.getImageData(0,0,w,h), ok=rWhiteCut(I.data,w,h,new Float32Array(w*h).map((_,i)=>I.data[i*4]<120?.99:.2)); return {ok,mid:I.data[(150*w+150)*4+3],ring:I.data[(150*w+80)*4+3],out:I.data[3]}; }; return [run(a),run(b)]; }""")
    assert r[0]["ok"] is False
    assert r[1] == {"ok": True, "mid": 0, "ring": 255, "out": 0}  # the hole in a ring is see-through


def test_every_scene_draws(gl):
    r = gl.evaluate("""async () => { const o={lang:'Hindi',mood:'premium',look:1,subs:true,seed:1,scale:.25}, b=await reelBuild(state,o), out={}; for(const k of b.T.order){ const s=b.T.sc[k]; b.R.frame(s.t0+(s.t1-s.t0)*.7); const c=rCv(27,48), x=c.getContext('2d'); x.drawImage(b.R.gl.cv,0,0,27,48); const d=x.getImageData(0,0,27,48).data; let m=0,v=0; for(let i=0;i<d.length;i+=4) m+=d[i+1]; m/=d.length/4; for(let i=0;i<d.length;i+=4) v+=Math.abs(d[i+1]-m); out[k]=[m,v/(d.length/4)]; } out.err=b.R.gl.gl.getError(); b.R.free(); return out; }""")
    assert r.pop("err") == 0
    for k, (mean, spread) in r.items():
        assert 4 < mean < 200 and spread > 6, (k, mean, spread)


def test_post_is_untouched_by_the_build_up_animation(gl):
    same = gl.evaluate("""() => { const F=FORMATS.portrait, shot=()=>{ const c=rCv(F.w,F.h); renderPost(c.getContext('2d'),F.w,F.h,{...state,format:'portrait'},false); return c.toDataURL(); }; const a=shot(); EL_ANIM=rPosterAnim(.4,F); const b=shot(); EL_ANIM=rPosterAnim(9,F); const c=shot(); EL_ANIM=null; return [a===b,a===c,a===shot()]; }""")
    assert same == [False, True, True]


def test_mp4_has_picture_and_sound(gl):
    r = gl.evaluate("""async () => { const o={lang:'Hindi',mood:'drive',look:0,subs:true,seed:0,scale:.125}, b=await reelBuild(state,o); b.T.dur=2; const x=await reelExport(b.R,b.T,b.mix,{}); b.R.free(); const u=new Uint8Array(await x.blob.arrayBuffer()); let s=''; for(let i=0;i<u.length;i+=30000) s+=String.fromCharCode(...u.subarray(i,i+30000)); return [btoa(s),x.audio]; }""")
    data = base64.b64decode(r[0])
    assert data[4:8] == b"ftyp" and b"moov" in data and b"vide" in data
    assert r[1] == "none" or b"soun" in data


def test_reel_window_works_without_a_voice(gl):
    """a voice error must not stop the reel"""
    gl.evaluate("() => { speak=async()=>{ throw new Error('Add your Sarvam key in Voice settings first.'); }; }")
    gl.click("#reelBtn")
    gl.wait_for_function("() => !!RL.b", timeout=90000)
    assert "Made without a voice" in gl.inner_text("#rlMsg") and "Sarvam key" in gl.inner_text("#rlMsg")
    assert gl.is_enabled("#rlDl")
    gl.click("#rlClose")
    assert gl.evaluate("() => RL.b===null && $('reelModal').hidden")


def test_keys_stay_in_this_browser(page):
    page.evaluate("() => saveVoiceCfg({sarvamKey:'sk-test-1',elevenKey:'el-test-2'})")
    dump = page.evaluate("() => JSON.stringify([state,Object.keys(localStorage).filter(k=>k!=='parco-voice-v1').map(k=>localStorage[k])])")
    assert "sk-test-1" not in dump and "el-test-2" not in dump


def test_sarvam_request_shape(page):
    sent = {}

    def fake(route):
        sent.update(route.request.post_data_json, key=route.request.headers.get("api-subscription-key"))
        route.fulfill(status=402, content_type="application/json", headers={"access-control-allow-origin": "*"}, body='{"error":{"message":"no credits"}}')

    page.context.route("https://api.sarvam.ai/**", fake)
    msg = page.evaluate("async () => { try{ await speak('Caterpillar 3116 चाहिए?','Hindi',{...VOICE_DEF,provider:'sarvam',sarvamKey:'k1'}); return ''; }catch(e){ return e.message; } }")
    assert "out of credits" in msg
    assert sent["language_code"] == "hi-IN" and sent["model"] == "bulbul:v4-flash" and sent["speaker"] == "ishita_hi_ads" and sent["key"] == "k1"
    assert sent["text"] == "Caterpillar thirty one sixteen चाहिए?"
