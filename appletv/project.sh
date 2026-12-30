#!/bin/bash
# Makes the Xcode project with the Tuist version Nuvio pins.
set -euo pipefail
cd "$(dirname "$0")/../app"
xcodebuild -version
xcrun --sdk appletvos --show-sdk-version
command -v mise >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install -q mise
mise trust -q mise.toml
mise install
cd tvosApp && mise exec -- tuist generate --no-open
