#!/usr/bin/env python3
"""Derive reliability from project records, kit checks, and git; no hand-kept totals."""
import argparse
import ast
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent.parent

def checks():
    tree = ast.parse((KIT / 'kit/ci.py').read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CHECKS' for t in n.targets))

RESULTS = KIT / 'kit/tests/plant-results.json'

def fingerprint(row, entry, mt):
    h = hashlib.sha256()
    h.update(json.dumps(row, sort_keys=True).encode())
    for path in (KIT / 'kit' / row[1], (KIT if entry['repo'] == 'kit' else mt) / entry['diff']):
        h.update(path.read_bytes())
    return h.hexdigest()

def plants(rows, mt):
    manifest = json.loads((KIT / 'kit/tests/plants.json').read_text())
    saved = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    verdict = {}
    for row in rows:
        name = row[0]
        if name not in manifest:
            continue
        try:
            result = saved[name]
            if result['hash'] != fingerprint(row, manifest[name], mt):
                raise ValueError('content changed')
            verdict[name] = result['effective']
        except (KeyError, OSError, TypeError, ValueError):
            raise ValueError(f'{name}: stale plant result; rerun --selftest-plants')
    return verdict

def selftest(rows, mt, profile, pi):
    manifest = json.loads((KIT / 'kit/tests/plants.json').read_text())
    results = {}
    for name, entry in manifest.items():
        row = next((r for r in rows if r[0] == name), None)
        try:
            if row is None or entry['repo'] not in ('kit', 'mt'):
                raise ValueError('invalid check or target repo')
            base = KIT if entry['repo'] == 'kit' else mt
            diff = (base / entry['diff']).resolve()
            if not diff.is_relative_to(base) or not diff.is_file():
                raise ValueError('invalid diff path')
            with tempfile.TemporaryDirectory(prefix='sl4-plant-') as td:
                root = Path(td)
                kit, project = root / 'skills', root / mt.name
                for source, target in ((KIT, kit), (mt, project), (profile, root / 'profile'), (pi, root / 'pi-optchat')):
                    subprocess.run(['git', 'clone', '--quiet', str(source), str(target)], check=True, capture_output=True, timeout=60)
                target = kit if entry['repo'] == 'kit' else project
                if name in ('design-ledger', 'design-tags'):
                    fixture = project / 'plant/design.md'
                    fixture.parent.mkdir(parents=True, exist_ok=True)
                    fixture.write_bytes((kit / 'kit/tests/plant-design.txt').read_bytes())
                    subprocess.run(['git', 'add', 'plant/design.md'], cwd=project, check=True, capture_output=True)
                def ci():
                    p = subprocess.run([sys.executable, str(kit / 'kit/ci.py'), '--profile', 'commit', '--root', str(target), '--lead-profile', str(root / 'profile'), '--pi', str(root / 'pi-optchat')], cwd=target, capture_output=True, text=True, timeout=300)
                    match = re.search(r'^' + re.escape(name) + r': (\d+) subject\(s\), (\d+) failed$', p.stdout, re.M)
                    if not match:
                        raise ValueError(f'CI did not report check: {p.stdout[-500:]} {p.stderr[-500:]}')
                    return tuple(map(int, match.groups()))
                baseline = ci()
                if baseline[0] < 1 or baseline[1]:
                    raise ValueError(f'baseline {baseline[0]}/{baseline[1]}')
                subprocess.run(['git', 'apply', str(diff)], cwd=target, check=True, capture_output=True, timeout=30)
                subprocess.run(['git', 'add', '-A'], cwd=target, check=True, capture_output=True, timeout=30)
                planted = ci()
                if planted[1] < 1:
                    raise ValueError(f'planted {planted[0]}/{planted[1]}')
                results[name] = {'hash': fingerprint(row, entry, mt), 'effective': True, 'baseline': baseline, 'planted': planted}
                print(f'{name}: baseline {baseline[0]}/{baseline[1]}, planted {planted[0]}/{planted[1]}')
        except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as exc:
            print(f'{name}: {exc}')
            if row is not None:
                try: results[name] = {'hash': fingerprint(row, entry, mt), 'effective': False, 'error': str(exc)}
                except (KeyError, OSError, TypeError): pass
    RESULTS.write_text(json.dumps(results, indent=2) + '\n')
    return len(results) == len(manifest) and all(r['effective'] for r in results.values())

def metrics(mt, profile, pi):
    rows = checks()
    catches = [json.loads(p.read_text()) for p in sorted((mt / 'records').glob('catch-*.json'))]
    fixed = [c for c in catches if c.get('status') == 'fixed']
    scripts = {'kit/' + r[1] for r in rows}
    rules = {r['id'] for r in json.loads((KIT / 'kit/rules.json').read_text())['rules'] if (KIT / 'kit/cases' / (r['id'] + '.md')).is_file()}
    en = sum(c.get('mechanism') in scripts for c in fixed)
    ca = sum(c.get('mechanism') in rules for c in fixed)
    rep = repden = judged = judden = 0
    for c in catches:
        prior = [p for p in catches if p.get('cause') and p.get('cause') == c.get('cause') and p.get('date', '') < c.get('date', '')]
        is_judged = any(p.get('fix_live') and not p.get('fix_event') for p in prior)
        if prior:
            judden += 1
            if is_judged: judged += 1
        events = [p['fix_event'] for p in prior if p.get('fix_event')]
        if events:
            repden += 1
            for event in events:
                if is_judged: break
                if event['date'] >= c['date']: continue
                if event.get('revert'):
                    repo = (mt.parent / event['repo']).resolve()
                    if not repo.is_relative_to(mt.parent.resolve()): raise ValueError('event repository escapes build')
                    date = subprocess.run(['git', '-C', str(repo), 'show', '-s', '--format=%cI', event['revert']], capture_output=True, text=True, check=True).stdout[:10]
                    if date < c['date']: continue
                rep += 1
                break
    verdict = plants(rows, mt)
    log = KIT / '.kit/runs.jsonl'
    runs = [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else []
    streak = {}
    for run in runs:
        for r in run.get('checks', []):
            name = r.get('check')
            if r.get('failed'): streak[name] = 0
            elif not run.get('kit_dirty') and r.get('files'): streak[name] = streak.get(name, 0) + 1
    wrong = mt / 'records/confident-wrong.jsonl'
    entries = [json.loads(x) for x in wrong.read_text().splitlines() if x.strip()] if wrong.exists() else []
    recorded = [r for r in entries if 'retires' not in r]
    retired = {r['retires'] for r in entries if 'retires' in r} & {r['id'] for r in recorded}
    # Reconstruct the saved view as Memory.render() does, using the saved nodes.
    view = profile / 'view.json'
    memory = pi / 'src/core/memory.ts'
    if not view.is_file() or not memory.is_file() or not (profile / 'tree').is_dir():
        raise ValueError('missing required profile view/tree or pi memory.ts')
    if True:
        cap_match = re.search(r'export const VIEW = ([0-9_]+);', memory.read_text())
        if not cap_match: raise ValueError('cannot derive view limit from memory.ts')
        cap = int(cap_match.group(1).replace('_', ''))
        nodes = {}
        for file in sorted((profile / 'tree').glob('*.jsonl')):
            for line in file.read_text().splitlines():
                if line.strip():
                    node = json.loads(line)
                    nodes[(node['l'], node['i'])] = node['text']
        parts = json.loads(view.read_text())['parts']
        rendered = []
        for level, index in parts:
            text = re.sub(r'[\r\n]+', ' ', nodes.get((level, index), '(not summarized yet: zoom it)'))
            rendered.append(f'{index * 2 ** level}+{2 ** level}|{text}')
        size = len(('<chat>\n' + '\n'.join(rendered) + '\n</chat>').encode('utf-8'))
        budget = (size, cap)
    return [(en,len(fixed)), (ca,len(fixed)), (rep,repden), (judged,judden), (sum(verdict.values()),len(rows)), (max(streak.values(), default=0),len(runs)), budget, (len(retired),len(recorded))]

KEYS = ('follow_through_enforced','follow_through_carried','repeat_share','repeat_judged','check_inventory','always_green','context_budget','confident_wrong')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--lead-profile', type=Path)
    p.add_argument('--pi', type=Path)
    p.add_argument('--project', type=Path, default=Path.cwd())
    p.add_argument('--check', action='store_true')
    p.add_argument('--write', action='store_true')
    p.add_argument('--verify', action='store_true')
    p.add_argument('--selftest-plants', action='store_true')
    p.add_argument('--metric', choices=KEYS)
    args = p.parse_args()
    for name in ('lead_profile', 'pi'):
        path = getattr(args, name)
        if path is None or not path.is_dir():
            print('missing or nonexistent --' + name.replace('_', '-')); return 1
    if args.selftest_plants:
        return 0 if selftest(checks(), (args.project if args.project != Path.cwd() else KIT.parent / 'Literary-MT-Research').resolve(), args.lead_profile.resolve(), args.pi.resolve()) else 1
    mt = args.project.resolve()
    try:
        nums = metrics(mt, args.lead_profile.resolve(), args.pi.resolve())
    except ValueError as exc:
        print(exc); return 1
    lines = []
    for key, (num, den) in zip(KEYS, nums):
        value = f'{num}/{den}' if den else 'undefined (no data: ' + 'zero denominator' + ')'
        cmd = f'python3 ../skills/kit/reliability.py --lead-profile \"$LEAD_PROFILE\" --pi \"$PI\" --metric {key}'
        lines.append(f'{key}: {value} cmd: {cmd}')
    if args.metric:
        print(lines[KEYS.index(args.metric)]); return 0
    text = '# Reliability (derived; do not edit)\n\n' + '\n'.join(lines) + '\n'
    if args.write: (mt / 'RELIABILITY.md').write_text(text)
    elif args.verify:
        if not (mt / 'RELIABILITY.md').is_file() or (mt / 'RELIABILITY.md').read_text() != text:
            print('FAIL reliability: RELIABILITY.md stale; run reliability.py --write'); return 1
        print('PASS reliability: RELIABILITY.md current')
    else: print('\n'.join(lines))
    return 0

if __name__ == '__main__':
    sys.exit(main())
