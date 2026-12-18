"""Schreibt ganz oben in jede Datei des Hörwegs einen Kopf mit allen Verbindungen ihrer Bausteine.

Quelle: die Gehirnkarte netz.txt (alle Verbindungen, die es im Gehirn gibt) und true_hearing/leitungen.py
(welche davon im Hörweg schon verdrahtet sind). Format wie bei allen Gehirnteilen (Bauplan aller Gehirnteile).
Aufruf: python3 -m true_hearing.verbindungen_kopf PFAD/netz.txt
Eine Prüfung (tests/test_hoerbahn.py) schlägt fehl, wenn Kopf und Leitungsliste nicht mehr zusammenpassen.
"""
import os
import re
import sys

from .leitungen import LEITUNGEN, TEILE, ist_steckplatz

ANF = "# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) ====="
END = "# ===== ENDE VERBINDUNGEN ====="
HIER = os.path.dirname(os.path.abspath(__file__))
DATEIEN = {"Mittelohr": "ohr/mittelohr.py", "Innenohr": "ohr/innenohr.py", "Hoerfasern": "ohr/hoernerv_fasern.py",
           "Schneckenkernzellen": "hirnstamm/schneckenkern_zellen.py", "Olive": "hirnstamm/olive_zellen.py",
           "Schleifenbahn": "hirnstamm/olive_zellen.py", "Huegel": "hirnstamm/huegel.py",
           "Thalamus": "thalamus_kerne.py", "Hoerkern": "rinde/hoerfelder.py", "Guertel": "rinde/hoerfelder.py",
           "Parabelt": "rinde/hoerfelder.py"}
DOPPELT = {"thal", "neben", "rtn", "zh_mgd"}       # in der Karte mit zwei Hälften je Seite einmal
NAMEN_FEHLEN = {"si_nerv_mittel": "Hörnervfasern mittlerer Grundaktivität"}   # noch nicht in netz.txt
LEIT = {l.name: l for l in LEITUNGEN}


def karte_lesen(pfad):
    B, cur = {}, None
    for z in open(pfad, encoding="utf-8"):
        s = z.strip()
        if s.startswith("BAUSTEIN "):
            p = [x.strip() for x in s[9:].split("|")]
            cur = B[p[0]] = {"name": p[1], "aus": []}
        elif s.startswith("->") and cur is not None:
            p = [x.strip() for x in s[2:].split("|")]
            zeit = next((x[5:].strip() for x in p[3:] if x.startswith("zeit:")), "")
            cur["aus"].append({"ziel": p[0], "traegt": p[1], "stand": p[2], "zeit": zeit})
    for l in LEITUNGEN:                      # Leitungen des Hörwegs, die in der Karte noch fehlen (gemeldete Lücken)
        for k in (l.von, l.nach):
            B.setdefault(k, {"name": NAMEN_FEHLEN.get(k, k), "aus": []})
        if not any(d["ziel"] == l.nach for d in B[l.von]["aus"]):
            B[l.von]["aus"].append({"ziel": l.nach, "traegt": ", ".join(f.inhalt for f in l.felder), "stand": "lücke",
                                    "zeit": ""})
    return B


def zustand(name, karte_stand):
    l = LEIT.get(name)
    if l is None:
        if karte_stand == "umweg":
            return "Umweg der alten Anima, nicht verdrahtet"
        return "im Hörweg noch nicht angelegt"
    if ist_steckplatz(l):
        ruhe = sorted({f.ruhewert for f in l.felder})
        st = f"Steckplatz (Ruhewert {', '.join(f'{r:g}' for r in ruhe)})"
    elif l.intern:
        st = "verbunden, im selben Rechenschritt"
    else:
        st = "verbunden, wirkt"
    if karte_stand == "lücke":
        st += ", fehlt noch in netz.txt"
    teile = [st]
    if l.verzug_ms:
        teile.append(f"Verzögerung {l.verzug_ms:g} ms" + (f" (im Rechenschritt {l.verzug_im_teil})" if l.verzug_im_teil else ""))
    teile.append(f"Takt {l.takt}")
    teile.append(", ".join(sorted({f.wertart for f in l.felder})))
    teile.append(f"{sum(f.kanaele for f in l.felder)} Kanäle")
    teile.append("Felder " + ", ".join(f.name for f in l.felder))
    return ", ".join(teile)


def modulblock(B, k):
    ein = [(a, d) for a in B for d in B[a]["aus"] if d["ziel"] == k]
    laeuft = "einmal, Mitte (ein Mikrofon)" + ("; in der Karte mit zwei Hälften zweimal (Endung __l und __r)"
                                                if k in DOPPELT else "")
    z = [f"# Modul: {B[k]['name']} ({k}), Stand im Hörweg: {TEILE[k][0]}, Rechenschritt {TEILE[k][1]}",
         f"# Läuft: {laeuft}", "#", f"# BEKOMMT VON ({len(ein)} Modulen):"]
    for a, d in ein:
        zt = f", Verzögerung laut Karte {d['zeit']}" if d["zeit"] else ""
        z.append(f"#   <- {B[a]['name']} ({a}): {d['traegt']}  [{zustand(f'{a}>{k}', d['stand'])}{zt}]")
    z += ["#", f"# SCHICKT AN ({len(B[k]['aus'])} Module):"]
    for d in B[k]["aus"]:
        zt = f", Verzögerung laut Karte {d['zeit']}" if d["zeit"] else ""
        z.append(f"#   -> {B[d['ziel']]['name'] if d['ziel'] in B else d['ziel']} ({d['ziel']}): {d['traegt']}  "
                 f"[{zustand(k + '>' + d['ziel'], d['stand'])}{zt}]")
    return z


def bausteine_je_datei():
    aus = {}
    for k, (stand, code) in TEILE.items():
        if code in DATEIEN:
            aus.setdefault(DATEIEN[code], []).append(k)
    return aus


def kopf(B, ids):
    z = [ANF]
    for i, k in enumerate(ids):
        if i:
            z += ["#", "# " + "-" * 60]
        z += modulblock(B, k)
    return "\n".join(z + [END]) + "\n"


def kopf_lesen(text):
    """-> Liste der Verbindungen im Kopf: (von, nach, zustand)"""
    if ANF not in text:
        return None
    block = text[text.index(ANF):text.index(END)]
    aus, modul = [], None
    for z in block.splitlines():
        m = re.match(r"# Modul: .*\((\S+)\), Stand", z)
        if m:
            modul = m.group(1)
        m = re.match(r"#   (<-|->) .*\((\S+)\): .*  \[(.*)\]$", z)
        if m:
            a, b = (m.group(2), modul) if m.group(1) == "<-" else (modul, m.group(2))
            aus.append((a, b, m.group(3)))
    return aus


def alle_setzen(netz):
    B = karte_lesen(netz)
    for datei, ids in bausteine_je_datei().items():
        pfad = os.path.join(HIER, datei)
        t = open(pfad, encoding="utf-8").read()
        if ANF in t:
            t = t[t.index(END) + len(END):].lstrip("\n")
        open(pfad, "w", encoding="utf-8").write(kopf(B, ids) + t)
        print(datei, ids)


if __name__ == "__main__":
    alle_setzen(sys.argv[1])
