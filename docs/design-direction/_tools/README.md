# Design-direction tools

## Overview
Two standard-library-only scripts that produce the static design-direction mockups in `../mockups/` and print WCAG contrast figures for the proposed colour themes. They are design tooling only: the application does not import them, and they do not import the application.

## Interface
- `python3 gen.py <outdir>` takes one required positional argument, the output directory, and no flags. If the argument is missing, `sys.argv[1]` raises `IndexError`. [gen.py:OUT]
- `python3 tokens.py` takes no arguments and prints a contrast table for every theme. [tokens.py:`__main__` block]
- `tokens.T` holds six themes: `A-light`, `A-dark`, `B-light`, `B-dark`, `C-dark`, `C-light`. Each theme has 15 tokens: `bg`, `surface`, `sidebar`, `text`, `muted`, `accent`, `onaccent`, `safe`, `caution`, `danger`, `safebg`, `cautionbg`, `dangerbg`, `console`, `consoletext`. [tokens.py:T]
- `tokens.lum(h)` returns the WCAG relative luminance of a `#RRGGBB` colour. `tokens.cr(a, b)` returns the contrast ratio (L1+0.05)/(L2+0.05), with the lighter colour first. [tokens.py:lum] [tokens.py:cr]
- `gen.ic(n, s=18)` returns an inline stroke SVG for icon `IC[n]` (27 icons). [gen.py:ic] [gen.py:IC]
- `gen.vars_css(theme_key, names)` returns CSS custom properties `--k:value;` taken from `T[theme_key]`. [gen.py:vars_css]
- `gen.logrows(cls_prefix='lg')` renders the sample `LOGS` lines. The `cls_prefix` parameter is not used. [gen.py:logrows]
- `gen.css_A` / `css_B` / `css_C` and `gen.body_A` / `body_B` / `body_C` build each direction's CSS and body. `page='dash'` renders the Dashboard; any other value renders the Logs page. [gen.py:css_A] [gen.py:body_A]
- `gen.D` maps each direction to its slug: `A` → `meridian`, `B` → `fluent-bench`, `C` → `pitlane`. [gen.py:D]
- Output: six files named `{A|B|C}-{slug}-{dashboard|logs}.html`. In the generated pages, the query `?theme=light|dark` sets the theme and removes the toggle button. [gen.py:module tail]
- `NAV`, `CHECKS` and `LOGS` are static sample data for the mockups. They are not read from the application's command library. [gen.py:NAV] [gen.py:CHECKS] [gen.py:LOGS]

## Invariants
- `gen.py` must be run with `_tools/` as the script directory, because `from tokens import T` is a sibling import. [gen.py:line 2]
- Every theme used in `D` must define every name in `KEYS`. Otherwise `vars_css` raises `KeyError`; there is no explicit check. [gen.py:KEYS] [gen.py:vars_css]
- `logrows` accepts only the log levels `I`, `D`, `W` and `E`. Any other level raises `KeyError`. [gen.py:logrows]
- The default `data-theme` is `dark` for direction C and `light` for A and B. [gen.py:module tail]
- The A and B dashboards render `CHECKS[:6]`, which leaves out the DESTRUCTIVE reboot check. The C dashboard renders all seven checks. [gen.py:body_A] [gen.py:body_B] [gen.py:body_C]
- The contrast check is report-only. `tokens.py` prints `OK` (ratio ≥ 4.5) or `FAIL` for 15 fixed pairs per theme, with no assert and no non-zero exit code. `gen.py` runs no contrast check. [tokens.py:`__main__` block] [gen.py:line 2]

## Side Effects
- `gen.py` creates `<outdir>` (`mkdir(parents=True, exist_ok=True)`) and overwrites the six HTML files in it, then prints `ok`. [gen.py:OUT] [gen.py:module tail]
- `tokens.py`, run directly, prints to stdout only and writes no files. [tokens.py:`__main__` block]

## Verification
- No automated tests cover these scripts.
- Manual: `cd docs/design-direction/_tools && python3 tokens.py && python3 gen.py ../mockups`
- `gen.py` writes only HTML. The 12 PNGs in `../mockups/png/` are rendered separately (1280×800) and must be re-rendered after regenerating.
