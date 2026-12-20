# ADB Validation Console

Portable, local desktop utility for Android Automotive / IVI validation. Python 3.9+, Tkinter and the standard library are sufficient to run from source on Windows or macOS. It never calls a cloud service.

## Interface previews

These screenshots show the running application ("Road map" design) in `--preview` mode. The visible **SAMPLE DATA**, **PREVIEW**, **SAMPLE DEVICE** and **[SAMPLE]** labels identify built-in sample data; no ADB commands were executed. They demonstrate the interface, not a connected Android/IVI device or completed device validation. [Screenshot provenance](docs/screenshots/README.md)

![ADB Validation Console Dashboard in sample-preview mode](docs/screenshots/adb-dashboard-preview.jpg)

**Dashboard:** the connection route (this laptop → ADB server → TCP/IP or USB link → device → evidence pack, each stop showing its live state), quick checks for device information, live logcat, validation snapshots and Bluetooth, the evidence table with per-check status, and the Target panel with device properties and the session console. The displayed target, route, evidence and console output are sample fixtures.

![ADB Validation Console Shell page with an unexecuted example command in sample-preview mode](docs/screenshots/adb-shell-preview.jpg)

**Shell:** choose an Android shell command or ADB command and enter one command at a time. This view shows `getprop ro.build.type` typed into the command field; **Run was not pressed**. The console still contains the same sample output.

## Put it beside Platform Tools

```text
C:\platform-tools\
  adb.exe
  AdbWinApi.dll
  AdbWinUsbApi.dll
  fastboot.exe
  adb_validation_console.py
  platform_tools.py
  command_library.py
  config_manager.py
  remote_browser.py
  Launch_ADB_Console.bat
  build_exe.bat
```

Double-click `Launch_ADB_Console.bat`. Alternatively, type `cmd` in the Explorer address bar while in `platform-tools`, then run `python adb_validation_console.py` (or `py -3 adb_validation_console.py`). If you build an EXE, copy `dist\AdbValidationConsole.exe` beside `adb.exe` and double-click it. Python is not needed to run that EXE.

On macOS, review the source UI with `python3 adb_validation_console.py`. It can use the installed `adb` from PATH. Run `python3 adb_validation_console.py --preview` for a labeled sample view that executes no ADB commands. A packaged macOS app is not included yet.

Discovery order: EXE directory when frozen, source directory, current working directory, saved Platform Tools folder, system PATH. Every ADB process receives the absolute ADB path and its directory as the working directory. `adb version` and `adb devices -l` run at startup. If ADB is missing, choose a Platform Tools folder in Settings.

## Use

Select an online, authorized device from the top selector. Commands targeting a device include `-s SERIAL`. Buttons display their exact command in the preview bar before execution. Safe reads run immediately; state-changing commands ask for confirmation. The Stop button terminates active streams and cancellable report/bugreport commands. F5 refreshes devices, Ctrl+L clears console, Ctrl+K opens Shell, Ctrl+S saves console.

On macOS, Command+L, Command+K, and Command+S also work. Click the command preview footer to copy its full command.

Right-click a preset button to add/remove a favorite. History and favorites are stored in `adb_console_config.json` beside the application. `ADB_Output` beside the application contains Bugreports, Logcat, Screenshots, ScreenRecords, Pulls, Reports and SupportBundle. Copy logcat files and support bundles only after reviewing them: they can contain device identifiers and private diagnostic data.

## Commands and areas

