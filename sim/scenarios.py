#!/usr/bin/env python3
"""Simulator scenario tests (audit 2026-12-08): runs out/hudsim in service mode with the bitmap HUD and checks the
worker's own log. SIMULATOR ONLY - none of this is a measurement on the car.
  python3 -I sim/scenarios.py          (after ./build.sh and sim/build.sh)"""
import os, re, shutil, subprocess, sys, tempfile

def run(script, secs, extra=None, files=None):
    root = tempfile.mkdtemp()
    os.makedirs(root + '/d'); os.makedirs(root + '/dev/shmem')
    for f, text in (files or {}).items():
        os.makedirs(os.path.dirname(root + '/' + f), exist_ok=True)
        open(root + '/' + f, 'w').write(text)
    env = dict(os.environ, SIM_CAR='1', SIM_BMP='f80', SIM_ROOT=root, SIM_SCRIPT=script, SIM_ANSMS='40',
               SL_MODE='sport', SL_DIR=root + '/d', SP_LAYOUT='b', SL_SECONDS=str(secs), SP_LOG='1')
    env.update(extra or {})
    out = subprocess.run(['out/hudsim'], env=env, capture_output=True, timeout=secs + 40).stdout.decode('latin-1')
    shutil.rmtree(root, ignore_errors=True)
    rows = []
    t0 = None
    for line in out.splitlines():
        m = re.match(r'\s*(\d+) s\s+shiftlight: (.*)', line)
        if not m:
            continue
        t = int(m.group(1)); t0 = t if t0 is None else t0
        rows.append((t - t0, m.group(2)))
    return rows

fails = checks = 0
def check(ok, what):
    global fails, checks
    checks += 1
    if not ok:
        fails += 1
        print('FAIL', what)

def hud(rows):
    r = []
    for t, s in rows:
        m = re.match(r'bitmap HUD: rpm (\d+) \(engine (\d+), (\d+) ms old\) gear (\S) \(car (-?\d+)', s)
        if m:
            r.append((t, int(m.group(1)), int(m.group(3)), m.group(4), int(m.group(5))))
    return r

# 1. the engine-speed broadcast stops at 6 s and comes back at 10 s; 2. the car sends gear 0 from 13 s to 17 s
h = hud(run('0:hud,6:norpm,10:hud,13:gear0,17:hud', 20))
check(len(h) >= 15, 'enough log rows (%d)' % len(h))
for t, rpm, age, g, raw in h:
    if age > 500:
        check(rpm == 0, 't=%d: revs %d ms old still shown (%d)' % (t, age, rpm))
    if raw == 0:
        check(g == '-', 't=%d: car gear 0 shown as %s (must be unavailable)' % (t, g))
    if 5 <= raw <= 11:
        check(g == chr(ord('1') + raw - 5), 't=%d: car gear %d shown as %s' % (t, raw, g))
check(any(r[4] == 0 for r in h), 'the gear-0 phase was seen')
stale = [i for i, r in enumerate(h) if r[2] > 500]
check(len(stale) >= 2, 'the stale-rpm phase was seen')
check(stale and any(r[1] > 0 and r[2] < 300 for r in h[stale[-1] + 1:]), 'revs shown again after the broadcast returns')

# 3. tyres: the car answers FFFE (as this F80 did): the tyre screen must not appear; with readings it must
rows = run('0:stop', 14, {'SIM_TYRES': 'none'})
check(not any('tyre screen' in s for t, s in rows), 'tyre screen shown without readings')
rows = run('0:stop', 14, {'SIM_TYRES': '1'})
ty = [s for t, s in rows if 'tyre screen' in s]
check(len(ty) >= 1 and '230 232 240 180' in ty[0], 'tyre screen with the simulated readings: %s' % ty[:1])

# 4. the curve style (sport-style curve / SP_STYLE): set up with it, every picture accepted
rows = run('0:hud', 8, {'SP_STYLE': 'curve', 'SIM_PULL': '1', 'SP_TX': '1'})
check(any('style curve' in s for t, s in rows), 'the curve style was set up')
h = [s for t, s in rows if 'pictures (' in s]
m = re.search(r'(\d+) pictures \((\d+) accepted\)', h[-1]) if h else None
check(m and int(m.group(1)) >= 5 and m.group(1) == m.group(2), 'curve pictures sent and all accepted: %s' % (h[-1:]))

# 5. the temperature screen (sport-temps on / SP_TEMPS): values shown and followed; the oil-0 placeholder is "--"
rows = run('0:hud', 10, {'SP_TEMPS': '1', 'SIM_TEMPS': 'warm', 'SP_TX': '1'})
ev = [s for t, s in rows if 'temperature screen' in s]
lg = [s for t, s in rows if 'bitmap HUD: temperatures coolant' in s]
check(ev and 'NOT' not in ev[0], 'temperature screen shown: %s' % ev[:1])
vals = [int(re.search(r'coolant (-?\d+)', s).group(1)) for s in lg]
check(len(vals) >= 3 and vals[-1] > vals[0] > 0, 'coolant followed: %s' % vals)
check(not any('rpm ' in s and 'pictures' in s and 'temperatures' not in s for t, s in rows), 'no rev pictures on the temperature screen')
rows = run('0:hud', 6, {'SP_TEMPS': '1', 'SIM_TEMPS': 'zero'})
ev = [s for t, s in rows if 'temperature screen' in s]
check(ev and 'coolant 90 oil -999' in ev[0], 'oil 0 beside a warm coolant shown as unknown: %s' % ev[:1])
rows = run('0:hud', 6, {'SP_TEMPS': '1'})
ev = [s for t, s in rows if 'temperature screen' in s]
check(ev and 'coolant -999 oil -999' in ev[0], 'no temperatures: dashes: %s' % ev[:1])

