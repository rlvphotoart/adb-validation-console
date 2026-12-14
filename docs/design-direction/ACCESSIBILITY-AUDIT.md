# ADB Validation Console — Accessibility & Usability Audit

Audit of `adb_validation_console.py` at `main` (f1211e1). Standard: WCAG 2.2 AA, applied to a desktop Tk app.
Method: static code review and computed contrast ratios (WCAG relative luminance formula) for every palette pair. I did not run assistive technology (no NVDA/VoiceOver pass). The "Screen readers" section is based on known Tk limits, not a live test. Audit only: no code was changed.

## 1. Summary

| Severity | Count |
|---|---|
| High | 6 (A1–A6) |
| Medium | 8 (B1–B8) |
| Low | 5 (C1–C5) |

The palette is mostly healthy. Body text and status colours pass AA on every surface. The real problems are structural:
- Navigation and action tiles are mouse-only.
- The type scale goes down to 7pt.
- Danger semantics rely on colour and are not wired to the buttons.
- Nothing scales for DPI.

## 2. Colour contrast (computed)

Ratios against each surface. AA needs 4.5:1 for text and 3:1 for UI components and focus indicators.

| Foreground | BG #0C121A | SIDEBAR #101B27 | PANEL #152331 | CARD #1B2D3C |
|---|---|---|---|---|
| TEXT #EAF3F7 | 16.7 | 15.5 | 14.2 | 12.6 |
| MUTED #9AB0BE | 8.4 | 7.7 | 7.1 | 6.3 |
| ACCENT #56C7DA | 9.5 | 8.8 | 8.0 | 7.1 |
| GREEN #52D5A4 | 10.2 | 9.5 | 8.7 | 7.7 |
| AMBER #E8B86B | 10.3 | 9.5 | 8.7 | 7.7 |
| RED #F08080 | 7.3 | 6.7 | 6.2 | 5.5 |
| group labels #6F90A3 (line 212) | 5.5 | 5.1 | 4.7 | **4.2 ✗** |

Other pairs:
- Console text #D9E8EF on #080F17: 15.3. MUTED on console: 8.5. RED on console: 7.4. ACCENT on console: 9.7.
- Tooltip #18242D on #F0F5F7: 14.4.
- Nav active/hover: MUTED on #244456 is 4.58, which passes narrowly. TEXT on it is 9.2.
- White on Accent button #147B91: 4.92 (passes). **On its hover colour #1A9AB1 it is 3.33 ✗ (fails 4.5).**
- White on Danger #703C43: 8.7. White on Caution #67502B: 7.6.
- MUTED on #28475A (hover of TButton, line 155): 4.36 ✗ (marginal fail). Only relevant where muted text sits on a hovered button.
- **Non-text contrast:** BORDER #2A4051 against BG is 1.75, against CARD 1.31 and against PANEL 1.48. All fail the 3:1 requirement for component boundaries (1.4.11). Scrollbar thumb #2A4051 on SIDEBAR is 1.6 ✗.

Text colours pass everywhere except the items marked ✗. Component and border contrast is the main colour failure.

## 3. Findings

### High

**A1 — Sidebar navigation is not keyboard-reachable.** `adb_validation_console.py:214-219`. Nav items are `tk.Label` bound only to `<Button-1>`. Labels are not in the Tab order, have no key bindings and no focus ring. Keyboard-only users can reach only `Ctrl+K` (Shell) and cannot switch pages at all. WCAG 2.1.1, 2.4.7 (fails).
→ Use focusable widgets (ttk.Button/Radiobutton style or `takefocus=1` + `<Return>/<space>` + visible focus) and arrow-key navigation within the group.

**A2 — Command tiles and Dashboard action cards are mouse-only.** `presets()` at 484-502 and 587-592. Frames and Labels with `<Button-1>`. They are not focusable, can't be activated from the keyboard, and favouriting exists only on right-click (`<Button-3>`, line 501), with no keyboard alternative. This blocks running any preset without a mouse. The same pattern is used by the footer "click to copy" label (197) and the Dropdown arrow. 2.1.1 (fails).

