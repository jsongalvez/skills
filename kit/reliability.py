#!/usr/bin/env python3
"""Derive reliability from project records, kit checks, and git; no hand-kept totals."""
import argparse
import ast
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

def plants(rows):
    manifest = json.loads((KIT / 'kit/tests/plants.json').read_text())
    verdict = {}
    for name, rel in manifest.items():
        row = next((r for r in rows if r[0] == name), None)
        path = (KIT / rel).resolve()
        if not row or not path.is_relative_to(KIT) or not path.is_file():
            verdict[name] = False
            continue
        with tempfile.TemporaryDirectory(prefix='sl4-plant-') as tmp:
            copy = Path(tmp) / 'kit'
            shutil.copytree(KIT, copy, symlinks=True, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            try:
                command = [sys.executable, str(copy / 'kit' / row[1]), *row[2]]
                baseline = subprocess.run(command, cwd=copy, capture_output=True, timeout=60).returncode
                applied = baseline == 0 and subprocess.run(['git', 'apply', str(path)], cwd=copy, capture_output=True, timeout=30).returncode == 0
                if applied:
                    proc = subprocess.run([sys.executable, str(copy / 'kit' / row[1]), *row[2]], cwd=copy, capture_output=True, timeout=60)
                    verdict[name] = proc.returncode != 0
                else:
                    verdict[name] = False
            except (OSError, subprocess.TimeoutExpired):
                verdict[name] = False
    return verdict

def metrics(mt):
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
    verdict = plants(rows)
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
    profile = mt.parent / 'profile'
    view = profile / 'view.json'
    memory = mt.parent / 'pi-optchat/src/core/memory.ts'
    budget = (0, 0)
    if view.is_file() and memory.is_file() and (profile / 'tree').is_dir():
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
    p.add_argument('--project', type=Path, default=Path.cwd())
    p.add_argument('--check', action='store_true')
    p.add_argument('--write', action='store_true')
    p.add_argument('--verify', action='store_true')
    p.add_argument('--selftest-plants', action='store_true')
    p.add_argument('--metric', choices=KEYS)
    args = p.parse_args()
    if args.selftest_plants:
        bad = [k for k,v in plants(checks()).items() if not v]
        if bad: print('ineffective plants: ' + ', '.join(bad)); return 1
        print('all listed plants effective'); return 0
    mt = args.project.resolve()
    nums = metrics(mt)
    lines = []
    for key, (num, den) in zip(KEYS, nums):
        value = f'{num}/{den}' if den else 'undefined (no data: ' + ('session view not recorded' if key == 'context_budget' else 'zero denominator') + ')'
        cmd = f'python3 ../skills/kit/reliability.py --metric {key}'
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
