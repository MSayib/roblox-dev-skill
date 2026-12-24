"""Isolated Codex CLI skill-discovery probe for run_evals.py (macOS/Linux)."""
from collections import Counter
import os
from pathlib import Path
import subprocess
import tempfile


def run(prompt, skill, timeout):
    """Expose just the selected user skill, retaining the CLI's own login location."""
    with tempfile.TemporaryDirectory(prefix='skill-eval-') as home:
        link = Path(home) / '.agents' / 'skills' / skill.name
        link.parent.mkdir(parents=True)
        link.symlink_to(skill, target_is_directory=True)
        work = Path(home) / 'test'
        work.mkdir()
        env = dict(os.environ, HOME=home, CODEX_HOME=os.environ.get('CODEX_HOME') or str(Path.home() / '.codex'))
        return subprocess.run([
            'codex', 'exec', '--ignore-user-config', '--skip-git-repo-check',
            '--ephemeral', '--no-subagents', '--sandbox', 'read-only', '--json',
            'Answer as a dry run. Do not connect to Studio, change settings, or modify files.\n' + prompt,
        ], cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            text=True, timeout=timeout)


def evaluate(events, skill, rec):
    """A command naming a file can fail or just list it. Require matching text in its output."""
    sources = [skill / 'SKILL.md', *sorted((skill / 'references').glob('*.md'))]
    lines = {p.name: {s.strip() for s in p.read_text(encoding='utf-8').splitlines()
                      if len(s.strip()) >= 32} for p in sources}
    # Boilerplate such as a common service declaration can occur in many
    # guides. Such a line cannot prove which of the files was opened.
    occurrences = Counter(line for group in lines.values() for line in group)
    complete = False
    evidence = set()
    for event in events:
        kind, item = event.get('type'), event.get('item', {})
        if kind == 'turn.completed':
            complete = True
        if kind in ('error', 'turn.failed') or item.get('type') == 'error':
            rec['error'] = item.get('message') or event.get('message') or 'Codex error'
        if kind != 'item.completed':
            continue
        if item.get('type') == 'agent_message' and item.get('phase') == 'final_answer':
            rec['answer'] = item.get('text', '')
        if item.get('type') != 'command_execution' or item.get('status') != 'completed':
            continue
        cmd = item.get('command', '')
        output = item.get('aggregated_output', '')
        if skill.name not in cmd and skill.name not in output:
            continue
        for name, candidates in lines.items():
            if any(occurrences[line] == 1 and line in output for line in candidates):
                evidence.add(name)
    if not complete:
        rec['error'] = rec['error'] or 'missing turn.completed'
    rec['triggered'] = bool(evidence)
    rec['skill_files'] = sorted(evidence)
    rec['references_read'] = sorted(evidence - {'SKILL.md'})
