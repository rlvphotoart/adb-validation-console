# ADB Validation Console — Visual / UX Audit

Scope: visual and UX review of the current Tkinter app (`adb_validation_console.py`, ~1100 lines), based on the two reference screenshots (`docs/screenshots/adb-dashboard-preview.jpg`, `adb-shell-preview.jpg`, macOS, 1500×900) and a read of the style code (palette lines 23–33, `_style()` ~148–170, shell layout ~173–245). Nothing in the app was changed. Pages not captured in screenshots (Connection, Device Info, Logs, Files, Display, Apps, Network, Bluetooth, Automotive, Diagnostics, Favorites, History, Settings) were reviewed from code only and are marked *(code)*. **I have not seen the app render on Windows**; Windows notes are predictions from the font/theme code and must be confirmed on a real machine.

Contrast figures are WCAG 2.x ratios I computed from the hex values in the code.

## Summary

The app is functional and the dark teal palette is coherent, but it reads as a developer utility rather than a product. The biggest gaps are not colour — most text pairs already pass AA — but **type size, layout proportions, native-widget leakage, and the absence of any component system** (icons, consistent buttons, states). A redesign should therefore change structure and components, not just recolour.

## Findings, ranked by severity

### Critical (blocks the "production app" feel)

**C1. The console dock steals ~35% of the window and squeezes every page.** The vertical `Panedwindow` gives the Session Console its own toolbar row, a separate Find row, then the log area, then a command-preview footer (Dashboard screenshot, y≈620–930). On the Dashboard the "Evidence and quick checks" cards are cut off mid-row at y≈610 and the user must scroll an inner pane. The Find row alone wastes ~40 px.
→ Fix: one-line console toolbar, find as an icon-triggered field, collapsible dock; Logs becomes a full-height page.

**C2. Sidebar is a scrolling list.** In `adb-shell-preview.jpg` the sidebar is scrolled so "Workspace/Dashboard/Connection/Device Info" are hidden and "Files" is clipped at the top, with a chunky arrow-ended scrollbar. 17 items at 36 px rows + 4 group headers do not fit in a 650 px minimum height (`minsize(1100,650)`). Users lose orientation and the scrollbar is the heaviest element in the sidebar.
→ Fix: 28–32 px rows, group collapsing or fewer groups, no scrollbar at ≥ 700 px height; pin Settings at the bottom.

**C3. Tiny text everywhere.** Many labels are 7–9 pt: group headers 8 pt bold uppercase (`'#6F90A3'`), card eyebrow labels 8 pt, risk badges "SAFE" 7 pt (`line 492`), header subtitle 8 pt, "COMMAND PREVIEW" 8 pt, raw command 8 pt mono. On a 1500 px screenshot these are ≈ 9–10 px tall. They pass numeric contrast but fail readability, especially on high-DPI Windows scaling or for a user at an IVI bench ½ metre from the screen. ALL-CAPS at 7–8 pt bold is the main "unfinished tool" tell.
→ Fix: 12 px minimum for any text; reserve caps for at most one 11 px tracked label style.

**C4. Native widget leakage breaks the dark theme.** The screenshots show a macOS-native radio group (Shell page: "ADB shell command / ADB command") and native check boxes ("Auto-scroll" shows an ✕ glyph, "Wrap") with white fills on dark. The Find entry renders as a bright bordered white-outlined box. These are `tk.Radiobutton/ttk.Checkbutton` defaults that ignore the palette. Nothing else in the UI uses this visual language, so they look like bugs.
→ Fix: custom-drawn toggle / checkbox / radio components.

### High

**H1. No iconography.** There are no icons anywhere — nav, device selector, buttons, status. The only graphic is the "AV" monogram tile. Navigation and action recognition depend entirely on reading 17 text labels; this is the single biggest difference from Apple/Microsoft-style apps.

