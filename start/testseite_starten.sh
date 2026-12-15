#!/bin/bash
# True Hearing Testseite starten: Wortfeld (Spracherkennung, Prozessor) falls eingerichtet, dann Hörweg-Dienst und Browser.
HIER="$(cd "$(dirname "$0")/.." && pwd)"; cd "$HIER" || exit 1
mkdir -p laufzeit
PORT="${TRUE_HEARING_PORT:-8794}"; WPORT="${TRUE_HEARING_WORTFELD_PORT:-8793}"
VENV="${TRUE_HEARING_VENV:-$HOME/.local/true-hearing/venv}"
export HF_HOME="${HF_HOME_TRUE_HEARING:-$HOME/.local/true-hearing/hf}"
# Gesamtbetrieb mit Anima: laufzeit/wortfeld_modell kann ein kleineres Nachprüf-Modell nennen (spart RAM)
[ -s laufzeit/wortfeld_modell ] && export TRUE_HEARING_WORTFELD_MODELL="$(head -1 laufzeit/wortfeld_modell)"
if [ -x "$VENV/bin/python" ] && ! curl -s -m 1 "http://127.0.0.1:$WPORT/health" >/dev/null; then
  TRUE_HEARING_WORTFELD_PORT=$WPORT HF_HUB_OFFLINE=1 nohup nice -n 5 setsid "$VENV/bin/python" -m true_hearing.wortfeld_dienst > laufzeit/wortfeld.log 2>&1 &
  echo $! > laufzeit/wortfeld.pid
fi
if ! curl -s -m 1 "http://127.0.0.1:$PORT/stand" >/dev/null; then
  PY=python3; [ -x "$VENV/bin/python" ] && PY="$VENV/bin/python"     # mit Venv: fortlaufendes Hören (Live) möglich
  OMP_WAIT_POLICY=PASSIVE HF_HUB_OFFLINE=1 TRUE_HEARING_PORT=$PORT TRUE_HEARING_WORTFELD_URL="http://127.0.0.1:$WPORT" nohup nice -n 5 setsid "$PY" -m true_hearing.dienst > laufzeit/dienst.log 2>&1 &
  echo $! > laufzeit/dienst.pid
  for i in $(seq 20); do curl -s -m 1 "http://127.0.0.1:$PORT/stand" >/dev/null && break; sleep 0.5; done
fi
[ "$1" = "--ohne-browser" ] || xdg-open "http://127.0.0.1:$PORT" >/dev/null 2>&1 &
