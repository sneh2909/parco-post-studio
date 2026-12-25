"""Easy mode: a person who only knows how to pick a photo and type a name must reach a post, a caption and a saved copy."""
import base64
import io

import pytest
from PIL import Image, ImageDraw


def png(size=(500, 640), bg="white", busy=False):
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    if busy:
        for i in range(0, size[0], 24):
            d.rectangle((i, 0, i + 12, size[1]), fill=(90 + i % 120, 60, 30 + i % 200))
    d.ellipse((size[0] * .22, size[1] * .24, size[0] * .78, size[1] * .76), fill=(60, 64, 72))
    b = io.BytesIO()
    im.save(b, "PNG")
    return {"name": "part.png", "mimeType": "image/png", "buffer": b.getvalue()}


@pytest.fixture
def easy(page):
    page.click("#modeBtn")
    page.wait_for_selector("#ezDrop")
    return page


def fill(page, **kw):
    for k, v in kw.items():
        page.fill(f"#ez_{k}", v)


def finish(page):
    page.click("[data-ez=next2]")
    page.wait_for_selector("#ezCv")
    page.wait_for_function("() => EZ.list.length && document.querySelectorAll('.ez-d').length===EZ.list.length")


def test_easy_mode_is_the_first_screen(browser, base_url):
    ctx = browser.new_context()
    ctx.route("**/config.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body="window.PARCO_CONFIG={users:[]};"))
    pg = ctx.new_page()
    pg.goto(base_url)
    pg.wait_for_selector("#ezDrop")
    assert not pg.is_visible("#app") and not pg.is_visible("#aiBtn") and pg.is_visible("#library")
    ctx.close()


def test_sign_in_page_still_comes_first(browser, base_url):
    ctx = browser.new_context()
    ctx.route("**/config.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body="window.PARCO_CONFIG={users:[{id:'a',name:'A',role:'admin',salt:'AAAAAAAAAAAAAAAAAAAAAA==',hash:'x'}]};"))
    pg = ctx.new_page()
    pg.goto(base_url)
    pg.wait_for_function("() => typeof EZ==='object' && EZ.on")
    assert pg.is_visible("#gate") and not pg.is_visible("#easy")
    ctx.close()


def test_photo_name_done(easy):
    easy.click("[data-ez=next1]")
    assert "photo" in easy.inner_text("#ezMsg")
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    easy.click("[data-ez=next2]")
    assert "name" in easy.inner_text("#ezMsg")
    fill(easy, name="Liner Piston Ring Kit", eng="Caterpillar 3116", make="KMP UK", part="1P 3036A", fit="Volvo 290, EC 210")
    finish(easy)
    s = easy.evaluate("() => ({t:state.text,specs:state.specs,n:state.photos.length,g:TEMPLATES[state.template].group,c:document.getElementById('ezCap').value})")
    assert s["t"]["headline"] == "Liner Piston Ring Kit" and s["t"]["compat"] == "Volvo 290 | EC 210" and s["t"]["series"] == "Overhaul Monday"
    assert [r["v"] for r in s["specs"]] == ["Caterpillar 3116", "KMP UK", "1P 3036A"] and s["n"] == 1 and s["g"] == "series"
    for word in ("Liner Piston Ring Kit for Caterpillar 3116", "KMP UK", "1P 3036A", "Volvo 290, EC 210", "+91", "#caterpillar"):
        assert word in s["c"], word
    assert "price" not in s["c"].lower() and "₹" not in s["c"]


def test_saved_by_itself_and_opens_again(easy):
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Feed Pump", make="Bosch")
    finish(easy)
    easy.wait_for_function("() => document.getElementById('ezSaved').textContent!=='' && state.libId")
    look = easy.evaluate("() => { const o=EZ.list.find(o=>o.template!==state.template); document.querySelectorAll('.ez-d')[EZ.list.indexOf(o)].click(); return o.template; }")
    easy.wait_for_function("t => state.template===t", arg=look)
    easy.wait_for_timeout(1500)
    easy.click("[data-ez=new]")
    assert easy.evaluate("() => state.photos.length===0 && state.text.headline==='' && state.text.phones!==''")
    easy.click("#lib [data-open]")
    easy.wait_for_selector("#ezCv")
    assert easy.evaluate("() => [state.template,state.text.headline,EZ.f.name,EZ.f.make]") == [look, "Feed Pump", "Feed Pump", "Bosch"]
    assert easy.evaluate("async () => (await db.collection('posts').get()).docs?.length ?? 1") == 1


def test_downloads_the_right_size(easy):
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Oil Cooler")
    finish(easy)
    for fmt, size in (("portrait", (1080, 1350)), ("story", (1080, 1920))):
        easy.click(f"[data-ez=fmt][data-f={fmt}]")
        with easy.expect_download() as d:
            easy.click("[data-ez=dl]")
        assert Image.open(d.value.path()).size == size


def test_every_design_fits_and_changes_something(easy):
    for n in (1, 2, 3, 4):
        r = easy.evaluate("""n => { EZ.kind='overhaul'; EZ.log=null; state.photos=Array(n).fill(0); const a=ezDesigns(0,6), b=ezDesigns(6,6); return [a.length,b.length,new Set([...a,...b].map(o=>JSON.stringify(o))).size,[...a,...b].every(o=>tplFits(TEMPLATES[o.template],n)&&THEMES[o.theme])]; }""", n)
        assert r == [6, 6, 12, True], n
    easy.evaluate("() => { state.photos=[]; }")


def test_messy_photo_is_cleaned_and_can_be_put_back(easy):
    easy.evaluate("() => { aiProbability=async (s)=>{ const p=new Float32Array(s.w*s.h); for(let y=0;y<s.h;y++) for(let x=0;x<s.w;x++) p[y*s.w+x]=Math.hypot(x/s.w-.5,y/s.h-.5)<.3?1:0; return p; }; }")
    easy.set_input_files("#ezFile", png(busy=True))
    easy.wait_for_selector("[data-ez=orig]", timeout=20000)
    assert easy.evaluate("() => !!state.photos[0].orig")
    easy.click("[data-ez=orig]")
    easy.wait_for_function("() => !state.photos[0].orig && state.photos[0].cutDismissed")


def test_failed_clean_up_keeps_the_photo(easy):
    easy.evaluate("() => { aiProbability=async()=>{ throw new Error('no model'); }; }")
    easy.set_input_files("#ezFile", png(busy=True))
    easy.wait_for_function("() => state.photos.length===1 && !cutQBusy && state.photos[0].cutDismissed")
    assert not easy.is_visible("#cutModal") if easy.query_selector("#cutModal") else True
    easy.click("[data-ez=next1]")
    easy.wait_for_selector("#ez_name")


def test_brand_logo_is_remembered(easy):
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Oil Pump JCB 3DX", make="Mahle")
    easy.set_input_files("#ezLogoF", png((300, 120), "navy"))
    easy.wait_for_selector("#ezLogoBox img")
    finish(easy)
    easy.click("[data-ez=new]")
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Liner Kit John Deere", make="MAHLE")
    easy.press("#ez_make", "Tab")
    easy.wait_for_selector("#ezLogoBox img")
    finish(easy)
    assert easy.evaluate("() => state.brandLogo==='custom' && !!state.brandImg")


def test_languages(easy):
    keys = easy.evaluate("""() => { const w=(o,p='')=>Object.entries(o).flatMap(([k,v])=>v&&typeof v==='object'?w(v,p+k+'.'):[p+k]); return Object.values(EZ_T).map(o=>w(o).sort().join()); }""")
    assert keys[0] == keys[1] == keys[2]
    for lang, word in (("hi", "फोटो"), ("gu", "ફોટા"), ("en", "photos")):
        easy.select_option("#ezLang", lang)
        assert word in easy.inner_text("#easy h1")
        assert easy.evaluate("() => document.documentElement.scrollWidth<=innerWidth")


def test_works_on_a_phone(easy):
    easy.set_viewport_size({"width": 360, "height": 740})
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    assert easy.evaluate("() => document.documentElement.scrollWidth<=innerWidth")
    easy.click("[data-ez=next1]")
    fill(easy, name="Injector Sleeve")
    assert easy.evaluate("() => document.documentElement.scrollWidth<=innerWidth")
    finish(easy)
    assert easy.evaluate("() => document.documentElement.scrollWidth<=innerWidth")


def test_moves_to_the_full_studio_and_back(easy):
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Water Pump Shaft", eng="Argo 4000")
    finish(easy)
    easy.click("[data-ez=full]")
    assert easy.is_visible("#app") and not easy.is_visible("#easy") and easy.evaluate("() => state.text.headline") == "Water Pump Shaft"
    easy.fill("#headline" if easy.query_selector("#headline") else "[data-t=headline]", "Water Pump Shaft Long") if easy.query_selector("#headline, [data-t=headline]") else easy.evaluate("() => { state.text.headline='Water Pump Shaft Long'; }")
    easy.click("#modeBtn")
    easy.wait_for_selector("#ezCv")
    assert easy.evaluate("() => EZ.f.name") == "Water Pump Shaft Long"


def test_reel_window_is_short(easy):
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Water Pump")
    finish(easy)
    easy.evaluate("() => { rlBuild=async()=>{}; }")
    easy.click("[data-ez=reel]")
    assert easy.is_visible("#rlDl") and easy.is_visible("#rlAgain") and not easy.is_visible("#rlLines") and not easy.is_visible("#vElevenKey")
    easy.click("#rlMore > summary")
    assert easy.is_visible("#rlLines") and easy.is_visible("#rlBetter")
    easy.select_option("#rlProv", "eleven")
    easy.fill("#vElevenKey", "k")
    easy.press("#vElevenKey", "Tab")
    assert easy.evaluate("() => voiceCfg().provider==='eleven' && voiceCfg().elevenModel==='eleven_v4'")
    easy.click("#rlClose")


def test_weekly_calendar(easy):
    """Monday engine parts, Wednesday Dowty, Friday NASCO parts for self-loading mixers."""
    got = easy.evaluate("""() => [['Liner Piston Ring Kit','KMP UK'],['Gear Pump','Dowty'],['Water Pump','NASCO'],['Drum Roller for self loading mixer',''],['Water Pump','CGP']].map(([p,m])=>seriesFor({product:p,writeup:'',text:{headline:p,category:'',compat:''},specs:[{k:'Make',v:m}]}))""")
    assert got == ["overhaul", "pumpup", "drumroll", "drumroll", "overhaul"]
    easy.set_input_files("#ezFile", png())
    easy.wait_for_selector(".ez-p")
    easy.click("[data-ez=next1]")
    fill(easy, name="Arm Pin Bush Set")
    easy.click("[data-k=drumroll]")
    assert easy.input_value("#ez_make") == "NASCO" and easy.is_visible("#ezLogoBox img")
    easy.click("[data-k=overhaul]")
    assert easy.input_value("#ez_make") == ""
    easy.click("[data-k=pumpup]")
    finish(easy)
    assert easy.evaluate("() => [state.text.series,rFacts(state).make]") == ["Pump Up Wednesday", "Dowty"]
    prompt = easy.evaluate("() => weekPrompt([{name:'A',writeup:'B'}],2,'2026-12-28','English','Friendly')")
    assert "day 1 is Monday" in prompt and "Friday NASCO" in prompt


def test_three_brands(easy):
    """NASCO, Dowty and PARCO posts look different: logo, colours, make; a typed product name is enough."""
    def make(name, tap=None):
        easy.set_input_files("#ezFile", png())
        easy.wait_for_selector(".ez-p")
        easy.click("[data-ez=next1]")
        fill(easy, name=name)
        if tap:
            easy.click(f"[data-k={tap}]")
        easy.wait_for_timeout(100)
        finish(easy)
        r = easy.evaluate("() => ({b:state.brandLogo,t:state.theme,m:rFacts(state).make,s:state.text.series,all:EZ.list.every(o=>!houseOf(state)||o.theme===HOUSE[houseOf(state)].theme)})")
        return r
    assert make("Pin Bush Set") == {"b": "nasco", "t": "nasco", "m": "NASCO", "s": "Drum Roll Friday", "all": True}
    # the brand can be changed afterwards and the design follows
    easy.click("[data-ez=go2]")
    easy.click("[data-k=pumpup]")
    finish(easy)
    assert easy.evaluate("() => [state.brandLogo,state.theme,rFacts(state).make]") == ["dowty", "dowty", "Dowty"]
    easy.click("[data-ez=new]")
    r = make("Liner Piston Ring Kit")
    assert r["b"] == "none" and r["t"] not in ("nasco", "dowty") and r["m"] == ""


def test_brand_logo_is_painted(easy):
    """the brand card beside PARCO's logo is wider than PARCO's alone, on every Series design"""
    r = easy.evaluate("() => { const w=b=>lockup({brandLogo:b},80,600).w; return [w('none'),w('nasco'),w('dowty'),!!LOGO.nasco,!!LOGO.dowty]; }")
    assert r[1] > r[0] * 1.4 and r[2] > r[0] * 1.05 and r[3] and r[4] and r[1] <= 600