**H2. Button hierarchy and affordance.** Console toolbar actions (Open output, Save, Copy, Clear, Stop) use `Quiet.TButton` with `background=PANEL` on a `PANEL` bar: they look like plain text, with no border, no hover cue until hit (hover colour only on `active`), no icon. "Stop" — a destructive action — is styled identically to "Copy". The Shell page's primary "Run" button (`#147B91` base) renders washed-out grey-blue in the screenshot and looks disabled. Hover `#1A9AB1` with white text is 3.33:1 (fails AA for the 10 pt bold label). Safe/Caution/Danger button styles exist (`Danger.TButton` `#703C43`, `Caution.TButton` `#67502B`) but are brown/maroon fills that read as "muddy", not as a clear severity scale, and they are not used consistently.

**H3. Keyboard focus and input states are not designed.** Only the default clam focus ring exists; the Find box shows a heavy light outline while other inputs have none (`TEntry` padding only). No disabled, error, or validation styling for inputs was found *(code)*. Required by WCAG 2.2 (2.4.7/2.4.11): a visible focus indicator with ≥ 3:1 contrast.

**H4. Low-contrast non-text boundaries.** Card/panel borders `#2A4051` on `BG #0C121A` are 1.75:1 and the card fill `#1B2D3C` vs `#0C121A` is also low, so structure relies on faint edges. Acceptable for decorative cards, but input borders and focus rings need ≥ 3:1 (WCAG 1.4.11).

**H5. Header is crowded and inconsistent.** Brand block (AV tile + 16 pt title + 8 pt caps subtitle), two tiny chips ("PREVIEW", "SAMPLE DEVICE" — different colours with no legend), device combobox and a "Refresh" button that looks like text. The device combobox (the most important control) is not visually primary. A second full-width strip below repeats the device facts in a single 10 pt line ("Device: … · TCP/IP · Android: 14 · …") with no structure, and then the Dashboard shows "Device state" and "Default target" again — **the same information appears three times**.

### Medium

**M1. Typography: mixed fonts and weights.** `UI_FONT` is `Segoe UI` on Windows and `Helvetica Neue` on macOS (not the system font, so no optical sizing and bad small-size rendering), the Tooltip hard-codes `'Segoe UI'` (line 70) even on macOS, and monospace is Consolas/Menlo. Everything uses bold for emphasis: card titles, buttons, chips, group labels — so nothing stands out. Size scale in use: 7, 8, 9, 10, 11, 12, 13, 16, 22 — nine sizes with no rhythm.

**M2. Spacing / density.** Padding is ad-hoc (`pady=9`, `padx=13`, `pady=(16,5)`, `pady=(2,0)`). Cards have equal visual weight to the status tiles, section titles are 12 pt bold followed by 9 pt grey sub-text that merely restates the title ("Start here / Connect a device, inspect its identity…"). The Dashboard's three status tiles use 40 px of height for a single word each.

**M3. Page titles are oversized relative to everything else.** 22 pt bold page title + subtitle consumes ~70 px on every page; the content below then uses 8–10 pt. The hierarchy jumps from huge to tiny with nothing in between.

**M4. Scrollbars.** Two `ScrollPane`s each with classic arrow-ended clam scrollbars (≈ 15 px with arrows), plus a third on the console. They are the heaviest controls on screen and are visible even when nothing can scroll. Modern look = thin overlay or hidden-until-hover bar.

**M5. Pane divider.** The sash between content and console is a 1-px grip glyph at screen centre (y≈617) with no affordance; users will not discover that it can be dragged.

**M6. Cards (Evidence and quick checks).** Each card shows name, tiny "SAFE" label at the far right, and a truncated 8 pt mono command (`raw[:39]+'…'`). Useful, but all cards look identical regardless of risk, and the whole tile is the click target with no hover/pressed feedback besides colour *(code)*. Danger levels are indicated only by 7 pt coloured text, i.e. colour + tiny text.

**M7. Status colours are not used as a system.** `GREEN/AMBER/RED` are used for text in places, buttons in others, and chips elsewhere; the "IDLE"/"RUNNING" chip, "SAFE" labels, and header chips each use a different shape.

### Low

