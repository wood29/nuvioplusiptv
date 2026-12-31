#!/bin/bash
# Fetches the pinned Nuvio release into app/ and applies our name, icon and app ID.
set -euo pipefail
cd "$(dirname "$0")/.."
. appletv/UPSTREAM
GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 --branch "$TAG" --recurse-submodules --shallow-submodules "$REPO" app
got="$(git -C app rev-parse HEAD)"
[ "$got" = "$COMMIT" ] || { echo "::error::$TAG is $got, expected $COMMIT"; exit 1; }
python3 appletv/apply.py app
# Our own changes to the app; a patch that no longer fits stops the build.
for patch in "$PWD"/appletv/patches/*.patch; do git -C app apply "$patch"; done
if [ -n "${TMDB_API_KEY:-}" ]; then
  echo "TMDB_API_KEY = $TMDB_API_KEY" > app/tvosApp/Configurations/Secrets.local.xcconfig
fi
