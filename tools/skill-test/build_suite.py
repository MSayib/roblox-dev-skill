#!/usr/bin/env python3
"""Turn the extracted blocks into Rojo-syncable files for the Studio runtime harness.

Usage:
    build_suite.py OUT_DIR

Reads OUT_DIR/manifest.json and OUT_DIR/static.json (run extract_blocks.py and run_static.py
first) and writes tools/skill-test/studio/generated/:

    suite/init.luau          ModuleScript aggregator requiring every suite/<stem>.luau module
    suite/<stem>.luau        one ModuleScript per doc/reference stem with its cases & modes
    server/<id>.server.luau  one Script per server case
    client/<id>.client.luau  one LocalScript per client case
    actor/<id>.server.luau   one Script inside an Actor per actor case
    PluginCases.luau         ModuleScript: the plugin-level cases, run by run_plugin_cases.luau
                             through MCP execute_luau (a game Script cannot reach them)

Each case is the block composed with its prelude(s) and expectation(s) (compose.py). A case with an
expectation gets a SkillTestExpect attribute, so the harness reports it as FAIL unless every check
passed and the expectation ran to its end.

Mode, in order: a `--@skilltest: skip <why>` directive; a fragment (static analysis found names
from the reader's project that no prelude supplies) -> skip:fragment; `plugin` -> plugin; a block
marked beta-syntax / legacy / antipattern / placeholder / project-tree -> skip:<that> (a prelude
lifts placeholder and project-tree: it builds what they refer to); anything that bans, teleports or
prompts a purchase (unless `defines-only`) -> skip:side-effect; actor; client (directive, or the source uses LocalPlayer /
UserInputService / PlayerGui / CurrentCamera) -> client; else server.
"""
import json, os, re, shutil, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose import compose  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# Third-party modules the skill teaches, fetched from their official repository at build time so a
# block that requires them runs against the real thing (never committed: see .gitignore).
VENDOR = {
    'ProfileStore': 'https://raw.githubusercontent.com/MadStudioRoblox/ProfileStore/main/ProfileStore.luau',
}
GEN = os.path.join(HERE, 'studio', 'generated')
CLIENT = re.compile(r'\.client\.luau|\bLocalPlayer\b|UserInputService|ContextActionService|PlayerGui|CurrentCamera')
SIDE_EFFECT = re.compile(r'BanAsync|Prompt\w*Purchase|PromptRobuxTransfer|TeleportAsync')


def mode_of(d, st, src):
    if 'skip' in d:
        return f"skip:{d['skip'] if d['skip'] is not True else 'directive'}"
    if 'fragment' in d:
        return 'skip:fragment'
    if st.get('fragment'):
        # A block whose only unresolved names are requires of modules the test project provides
        # (`--@skilltest: requires X`) still runs; anything else is the reader's own code.
        provided = 'requires' in d and all(n.startswith('require:') for n in st.get('missing', []))
        if not provided:
            return 'skip:fragment'
    if 'plugin' in d:
        return 'plugin'
    lifted = {'placeholder', 'project-tree'} if 'prelude' in d else set()
    for key in ('beta-syntax', 'placeholder', 'project-tree', 'antipattern', 'legacy'):
        if key in d and key not in lifted:
            return f'skip:{key}'
    # `defines-only`: the side-effecting call sits inside a function that neither the block nor its
    # expectation calls, so the block is safe to run.
    if SIDE_EFFECT.search(src) and 'defines-only' not in d:
        return 'skip:side-effect'
    if 'actor' in d:
        return 'actor'
    if 'client' in d or CLIENT.search(src):
        return 'client'
    return 'server'


def long_string(s):
    lvl = 0
    while f']{"=" * lvl}]' in s or s.endswith(']' + '=' * lvl):
        lvl += 1
    return f'[{"=" * lvl}[{s}]{"=" * lvl}]'


