# ADB Validation Console

**A desktop app for the ADB commands you keep retyping.** Collect logs, device info, screenshots and a zipped support bundle from Android and Android Automotive devices, without leaving one window.

Runs locally with no cloud calls. No Python packages to install.

![Dashboard with the connection route, quick checks and evidence table](docs/screenshots/adb-dashboard-preview.jpg)

*Screenshot from preview mode, with sample data.*

## Why use it

- **92 ready-made commands** for logs, apps, network, Bluetooth, audio, display, SELinux, kernel and `car_service`. See the [full list](COMMANDS.md).
- **You see the exact command** before it runs, and you can copy it.
- **Validation snapshot in one click:** a report of the device state, or a zipped support bundle to attach to a bug.
- **Live logcat** with level, text and regex filters, saved to a file.
- **Device file browser** with push and pull. System paths are read-only.
- **Asks before it changes anything.** Read commands run at once; commands that change the device need confirmation.

## Try it without a device

```
git clone https://github.com/rlvphotoart/adb-validation-console
cd adb-validation-console
python adb_validation_console.py --preview
```

Preview mode shows sample data and runs no ADB commands.

## Install

**Windows, no Python needed**

1. Download the ZIP from the [latest release](https://github.com/rlvphotoart/adb-validation-console/releases/latest) and extract it.
2. Put `AdbValidationConsole.exe` in the same folder as `adb.exe`, or choose your [Platform Tools](https://developer.android.com/tools/releases/platform-tools) folder in Settings.
3. Double-click it.

The EXE is not code-signed, so Windows may show a warning. SHA-256 checksums are attached to the release.

**Windows or macOS, from source**

You need Python 3.9 or newer with Tkinter, and `adb`. Run `python adb_validation_console.py`. The app finds `adb` in its own folder, in your PATH, or where you point it in Settings.

## Shortcuts

| Key | Action |
|---|---|
| F5 | Refresh devices |
| Ctrl+K | Open Shell |
| Ctrl+L | Clear console |
| Ctrl+S | Save console |

On macOS, use Command instead of Ctrl, and `python3` instead of `python` in the commands above.

## Project status

Automated tests run on every push to `main`. The app has **not yet been fully tested with a live device on Windows**, so reports from real devices are very welcome.

- It worked, or it didn't? [Open an issue](https://github.com/rlvphotoart/adb-validation-console/issues) with your Android version and device type.
- Logs and support bundles can contain device identifiers and private data. Review them before you share them.
- The app has no flashing or factory reset features. Its command blocking is a convenience check, not a security sandbox.

If it saves you some typing, a star helps other testers find it.

## More

- [Command reference](COMMANDS.md)
- [Usage, building the EXE and known limits](docs/USAGE.md)
- [Code contract for contributors](docs/CODE-CONTRACT.md)
- [Project case study](https://radulucavictor.ro/projects/adb-validation-console/)

Built by [Radu Luca Victor](https://radulucavictor.ro/), automotive validation engineer.
