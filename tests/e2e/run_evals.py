#!/usr/bin/env python3
"""Run evals from evals/evals.json against the installed skill through Claude Code or Codex.

Usage:
    run_evals.py OUT_DIR ID [ID ...] [--runner claude|codex] [--parallel N] [--timeout SECONDS]

The default Claude runner starts in an empty working directory:

    claude -p "<prompt>" --output-format stream-json --verbose --strict-mcp-config
           --allowedTools Skill,Read,Glob,Grep --disallowedTools Bash,Edit,Write

--strict-mcp-config with no config loads NO MCP servers, so an eval can never reach a Roblox Studio
you have open; only read tools are allowed, so it cannot change files. It records whether the skill
was invoked, which reference files were read, the final answer, and the cost, in OUT_DIR/<id>.json,
and prints a table. Grading the answer against the eval's `notes` is a judgement call and is left to
the reader (or another model); trigger accuracy is checked here.
"""
import argparse, concurrent.futures, json, os, subprocess, sys, tempfile
from pathlib import Path

import codex_eval

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.join(HERE, '..', '..', 'evals', 'evals.json')
SKILL = 'roblox-dev-skill'


def run_one(ev, out_dir, timeout, runner="claude"):
    cmd = ['claude', '-p', ev['prompt'], '--output-format', 'stream-json', '--verbose',
           '--strict-mcp-config', '--allowedTools', 'Skill,Read,Glob,Grep',
           '--disallowedTools', 'Bash,Edit,Write']
    rec = dict(runner=runner, id=ev['id'], prompt=ev['prompt'], should_trigger=ev.get('should_trigger', True),
               expected_references=ev.get('expected_references', []), notes=ev.get('notes', ''),
               triggered=False, references_read=[], answer='', cost_usd=None, error=None)
    try:
        if runner == 'codex':
            skill = Path.home() / '.agents' / 'skills' / SKILL
            proc = codex_eval.run(ev['prompt'], skill, timeout)
            codex_eval.evaluate((json.loads(l) for l in proc.stdout.splitlines() if l.strip()), skill, rec)
        else:
            with tempfile.TemporaryDirectory(prefix='skill-eval-') as work:
                proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout)
        for line in (proc.stdout.splitlines() if runner == 'claude' else []):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get('type') == 'assistant':
                for block in e.get('message', {}).get('content', []):
                    if block.get('type') != 'tool_use':
                        continue
                    inp = block.get('input', {})
                    if block.get('name') == 'Skill' and SKILL in str(inp.get('skill', '')):
                        rec['triggered'] = True
                    if block.get('name') == 'Read':
                        path = str(inp.get('file_path', ''))
                        if '/references/' in path:
                            rec['references_read'].append(os.path.basename(path))
            elif e.get('type') == 'result':
                rec['answer'] = e.get('result') or ''
                rec['cost_usd'] = e.get('total_cost_usd')
                if e.get('is_error'):
                    rec['error'] = rec['answer'][:200] or 'agent reported an error'
        if proc.returncode or not rec['answer'].strip():
            rec['error'] = rec['error'] or (proc.stderr or '')[-500:] or f'no valid result (exit {proc.returncode})'
        # A usage limit arrives as an ordinary "answer" and exit code. It measured nothing: say so, or it
        # reads as a skill that failed to trigger (2026-11-07: 11 evals that never ran showed as BAD).
        if 'hit your session limit' in rec['answer'] or 'usage limit' in rec['answer'][:200]:
            rec['error'] = rec['answer'][:200]
    except (ValueError, OSError) as exc:
        rec['error'] = str(exc)[:200]
    except subprocess.TimeoutExpired:
        rec['error'] = f'timeout after {timeout}s'
    with open(os.path.join(out_dir, f'{ev["id"]}.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
    return rec


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out_dir')
    parser.add_argument('ids', nargs='+', type=int)
    parser.add_argument('--runner', choices=['claude', 'codex'], default='claude')
    parser.add_argument('--parallel', type=int, default=3)
    parser.add_argument('--timeout', type=int, default=600)
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    out_dir, ids = args.out_dir, set(args.ids)
    parallel, timeout = args.parallel, args.timeout
    os.makedirs(out_dir, exist_ok=True)
    with open(EVALS, encoding='utf-8') as f:
        evals = [e for e in json.load(f)['evals'] if e['id'] in ids]
    if not evals or len(evals) != len(ids) or {e['id'] for e in evals} != ids:
        # A run of nothing must not look like a pass (an unsplit "3 5 8" argument once did exactly that).
        sys.exit(f'requested ids {sorted(ids)} matched {len(evals)} evals: nothing was measured')
    with concurrent.futures.ThreadPoolExecutor(parallel) as pool:
        results = list(pool.map(lambda e: run_one(e, out_dir, timeout, args.runner), evals))
    total = 0.0
    print(f'{"id":>3}  {"trigger":<16} {"refs read":<55} cost')
    for r in sorted(results, key=lambda r: r['id']):
        ok = r['triggered'] == r['should_trigger']
        trig = 'NOT MEASURED' if r['error'] else ('ok ' if ok else 'BAD ') + ('triggered' if r['triggered'] else 'not triggered')
        refs = ','.join(sorted(set(r['references_read'])))[:55]
        total += r['cost_usd'] or 0
        cost = f"{r['cost_usd']:.2f}" if r['cost_usd'] is not None else 'n/a'
        print(f'{r["id"]:>3}  {trig:<16} {refs:<55} {cost}' + (f'  ERROR {r["error"][:60]}' if r['error'] else ''))
    if args.runner == 'claude':
        print(f'total cost ${total:.2f}')
    print(f'answers in {out_dir}/<id>.json')
    return 0 if all(r['triggered'] == r['should_trigger'] and not r['error'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