**A3 — No visible focus indicator anywhere.** Global: `_style()` (150-170) sets no focus styling. ttk `clam` focus rings are not themed to the dark palette. Custom widgets (Dropdown label `takefocus=1`, line 79) show nothing when focused, because the frame border is a fixed `BORDER`. 2.4.7 and 2.4.13 (fail). The only existing `focus_set()` is the Shell entry (1027).

**A4 — State-changing buttons are not visually distinguished, and danger relies on colour/size cues.** `Danger.TButton` and `Caution.TButton` are defined (158-159) but **never used** (grep: only defined). Package actions "Clear App Data / Uninstall / Disable" (706-711) are built with `self.button()` → plain `TButton`/`Accent`, so they look identical to "Launch App". Safe/destructive distinction exists only on command tiles, as a 7pt coloured word (492) (see B1). 1.4.1, 3.3.4 (fails).

**A5 — Confirmation dialogs are weak for destructive actions.** `execute()` 399-401:
- One generic `askyesno('Confirm ADB command')` for CAUTION and DESTRUCTIVE alike. Same title, same buttons, so a user can't tell them apart. The danger word is only inside the body text.
- Yes is the default button, so a stray Enter confirms a destructive command.
- The dialog doesn't say what is lost: e.g. Clear App Data, Uninstall and Disable have no consequence text (only `reboot` has a custom message).
- No dialog names the target app or package for those commands except via the raw command string.
- Preview mode shows a dialog for every click instead of disabling the controls (324, 390, 433).
3.3.4 (fails for destructive). Also a usability issue.

**A6 — High-DPI / scaling is not handled.** There is no `SetProcessDpiAwareness` (Windows) and no `tk scaling` handling anywhere (grep: none). On Windows without DPI awareness the whole window is bitmap-scaled and blurry at 125–200%. Where Tk is DPI-aware, point fonts scale but pixel-fixed values don't: sidebar `width=215` (202), `rowheight=30` (164), tree column widths (741-743, 1050), `wraplength=980` (471), `minsize(1100,650)` (138), scrollbar `width=9` (168), `geometry('1500x900')` (137, and the saved geometry is restored without checking screen size). At 150–200% scaling or a 1366×768 laptop, `minsize` plus fixed columns produces clipping or an unreachable lower pane. 1.4.4, 1.4.10 (fails). The app also has no in-app text scale control.

### Medium

**B1 — Type scale is too small.** Sizes in pt: 7 (danger label, 492), 8 (group headers 212, tagline 178, pills 245, FIND 228, COMMAND PREVIEW 193, tile command 495, summary labels 577), 9 (tooltips, field labels 504, checkbuttons, Dropdown 78, mono preview 195). Many are bold uppercase with letter-spacing implied by caps, which hurts legibility. The most safety-relevant text (SAFE/CAUTION/DESTRUCTIVE, line 492) is the smallest, at 7pt. There is no WCAG minimum for font size, but 7–8pt UI text fails common usability guidance (≥10pt body, ≥9pt secondary on Windows/macOS defaults). Tooltips hard-code `'Segoe UI'` (70) rather than `UI_FONT`, so on macOS they fall back to a different face.

**B2 — Connection and run status is conveyed by colour and 8pt caps only.** Pills (245) use colour plus a word, which is OK, but the pill colour is fixed (`ACCENT`/`AMBER`) and does not change with state (`FAILED`, `UNAUTHORIZED`, `CONNECTED` all render in the same colours, 181-182, 343). The words carry the meaning. A user with colour-vision deficiency loses nothing, but sighted users lose the quick glance. Status changes are not announced (see §5). 1.4.1 (passes via text, but weak).

