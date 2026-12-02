# Security Policy — Strix Pulse Monitor

## Reporting a vulnerability

Please report privately via GitHub Security Advisories (the repo's **Security** tab) or
the [Strix Advanced Tools](https://github.com/strix-tool) maintainer contacts — not a public
issue. We aim to acknowledge within 72 hours.

## Threat model

Strix Pulse Monitor is a **local, read-only** desktop widget. It:

- makes **no network connections** — it only *measures* traffic via `psutil` counters;
  the About dialog's GitHub mark only asks the default browser to open a fixed HTTPS
  URL, and never fetches anything itself;
- requires **no elevation / admin**;
- spawns **no shell** — the subprocesses (`nvidia-smi`, a Windows `Get-Counter`
  query, macOS `/usr/sbin/ioreg`, and macOS `/usr/bin/defaults` for the preferred
  UI language) use fixed argument lists with no user input;
- uses **no dynamic code** (no `eval`/`exec`/`pickle`).

## Hardening

- **PowerShell by absolute path (Windows).** The GPU-counter fallback invokes
  `%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe` by full path, so a
  hijacked `%PATH%` cannot substitute a rogue `powershell.exe`.
- **Validated settings.** `settings.json` is parsed field-by-field (only integer `x`/`y`
  and boolean `pinned` accepted) and written atomically — a corrupt or tampered file is
  ignored, never crashes the app.
- **GPU reads are sandboxed on a daemon thread** with timeouts, so a slow/hung counter
  can never freeze the UI, and any parse error resets the reading to N/A.
- **Linux GPU source is unprivileged** — it reads `gpu_busy_percent` from sysfs (no root,
  no extra tools). Intel GPUs (which need privileged tooling) degrade to N/A rather than
  requesting elevation.
- **macOS GPU source is unprivileged** — it samples the IORegistry through
  `/usr/sbin/ioreg` (no root, no `powermetrics`, no TCC permission). The LaunchAgent for
  **Start on login** is a per-user `~/Library/LaunchAgents` plist written from fixed
  arguments; it is never installed system-wide.

## Data & privacy

The only files written are `settings.json` (window position, scale, pin and language)
and the optional login entry, under `%APPDATA%\PulseMonitor` (Windows),
`~/.config/PulseMonitor` (Linux), or `~/Library/Application Support/PulseMonitor`
and `~/Library/LaunchAgents/com.strix.pulsemonitor.plist` (macOS). No personal data,
no telemetry, and the app itself sends nothing; the only outbound action is the browser
opening the fixed GitHub URL when you click the logo in About.