def main(argv):
    if not argv:
        sys.exit(__doc__)
    out = argv[0]
    with open(os.path.join(out, 'manifest.json'), encoding='utf-8') as f:
        manifest = json.load(f)
    with open(os.path.join(out, 'static.json'), encoding='utf-8') as f:
        static = json.load(f)
    shutil.rmtree(GEN, ignore_errors=True)
    os.makedirs(os.path.join(GEN, 'client'))
    os.makedirs(os.path.join(GEN, 'server'))
    os.makedirs(os.path.join(GEN, 'actor'))
    os.makedirs(os.path.join(GEN, 'suite'))
    with open(os.path.join(GEN, 'actor', 'init.meta.json'), 'w', encoding='utf-8') as f:
        f.write('{ "className": "Actor" }\n')
    os.makedirs(os.path.join(GEN, 'modules'))
    for name, url in VENDOR.items():
        urllib.request.urlretrieve(url, os.path.join(GEN, 'modules', name + '.luau'))
    by_stem, counts, plugin_rows = {}, {}, []
    total_cases = 0
    for b in manifest:
        with open(os.path.join(out, 'blocks', b['id'] + '.luau'), encoding='utf-8') as f:
            src = f.read()
        c = compose(src, b['directives'], force_strict=False)
        mode = mode_of(c.directives, static.get(b['id'], {}), c.text)
        expects = 'expect' in c.directives
        counts[mode.split(':')[0]] = counts.get(mode.split(':')[0], 0) + 1
        total_cases += 1
        stem = os.path.splitext(os.path.basename(b['file']))[0]
        by_stem.setdefault(stem, []).append(
            f'\t{{ id = "{b["id"]}", file = "{b["file"]}", line = {b["line"]}, '
            f'mode = "{mode}", expect = {str(expects).lower()}, src = {long_string(src)} }},'
        )
        if 'provides' in b['directives']:
            with open(os.path.join(GEN, 'modules', b['directives']['provides'] + '.luau'), 'w', encoding='utf-8') as f:
                f.write(src)
        if mode == 'plugin':
            plugin_rows.append(f'\t{{ id = "{b["id"]}", expect = {str(expects).lower()}, src = {long_string(c.text)} }},')
        if mode in ('client', 'server', 'actor'):
            # The file name becomes the instance name, so a console line or a ScriptContext.Error
            # source names the block. The header comment goes AFTER the first line so a leading
            # --!strict stays a directive.
            first, _, rest = c.text.partition('\n')
            header = f'-- skilltest case {b["id"]} ({b["file"]}:{b["line"]}, block starts at line {c.block_start + 1})'
            kind = 'client' if mode == 'client' else 'server'
            with open(os.path.join(GEN, mode, f'{b["id"]}.{kind}.luau'), 'w', encoding='utf-8') as f:
                f.write(f'{first}\n{header}\n{rest}')
            if expects:
                with open(os.path.join(GEN, mode, f'{b["id"]}.meta.json'), 'w', encoding='utf-8') as f:
                    json.dump({'attributes': {'SkillTestExpect': True}}, f)
    with open(os.path.join(GEN, 'PluginCases.luau'), 'w', encoding='utf-8') as f:
        f.write('-- Generated by tools/skill-test/build_suite.py. Do not edit.\nreturn {\n')
        f.write('\n'.join(plugin_rows))
        f.write('\n}\n')
    for stem, stem_rows in by_stem.items():
        with open(os.path.join(GEN, 'suite', f'{stem}.luau'), 'w', encoding='utf-8') as f:
            f.write('-- Generated by tools/skill-test/build_suite.py. Do not edit.\nreturn {\n')
            f.write('\n'.join(stem_rows))
            f.write('\n}\n')
    mod_list = '\n'.join(f'\t"{stem}",' for stem in by_stem)
    with open(os.path.join(GEN, 'suite', 'init.luau'), 'w', encoding='utf-8') as f:
        f.write(
            '-- Generated by tools/skill-test/build_suite.py. Do not edit.\n'
            'local MODULES = {\n'
            f'{mod_list}\n'
            '}\n\n'
            'local cases = {}\n'
            'for _, name in MODULES do\n'
            '\tlocal mod = script:FindFirstChild(name)\n'
            '\tif mod and mod:IsA("ModuleScript") then\n'
            '\t\tfor _, entry in require(mod :: any) do\n'
            '\t\t\ttable.insert(cases, entry)\n'
            '\t\tend\n'
            '\tend\n'
            'end\n'
            'return cases\n'
        )
    print(f'suite: {total_cases} cases across {len(by_stem)} modules ' + ' '.join(f'{k}={v}' for k, v in sorted(counts.items())))


if __name__ == '__main__':
    main(sys.argv[1:])