- **Connection:** devices, server start/kill/reconnect, USB/TCP mode, connect/disconnect/reconnect target.
- **Device/build/security:** selected `getprop` fields, `uname`, `id`, `getenforce`, verified boot, root/unroot, factory paths and SELinux denials.
- **Logs/kernel/input:** live and saved logcat, Python text/regex filters and log levels, dmesg presets, input device discovery and live getevent.
- **Apps/processes:** package lists, package details, force stop, clear, launch, uninstall, disable/enable; ps, top, activity stack.
- **Files/display:** list, push, pull, screenshot, screenrecord, resolution, density, keyevents.
- **Device file browser:** the Files page opens `/sdcard` on the selected device, shows names, type, size, modification time and permissions, and supports Up, Go, Refresh, quick paths, name filtering and double-click folder navigation. Pull copies a selected file or folder to a chosen local directory. Push copies a chosen local file into the current device folder and requires confirmation. Browser push targets are limited to `/sdcard`, `/data/local/tmp` and equivalent emulated storage; factory and system paths are read-only.
- **Network/Bluetooth/audio/automotive:** IP/route/neighbors, connectivity/wifi, Bluetooth, audio/media, car_service and service list.
- **Diagnostics:** 16 dumpsys presets, custom service, storage/system reads, reboot controls, validation snapshot and zipped support bundle.
- **Shell:** custom ADB or Android shell subcommands. Arguments are parsed into a list; the app never invokes a host shell or `shell=True`.

## Build on Windows

Run `py -3 -m pip install pyinstaller`, then double-click `build_exe.bat`. The output is `dist\AdbValidationConsole.exe`; copy it to the folder containing `adb.exe` and its DLLs. The source launcher still works without PyInstaller. A Windows build should be smoke-tested on the target corporate image before relying on it for validation work.

The GitHub repository builds a Windows x64 executable on every push to `main`, or manually from **Actions → Windows executable → Run workflow**. Open a successful run and download the `ADB-Validation-Console-Windows-x64` artifact. Extract `AdbValidationConsole.exe` and `SHA256.txt`; put the EXE beside Android Platform Tools (`adb.exe` and its DLLs), or choose the Platform Tools folder in Settings. Actions artifacts are retained for 30 days; this download is an Actions build artifact, not a permanent, tagged GitHub Release. GitHub Actions verifies source tests and the executable file format; opening the GUI and using a real device still require a Windows machine.

## Boundaries

Validation so far covers automated source tests, the macOS UI in sample preview mode, and Windows executable format/checksum checks. End-to-end operation with a live Android/IVI device and a Windows GUI/device smoke test remain unverified. Preview data demonstrates the interface and does not establish device compatibility or production readiness.

The tool does not provide an interactive `adb shell` terminal; the Shell page runs one command at a time. Android permissions, root availability, vendor service names and `dmesg` access vary by build. Live logcat/getevent and screenrecord end through Stop. Some long Android operations may leave a partial output file after cancellation. ADB output is decoded as UTF-8 with replacement for invalid bytes. Manual command blocking is a convenience check, not a security sandbox; review command previews before running custom commands. No flashing, partition modification, factory reset or SELinux changes are implemented; typed commands that remount partitions, sideload, change verity or flash are blocked or need confirmation. The only privilege change is the **ADB Root / ADB Unroot** preset, which asks for confirmation and works only on debuggable builds.

The device file browser uses Android `ls -la` output. Most current Android builds support this format; unusual vendor `ls` formats may leave some rows unparsed, which the page reports. The browser has been tested with sample listings and on macOS without a connected device, but it still needs a live Android/IVI check for the target build.

## Code contract (EGM)

This section is the code-verified contract for agents and maintainers. Each entry cites `[file:symbol]`. It describes what the code does today, not intended behaviour.

### Local Interface & Invariants