**B3 — Dropdown is a custom widget with limited keyboard support.** `Dropdown` 74-99: opens with Return/space, but Up/Down in the popup depends on the native `tk.Menu`. There is no type-ahead, no Escape handling, and the popup is placed at the widget bottom edge with `tk_popup`, which may overflow the screen. Selected value and arrow-key behaviour are not exposed to the OS. Consider `ttk.Combobox(state='readonly')`, which is already styled (163).

**B4 — Global Ctrl+C binding clobbers normal copy.** `_shortcuts` 252 and `_copy_selection` 1076-1078. `clipboard_clear()` runs before the console selection is read, so pressing Ctrl+C in any Entry (the package field, the remote-path field, the Shell command field) can erase the clipboard before the widget's own handler copies. Pressing Ctrl+C with nothing selected in the console empties the clipboard. Also `Ctrl+L`/`Ctrl+K`/`Ctrl+S` fire while typing in text fields. Only act when focus is the console, and don't clear the clipboard unless there is a selection.

**B5 — Shortcut coverage is thin and undiscoverable.** Defined: F5, Ctrl+L, Ctrl+K, Ctrl+S, Ctrl+C (+Cmd variants on macOS for L/K/S only; **Cmd+C is not bound** (252-256), though macOS Tk usually provides it for Text/Entry natively). No shortcuts for page switching (Ctrl+1…9), Find (Ctrl+F), Stop (essential for long streams), focus console, or Refresh on macOS other than F5 (F5 is awkward on laptops). No shortcut help or menu bar; shortcuts appear nowhere in the UI. 2.1.1 passes only where an alternative exists, and the keyboard alternatives are missing for the mouse-only widgets in A1–A2.

**B6 — Target sizes.** Mostly fine: TButton padding gives about 31–36px high, tree rows 30px, nav rows about 38px. Exceptions: Quiet buttons (160, padding 10×7 at 9pt, about 27px high), checkbuttons, the Dropdown arrow, the tiny 7pt level label, and pointer-only favourite toggle. WCAG 2.5.8 minimum is 24×24 CSS px, which passes; the recommended 32px comfort size is missed on Quiet buttons. Hit targets shrink further if the user lowers the scale.

**B7 — Tab order and grouping follow construction order, not reading order.** The header controls are packed `side='right'`/`left` into a frame (183-187), and sidebar, main and console are three scroll panes. Because the nav items are not focusable (A1), Tab skips from Refresh straight into the main page content. There is no skip-to-content and no way to reach the sidebar scroll area by keyboard. `ScrollPane` binds only `<MouseWheel>` (113-114), so scrolling the pages and sidebar by keyboard (PageUp/Down, arrows) is unsupported, and Linux wheel events (`<Button-4/5>`) are not handled. 2.4.3 and 2.1.1 (fail).

**B8 — Error and empty states are dialog-only and inconsistent.** Errors are shown through modal `messagebox` calls (278, 292, 329, 391, 395, 398, 614, 717, 767…), which steal focus and are dismissed with no record in the console. Inline field validation does not exist (an invalid IP/port shows only a dialog, 614). Empty states are bare: "No devices detected" in the dropdown and "No options available" disabled menu entry (91), with no hint on how to fix it (connect USB, enable debugging, authorise the host). The file browser empty directory and the History/Favorites empty list show nothing explanatory (1045-1050). The error text colour is `RED` on console only; command failures are not summarised anywhere except the console and the small `exit` column. 3.3.1, 3.3.3 (partial).

### Low

**C1 — Hover feedback on nav and tiles is the only affordance** (218-219): hover recolours bg, active page indicated only by bg + bold (527-528), with no `aria-current` equivalent or accent bar. Active vs hover differ only slightly (`CARD` vs `#244456`).

**C2 — Tooltips are hover-only** (`Tooltip` 58-72). No keyboard trigger, not dismissible with Esc, disappear when pointer leaves, and may be offscreen near screen edges (1.4.13 fails). The favourite instruction ("Right-click to toggle favorite", 502) is presented only here.

