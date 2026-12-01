"""Existing players (saves from BEFORE checkpoints existed): their best wave still unlocks start points. Run with the server on :8802."""
import sys
from playwright.sync_api import sync_playwright
URL = "http://localhost:8802/game.html?debug=1"
fails = []
def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if extra != '' else ''))
    if not cond: fails.append(name)
def load_save(pg, save):
    pg.goto(URL); pg.wait_for_timeout(500)
    pg.evaluate("(s)=>localStorage.setItem('deadHorizonMetaV5',JSON.stringify(s))", save)
    pg.reload(); pg.wait_for_timeout(900)
def waves(pg): return pg.evaluate("DH_API.cp.list().map(c=>c.wave)")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={'width': 1280, 'height': 720}).new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    old = {'saveVersion': 2, 'coins': 999, 'stats': {'kills': 500, 'waves': 60, 'bestWave': 25, 'playTime': 5000}}   # an old save: no 'checkpoints' field at all
    load_save(pg, old)
    check('old save (best wave 25) unlocks start points 10 and 20', waves(pg) == [10, 20], waves(pg))
    check('old progress untouched (coins)', pg.evaluate("__DH.Meta.coins") == 999)
    check('they are marked legacy / starter supplies', pg.evaluate("DH_API.cp.list().every(c=>c.legacy&&c.inv.ammo==72&&c.inv.scrap==0&&Object.keys(c.perks).length==0)"))
    b0 = pg.evaluate("document.querySelector('#c').getBoundingClientRect().width"); bb = pg.locator('#c').bounding_box()
    pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] * 441 / 540); pg.wait_for_timeout(700)
    check('Start opens the selector for an old save', pg.evaluate("document.getElementById('cp-menu').classList.contains('on')"))
    txt = pg.evaluate("document.querySelector('#cp-menu .cp-opt[data-w=\"20\"]').textContent")
    check('selector says it is unlocked by best wave', 'best wave (25)' in txt, txt[:90])
    pg.click('#cp-menu button[data-w="20"]'); pg.wait_for_timeout(1000)
    check('starting from the unlocked wave 20 works with starter supplies', pg.evaluate("__DH.S.wave") == 20 and pg.evaluate("DH_API.inv.ammo") == 72 and pg.evaluate("DH_API.inv.scrap") == 0 and pg.evaluate("__DH.S.state") == 'play')
    # a real checkpoint always wins over a legacy one
    load_save(pg, {'saveVersion': 2, 'stats': {'bestWave': 35}, 'checkpoints': {'10': {'wave': 10, 'savedAt': 1.7e12, 'kills': 77, 'inv': {'scrap': 40, 'ammo': 50}}}})
    lst = pg.evaluate("DH_API.cp.list().map(c=>[c.wave,!!c.legacy,c.inv.scrap])")
    check('real checkpoint kept; missing ones filled in as legacy', lst == [[10, False, 40], [20, True, 0], [30, True, 0]], lst)
    # boundaries
    for best, want in ((0, []), (9, []), (10, [10]), (19, [10]), (20, [10, 20])):
        load_save(pg, {'saveVersion': 2, 'stats': {'bestWave': best}})
        check('best wave %d -> %s' % (best, want), waves(pg) == want, waves(pg))
    load_save(pg, {'saveVersion': 2, 'stats': {'bestWave': 'abc'}}); check('garbage best wave is ignored', waves(pg) == [])
    load_save(pg, {'saveVersion': 2, 'stats': {'bestWave': 99999}}); check('absurd best wave is capped (no runaway list)', len(waves(pg)) <= 50, len(waves(pg)))
    # reaching the wave for real replaces the legacy entry
    load_save(pg, {'saveVersion': 2, 'stats': {'bestWave': 12}})
    bb = pg.locator('#c').bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] * 441 / 540); pg.wait_for_timeout(700)
    pg.click('#cp-menu button[data-w="0"]'); pg.wait_for_timeout(900)
    pg.evaluate("DH_API.inv.scrap=33"); pg.evaluate("(w)=>{const S=__DH.S;S.wave=w-1;S.left=0;S.alive=0;DH_API.Z.length=0}", 10); pg.wait_for_timeout(400)
    pg.evaluate("__DH.S.inter=0.05"); pg.wait_for_timeout(900)
    c10 = pg.evaluate("__DH.Meta.checkpoints[10]")
    check('playing to wave 10 turns the legacy entry into a real checkpoint', c10 and not c10.get('legacy') and c10['inv']['scrap'] == 33, c10 and (c10.get('legacy'), c10['inv']['scrap']))
    check('no JS errors', not errs, errs)
    b.close()
print('\nFAILED:', fails if fails else 'none'); sys.exit(1 if fails else 0)