**Interface**
- `adb_validation_console.py` is the entry point: `App(tk.Tk)`, started by `App().mainloop()`. Flags: `--preview` (sample data, no ADB commands run), `--paper` (default) / `--night`; `--light` is kept as an alias of `--paper`. [adb_validation_console.py:App] [adb_validation_console.py:_saved_theme]
- `App.execute(args, device=True, danger='SAFE', timeout=30, filter_text='', label='')` runs one-shot ADB commands with preview, confirmation and history handling. `run_preset`, `run_manual`, history "Run Again" and the simple page actions call it. [adb_validation_console.py:App.execute]
- Other workflows call `tools.run` / `tools.start` directly, skipping `execute`: `full_info`, device refresh, input-device discovery, `browse_remote`, `screenshot`, `capture_to_file` (bugreports), `snapshot`, `bundle` and the streams. [adb_validation_console.py:App.full_info] [adb_validation_console.py:App.snapshot] [adb_validation_console.py:App.bundle] [adb_validation_console.py:App.start_stream]
- `App.start_stream` / `App.stop` handle the long-running streams: live logcat, getevent and screenrecord. [adb_validation_console.py:App.start_stream]
- `App.snapshot` writes the validation snapshot; `App.bundle` builds the zipped support bundle. Both run the `SNAPSHOT` items. [adb_validation_console.py:App.snapshot] [adb_validation_console.py:App.bundle]
- UI building blocks and constants: `Tooltip`, `Dropdown`, `ScrollPane`, `FlatButton`, `NavItem`, `Icon` / `draw_icon` / `ICONS` (Canvas-drawn line icons), `badge`, `THEMES` (`paper`, `night`), `OUT` (`BASE/'ADB_Output'`). [adb_validation_console.py:Tooltip] [adb_validation_console.py:THEMES] [adb_validation_console.py:OUT]
- Module-level helpers: `route_stages(state)` (pure: Dashboard connection-route stops and their `ok`/`warn`/`pending`/`fail` states), `evidence_status(...)` / `status_style`, `parse_adb_version`, `pick_font`, `theme_name`, `risk_style`, `log_level_tag`, `filter_lines` (an invalid regex is matched literally), `classify_manual(args)` → `BLOCKED|DESTRUCTIVE|CAUTION|SAFE`, `safe_serial`, `stamp`, `clock`. [adb_validation_console.py]
- `command_library.py`: `Command` (frozen dataclass); `COMMANDS` (dict keyed by preset name); `add(...)` (tokenises a static string with `shlex.split`); `INFO_PROPS` (16 `ro.*` properties); `SNAPSHOT` (`(label, argv, needs_device)` items). Danger levels: `SAFE`, `CAUTION`, `DESTRUCTIVE`. [command_library.py:Command] [command_library.py:add]
- `config_manager.py`: `BASE` (the EXE directory when frozen, otherwise the source directory); `CONFIG = BASE/'adb_console_config.json'`; `DEFAULT`; `Config` with `.path`, `.data`, `save()` → `bool` and `add_history(record)`. [config_manager.py:Config]
- `platform_tools.py`: `PlatformToolsManager(configured, executable, source, cwd, which)` (the last four are injectable for tests) with `detect()`, the `directory` property (raises `FileNotFoundError` without ADB), `argv(args, serial)`, `run(args, serial, timeout=30, stop=None)` → `Result`, and `start(args, serial, binary=False)` → `Popen`. Also `Device`, `parse_devices(output)` and `friendly_error(result)`. [platform_tools.py:PlatformToolsManager]
- `remote_browser.py` (pure functions): `RemoteEntry`, `normalize_remote_path`, `child_path`, `parent_path`, `safe_push_target`, `list_command`, `parse_long_listing(output, directory)` → `(entries, skipped)`, `display_size`. [remote_browser.py]

**Invariants**
- Worker threads never touch Tk directly. They queue callbacks on `App.jobs`, and the main loop drains the queue every 80 ms. All ADB I/O runs in daemon threads. [adb_validation_console.py:App.ui] [adb_validation_console.py:App.worker]
- Guards live in two places, so a new check added only to `execute` does not cover every path:
  - `execute` stops in preview mode, when ADB is missing, or when `device=True` and the *selected* device is not in state `device`. `BLOCKED` never runs, and any level other than `SAFE` needs a yes/no confirmation.
  - `serial()` returns `None` in preview mode or when no authorised device is selected. The direct `tools.run` callers stop on that `None`, but have no confirmation and write no history.
  - `reconnect_target` uses neither. It has its own preview check, which returns before the target is saved, then asks its own yes/no question and calls `tools.run` directly.

  [adb_validation_console.py:App.execute] [adb_validation_console.py:App.serial] [adb_validation_console.py:App.reconnect_target]
