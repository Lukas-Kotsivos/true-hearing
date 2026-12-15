#!/bin/bash
# True Hearing beenden (Testseite und Wortfeld). Gibt Speicher frei.
cd "$(dirname "$0")/../laufzeit" 2>/dev/null || exit 0
for n in dienst wortfeld; do
  [ -f "$n.pid" ] || continue
  p=$(cat "$n.pid"); kill -- -"$p" 2>/dev/null; kill "$p" 2>/dev/null; sleep 1; kill -9 "$p" 2>/dev/null; rm -f "$n.pid"; echo "$n beendet"
done
