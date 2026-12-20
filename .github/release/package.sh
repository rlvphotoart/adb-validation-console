#!/usr/bin/env bash
# Usage: package.sh TAG SOURCE_SHA RUN_ID  (run from repo root, artifacts in ./artifacts)
set -euo pipefail
TAG="$1"; SHA="$2"; RUN="$3"
DATE=$(echo "$TAG" | sed -E 's/^v([0-9]{4})\.([0-9]{2})\.([0-9]{2}).*/\1.\2.\3/')
LONG=$(date -d "${DATE//./-}" '+%-d %B %Y')
SRC=artifacts/ADB-Validation-Console-Windows-x64
test -f "$SRC/AdbValidationConsole.exe"
mkdir -p release stage
cp "$SRC/AdbValidationConsole.exe" stage/
(cd stage && sha256sum AdbValidationConsole.exe > SHA256.txt)
cat > stage/START-HERE.txt <<TXT
ADB-Validation-Console - Windows x64 - ${LONG}

Extract this ZIP into a writable folder. Put AdbValidationConsole.exe beside your existing adb.exe, AdbWinApi.dll and AdbWinUsbApi.dll, or select your Platform Tools folder in Settings. Double-click AdbValidationConsole.exe. Android Platform Tools: https://developer.android.com/tools/releases/platform-tools . A device-specific USB driver may also be needed. No Python installation is needed.

Keep this app in a writable user folder rather than Program Files.
These executables are not Authenticode signed. Follow your organization's software policy if Windows blocks execution.

Source commit: ${SHA}
Built and tested in GitHub Actions run ${RUN}.
Windows GUI and physical vehicle/device testing have not been performed for this release.
TXT
ZIP="ADB-Validation-Console-Windows-x64-${DATE}.zip"
(cd stage && zip -q -X "../release/$ZIP" AdbValidationConsole.exe SHA256.txt START-HERE.txt)
cp stage/AdbValidationConsole.exe release/
(cd release && sha256sum "$ZIP" AdbValidationConsole.exe > ADB-Validation-Console-SHA256.txt)
