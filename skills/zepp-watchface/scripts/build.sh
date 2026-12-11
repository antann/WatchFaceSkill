#!/usr/bin/env bash
# Build a watch face with zeus-cli installed in a local work folder.
# Works where `npm install -g` is not allowed (sandboxes, CI, locked-down machines).
#
#   bash build.sh <project folder> <work folder>
#
# The script:
#   1. installs @zeppos/zeus-cli in <work>/zeus (first time only, npm cache in <work>/npmcache)
#   2. copies the project to <work>/build_<name> (the real project stays clean, no dist/)
#   3. runs `zeus build` and prints the .zab produced and the suspicious log lines
# Exit 0 = build succeeded; last line "== OK: <zab>". Login, preview (QR) and simulator
# are interactive and stay with the user.
set -euo pipefail

PROJECT="$(cd "${1:?missing the project folder}" && pwd)"
WORK="${2:?missing the work folder}"
NAME="$(basename "$PROJECT")"
mkdir -p "$WORK"
WORK="$(cd "$WORK" && pwd)"
ZEUS="$WORK/zeus/node_modules/.bin/zeus"

if [ "$(node -p 'parseInt(process.versions.node)')" -lt 22 ]; then
  echo "== zeus-cli needs Node 22 or newer (found $(node -v))"; exit 1
fi

if [ ! -x "$ZEUS" ] && [ ! -f "$ZEUS.cmd" ]; then
  echo "== installing @zeppos/zeus-cli in $WORK/zeus (a few minutes)"
  npm install --prefix "$WORK/zeus" --cache "$WORK/npmcache" --no-audit --no-fund @zeppos/zeus-cli >"$WORK/zeus_install.log" 2>&1 \
    || { tail -20 "$WORK/zeus_install.log"; exit 1; }
fi
echo "== $("$ZEUS" -v 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' | grep -i '^zeus' || echo 'zeus ?')"

COPY="$WORK/build_$NAME"
rm -rf "$COPY"
mkdir -p "$COPY"
# copy everything except dist/ and node_modules/
(cd "$PROJECT" && tar --exclude=./dist --exclude=./node_modules -cf - .) | (cd "$COPY" && tar -xf -)

# zeus refuses appId 0 (the placeholder of new projects): for this test build only, the copy
# gets a temporary id. Publishing needs the real appId from the Zepp Console.
if node -e "process.exit(JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')).app.appId ? 1 : 0)" "$COPY/app.json"; then
  node -e "const f=process.argv[1],fs=require('fs'),a=JSON.parse(fs.readFileSync(f,'utf8'));a.app.appId=1000001;fs.writeFileSync(f,JSON.stringify(a,null,2))" "$COPY/app.json"
  echo "== WARNING: appId is 0 in app.json; test build uses 1000001. Set the Zepp Console appId before publishing."
fi

echo "== zeus build in $COPY"
set +e
(cd "$COPY" && "$ZEUS" build) >"$WORK/build_$NAME.log" 2>&1
STATUS=$?
set -e

grep -inE "warn|error|fail|deprecat" "$WORK/build_$NAME.log" | grep -viE "intermediate" || echo "(no warnings/errors in the log)"
ZAB="$(ls -t "$COPY"/dist/*.zab 2>/dev/null | head -1 || true)"
if [ "$STATUS" -ne 0 ] || [ -z "$ZAB" ]; then
  echo "== BUILD FAILED (exit $STATUS). Log: $WORK/build_$NAME.log"
  tail -30 "$WORK/build_$NAME.log"
  exit 1
fi
echo "== OK: $ZAB ($(du -h "$ZAB" | cut -f1))"