**L1.** Window title bar is the OS default (white/grey on macOS, white on Windows) around a dark app — the seam is visible in the screenshots. On Windows a dark title bar can be enabled with `DwmSetWindowAttribute` through `ctypes` (standard library).
**L2.** Monogram "AV" tile with 13 pt bold white on `#147B91` (4.92:1) is a placeholder logo, not a brand mark.
**L3.** Sample-mode indicators ("PREVIEW", "[sample]" suffix in the device name) are useful, but the product has no clear "sample / live" banner pattern.
**L4.** Footer "COMMAND PREVIEW" bar is useful for engineers (shows the exact argv) but is styled as dead space at 8–9 pt, and is separated from the Shell page where it matters most.

## State coverage

| State | Observed / found | Assessment |
|---|---|---|
| Empty (no device) | Device combobox text `'No devices detected'` (line 184); no illustrated or guided empty state *(code)* | Missing — should offer "Connect" / "Pair over Wi-Fi" actions |
| Loading / running | Chip text `RUNNING · SCREENSHOT` etc. (lines 628–972) | Text only; no spinner/progress, no per-page busy state |
| Error | 24 `messagebox` calls (`showwarning`/`showerror`) | Native modal boxes break the visual language and block the window; errors are not shown inline or in the console with severity styling |
| Success | Console text `Exit Code: 0 · Duration: 0.12s` | No visual confirmation (colour/icon) |
| Disabled | Not defined for ttk buttons/inputs *(code)* | Missing |
| Hover / pressed / focus | Hover only for `TButton`, `Quiet.TButton`, `Accent.TButton` | Incomplete; no pressed, no focus ring spec |
| Danger confirmation | Present for destructive commands as message boxes *(code)* | Should be a themed dialog with explicit command text |

## Page-by-page consistency

| Page | Evidence | Notes |
|---|---|---|
| Dashboard | screenshot | Status tiles + 4 steps + card grid; scrolls; repeats device info (H5) |
| Shell | screenshot | Native radio buttons (C4); the tall empty area below a short command bar; examples line is 9 pt plain text with no copy affordance |
| Connection, Device Info | code | Use `tk.Text` info box (`height=12`, mono 9 pt) with no structure — key/value data would be better as a two-column list/table |
| Logs, Files, Display | code | Share the console dock; Logs duplicates the dock instead of owning the page |
| Apps, Network, Bluetooth, Automotive, Diagnostics | code | Card grids from `COMMANDS` categories — consistent with Dashboard but with no grouping/search/filter for 100+ commands |
| Files | code | Treeview (`rowheight=30`) with clam default headings; no breadcrumb/path chips or icons for file/folder |
| Favorites, History, Settings | code | Settings uses native `ttk.Checkbutton`; low consistency |

## Windows vs macOS rendering

| Area | macOS (seen) | Windows (predicted, unverified) |
|---|---|---|
| UI font | Helvetica Neue (not the system UI font; looks slightly soft at 8–9 pt) | Segoe UI at 9–10 pt is crisp but at 100 % scaling the 7–8 pt labels are ≈ 9–11 px |
| Mono | Menlo | Consolas |
| DPI | Retina handled automatically by Tk | Needs DPI awareness (`SetProcessDpiAwareness`) or text and 1-px borders look blurry at 125–150 % — check |
| Title bar | Light native over dark UI | Light native; dark possible through DWM attribute |
| Native widgets | Aqua radio/check leak into the theme (C4) | `clam` theme is used on both so widgets differ less, but arrows/scrollbars look like a classic toolkit |

## What already works (keep)

- Coherent dark teal identity; primary text contrast is high (16.7:1 text on BG, muted `#9AB0BE` 6.3:1 on card).
- Strong information architecture: four nav groups (Workspace / Capture / System / Utilities), command preview that exposes the exact ADB argv, risk labels on commands. These are the product's trust features and should become *more* prominent, not less.
- Preview/sample mode — useful for demos and screenshots.

## Recommended priorities for any redesign

1. Fix layout proportions (C1, C2) and minimum text size (C3).
2. Replace native widget leakage with custom components (C4) and add icons (H1).
3. Define one button/chip/status system with safe → caution → destructive semantics (H2, M7).
4. Add focus/disabled/error states and themed dialogs (H3, State coverage).
5. Consolidate the device identity into one place (H5).
