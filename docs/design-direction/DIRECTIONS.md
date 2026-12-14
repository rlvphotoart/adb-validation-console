# Three visual directions

All three keep the product's trust features (command preview, risk labels, sample mode) and the existing 4-group information architecture. All use **sample data only** in mockups (`10.19.229.1:5555` is the sample address already in the preview). Mockups: `mockups/*.html` (open in a browser; a toggle switches light/dark) and pre-rendered `mockups/png/*-{light,dark}.png` at 1280×800.

> **Honesty note on the mockups.** They are HTML, so they show the *target* look. Things such as shadows, translucency, blur, 1-px anti-aliased rounded borders and variable fonts are easy in HTML and costly or impossible in Tkinter. Section "Feasibility" for each direction states what would differ. The mockups render with whatever fonts the viewing machine has (Inter / Segoe UI / system); the final fonts are specified below. Icons in the mockups are simple original stroke icons drawn for the mockup (24-px grid, 1.75 stroke); production would use a licensed set (see each direction).

Shared foundations (needed by every direction, so counted once in the effort estimates):
1. A `theme.py` token module (colours, type scale, spacing) replacing the constants on lines 23–33 and the ad-hoc paddings.
2. A small custom-widget kit drawn on `tk.Canvas`/`tk.Label` (button, icon button, chip, toggle, checkbox, radio, segmented control, thin scrollbar, card). This removes the native-widget leakage (audit C4).
3. PNG icon loader (`tk.PhotoImage` reads PNG natively in Tk 8.6; **SVG is not supported until Tk 9**, so icons are rendered to PNG at 1× and 2× at design time and committed).
4. Optional bundled fonts registered per process with `ctypes` (Windows `AddFontResourceExW` with `FR_PRIVATE`; macOS CoreText `CTFontManagerRegisterFontsForURL`) — standard library only, but must be tested on both OSes (risk R1).
5. Windows DPI awareness and dark title bar through `ctypes` (`SetProcessDpiAwareness`, `DwmSetWindowAttribute`).

Layout changes common to all three (from the audit): console becomes a collapsible dock with a one-line toolbar; Logs is a full-height page; sidebar rows shrink so it does not scroll at ≥ 700 px; device identity shown once (top bar) instead of three times; minimum text size 12 px (9 pt).

---

## Direction A — "Meridian"

**Pitch:** calm, spacious, Apple-style — a light-first, content-forward app with a source-list sidebar, soft rounded cards and one blue accent.
**Reference (inspired by, not copied):** macOS / Xcode / Instruments — unified toolbar, source-list sidebar with selection pill, segmented controls, large type, generous whitespace. No Apple assets (no SF Pro bundled, no SF Symbols).

![A dashboard light](mockups/png/A-meridian-dashboard-light.png)
![A logs dark](mockups/png/A-meridian-logs-dark.png)

Mockups: `mockups/A-meridian-dashboard.html`, `mockups/A-meridian-logs.html` (png in `mockups/png/`, light + dark each).

### Colour tokens (WCAG 2.x ratios computed)
**Light:** `bg` #F5F5F7 · `surface` #FFFFFF · `sidebar` #ECECF0 · `text` #1D1D1F · `muted` #5E5E66 · `accent` #0062CC · `onaccent` #FFFFFF · `safe` #1B7A3A · `caution` #8F5200 · `danger` #BF2118 · `safebg` #E3F4E8 · `cautionbg` #FBEFD9 · `dangerbg` #FBE5E3 · `console` #FFFFFF
Contrast: text/bg 15.5 · muted/surface 6.4 · accent/surface 5.8 · onaccent/accent 5.8 · safe/safebg 4.7 · caution/cautionbg 5.5 · danger/dangerbg 5.1 · consoletext/console 16.8
**Dark:** `bg` #1C1C1E · `surface` #2C2C2E · `sidebar` #242426 · `text` #F5F5F7 · `muted` #A3A3AB · `accent` #5AAEFF · `onaccent` #00203F · `safe` #4CD27A · `caution` #F2B24A · `danger` #FF7B72 · `safebg` #1F3A2A · `cautionbg` #43351A · `dangerbg` #4A2422 · `console` #161618
Contrast: text/bg 15.6 · muted/surface 5.6 · accent/surface 5.9 · onaccent/accent 7.0 · safe/safebg 6.4 · caution/cautionbg 6.4 · danger/dangerbg 5.3 · consoletext/console 16.6
Console is white-on-near-black in dark and black-on-white in light (follows theme). Borders: light `#D4D4DA`, dark `#3F3F43` (decorative; input borders and focus ring use `accent`, ≥ 3:1). Default theme: **follow OS** (light/dark), user override in Settings.