**C3 — "Click to copy" preview is a Label** (195-198), same issue as A2, and gives no copy confirmation.

**C4 — Treeview selection and heading contrast** inherit clam defaults. Heading TEXT on CARD passes (12.6), but selected-row colours are not set, so the selected state may use the default blue, which clashes with the theme and is not verified against the palette. Rows from `tag_configure('link', AMBER)` rely on colour alone for symlinks (745); the Type column exists, which mitigates it.

**C5 — Console is a disabled Text** (`state='disabled'`, 235-236): selectable, but the caret is not shown, and `insertbackground='white'` is moot. Long-running output auto-scroll behaviour is not user-controllable by keyboard. Fine for sighted keyboard users who can select with the mouse; poor for keyboard selection.

## 4. Safe vs state-changing actions

Current model:
- Three levels exist in `command_library`: SAFE / CAUTION / DESTRUCTIVE. Plus BLOCKED, enforced in `classify_manual` (46-56) and `execute` (398).
- Tiles show the level as a 7pt coloured word. Other pages (Apps, Display, Files, Connection) do not show it at all.
- Confirmation is a single generic dialog for CAUTION and DESTRUCTIVE (A5).
- `classify_manual` is substring-based and can mis-rate: a command containing `root` (e.g. a path) is CAUTION, and `' input keyevent'` needs a leading space to match. The `'reboot'` check is repeated twice, and `rm -` is BLOCKED but `rm` without a dash is not. This is a safety review item for Matei, not an accessibility item, but the UI should never present a "SAFE" badge on a mis-classified command.
- Preview mode (`--preview`) is safe (no ADB), but it leaves all controls looking active and reports via dialog. It needs a persistent banner and disabled run controls.

## 5. Screen readers and Tkinter

- Tk (Win32 and Cocoa) exposes very little to UI Automation / NSAccessibility. Standard native-ish widgets (`ttk.Button`, `ttk.Entry`) are partly exposed on Windows. Custom `tk.Label`/`Frame`/`Canvas` widgets (all nav, tiles, cards, pills, Dropdown) are exposed as unnamed or static text with no role or state, so a screen reader user can't tell they're actionable. On macOS, VoiceOver support for Tk is minimal.
- Live regions do not exist: status pills, console output and progress are not announced. There is no way to set an accessible name or description.
- Therefore the app cannot be made fully screen-reader accessible in Tk. This is a platform limit, and the redesign should state that plainly. Mitigations: prefer native `ttk` widgets, give every control a visible text label, keep output available as plain selectable text/files, provide keyboard parity, and avoid state conveyed only visually.
- If screen-reader support becomes a requirement, the realistic option is a different toolkit (Qt/PySide6 with QAccessible, or a web UI), which is a product decision for the owner. Not recommended for now; document the limitation instead.

## 6. Requirements for any new visual direction (must-meet)