- Every ADB process is started with an argv list, `cwd` set to the ADB directory and `stdin=DEVNULL`. Nothing uses `shell=True`. `run()` kills the process on timeout or when its stop event is set, and decodes output as UTF-8 with replacement. [platform_tools.py:PlatformToolsManager.run]
- ADB discovery order at startup: EXE directory (when frozen, or when the executable name starts with `adbvalidationconsole`), source directory, current working directory, configured folder, then `PATH`. A binary in the source directory or the current working directory takes precedence over the saved folder. Choosing a folder in Settings overrides discovery for the rest of the session; the folder must contain `adb.exe` or `adb`. [platform_tools.py:PlatformToolsManager.detect] [adb_validation_console.py:App.choose_tools]
- Only one stream runs at a time, and device auto-refresh pauses while it runs. The refresh interval is at least 5 s. A refresh re-reads the device header (Android, build, root, SELinux) only when the selected device or its state changed, or after a command ran.
- The on-screen console keeps the last 50,000 lines (`MAX_CONSOLE_LINES`). Live logcat is saved in full to `ADB_Output/Logcat`.
- Background jobs register a cancel event with `_track()` and always release it and the busy count in `finally`. Snapshot and bundle failures are reported in the console instead of leaving the status at RUNNING. A screenshot that times out kills its `adb` process. [adb_validation_console.py:App.start_stream] [adb_validation_console.py:App._periodic_refresh]
- Input validation happens before `execute`:
  - The TCP target needs an IP matching `[A-Za-z0-9.:-]+` and a port from 1 to 65535.
  - Package names must look like `a.b[.c]`.
  - Key events must be `KEYCODE_*` names or digits.
  - Dumpsys service names must match `[\w.]+`.

  [adb_validation_console.py:App.target] [adb_validation_console.py:App.package_action] [adb_validation_console.py:App.send_keyevent] [adb_validation_console.py:App.custom_service]
- Remote paths must be absolute and contain no NUL, CR or LF. Child names cannot be `.`, `..`, or contain `/`. Browser push is allowed only under `/sdcard`, `/data/local/tmp` or `/storage/emulated/0`, checked after normalisation. Listing uses `ls -la -- <quoted dir>/`. [remote_browser.py:normalize_remote_path] [remote_browser.py:safe_push_target] [remote_browser.py:list_command]
- `classify_manual` uses substring matching on the joined, lowercased argv. It is a convenience check, not a sandbox. The joined text starts with a space, so patterns such as `' push '` also match the first word in ADB mode. Levels:
  - `BLOCKED`: factory reset, format, wipe, unlock, flash, `setenforce`, `rm -…`, `mkfs`.
  - `DESTRUCTIVE`: `pm clear`, uninstall, `disable-user`, reboot, `rm`, `remount`, `sideload`, `disable-verity`/`enable-verity`.
  - `CAUTION`: root/unroot, `logcat -c`, screenrecord, `input …`, `push`, `tcpip`, `install`, `am force-stop`, `monkey -p`, `pm enable`, `kill-server`, `disconnect`, `settings put`, `svc …`.

  Anything else is `SAFE`. `tests/test_core.py` covers each level. History "Run Again" strips the recorded `-s SERIAL` and re-runs on the selected device. [adb_validation_console.py:classify_manual] [adb_validation_console.py:App.run_manual] [adb_validation_console.py:App.history_page]
- `pull_file` (the manual remote path field) has no remote-path guard and no confirmation. Pulling a folder from the browser asks for confirmation. [adb_validation_console.py:App.pull_file] [adb_validation_console.py:App.browser_pull_selected]
- Config loading starts from a deep copy of `DEFAULT` and silently ignores unreadable or non-dict JSON. Value types are not validated. History is newest-first and capped at 200 entries. `save()` returns `False` on `OSError` instead of raising, so a read-only folder loses settings and history but does not stop commands or closing the window. [config_manager.py:Config]
- The theme is fixed at import. Changing it needs a restart. Saved values from before the redesign (`dark`, `light`) start on `paper`. Fonts are not bundled: `resolve_fonts` picks the first installed family of `UI_FONTS`, `HEAD_FONTS` and `MONO_FONTS` (Barlow / Barlow Condensed / IBM Plex Mono, then platform fallbacks such as Bahnschrift, Segoe UI and Consolas on Windows). [adb_validation_console.py:_saved_theme]

