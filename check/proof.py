"""proof.py information-collection|richtext-5|template-7.4|template-8.0|template-8.1
Packages installed from exactly the commits of the pull requests. Ends red at the first thing that is not as expected."""
import json, os, shutil, subprocess, sys, urllib.request
HEADS = {  # package: repository, commit, version it stands for
 'information-collection-bundle': ('NetgenInformationCollectionBundle', 'b67b6fd3da158db3d16553a498f9a29df4713ff0', '3.0.2'),
 'richtext-datatype-bundle': ('NetgenRichTextDataTypeBundle', '4f7a0a0c69cc9037b63e23a49d5514702f2ef6b0', '5.0.3'),
 'site-bundle': ('site-bundle', 'da370607f5cb1ecfbf809fad6920810de82a6c03', '3.4.0.1'),
 'tagsbundle': ('TagsBundle', 'fef6eff95bea064b08ef1b3e3925de19397130d9', '5.3.5'),
 'legacy-bridge': ('LegacyBridge', '029c708427810c6f361df9c63baf96d5a3e536aa', '5.0.19')}
part = sys.argv[1]
if part == 'richtext-2':
    HEADS['richtext-datatype-bundle'] = ('NetgenRichTextDataTypeBundle', '698a1dd84c4f269ec33dbe7f753a94b7f202fe50', '2.1.2')
def run(cmd, d):
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr
def fresh(d):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
def head(p):
    r, sha, v = HEADS[p]; d = f'/tmp/heads/{p}'
    if not os.path.isdir(d):
        os.makedirs(d)
        for c in (['git', 'init', '-q'], ['git', 'fetch', '-q', '--depth', '1', f'https://github.com/se7enxweb/{r}.git', sha], ['git', 'checkout', '-q', 'FETCH_HEAD']):
            subprocess.run(c, cwd=d, check=True)
        got = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=d, capture_output=True, text=True).stdout.strip()
        assert got == sha; print('     ', p, 'from commit', got, flush=True)
    return {'type': 'path', 'url': d, 'options': {'symlink': False, 'versions': {f'se7enxweb/{p}': v}}}
def lock(d):
    return {x['name']: x for k in ('packages', 'packages-dev') for x in json.load(open(d + '/composer.lock')).get(k) or []}
def upstream(ps):
    ours = {r for n, x in ps.items() if n.startswith('se7enxweb/') for r in x.get('replace') or {}}
    return [f"{n} {x['version']}" for n, x in sorted(ps.items()) if n.startswith(('ibexa/', 'ezsystems/')) or n in ours]
failed = False
def say(ok, text):
    global failed; failed |= not ok; print('PASS' if ok else 'FAIL', text, flush=True)