Contrast
1. All text ≥ 4.5:1 against its actual surface, including hover/active/selected/disabled-enabled states; large text ≥ 3:1. Keep the current MUTED ≥ 7:1 on all surfaces as the floor for secondary text, and raise the group-header colour (#6F90A3 or equivalent) to ≥ 4.5:1 on CARD.
2. Component boundaries, input borders, focus indicators and the scrollbar thumb ≥ 3:1 against adjacent colours. The current BORDER is 1.3–1.75 and must be replaced.
3. Button hover/pressed states must keep ≥ 4.5:1 label contrast (current Accent hover is 3.33).
4. Provide a tested high-contrast variant (or ensure the default meets it); don't rely on colour alone for safe/caution/destructive and connection state.

Typography and scaling
5. Minimum 10pt (13px) for body, 9pt only for tertiary non-essential metadata, never below 9pt; no 7–8pt bold caps. Safety labels (SAFE/CAUTION/DESTRUCTIVE) ≥ 10pt.
6. Use `UI_FONT`/`MONO_FONT` consistently (including tooltips). Define sizes in one scale table, not inline.
7. DPI-aware startup on Windows (`SetProcessDpiAwareness`/per-monitor v2) and `tk scaling` derived from the system. Express sizes (sidebar width, row heights, columns, wraps, paddings) in scale-relative units. Verify at 100/125/150/200% on Windows and Retina macOS, and at 1366×768. Clamp restored geometry to the visible screen.
8. Layout must reflow at 200% text with no clipped controls, using minsize relative to scale.

Keyboard and focus
9. Every interactive element is reachable by Tab/Shift+Tab in reading order and activated with Enter/Space. This includes nav, tiles, cards, dropdowns and copy targets. No mouse-only (right-click) functions without a keyboard equivalent.
10. A 2px (or thicker) focus ring in a ≥ 3:1 colour on every focusable widget, in all states.
11. Nav supports arrow-key movement; pages have shortcuts (e.g. Ctrl/Cmd+1..9); add Ctrl/Cmd+F (find), Esc to stop/cancel and close popups, and a visible shortcut cheatsheet (F1 or `?`). Provide Cmd equivalents on macOS for every Ctrl shortcut. Global shortcuts must not hijack text entry (fix B4).
12. Scroll areas respond to keyboard and to all platform wheel events.
13. Tooltips must also appear on focus, be dismissible with Esc, and never be the only place information appears.

Safe vs destructive
14. Three distinct, consistently applied button treatments (safe / caution / destructive), each carrying an icon or text label as well as colour. Use the same on every page, with the badge shown wherever a command can run, not only on tiles. Wire up `Danger`/`Caution` styles.
15. Destructive confirmations: dialog title and body name the action, the exact target (package/device serial) and the consequence; the default focus is on Cancel; destructive confirm button labelled with the verb ("Uninstall", "Clear data"), not Yes/No. Consider type-to-confirm for data-loss actions.
16. Preview mode: persistent banner, run controls visibly disabled with a reason (not a dialog on every click).
17. A command preview is shown before any non-SAFE action, using the same text that will run.

Feedback, errors and empty states
18. Errors are inline and persistent (next to the field or in the console with an error style plus text prefix such as "Error:"), not modal-only. Each states what happened and what to do next.
19. Every empty state (no devices, no packages, empty folder, no history/favourites) explains why and the next step, with an action where possible (Refresh, Open Settings).
20. Status (connection, running/idle, last result) is shown as icon + text, never colour alone, and each state has a distinct treatment. Busy operations show progress or a cancel affordance.

Targets and pointer
21. Interactive targets ≥ 32×32px logical (24×24 absolute minimum), with ≥ 4px spacing. Quiet buttons and arrows included.
22. Hover is never the only affordance for an action.

Screen-reader reality
23. Use native `ttk`/Tk widgets for anything interactive where possible; give each a text label; keep every result available as plain text and saved files. Document that full screen-reader support is out of scope for Tkinter, and obtain an owner decision before any toolkit change.

## 7. Suggested remediation order (for Andrei's organisation)

1. A1/A2/A3/B7 — keyboard + focus foundation (one focusable-widget helper used by nav, tiles, cards).
2. A4/A5 — wire danger styles and rewrite confirmations; preview-mode banner.
3. A6/B1 — DPI awareness and type scale.
4. Palette fixes: border/thumb/focus colours, Accent hover, group header colour.
5. B4/B5 — shortcut hygiene and a cheatsheet; B8 inline errors and empty states.

## 8. Not verified / limits

- No assistive technology was run, and no live screenshots were measured. Pixel sizes for target-size estimates come from code padding and fonts, and should be re-measured on Windows and macOS.
- Windows DPI behaviour is inferred from the absence of DPI calls; confirm on a Windows 10/11 machine at 150%.
- Line numbers refer to commit f1211e1; the parallel visual-redesign work (RLV-55) may shift them.
