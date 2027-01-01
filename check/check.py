"""Which packages does Composer take when one of ours is added? check.py alone|projects|list <line>"""
import json, os, shutil, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
THREE = ['admin-ui', 'user', 'fieldtype-richtext']
NEXT = {'admin-ui': '6.0.0.4', 'user': '6.0.0.5', 'fieldtype-richtext': '6.0.0.4'}
def run(cmd, d):
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr
def get(url):
    try: return urllib.request.urlopen(url, timeout=30).read().decode()
    except Exception: return None
def repo(state, p):
    return {'type': 'path', 'url': f'{HERE}/{state}/{p}', 'options': {'symlink': False, 'versions': {f'se7enxweb/{p}': NEXT[p]}}}
def lock(d):
    return {x['name']: x for x in json.load(open(d + '/composer.lock'))['packages']}
def reason(out):
    return [l.strip()[:230] for l in out.splitlines() if l.strip().startswith('- ') or 'not satisfy' in l][:4]
def solve(d, require, php, stability='dev', repos=()):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    json.dump({'name': 'check/check', 'require': require, 'repositories': list(repos), 'minimum-stability': stability, 'prefer-stable': True,
        'config': {'platform': {'php': php}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
    return run(['composer', 'update', '--no-install', '--no-progress', '--ignore-platform-req=ext-*'], d)
def upstream(packages):
    return [f"{n} {x['version']}" for n, x in sorted(packages.items()) if n.startswith(('ibexa/', 'ezsystems/'))]
failed = False
def say(ok, text):
    global failed; failed |= not ok; print('PASS' if ok else 'FAIL', text, flush=True)
if sys.argv[1] == 'alone':
    for p in THREE:
        for stability in ('stable', 'dev'):
            for php in ('8.4.20', '8.5.5'):
                for state in ('old', 'new'):
                    d = f'/tmp/w/{p}-{state}-{php}-{stability}'
                    c, out = solve(d, {f'se7enxweb/{p}': NEXT[p]}, php, stability, [repo(state, p)])
                    got = upstream(lock(d)) if c == 0 else []
                    text = f"{p} {state}, PHP {php[:3]}, minimum-stability {stability}: " + ('not installable ' + str(reason(out)) if c else f'installable, from upstream: {got}')
                    if state == 'new': say(c == 0 and not got, text)
                    elif php < '8.5': say(c != 0, text)
                    else: print('INFO', text, flush=True)
        c, out = run(['composer', 'install', '--no-progress', '--no-scripts', '--ignore-platform-req=ext-*'], f'/tmp/w/{p}-new-8.4.20-stable')
        say(c == 0, f'{p} new, PHP 8.4: downloaded and installed' + ('' if c == 0 else out[-1500:]))
elif sys.argv[1] == 'projects':
    for name, ref in (('exponential-platform-dxp-starter', '2.x'), ('exponential-platform-legacy', '6.x'), ('exponential-platform-nexus', '6.x')):
        for group in [[p] for p in THREE] + [THREE]:
            d = '/tmp/w/project'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            for f in ('composer.json', 'composer.lock'):
                open(f'{d}/{f}', 'w').write(get(f'https://raw.githubusercontent.com/se7enxweb/{name}/{ref}/{f}'))
            j = json.load(open(d + '/composer.json')); r = j.get('repositories', [])
            r = list(r.values()) if isinstance(r, dict) else r
            j['repositories'] = [repo('new', p) for p in group] + r
            json.dump(j, open(d + '/composer.json', 'w'))
            before = lock(d)
            c, out = run(['composer', 'update', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'] + [f'se7enxweb/{p}' for p in group], d)
            if c: say(False, f'{name} {group}: {reason(out) or out[-900:]}'); continue
            after = lock(d)
            moved = sorted(n for n in before.keys() | after.keys() if before.get(n, {}).get('version') != after.get(n, {}).get('version'))
            say(set(moved) == {f'se7enxweb/{p}' for p in group}, f"{name}: changed " + ', '.join(f"{n} {before.get(n, {}).get('version')} -> {after.get(n, {}).get('version')}" for n in moved))
else:
    line = sys.argv[2]
    php = {'6': '8.4.20', '5': '8.3.30', '4.6': '8.3.30'}[line]
    sources = {'6': [('legacy', '6.x'), ('nexus', '6.x'), ('dxp-starter', '2.x')], '5': [('legacy', '5.x'), ('nexus', '1.3.0.x')],
        '4.6': [('nexus', '1.2.0.x')]}[line]
    ours = {}
    for n, ref in sources:
        t = get(f'https://raw.githubusercontent.com/se7enxweb/exponential-platform-{n}/{ref}/composer.lock')
        if t is None: print('INFO no lock file', n, ref); continue
        for x in json.loads(t)['packages']:
            if x['name'].startswith('se7enxweb/'): ours.setdefault(x['name'], x)
    provides = {r: n for n, x in ours.items() for r in (x.get('replace') or {})}
    print('INFO', len(ours), 'packages of ours on line', line, flush=True)
    for n, x in sorted(ours.items()):
        asks = [r for r in (x.get('require') or {}) if r in provides and not r.startswith('symfony/')]
        if not asks: continue
        v = x['version'].lstrip('v'); d = '/tmp/w/list'
        c, out = solve(d, {n: '^' + v if v[0].isdigit() else x['version']}, php)
        got = [f"{k} {y['version']} (ours: {provides[k][10:]})" for k, y in sorted(lock(d).items()) if k in provides and not k.startswith('symfony/')] if c == 0 else []
        result = 'NOT INSTALLABLE ' + str(reason(out)) if c else ('WRONG ' + ', '.join(got) if got else 'RIGHT')
        print(f'LIST {line} | {n} {x["version"]} | asks for {", ".join(asks)} | {result}', flush=True)
sys.exit(1 if failed else 0)