def alone(p, others, stabilities):
    for s in stabilities:
        d = fresh(f'/tmp/w/{s}')
        json.dump({'name': 'check/check', 'require': {f'se7enxweb/{p}': HEADS[p][2]}, 'repositories': [head(q) for q in [p] + others], 'minimum-stability': s, 'prefer-stable': True,
            'config': {'platform': {'php': '8.3.30'}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
        c, out = run(['composer', 'update', '--no-progress', '--no-scripts', '--ignore-platform-req=ext-*'], d)
        say(c == 0 and not upstream(lock(d)), f'{p} added alone on PHP 8.3, minimum-stability {s}: ' + (out[-1500:] if c else f'installed, from upstream: {upstream(lock(d))}'))
def locked(p, name, ref, others=()):
    d = fresh('/tmp/w/lock')
    for f in ('composer.json', 'composer.lock'):
        open(f'{d}/{f}', 'w').write(urllib.request.urlopen(f'https://raw.githubusercontent.com/se7enxweb/{name}/{ref}/{f}', timeout=30).read().decode())
    j = json.load(open(d + '/composer.json')); r = j.get('repositories', []); r = list(r.values()) if isinstance(r, dict) else r
    j['repositories'] = [head(p)] + r; json.dump(j, open(d + '/composer.json', 'w')); before = lock(d)
    c, out = run(['composer', 'update', f'se7enxweb/{p}', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'], d)
    if c: say(False, f'{name} {ref}: {out[-1500:]}'); return
    after = lock(d); key = lambda x: (x.get('version'), (x.get('source') or x.get('dist') or {}).get('reference'))
    moved = [n for n in sorted(before.keys() | after.keys()) if key(before.get(n, {})) != key(after.get(n, {}))]
    say(moved == [f'se7enxweb/{p}'], f"{name} {ref}, lock file: changed " + ', '.join(f"{n} {before.get(n, {}).get('version')} -> {after.get(n, {}).get('version')}" for n in moved))
if part == 'information-collection':
    alone('information-collection-bundle', [], ('stable', 'dev')); locked('information-collection-bundle', 'exponential-platform-nexus', '1.2.0.x')
elif part == 'richtext-5':
    alone('richtext-datatype-bundle', ['legacy-bridge'], ('dev',)); locked('richtext-datatype-bundle', 'exponential-platform-legacy', '5.x')
elif part == 'richtext-2':
    alone('richtext-datatype-bundle', [], ('stable', 'dev')); locked('richtext-datatype-bundle', 'exponential-platform-nexus', '1.2.0.x')
elif part == 'site-bundle':
    # Composer may still choose every published version, so its own choice shows
    offer = {**head('site-bundle'), 'canonical': False}; N = 'se7enxweb/site-bundle'
    flags = ['--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*']
    def project(d, php, require, repos):
        json.dump({'name': 'check/check', 'require': require, 'repositories': repos, 'config': {'platform': {'php': php}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
    def have(d): return lock(d)[N]['version'], upstream(lock(d))
    tags = head('tagsbundle')
    for php in ('8.2.30', '8.3.30', '8.4.16', '8.5.1'):
        d = fresh('/tmp/w/new'); project(d, php, {N: '^3.0'}, [offer, tags])
        code, out = run(['composer', 'update', '--no-install'] + flags, d)
        say(code == 0 and have(d) == ('3.4.0.1', []), f'new project, ^3.0, PHP {php}, tags bundle from branch 5.3: ' + (out[-900:] if code else str(have(d))))
    for cmd in ([N], [N, '-w'], [N, '-W'], []):
        d = fresh('/tmp/w/old'); project(d, '8.3.30', {N: '^3.0'}, [])
        code, out = run(['composer', 'update', '--no-install'] + flags, d); assert code == 0, out[-1500:]
        before = lock(d); assert before[N]['version'] == '3.4.0'
        project(d, '8.3.30', {N: '^3.0'}, [offer])
        code, out = run(['composer', 'update'] + cmd + ['--no-install'] + flags, d)
        after = lock(d); text = f'installed with 3.4.0, then composer update {" ".join(cmd)}: '
        text += ('refused ' + out[-1200:]) if code else f'{have(d)}\n        gone {sorted(before.keys() - after.keys())}\n        new {sorted(after.keys() - before.keys())}'
        # the released tags bundle v5.3.4 still asks for ibexa/solr
        if '-W' in cmd or not cmd: say(code == 0 and have(d)[0] == '3.4.0.1' and all(x.startswith('ibexa/solr ') for x in have(d)[1]), text)
        else: print('     ', text, flush=True)
elif part == 'site-bundle-5.1':
    HEADS['site-bundle'] = ('site-bundle', '1a5ec66ac0d5fd1b593561f74871c0aefed7f15a', '5.1.4'); N = 'se7enxweb/site-bundle'
    for php in ('8.4.16', '8.5.1'):
        d = fresh('/tmp/w/new')
        json.dump({'name': 'check/check', 'require': {N: '5.1.4'}, 'repositories': [head('site-bundle')], 'config': {'platform': {'php': php}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
        code, out = run(['composer', 'update', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'], d)
        say(code == 0 and '/content-forms' not in ' '.join(upstream(lock(d))), f'site-bundle 5.1.4 added alone on PHP {php}: ' + (out[-1500:] if code else f'installable, from upstream: {upstream(lock(d))}'))
else:
    php = {'7.4': '7.4.33', '8.0': '8.0.30', '8.1': '8.1.33'}[part.split('-')[1]]
    text = urllib.request.urlopen('https://raw.githubusercontent.com/se7enxweb/exponential-platform-legacy/4.6.x/composer.json', timeout=30).read().decode(); got = {}
    for state in ('today', 'changed'):
        d = fresh('/tmp/w/template'); j = json.loads(text); j.setdefault('config', {})['platform'] = {'php': php}
        if state == 'changed': j['repositories'] = [head('information-collection-bundle')]
        json.dump(j, open(d + '/composer.json', 'w'))
        c, out = run(['composer', 'update', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'], d)
        if c: say(False, f'Legacy 4.6.x template on PHP {php}, {state}: not installable {out[-2500:]}'); continue
        got[state] = {n: x['version'] for n, x in lock(d).items()}
        print('      ', state, {n: v for n, v in got[state].items() if 'information-collection' in n or 'layouts-ibexa' in n or 'admin-ui' in n or n.endswith(('/jwt', 'email-validator', 'metadata-bundle'))}, len(got[state]), 'packages', flush=True)
    if len(got) == 2:
        a, b = got['today'], got['changed']; diff = {n: (a.get(n), b.get(n)) for n in sorted(a.keys() | b.keys()) if a.get(n) != b.get(n)}
        say(set(diff) == {'se7enxweb/information-collection-bundle'}, f'Legacy 4.6.x template on PHP {php}: installable before and after, only this differs: {diff}')
sys.exit(failed)
