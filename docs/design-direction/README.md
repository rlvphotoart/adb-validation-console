# ADB Validation Console — design direction (RLV-56)

Design/spec work only. No app code was changed for this work.

> Status (December 2026): none of A/B/C below was shipped. The implemented design is **"Road map"** (paper ground, ink sidebar, road-red/yellow connection route on the Dashboard); see `THEMES`, `route_stages` and `App.dashboard_page` in `adb_validation_console.py`.

| File | What |
|---|---|
| [AUDIT.md](AUDIT.md) | Ranked visual/UX audit of the current app |
| [ACCESSIBILITY-AUDIT.md](ACCESSIBILITY-AUDIT.md) | Accessibility and usability audit of the current app (WCAG 2.2 AA) |
| [DIRECTIONS.md](DIRECTIONS.md) | Three directions: tokens (WCAG-checked), type, spacing, components, icons, Tkinter feasibility, effort, risks |
| `mockups/*.html` | 6 static mockups (Dashboard + Logs × 3), light/dark toggle |
| `mockups/png/*.png` | 12 renders (1280×800) to show the owner |
| `_tools/` | `python3 gen.py <outdir>` regenerates the mockups; `python3 tokens.py` prints the contrast numbers (report-only, no failing exit) |

## Subdirectories & Boundaries
- `_tools`: [./_tools/README.md](./_tools/README.md) - Standard-library scripts that generate the six `mockups/*.html` files and print WCAG contrast ratios for the theme tokens. They are not imported by the application.
- `mockups`: static HTML and PNG output (no code contract).

## Comparison

| | A — Meridian | B — Fluent Bench | C — Pitlane |
|---|---|---|---|
| Feel | Calm, spacious, Apple-style | Windows 11 workbench | Dense pro dev tool (Linear/JetBrains) |
| Default theme | Light (+ dark) | Follow Windows (light + dark) | Dark (+ light) |
| Density | Low–medium | Medium | High |
| Best for | Presentation, demos, non-expert users | Windows-first teams | Daily use by validation engineers |
| Fits Tkinter | Partly — needs shadows, rounded, anti-aliasing | Mostly — but cannot match real Win11 | **Best** — flat/hairline |
| Needs other toolkit for full fidelity | Yes (Qt) | Yes (Qt) | No |
| Effort (Tkinter) | **L** | **M–L** | **M** (+S/M optional command palette) |
| Main risk | Rough rounded edges on Windows; 2 full themes | Uncanny valley vs real Windows; weak on macOS | Density/legibility on real screens; new keyboard behaviour |
| Stays stdlib-only / offline | Yes | Yes | Yes |

All three are achievable **without changing toolkit**; only the fidelity differs. Switching to PySide6/Qt is *not* proposed as the default — it is an owner decision with real costs (rewrite of the UI layer, larger exe, new dependency).

## Recommendation

**Direction C — Pitlane**, with its light theme as a secondary option.
- It is the only direction that Tkinter can render faithfully (flat surfaces, hairlines, text-heavy) on both Windows and macOS, so what the owner approves is what ships.
- The users are validation engineers; density, mono data, filterable logs and a command palette serve their work, and the existing differentiators (command preview, risk labels) become table columns and chips.
- It avoids imitating OS chrome, so it does not look "almost native but wrong" on either platform.

If the owner values a softer, presentation-style look more than daily-use density, pick **A** but expect the L effort and visibly less polish than the mockup unless Qt is accepted. Choose **B** only if the team is Windows-only.

## Decisions needed from the owner
1. Pick a direction (A / B / C) — or a hybrid (e.g. C's layout with A's light theme).
2. Stay stdlib-only Tkinter (recommended) or approve a Qt migration (changes packaging/size/dependencies).
3. Approve bundling fonts (Inter, JetBrains Mono — OFL 1.1) and an icon set (Lucide — ISC) with their licence files in the exe/repo.
4. Are behaviour additions in scope for the follow-up implementation (command palette, keyboard shortcuts, themed confirm dialogs instead of native message boxes)?
5. Someone with a Windows machine to capture the current app at 100/125/150 % DPI (not verifiable from this macOS environment).
