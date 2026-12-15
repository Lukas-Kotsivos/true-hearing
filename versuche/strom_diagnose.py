"""Diagnose: HoerStrom mit fortlaufendem Wortfeld, Echtzeit-Einspielen, Meldungen mit Zeit und Rückstand."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_vergleich import lies, abspielen, sprechende
from true_hearing.strom import HoerStrom
from true_hearing.wortfeld_strom import WortStrom, laden

laden()
for pfad in sys.argv[1:]:
    y = np.concatenate([lies(pfad), np.zeros(16000, np.float32)])
    st = time.monotonic(); wss = []
    def fabrik(melden):
        w = WortStrom(melden=melden, vorausschau=3); wss.append(w); return w
    def melden(m):
        if m["art"] != "wort" and m["art"] != "teil":
            print(f"  {time.monotonic()-st:5.2f} {m['art']:16s} {m.get('text','')} {m.get('nach_pause_s','')} {m.get('grenzton','')}", flush=True)
    s = HoerStrom(strom=fabrik, melden=melden)
    print(os.path.basename(pfad), "Sprechende", round(sprechende(y), 2))
    cpu = time.process_time()
    abspielen(y, s.hinein, st)
    s.schluss(); time.sleep(1.0)
    print("  Rückstand max je Strom:", [round(w.rueckstand_max, 2) for w in wss], "Kerne:", round((time.process_time() - cpu) / (time.monotonic() - st), 2))
