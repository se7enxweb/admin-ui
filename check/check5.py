"""Lines 5 and 4.6: our packages added alone, and the lock files of complete projects. check5.py alone|projects 5|4.6"""
import json, os, shutil, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
# package: folder, next version, constraint, packages whose new state it needs
LINES = {
 '5': {
  'ezplatform-xmltext-fieldtype': ('ezplatform-xmltext-fieldtype@5.x', '5.x-dev', '5.x-dev', []),
  'legacy-bridge': ('LegacyBridge@5.x', '5.0.19', '5.0.19', ['ezplatform-xmltext-fieldtype']),
  'richtext-datatype-bundle': ('NetgenRichTextDataTypeBundle@5.x', '5.0.3', '5.0.3', ['legacy-bridge', 'ezplatform-xmltext-fieldtype'])},
 '4.6': {
  'metadata-bundle': ('metadata-bundle@4.0.x', '4.0.2', '4.0.2', []),
  'layouts-ibexa': ('layouts-ibexa@1.4', '1.4.12', '1.4.12', []),
  'admin-ui-bundle': ('NetgenAdminUIBundle@4.x', '4.0.4', '4.0.4', []),
  'richtext-datatype-bundle': ('NetgenRichTextDataTypeBundle@2.x', '2.1.2', '2.1.2', []),
  'ibexa-search-extra': ('ibexa-search-extra@3.6.x', '3.6.5', '3.6.5', []),
  'information-collection-bundle': ('NetgenInformationCollectionBundle@3.x', '3.0.2', '3.0.2', []),
  'site-legacy-bundle': ('site-legacy-bundle@2.0.0-p', '2.0.0-p4', '2.0.0-p4', ['metadata-bundle', 'information-collection-bundle'])}}
PROJECTS = {'5': [('exponential-platform-legacy', '5.x'), ('exponential-platform-nexus', '1.3.0.x')], '4.6': [('exponential-platform-nexus', '1.2.0.x')]}
PHPS = {'5': ('8.3.30', '8.5.5'), '4.6': ('8.3.30', '8.1.33')}
mode, line = sys.argv[1:3]
L = LINES[line]
def run(cmd, d):
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr
def repo(state, p):
    f, v, _, _ = L[p]
    return {'type': 'path', 'url': f'{HERE}/{state}5/{f}', 'options': {'symlink': False, 'versions': {f'se7enxweb/{p}': v}}}
def lock(d):
    return {x['name']: x for k in ('packages', 'packages-dev') for x in json.load(open(d + '/composer.lock')).get(k) or []}
def reason(out):
    return [l.strip()[:260] for l in out.splitlines() if l.strip().startswith('- ') or 'not satisfy' in l][:5]
def solve(d, p, state, php, stability):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    repos = [repo(state, q) for q in [p] + (L[p][3] if state == 'new' else [])]
    json.dump({'name': 'check/check', 'require': {f'se7enxweb/{p}': L[p][2]}, 'repositories': repos, 'minimum-stability': stability, 'prefer-stable': True,
        'config': {'platform': {'php': php}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
    return run(['composer', 'update', '--no-install', '--no-progress', '--ignore-platform-req=ext-*'], d)
def upstream(ps):
    ours = {r for n, x in ps.items() if n.startswith('se7enxweb/') for r in x.get('replace') or {}}
    return [f"{n} {x['version']}" for n, x in sorted(ps.items()) if n.startswith(('ibexa/', 'ezsystems/')) or n in ours]
failed = False
def say(ok, text):
    global failed; failed |= not ok; print('PASS' if ok else 'FAIL', text, flush=True)
if mode == 'alone':
    for p in [p for p in L if p in os.environ.get('ONLY', p).split(',')]:
        for stability in ('dev', 'stable'):
            for php in PHPS[line]:
                for state in ('old', 'new'):
                    d = f'/tmp/w/{p}-{state}-{php}-{stability}'
                    c, out = solve(d, p, state, php, stability)
                    got = upstream(lock(d)) if c == 0 else []
                    text = f"{p} {state}, PHP {php[:3]}, minimum-stability {stability}: " + ('not installable ' + str(reason(out)) if c else f'installable, from upstream: {got}')
                    if stability == 'dev' and php == '8.3.30': say((c == 0 and not got) if state == 'new' else bool(c or got), text)
                    else: print('INFO', text, flush=True)
                    if state == 'new' and c == 0: print('     others:', ', '.join(f"{n} {x['version']}" for n, x in sorted(lock(d).items()) if n.startswith(('netgen/', 'lolautruche/', 'se7enxweb/exponential-platform-dxp-core'))), flush=True)
        c, out = run(['composer', 'install', '--no-progress', '--no-scripts', '--ignore-platform-req=ext-*'], f'/tmp/w/{p}-new-8.3.30-dev')
        say(c == 0, f'{p} new, PHP 8.3: downloaded and installed' + ('' if c == 0 else out[-1500:]))
else:
    for name, ref in PROJECTS[line]:
        text = {f: urllib.request.urlopen(f'https://raw.githubusercontent.com/se7enxweb/{name}/{ref}/{f}', timeout=30).read().decode() for f in ('composer.json', 'composer.lock')}
        have = {x['name'] for x in json.loads(text['composer.lock'])['packages']}
        mine = [p for p in L if f'se7enxweb/{p}' in have]
        print('INFO', name, ref, 'contains', mine, flush=True)
        d = '/tmp/w/today'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for f in text: open(f'{d}/{f}', 'w').write(text[f])
        c, out = run(['composer', 'install', '--dry-run', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'], d)
        say(c == 0 and open(f'{d}/composer.lock').read() == text['composer.lock'], f'{name} {ref}: composer install from the lock file of today, ' + ' | '.join(l.strip() for l in out.splitlines() if 'Package operations' in l or 'xmltext' in l or 'lock file' in l) + ('' if c == 0 else out[-900:]))
        for group in [[p] for p in mine] + [mine]:
            d = '/tmp/w/project'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            for f in text: open(f'{d}/{f}', 'w').write(text[f])
            j = json.load(open(d + '/composer.json')); r = j.get('repositories', [])
            r = list(r.values()) if isinstance(r, dict) else r
            j['repositories'] = [repo('new', p) for p in group] + r
            # Nexus 1.2 asks for one exact version of this package, so its composer.json has to name the next one
            if 'site-legacy-bundle' in group: j['require']['se7enxweb/site-legacy-bundle'] = L['site-legacy-bundle'][1]
            json.dump(j, open(d + '/composer.json', 'w'))
            before = lock(d)
            c, out = run(['composer', 'update', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'] + [f'se7enxweb/{p}' for p in group], d)
            if c: say(False, f'{name} {ref} {group}: {reason(out) or out[-900:]}'); continue
            after = lock(d)
            key = lambda x: (x.get('version'), (x.get('source') or x.get('dist') or {}).get('reference'))
            moved = sorted(n for n in before.keys() | after.keys() if key(before.get(n, {})) != key(after.get(n, {})))
            say(set(moved) == {f'se7enxweb/{p}' for p in group} and not upstream(after), f"{name} {ref}: changed " + ', '.join(f"{n} {before.get(n, {}).get('version')} -> {after.get(n, {}).get('version')}" for n in moved) + f'; from upstream: {upstream(after)}')
sys.exit(failed)
