"""Checkpoint test: a checkpoint is saved when wave 10/20 begins, persists across reloads, the start selector offers Wave 1 + each checkpoint,
restoring brings back inventory / perks / kills / ammo with full HP, game over can open the selector, bad saves are sanitised, phone taps work.
Run with the server on :8802 (tests/with_srv.sh).  Prints PASS/FAIL lines."""
import sys, json
from playwright.sync_api import sync_playwright
URL = "http://localhost:8802/game.html?debug=1"
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if extra != '' else ''))
    if not cond: fails.append(name)

def click_canvas(pg, fx, fy):
    b = pg.locator('#c').bounding_box(); pg.mouse.click(b['x'] + b['width'] * fx, b['y'] + b['height'] * fy)

def kill_player(pg):
    # death is only evaluated when the player takes damage, so put a heavy hitter next to a 1-HP player
    pg.evaluate("()=>{__DH.P.hp=1;__DH.P.inv=0;__DH.spawnType('tank',14)}")
    for _ in range(40):
        pg.wait_for_timeout(150)
        if pg.evaluate("__DH.S.state")=='dead': break

def reach_wave(pg, w):
    pg.evaluate("(w)=>{const S=__DH.S;S.wave=w-1;S.left=0;S.alive=0;DH_API.Z.length=0}", w); pg.wait_for_timeout(400)
    pg.evaluate("__DH.S.inter=0.05"); pg.wait_for_timeout(900)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(URL); pg.wait_for_timeout(900)
    # --- 1. no checkpoints yet: Start begins a normal run immediately
    click_canvas(pg, .5, 441 / 540); pg.wait_for_timeout(900)
    check('no checkpoint -> Start goes straight into wave 1', pg.evaluate("__DH.S.state")=='play' and pg.evaluate("__DH.S.wave")==1 and not pg.evaluate("document.getElementById('cp-menu')?.classList.contains('on')"))
    # --- 2. build a recognisable run state and play into wave 10 and 20
    pid = pg.evaluate("DEAD_HORIZON_DATA.progression.perks[0].id")
    pg.evaluate("(id)=>{const S=__DH.S,i=DH_API.inv;i.scrap=77;i.bandage=5;i.metal=31;S.perks[id]=1;S.kills=134;__DH.P.mag.pistol=5}", pid)
    reach_wave(pg, 10)
    check('reaching wave 10 starts wave 10', pg.evaluate("__DH.S.wave")==10)
    cp = pg.evaluate("__DH.Meta.checkpoints[10]")
    check('checkpoint 10 saved with the run state', bool(cp) and cp['inv']['scrap']==77 and cp['inv']['bandage']==5 and cp['kills']==134 and cp['perks'].get(pid)==1 and cp['mag']['pistol']==5, cp and {k:cp[k] for k in ('wave','kills')})
    pg.evaluate("DH_API.inv.scrap=500;__DH.Meta.coins=4321"); reach_wave(pg, 20)
    cps = pg.evaluate("DH_API.cp.list().map(c=>c.wave)")
    check('checkpoint 20 also saved; list is [10, 20]', cps==[10,20], cps)
    check('non-boss waves never create a checkpoint', pg.evaluate("(()=>{const m=__DH.Meta.checkpoints;return Object.keys(m).every(k=>k%10==0)})()"))
    stored = pg.evaluate("JSON.parse(localStorage.getItem('deadHorizonMetaV5')).checkpoints")
    check('checkpoints are written to localStorage', sorted(stored.keys())==['10','20'], sorted(stored.keys()))
    # --- 3. reload: selector appears, lists Wave 1 + 10 + 20 and a locked 30
    pg.reload(); pg.wait_for_timeout(900); click_canvas(pg, .5, 441 / 540); pg.wait_for_timeout(500)
    check('REGRESSION: existing save data (coins) survives a reload', pg.evaluate("__DH.Meta.coins")>=4321, pg.evaluate("__DH.Meta.coins"))
    check('selector opens on Start when checkpoints exist', pg.evaluate("document.getElementById('cp-menu').classList.contains('on')"))
    opts = pg.evaluate("[...document.querySelectorAll('#cp-menu button[data-w]')].map(b=>+b.dataset.w)")
    ds = pg.evaluate("document.querySelector('#cp-menu .cp-opt[data-w=\"10\"] .ds').textContent")
    check('saved-at timestamp survives save/load (not clamped to 1970)', pg.evaluate("DH_API.cp.list()[0].savedAt") > 1.6e12 and 'd ago' not in ds, ds)
    check('options are NEW RUN + each checkpoint', opts==[0,10,20], opts)
    check('next checkpoint shown as locked (wave 30)', pg.evaluate("document.querySelector('#cp-menu .cp-opt.lock .wv b')?.textContent")=='30')
    check('game not started while choosing', pg.evaluate("__DH.S.state")=='menu')
    pg.screenshot(path='/tmp/dh_cp_menu.png')
    # keyboard: Escape closes, Start reopens
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    check('Escape closes the selector', not pg.evaluate("document.getElementById('cp-menu').classList.contains('on')"))
    click_canvas(pg, .5, 441 / 540); pg.wait_for_timeout(650)
    # --- 4. pick checkpoint 10 -> state restored
    pg.click('#cp-menu button[data-w="10"]'); pg.wait_for_timeout(900)
    check('selector closes and run starts', not pg.evaluate("document.getElementById('cp-menu').classList.contains('on')") and pg.evaluate("__DH.S.state")=='play')
    check('starts at wave 10', pg.evaluate("__DH.S.wave")==10, pg.evaluate("__DH.S.wave"))
    inv = pg.evaluate("DH_API.inv")
    check('inventory restored (scrap 77, bandage 5, metal 31)', inv['scrap']==77 and inv['bandage']==5 and inv['metal']==31, {k:inv[k] for k in ('scrap','bandage','metal')})
    check('perks restored', pg.evaluate("__DH.S.perks")[pid]==1)
    check('kills restored', pg.evaluate("__DH.S.kills")==134)
    check('pistol magazine restored', pg.evaluate("__DH.P.mag.pistol")==5)
    check('full HP on restore', pg.evaluate("__DH.P.hp==__DH.P.max"))
    check('a few seconds of breathing room before spawns', pg.evaluate("__DH.S.sp")>=3.5, pg.evaluate("__DH.S.sp"))
    t_before = pg.evaluate("__DH.Meta.checkpoints[10].savedAt"); pg.wait_for_timeout(300)
    check('restoring does not overwrite the checkpoint', pg.evaluate("__DH.Meta.checkpoints[10].savedAt")==t_before and pg.evaluate("__DH.Meta.checkpoints[10].inv.scrap")==77)
    check('checkpoint 20 still available', pg.evaluate("!!__DH.Meta.checkpoints[20]"))
    # --- 5. die -> overlay has the Checkpoints button -> choose NEW RUN
    kill_player(pg)
    check('dead state reached', pg.evaluate("__DH.S.state")=='dead')
    click_canvas(pg, .5, (320 + 56 + 22) / 540); pg.wait_for_timeout(650)
    check('game-over "Checkpoints" button opens the selector', pg.evaluate("document.getElementById('cp-menu').classList.contains('on')"))
    pg.click('#cp-menu button[data-w="0"]'); pg.wait_for_timeout(800)
    check('NEW RUN starts at wave 1 with the starter kit', pg.evaluate("__DH.S.wave")==1 and pg.evaluate("DH_API.inv.scrap")==0 and pg.evaluate("DH_API.inv.ammo")==72)
    # --- 6. 'R' / Restart still means a fresh wave-1 run
    kill_player(pg); pg.keyboard.press('KeyR'); pg.wait_for_timeout(600)
    check('R restarts from wave 1 as before', pg.evaluate("__DH.S.state")=='play' and pg.evaluate("__DH.S.wave")==1)
    # --- 7. corrupt / hand-edited save is sanitised
    pg.evaluate("""()=>{const m=JSON.parse(localStorage.getItem('deadHorizonMetaV5'));m.stats=m.stats||{};m.stats.bestWave=0;m.checkpoints={'15':{wave:15,inv:{scrap:9}},'20':{wave:20,kills:-5,inv:{scrap:'9999999999999',evil:5},perks:{nope:3},mag:{ghost:4}},'abc':{wave:1},'30':null};localStorage.setItem('deadHorizonMetaV5',JSON.stringify(m))}""")
    pg.reload(); pg.wait_for_timeout(900)
    san = pg.evaluate("DH_API.cp.list()")
    check('invalid checkpoints dropped, only wave 20 survives', [c['wave'] for c in san]==[20], [c['wave'] for c in san])
    c20 = san[0] if san else {}
    check('values clamped / unknown keys removed', c20.get('kills')==0 and c20.get('inv',{}).get('scrap')==1000000000 and 'evil' not in c20.get('inv',{}) and c20.get('perks')=={} and c20.get('mag')=={}, c20.get('inv',{}).get('scrap'))
    check('no JS errors (desktop)', not errs, errs)
    b.close()

    # --- 8. phone: tap Start, tap the checkpoint
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.evaluate("""()=>{const m=JSON.parse(localStorage.getItem('deadHorizonMetaV5')||'null')||{saveVersion:2};m.checkpoints={'10':{wave:10,savedAt:Date.now()-3600e3,kills:42,inv:{scrap:12,ammo:60,bandage:3},wp:'pistol'}};localStorage.setItem('deadHorizonMetaV5',JSON.stringify(m))}""")
    pg.reload(); pg.wait_for_timeout(900)
    bb = pg.locator('#c').bounding_box(); pg.touchscreen.tap(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] * 441 / 540); pg.wait_for_timeout(700)
    check('phone: the tap that opens the selector does not also start a run (tap-through guard)', pg.evaluate("__DH.S.state")=='menu' and not pg.evaluate("__DH.GameState.isPlaying"))
    check('phone: selector opens on tap', pg.evaluate("document.getElementById('cp-menu').classList.contains('on')"))
    r = pg.evaluate("(()=>{const c=document.querySelector('#cp-menu .cp-card').getBoundingClientRect(),o=[...document.querySelectorAll('#cp-menu button')].map(b=>b.getBoundingClientRect());return {fits:c.top>=0&&c.bottom<=innerHeight+1&&c.left>=0&&c.right<=innerWidth+1,minH:Math.round(Math.min(...o.map(x=>x.height)))}})()")
    check('phone: selector fits the screen, tap targets >= 44px', r['fits'] and r['minH']>=44, r)
    pg.screenshot(path='/tmp/dh_cp_menu_phone.png')
    t = pg.locator('#cp-menu button[data-w="10"]').bounding_box(); pg.touchscreen.tap(t['x'] + t['width'] / 2, t['y'] + t['height'] / 2); pg.wait_for_timeout(1000)
    check('phone: tapping checkpoint 10 starts wave 10 with restored supplies', pg.evaluate("__DH.S.wave")==10 and pg.evaluate("DH_API.inv.scrap")==12 and pg.evaluate("__DH.S.kills")==42)
    check('phone: touch controls live after start', pg.evaluate("document.getElementById('touch-ui').classList.contains('live')"))
    check('no JS errors (phone)', not errs, errs)
    b.close()
print('\nFAILED:', fails if fails else 'none')
sys.exit(1 if fails else 0)
