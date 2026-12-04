"""Wizard cosmetic test: shop card + animated preview, buy (coins check), equip, in-game frames (idle / 8-frame run cycle / jump), both directions,
persistence across reload, switching back to Survivor. Run with the server on :8802 (tests/with_srv.sh)."""
import sys, json, hashlib
from playwright.sync_api import sync_playwright
URL = "http://localhost:8802/game.html?debug=1"
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if extra != '' else ''))
    if not cond: fails.append(name)

BLUE = """(()=>{const c=document.getElementById('c'),g=c.getContext('2d'),r=%s;const d=g.getImageData(r[0],r[1],r[2],r[3]).data;let n=0;for(let i=0;i<d.length;i+=4){if(d[i+2]>d[i]+45&&d[i+2]>d[i+1]+25)n++}return n})()"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(URL); pg.wait_for_timeout(900)
    bb = pg.locator('#c').bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] * 441 / 540); pg.wait_for_timeout(1000)   # start a run
    # ---------- shop ----------
    pg.evaluate("__DH.Meta.coins=5000"); pg.evaluate("__DH.openMeta('shop')"); pg.wait_for_timeout(500)
    card = pg.evaluate("""(()=>{const c=document.querySelector('[data-selectcos="char_wizard"]');if(!c)return null;const im=c.querySelector('img');return {name:c.querySelector('h4').textContent,cls:c.querySelector('h4').className,txt:c.textContent,loaded:im.complete&&im.naturalWidth>0,w:im.naturalWidth,h:im.naturalHeight}})()""")
    check('shop has a Wizard card (Epic, 2500 coins)', bool(card) and card['name'] == 'Wizard' and 'rare3' in card['cls'] and '2500' in card['txt'], card)
    check('card portrait image loads', bool(card) and card['loaded'] and card['w'] == 96 and card['h'] == 144, card and (card['w'], card['h']))
    pg.click('[data-selectcos="char_wizard"]'); pg.wait_for_timeout(300)
    frames = set()
    for _ in range(6):
        pg.wait_for_timeout(110); frames.add(hashlib.md5(pg.evaluate("document.getElementById('cosmetic-preview-canvas').toDataURL()").encode()).hexdigest())
    check('shop preview animates (walk cycle, several different frames)', len(frames) >= 4, len(frames))
    check('preview shows the blue wizard', pg.evaluate(BLUE % "[100,40,200,220]") > 800 if False else pg.evaluate("""(()=>{const c=document.getElementById('cosmetic-preview-canvas'),d=c.getContext('2d').getImageData(90,40,220,220).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i+2]>d[i]+45&&d[i+2]>d[i+1]+25)n++;return n})()""") > 800)
    pg.screenshot(path='/tmp/dh_wizard_shop.png')
    # not enough coins -> buy disabled / nothing happens
    pg.evaluate("__DH.Meta.coins=100"); pg.click('[data-selectcos="char_wizard"]'); pg.wait_for_timeout(250)
    dis = pg.evaluate("document.querySelector('[data-buy=\"char_wizard\"]').disabled")
    check('cannot buy without enough coins', dis is True)
    pg.evaluate("__DH.Meta.coins=5000"); pg.click('[data-selectcos="char_wizard"]'); pg.wait_for_timeout(250)
    pg.click('[data-buy="char_wizard"]'); pg.wait_for_timeout(500)
    check('buying costs 2500 and unlocks the Wizard', pg.evaluate("__DH.Meta.coins") == 2500 and pg.evaluate("__DH.Meta.ownedCos.includes('char_wizard')"), pg.evaluate("__DH.Meta.coins"))
    pg.click('[data-equip="char_wizard"]'); pg.wait_for_timeout(400)
    check('equipping sets the Wizard as the character', pg.evaluate("__DH.Meta.equipped.character") == 'char_wizard')
    pg.keyboard.press('Escape'); pg.evaluate("__DH.GameState.metaOpen&&document.querySelector('#meta-menu .close,#meta-close')?.click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('meta-menu').classList.remove('on');__DH.GameState.metaOpen=false;__DH.GameState.isPaused=false"); pg.wait_for_timeout(500)
    # ---------- in game ----------
    pg.evaluate("(()=>{const P=__DH.P;P.hp=P.max;})()")
    seen_idle = set()
    for _ in range(8): pg.wait_for_timeout(120); seen_idle.add(pg.evaluate("__DH.P._fr"))
    check('standing still uses the idle frames (0-3)', seen_idle and all(0 <= f <= 3 for f in seen_idle), sorted(seen_idle))
    pxy = pg.evaluate("[__DH.P.x,__DH.P.y]")
    # run right: the run cycle is distance-driven and uses columns 4-11
    pg.keyboard.down('KeyD'); run = []
    for _ in range(40): pg.wait_for_timeout(45); run.append(pg.evaluate("__DH.P._fr"))
    pg.screenshot(path='/tmp/dh_wizard_run.png', clip={'x': 520, 'y': 380, 'width': 240, 'height': 190})
    pg.keyboard.up('KeyD')
    rf = sorted(set(f for f in run if f >= 4))
    check('running cycles through the 8 walk frames (4-11)', rf == list(range(4, 12)) or len(rf) >= 7, rf)
    # run left
    pg.keyboard.down('KeyA'); runl = []
    for _ in range(30): pg.wait_for_timeout(45); runl.append(pg.evaluate("__DH.P._fr"))
    pg.screenshot(path='/tmp/dh_wizard_runL.png', clip={'x': 520, 'y': 380, 'width': 240, 'height': 190}); pg.keyboard.up('KeyA')
    check('running left also animates', len(set(f for f in runl if f >= 4)) >= 6, sorted(set(runl)))
    # jump
    pg.wait_for_timeout(400); pg.keyboard.down('Space'); air = set()
    for _ in range(30): pg.wait_for_timeout(40); air.add(pg.evaluate("__DH.P._fr"))
    pg.keyboard.up('Space')
    check('jumping uses the air frames (12-15)', any(12 <= f <= 15 for f in air), sorted(air))
    # wizard is actually what is drawn: blue pixels around the player
    pg.wait_for_timeout(1200)
    reg = pg.evaluate("(()=>{const P=__DH.P,cxp=DH_API.cx;const sx=Math.round(DH_API.P.x-DH_API.cx),sy=Math.round(DH_API.P.y);const k=document.getElementById('c').width/960;return [Math.round((sx-34)*k),Math.round((sy-70)*k),Math.round(68*k),Math.round(76*k)]})()")
    blue_w = pg.evaluate(BLUE % json.dumps(reg))
    check('the canvas draws a blue wizard at the player position', blue_w > 120, blue_w)
    pg.screenshot(path='/tmp/dh_wizard_game.png')
    # ---------- persistence + switching back ----------
    pg.reload(); pg.wait_for_timeout(900)
    check('Wizard stays equipped after reload', pg.evaluate("__DH.Meta.equipped.character") == 'char_wizard' and pg.evaluate("__DH.Meta.ownedCos.includes('char_wizard')"))
    bb = pg.locator('#c').bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] * 441 / 540); pg.wait_for_timeout(1000)
    pg.evaluate("__DH.Meta.equipped.character='char_survivor'"); pg.wait_for_timeout(700)
    reg2 = pg.evaluate("(()=>{const sx=Math.round(DH_API.P.x-DH_API.cx),sy=Math.round(DH_API.P.y);const k=document.getElementById('c').width/960;return [Math.round((sx-34)*k),Math.round((sy-70)*k),Math.round(68*k),Math.round(76*k)]})()")
    blue_s = pg.evaluate(BLUE % json.dumps(reg2))
    check('switching back to Survivor draws the Survivor again (far fewer blue pixels)', blue_s < blue_w * 0.4, (blue_s, blue_w))
    check('no JS errors', not errs, errs)
    b.close()
print('\nFAILED:', fails if fails else 'none'); sys.exit(1 if fails else 0)