### Type scale (px / ≈pt)
UI font: system UI font (macOS: Tk's `TkDefaultFont` resolves to SF; Windows: Segoe UI Variable → Segoe UI; **no SF is bundled**). Fallback bundled: **Inter** (SIL OFL 1.1). Mono: **JetBrains Mono** (OFL 1.1) or system (Menlo / Cascadia Mono).
Page title 26/20 bold · Section 15/11 semibold · Body 13/10 regular · Caption 12/9 · Mono console 12/9. Only two weights: regular and semibold.

### Spacing grid
8-px base (4 for tight). Page padding 28; card padding 14×16; card gap 14; control height 32; sidebar row 30; radius 12 (cards), 8 (controls), 7 (nav), 10 (chips).

### Components
- **Sidebar** 224 px, `sidebar` fill, group headings 11 px semibold muted (sentence case, not caps), items 30 px with 18-px icon (accent-tinted), selected = accent pill with on-accent text.
- **Top bar** 52 px: app title, segmented control **Sample / Live ADB**, spacer, device popup (icon + mono address + status dot + chevron), icon refresh button.
- **Cards** white on `bg`, 1-px line + soft shadow (light) / no shadow (dark), 12-px radius.
- **Buttons:** default = outlined surface; primary = filled accent; caution = outlined, caution-coloured text + ⚠ icon; danger = outlined red text, confirm dialog before run; height 32, radius 8; icon + label; focus = 2-px accent ring offset 2.
- **Console:** docked panel, 12-px mono, line number gutter, timestamp (muted), tag (accent), error/warn rows tinted; toolbar one row (Copy, Clear, Stop).
- **Status chips:** pill, tinted background + text colour + (in production) 12-px icon so state is not colour-only.
- **Tables:** 28-px rows, no vertical lines, hover tint, sticky header, zebra off.
- **Iconography:** outline icons 18 px, 1.75 stroke. Production: **Lucide** (ISC licence) or **Phosphor** (MIT), pre-rendered to PNG ×1/×2; tinted per theme (render two colour sets or recolour at load).

### Feasibility
| Need | Tkinter (stdlib) | Notes |
|---|---|---|
| Rounded cards, pills, segmented control | Yes, drawn on `Canvas` (polygon `smooth=True` or arc+rect) | Edges are not anti-aliased on Windows/Linux Tk; looks noticeably rougher than the mockup at 100 % scale |
| Soft shadows, translucency/vibrancy | **No** (can fake 1–2 px offset lines) | The mockup's light-mode shadow would become a hairline border |
| Light + dark switching | Yes with token swap + widget re-skin | Needs every widget to be token-driven; moderate work |
| Follow OS appearance | macOS: partial (`defaults read` / `tk::unsupported::MacWindowStyle`) ; Windows: registry via `winreg` | OK, stdlib |
| Native-feeling fonts | macOS system font yes; Windows Segoe UI | Same as today but with a real scale |
| Inter bundled | Yes via the ctypes registration | Risk R1 |

Toolkit alternative: **PySide6/Qt** gives real anti-aliasing, shadows, DPI handling and QSS — the Meridian look is most faithful there. Cost: PyInstaller exe grows by tens of MB (measure; commonly 50–100 MB onefile), adds an LGPL runtime dependency, breaks the "standard library only" rule, and needs a rewrite of the ~1100-line UI layer. **Owner decision** if chosen.

**Effort:** foundation M + A-specific theming L ≈ **L** in Tkinter (dual themes, rounded/shadow approximations). **Risks:** rounded-corner roughness on Windows; light mode exposes every unthemed widget; two full themes doubles QA.

---

## Direction B — "Fluent Bench"

**Pitch:** a Windows 11-native-feeling workbench — NavigationView sidebar, command bar, InfoBar banners and compact 4-px controls.
**Reference (inspired by):** Microsoft Fluent 2 / Windows 11 apps (Settings, Terminal, Dev Home) — accent pill on selected nav item, layered surface (`bg` → `surface`), bottom-underlined focused inputs, switches, InfoBar.

![B dashboard dark](mockups/png/B-fluent-bench-dashboard-dark.png)
![B logs light](mockups/png/B-fluent-bench-logs-light.png)

Mockups: `mockups/B-fluent-bench-dashboard.html`, `mockups/B-fluent-bench-logs.html` (png in `mockups/png/`).

### Colour tokens
**Light:** `bg` #F3F3F3 · `surface` #FFFFFF · `sidebar` #EBEBEB · `text` #1A1A1A · `muted` #5A5A5A · `accent` #0F6CBD · `onaccent` #FFFFFF · `safe` #0E700E · `caution` #835B00 · `danger` #B10E1C · `safebg` #DFF6DD · `cautionbg` #FFF4CE · `dangerbg` #FDE7E9 · `console` #FFFFFF
Contrast: text/bg 15.7 · muted/surface 6.9 · accent/surface 5.4 · onaccent/accent 5.4 · safe/safebg 5.5 · caution/cautionbg 5.5 · danger/dangerbg 6.0 · consoletext/console 17.4
**Dark:** `bg` #202020 · `surface` #2B2B2B · `sidebar` #1B1B1B · `text` #FFFFFF · `muted` #C2C2C2 · `accent` #479EF5 · `onaccent` #001B33 · `safe` #6CCB5F · `caution` #FCE100 · `danger` #FF99A4 · `safebg` #1E3A1B · `cautionbg` #433519 · `dangerbg` #4A1F26 · `console` #171717
Contrast: text/bg 16.3 · muted/surface 7.9 · accent/surface 5.0 · onaccent/accent 6.2 · safe/safebg 6.2 · caution/cautionbg 9.0 · danger/dangerbg 6.8 · consoletext/console 16.0
Borders `#E0E0E0` / `#3A3A3A` (card stroke, decorative); input stroke `#D0D0D0` / `#505050` plus accent bottom border on focus. Default: follow Windows app mode.

### Type scale
UI: **Segoe UI Variable / Segoe UI** (Windows system font, not bundled — we only *use* it where installed); macOS/Linux fallback **Inter** (OFL). Mono: **Cascadia Mono** (OFL 1.1; bundle) or Consolas.
Title 24/18 semibold · Subtitle 16/12 semibold · Body 14/10.5 · Caption 12/9 · Mono 12.5/9.5.

### Spacing
4-px base, Fluent steps 4/8/12/16/24. Nav row 36 (item gap 2), control height 32, card padding 16, radius 8 (card), 4 (controls, chips, InfoBar), page padding 24.

### Components
- **Sidebar** 260 px, same colour as `bg` (Mica-like flat), 20-px icons, 36-px rows, selected = raised `surface` + 3-px accent bar at left, icon turns accent.
- **Top bar:** thin title row (logo, name, mode) + **command bar** per page (page title 24 left; device combo with accent bottom border + Refresh on right).
- **InfoBar:** left 4-px accent stripe + icon + text (used for "Preview mode — no ADB commands executed", errors, success).
- **Buttons:** standard (outlined), accent (filled), subtle (transparent), caution (amber outline), danger (red outline + red text); radius 4, height 32; focus ring 2-px accent + inner 1-px surface.
- **Toggle switches** for Auto-scroll / Wrap; **console** with line numbers, level colours; status chips with 4-px radius (rectangular, Fluent-like).
- **Tables:** 36-px rows (touch-friendly), hover fill, selected = accent tint with left bar.
- **Iconography:** **Fluent UI System Icons** (Microsoft, MIT licence — verify the licence file at adoption) 20-px regular; fallback Lucide.

### Feasibility
| Need | Tkinter | Notes |
|---|---|---|
| Flat layered surfaces, 4-px radius | Yes (small radii survive the lack of anti-aliasing best) | Closest of the three to Tk's strengths |
| Mica / acrylic / real Win11 title bar | **No** | Only dark title bar (DWM attribute) and caption colour on Win11 via `ctypes` |
| Toggle switch, InfoBar, command bar | Yes, custom widgets | |
| Pixel match with real Windows 11 controls | **No** | Users who know Windows will spot non-native scrollbars/text selection → uncanny valley on Windows; on macOS the look is foreign |

Alternative toolkit: **PySide6 + QSS** can imitate Fluent well; third-party Fluent widget libraries exist but check their licences before use (some are GPL — incompatible with redistribution of a closed exe) — **owner decision** if pursued.

**Effort:** foundation M + B-specific ≈ **M–L** in Tkinter. **Risks:** Windows-first look is a weaker fit for the macOS-from-source users; expectation gap vs genuine Fluent apps.

---

## Direction C — "Pitlane"

**Pitch:** a dense, keyboard-first pro tool — dark by default, one indigo accent, mono data everywhere, command palette in the top bar.
**Reference (inspired by):** Linear, Vercel dashboard, JetBrains / VS Code — 28-px rows, hairline borders, monospace metadata, shortcut hints, tables instead of card grids.

![C dashboard dark](mockups/png/C-pitlane-dashboard-dark.png)
![C logs dark](mockups/png/C-pitlane-logs-dark.png)

Mockups: `mockups/C-pitlane-dashboard.html`, `mockups/C-pitlane-logs.html` (png in `mockups/png/`, light + dark).

### Colour tokens
**Dark (default):** `bg` #0B0D10 · `surface` #12151A · `sidebar` #0E1115 · `text` #E7EAEE · `muted` #8E98A5 · `accent` #8B95FF · `onaccent` #0B0D10 · `safe` #3DD68C · `caution` #F5A524 · `danger` #FF6B70 · `safebg` #11302A · `cautionbg` #3A2A0E · `dangerbg` #3F1A1D · `console` #080A0D
Contrast: text/bg 16.1 · muted/surface 6.3 · accent/surface 6.8 · onaccent/accent 7.3 · safe/safebg 7.6 · caution/cautionbg 6.8 · danger/dangerbg 5.5 · consoletext/console 14.1
**Light:** `bg` #F6F7F9 · `surface` #FFFFFF · `sidebar` #EEF0F3 · `text` #111418 · `muted` #586270 · `accent` #4450CC · `onaccent` #FFFFFF · `safe` #0F7A4A · `caution` #8A5300 · `danger` #C42A30 · `safebg` #DDF4E9 · `cautionbg` #FBEBD0 · `dangerbg` #FBE3E4 · `console` #FFFFFF
Contrast: text/bg 17.2 · muted/surface 6.2 · accent/surface 6.4 · onaccent/accent 6.4 · safe/safebg 4.7 · caution/cautionbg 5.4 · danger/dangerbg 4.6 · consoletext/console 18.5
Borders: dark `#262B33` (decorative), light `#DCE0E6`; hover fill dark `#171B21`, light `#EEF0F3`. Risk is always shown by chip **text** (SAFE / CAUTION / DESTRUCTIVE), never colour alone.

### Type scale
UI: **Inter** (OFL, bundled; the system font is the fallback if registration fails). Mono: **JetBrains Mono** (OFL, bundled) — used for addresses, commands, timestamps, chips.
Page title 18/13.5 semibold · Section label 12/9 medium muted · Body 12.5/9.5 · Caption 11/8.5 (minimum, used only for chip/gutter text) · Mono 12/9.
Note: this is the densest scale; body is 12.5 px — still above the audit's 12-px floor, but tests on a real 1080p Windows 100 % display are required.

### Spacing
4-px base. Row 28–30, control height 28, card padding 12×14, gap 10, radius 8 (cards), 6 (controls), 4 (chips), page padding 20. Sidebar 208 px.

### Components
- **Sidebar** 208 px, 28-px rows, 16-px icons, selected = subtle hover fill + accent icon, optional shortcut hints (`G D`, `G L`, `G S`).
- **Top bar** 44 px: logo + name, **command palette** field (`Ctrl K`: jump to page, run any of the 100+ library commands — also solves "no search across commands"), device pill (mono address + status dot), SAMPLE/LIVE chip, Refresh.
- **Quick checks as a table** (Check · Command · Risk · Run) rather than 7 pt-label cards — scans faster and exposes the raw command at readable size.
- **Buttons:** default (outlined), primary (filled indigo, **one per view**), caution / danger = coloured text on outline; danger always opens a confirm dialog with the exact argv. Height 28.
- **Console:** darkest surface, gutter with border, level letter column, tag column in accent, level filter chips `ALL V D I W E` and a `tag:` / `level:` filter syntax, status bar with counters ("14 lines · 2 errors · 2 warnings").
- **Status chips:** mono 10.5 px, 4-px radius, tinted background.
- **Iconography:** **Lucide** (ISC) 16 px, 1.75 stroke — recoloured via the PNG tint pipeline.

### Feasibility
| Need | Tkinter | Notes |
|---|---|---|
| Flat, hairline, square-ish UI | **Yes — best match for Tk** | No shadows/blur/rounded-heavy chrome required |
| Dark default, light variant | Yes | Dark-first reduces the rough-edge issue (no light halos) |
| Command palette | Yes (`Toplevel` + `Listbox`, filter on keypress) | New behaviour — scope separately from the visual work |
| Inter / JetBrains Mono | Yes, bundled with ctypes registration | Risk R1; fallback to system fonts is automatic |
| Level filters, line gutter, row tinting | Yes with `tk.Text` tags (gutter as a second Text/Canvas synced to scroll) | Gutter sync is the fiddly part |

No toolkit change needed. **Effort:** foundation M + C-specific ≈ **M** (the lowest of the three; command palette is optional +S/M). **Risks:** density can feel cold/technical for non-engineers; 12.5-px body must be verified on real hardware; keyboard shortcuts are new behaviour (flag to product owner).

---

## Shared risks
- **R1 Bundled fonts:** per-process registration via `ctypes` works on Windows and macOS in principle but I have not tested it in this repo; fallback to system fonts must be automatic. Font and icon licences (OFL 1.1, ISC, MIT) must be shipped with the exe/README.
- **R2 Windows rendering is untested:** all measurements here come from macOS screenshots and code. First implementation task should capture Windows screenshots at 100/125/150 % DPI.
- **R3 PyInstaller:** added data files (fonts, PNG icons, licences) require changes to `build_exe.bat` (`--add-data`) — packaging task, not covered here.
- **R4 Scope creep:** command palette, shortcuts, themed dialogs and light/dark switching are behaviour additions beyond a pure re-skin; they are optional per direction and listed separately.