**Side Effects**
- On import, `adb_validation_console.py` creates `ADB_Output/{Bugreports,Logcat,Screenshots,ScreenRecords,Pulls,Reports,SupportBundle}` under `BASE`, and reads `adb_console_config.json`. If `BASE` is not writable, this raises before the window opens. [adb_validation_console.py:OUT] [adb_validation_console.py:_saved_theme]
- Files written under `ADB_Output`:
  - `Logcat/logcat_<serial>_<stamp>.txt` (live and saved logcat)
  - `Screenshots/*.png` (written only if the data has a PNG header)
  - `ScreenRecords/recording_<stamp>.mp4`
  - `Bugreports/bugreport_<serial>_<stamp>.zip`
  - `Reports/ValidationSnapshot_<stamp>.txt`
  - `SupportBundle/SupportBundle_<stamp>.zip`, containing `NN_<label>.txt`, `bugreport.zip` (stored without recompression) and `manifest.json`. The working folder `SupportBundle/<stamp>/` is deleted once the zip is complete, and kept if zipping fails.

  [adb_validation_console.py:App.start_stream] [adb_validation_console.py:App.screenshot] [adb_validation_console.py:App.bundle]
- Files written to a location the user picks: Save Console (`console_<stamp>.txt`), Bugreport As, and pull destinations (written by `adb pull`). [adb_validation_console.py:App.save_console] [adb_validation_console.py:App.bugreport_as] [adb_validation_console.py:App.pull_file] [adb_validation_console.py:App.browser_pull_selected]
- On the device, screen recording writes `/sdcard/validation_recording.mp4`. Presets and manual commands can change device state:
  - reboot, root/unroot
  - `logcat -c`
  - key events
  - `tcpip`
  - push (browser and manual)
  - package clear, uninstall, disable, enable, force-stop and monkey launch

  [adb_validation_console.py:App.start_recording] [adb_validation_console.py:App.package_action] [adb_validation_console.py:App.push_file] [command_library.py:add]
- `adb_console_config.json` is written atomically (`.json.tmp` then replace). It is written after every `execute` run (history), and when target, Platform Tools folder, favourites, theme or window geometry change. [config_manager.py:Config.save] [adb_validation_console.py:App._finish]
- Other host effects: the console, preview and history copy actions write to the clipboard. Ctrl+C copies the console selection and leaves the clipboard untouched when nothing is selected. `open_folder` calls `os.startfile` on Windows and `open` on macOS. [adb_validation_console.py:App.copy_console] [adb_validation_console.py:App.open_folder]

### Subdirectories & System Boundaries
- `docs`: [./docs/README.md](./docs/README.md) - Documentation and the design-direction mockup tooling. Nothing in it is imported by the application.
- `tests`: `unittest` suites for the core helpers, the remote browser and the theme (no contract file).

### Global Invariants
- Runtime code uses only the Python standard library and Tkinter, and makes no network calls except ADB itself and commands sent to the device. [adb_validation_console.py:imports] [platform_tools.py:imports]
- At runtime only `adb_validation_console.py` imports the other four root modules (the tests import them too). Processes are started only by `platform_tools.py` (ADB) and `App.open_folder` (`open` on macOS). Files are written only by `config_manager.py` and `adb_validation_console.py`.

### Global Side Effects
- ADB server and device: commands sent through `PlatformToolsManager`.
- Local disk: `ADB_Output/` and `adb_console_config.json`, both beside the application (`BASE`), plus files saved or pulled to locations the user picks.

### System Verification
- Run: `python -m unittest discover -s tests -v` (the same as CI in `.github/workflows/windows-exe.yml`, which also runs `py_compile` on the five root modules).

## Project case study

[Read the project case study](https://radulucavictor.ro/projects/adb-validation-console/) for the workflow problem, my contribution and verification context. See [Radu Luca Victor's professional portfolio](https://radulucavictor.ro/) for engineering delivery, automotive validation, independent digital projects and the full CV.
