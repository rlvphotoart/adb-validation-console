# Screenshot provenance

Both images are captures of the running ADB Validation Console on **20 December 2026, Europe/Bucharest**, launched with `--preview`, after the "Road map" redesign. They were captured on Linux (Python 3.12, Tk 8.6) on a virtual X display at 1440 × 900 pixels and saved as JPEG with metadata stripped. Barlow, Barlow Condensed and IBM Plex Mono were installed on the capture machine; on Windows and macOS the application uses the first installed family of its fallback chain (for example Bahnschrift, Segoe UI and Consolas on Windows), so letterforms differ slightly.

The Dashboard retains the visible **SAMPLE DATA** header tag and **[SAMPLE]** indicators, and its Target panel states "Preview mode · sample device, no command executed". The Shell page was opened from the sidebar; `getprop ro.build.type` was entered without pressing Run, and the page also shows the **PREVIEW** and **SAMPLE DEVICE** status pills. Device details, the connection route, the evidence table and console output come from built-in sample fixtures. No ADB command or real-device result is shown.

These images demonstrate interface layout and available controls. Live Android/IVI operation and Windows GUI/device acceptance remain separate, unverified checks. The captures contain only the application window.

| Image | SHA-256 |
| --- | --- |
| [Dashboard preview](adb-dashboard-preview.jpg) | `517a2c2a5cf00acb13847000c62f785a5043750e1555b3e15569e0446f48ebc7` |
| [Shell preview](adb-shell-preview.jpg) | `6f6a5528045cc88505019ab43b388ba2be245378d2967c416b001e0b784686b4` |

The application source is `adb_validation_console.py` from the commit that adds these images (Road map redesign).
