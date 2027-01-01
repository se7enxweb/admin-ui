"""more.py template|bundle : the Legacy 4.6.x template on old PHP versions; why site-legacy-bundle alone still gets other packages"""
import json, os, shutil, sys, urllib.request
part = sys.argv[1]; sys.argv = ['x', 'none', '4.6']
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check5.py')).read().split("failed = False")[0]
exec(src)
def tell(head, c, out, d):
    if c: print(head, 'NOT INSTALLABLE', *reason(out) or [out[-1500:]], sep='\n    ', flush=True); return
    p = lock(d); show = ('se7enxweb/richtext-datatype-bundle', 'se7enxweb/fieldtype-richtext', 'se7enxweb/jwt', 'lcobucci/jwt', 'se7enxweb/site-bundle', 'se7enxweb/information-collection-bundle', 'se7enxweb/exponential-platform-dxp-core', 'se7enxweb/site-legacy-bundle', 'se7enxweb/metadata-bundle', 'se7enxweb/layouts-ibexa', 'netgen/layouts-ibexa')
    print(head, 'installable;', ', '.join(f"{n} {p[n]['version']}" for n in show if n in p), '| from upstream:', upstream(p), flush=True)
    return {n: x['version'] for n, x in p.items()}
def fresh(d):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
if part == 'template':
    text = urllib.request.urlopen('https://raw.githubusercontent.com/se7enxweb/exponential-platform-legacy/4.6.x/composer.json').read().decode()
    for php in ('7.4.33', '8.0.30', '8.1.33', '8.2.30', '8.3.30'):
        got = []
        for state in ('old', 'new'):
            d = fresh('/tmp/w/t'); j = json.loads(text)
            j['repositories'] = [repo(state, 'richtext-datatype-bundle')]; j.setdefault('config', {})['platform'] = {'php': php}
            json.dump(j, open(d + '/composer.json', 'w'))
            c, out = run(['composer', 'update', '--no-install', '--no-scripts', '--no-plugins', '--no-progress', '--ignore-platform-req=ext-*'], d)
            got.append(tell(f'Legacy 4.6.x, PHP {php}, richtext-datatype-bundle {state}:', c, out, d))
        if all(got): print('  PASS the same packages' if got[0] == got[1] else '  DIFFERENT ' + str({n: (got[0].get(n), got[1].get(n)) for n in got[0].keys() | got[1].keys() if got[0].get(n) != got[1].get(n)}), flush=True)
else:
    for extra in ({}, {'se7enxweb/site-bundle': '3.0.8'}, {'se7enxweb/site-bundle': '^3.3.9'}):
        d = fresh('/tmp/w/b')
        json.dump({'name': 'check/check', 'require': {'se7enxweb/site-legacy-bundle': '2.0.0-p4', **extra}, 'repositories': [repo('new', p) for p in ('site-legacy-bundle', 'metadata-bundle', 'information-collection-bundle')],
            'minimum-stability': 'dev', 'prefer-stable': True, 'config': {'platform': {'php': '8.3.30'}, 'allow-plugins': False}}, open(d + '/composer.json', 'w'))
        c, out = run(['composer', 'update', '--no-install', '--no-progress', '--ignore-platform-req=ext-*'], d)
        tell(f'site-legacy-bundle 2.0.0-p with {extra}:', c, out, d)
        if c: print(out[-5000:], flush=True)
