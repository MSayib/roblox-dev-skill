# `~/RobloxDocs/`: the local API reference

[← README](../README.md)

The skill integrates with a **local API reference hub** for token-efficient lookups:

```
~/RobloxDocs/
├── RobloxAPI/
│   ├── dumps/                         # Full-API-Dump.json per version
│   │   └── latest.json → (symlink)
│   ├── classes/                       # one JSON per class (983 on 0.751, ~2 KB median)
│   ├── enums/                         # one JSON per enum (682 on 0.751)
│   ├── services/                      # names ending in Service (281 on 0.751)
│   ├── deprecated/                    # 48 deprecated class JSONs
│   ├── class-index.json               # Lightweight index for quick lookup
│   ├── enum-index.json
│   ├── service-index.json
│   ├── deprecated-index.json
│   └── diffs/                         # member-level diffs between consecutive dumps
├── scripts/
│   ├── roblox-api-monitor.py          # check → download → validate → diff → split → audit
│   ├── roblox-api-monitor.sh          # shim for the above (keeps the documented path working)
│   ├── split-api-dump.py              # one-pass splitter (no jq)
│   ├── diff-api-dumps.py              # member-level diff + grep-back into the skill's docs
│   └── audit-skill-examples.py        # validates the skill's code examples against the dump
├── config                             # SKILL_REFS=…, AUDIT_MODE=warn|strict|off
└── README.md
```

Measured 2026-12-24 on 0.751.0.7511598, the full dump was 9,165,949 bytes. The 983 class files
ranged from 101 to 107,988 bytes with a median of 2,093 bytes (about 0.02% of the full dump).
See [SKILL.md](../SKILL.md) for the portable measurement command.

## Setting up and refreshing RobloxDocs

The installer sets it up (`--docs-only` / `-DocsOnly` to do only that). To refresh it to a new
engine version later:

```bash
~/RobloxDocs/scripts/roblox-api-monitor.sh                      # macOS, Linux, WSL, Git Bash
python "%USERPROFILE%\RobloxDocs\scripts\roblox-api-monitor.py"    # Windows without bash
```

It checks the current Studio version, downloads the dump only when it changed, validates it before
it replaces anything, diffs it member-by-member against the previous one, re-splits it, and audits
the skill's code examples against it. It needs **Python 3.6+** — no `jq`, no zsh. `curl` is used only as a fallback when Python has no
usable TLS certificates, and bash only to run the `.sh` shim.
Roblox ships roughly weekly; the skill tells you when the local dump looks stale and never refreshes
on its own.
