#!/bin/bash
# Starts the app in an Apple TV 4K simulator and saves what it shows.
set -euo pipefail
APP="$1"; mkdir -p pictures
id="$(xcrun simctl list devices available --json | python3 -c '
import json,sys
d=[x for k,v in json.load(sys.stdin)["devices"].items() if ".tvOS-" in k for x in v]
print(next((x for x in d if "4K" in x["name"]), d[0])["udid"])')"
xcrun simctl boot "$id" || true
xcrun simctl bootstatus "$id" -b
xcrun simctl install "$id" "$APP"
xcrun simctl launch "$id" com.wood29.avoniotv
sleep 1; xcrun simctl io "$id" screenshot pictures/1-start.png
sleep 14; xcrun simctl io "$id" screenshot pictures/2-after-15s.png
sleep 25; xcrun simctl io "$id" screenshot pictures/3-after-40s.png
xcrun simctl spawn "$id" launchctl list | grep com.wood29.avoniotv | tee pictures/running.txt \
  || { echo "::error::The app closed itself"; find ~/Library/Logs/DiagnosticReports -name 'NuvioTV*' -exec cp {} pictures/ \;; exit 1; }