# 6. a CarPlay route (librghook's file, the new RAM path of carplay-advanced 1.4.4+ and the old one): no pictures;
#    route_state 0 (a guidance app open without a route) still draws
for f in ('dev/shmem/carplaymenu-routeguidance', 'var/iap/pps/routeguidance'):
    rows = run('0:hud', 6, {}, {f: 'route_state:n:1\n'})
    check(not any('pictures (' in s for t, s in rows), 'no pictures during a CarPlay route (%s)' % f)
rows = run('0:hud', 6, {}, {'dev/shmem/carplaymenu-routeguidance': 'route_state:n:0\n'})
check(any('pictures (' in s for t, s in rows), 'route_state 0: the HUD still draws')

# 7. the shift point is the menu's (the rpm file), not a fixed 7,200: an N20 never reaches 7,200
rows = run('0:hud', 5, {'SL_DIR': '/d'}, {'d/shift-rpm': '6000\n'})
check(any('shift 6000' in s or 'shift point 6000' in s for t, s in rows), 'shift point from the menu file: %s' % [s for t, s in rows if 'shift' in s][:2])

# 8. a CarPlay route starting while we draw: our picture goes and panel 1 (the guidance frame, hidden while we draw)
#    is shown again, or a 6WA would not show CarPlay Advanced's arrow on 5/6 (car finding 2026-12-08)
import time as _t
root = tempfile.mkdtemp(); os.makedirs(root + '/d'); os.makedirs(root + '/dev/shmem')
env = dict(os.environ, SIM_CAR='1', SIM_BMP='f80', SIM_ROOT=root, SIM_SCRIPT='0:hud', SIM_ANSMS='40', SL_MODE='sport',
           SL_DIR=root + '/d', SP_LAYOUT='b', SL_SECONDS='12', SP_LOG='1', SIM_VISLOG='1', SP_TX='1')
pr = subprocess.Popen(['out/hudsim'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
_t.sleep(5)
open(root + '/dev/shmem/carplaymenu-routeguidance', 'w').write('route_state:n:1\n')
out = pr.communicate(timeout=60)[0].decode('latin-1')
shutil.rmtree(root, ignore_errors=True)
vis = re.findall(r'panel 1 visible (\d)', out)
check(vis[:1] == ['0'], 'panel 1 hidden while we draw: %s' % vis)
check(vis[-1:] == ['1'], 'panel 1 shown again for the CarPlay route: %s' % vis)
check('CarPlay route' in out or 'route' in out.lower(), 'the worker saw the route')

# 9. the band's lag behind the engine with real revs only (SIM_LAGLOG: each drawn picture against the launch profile,
#    a 6WA that takes 246 ms to draw a picture as in the car's log); and the sport-sync 2 test falling back by itself
#    when the cluster really draws (the wait doubles)
def lag_run(extra):
    root = tempfile.mkdtemp(); os.makedirs(root + '/d'); os.makedirs(root + '/dev/shmem')
    env = dict(os.environ, SIM_CAR='1', SIM_BMP='f80', SIM_ROOT=root, SIM_SCRIPT='0:hud', SIM_PULL='2000',
               SIM_LOOP='10000', SIM_ANSMS='1', SIM_DRAWMS='246', SL_MODE='sport', SL_DIR='/d', SP_LAYOUT='b', SP_TX='1',
               SL_SECONDS='24', SIM_LAGLOG='1', **extra)
    out = subprocess.run(['out/hudsim'], env=env, capture_output=True, text=True, timeout=120).stdout
    shutil.rmtree(root, ignore_errors=True)
    lags = []
    for m in re.finditer(r'shown (\d+) at (\d+) ms, engine (\d+), lag (-?\d+) ms', out):
        ph = int(m.group(2)) % 10000
        if 900 < ph < 2000 or 2600 < ph < 4100 or 4700 < ph < 7000:
            lags.append(int(m.group(4)))
    lags.sort()
    return (lags[len(lags) // 2] if lags else 9999), out
lag1, out1 = lag_run({})
check(0 < lag1 < 700, 'rising lag with real revs %d ms' % lag1)
check(re.search(r'shown (\d+) at', out1) and not re.search(r'pred', out1), 'no prediction')
lag2, out2 = lag_run({'SP_SYNCN': '2'})
check('back to waiting after every picture' in out2, 'sport-sync 2 falls back when the cluster really draws (lag %d ms)' % lag2)

print('sim scenarios: %d checks, %d failed' % (checks, fails))
sys.exit(1 if fails else 0)
