"""Liste wav<TAB>text<TAB>sprecher für die Berliner Gefühls-Sprachaufnahmen (EmoDB, 10 Sprecher, 10 Sätze)."""
import glob
import os
import sys

SAETZE = {
    "a01": "Der Lappen liegt auf dem Eisschrank.",
    "a02": "Das will sie am Mittwoch abgeben.",
    "a04": "Heute abend könnte ich es ihm sagen.",
    "a05": "Das schwarze Stück Papier befindet sich da oben neben dem Holzstück.",
    "a07": "In sieben Stunden wird es soweit sein.",
    "b01": "Was sind denn das für Tüten, die da unter dem Tisch stehen?",
    "b02": "Sie haben es gerade hochgetragen und jetzt gehen sie wieder runter.",
    "b03": "An den Wochenenden bin ich jetzt immer nach Hause gefahren und habe Agnes besucht.",
    "b09": "Ich will das eben wegbringen und dann mit Karl was trinken gehen.",
    "b10": "Die wird auf dem Platz sein, wo wir sie immer hinlegen.",
}

if __name__ == "__main__":
    for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.wav"))):
        n = os.path.basename(f)
        if n[2:5] in SAETZE:
            print(f"{f}\t{SAETZE[n[2:5]]}\temodb{n[:2]}")
