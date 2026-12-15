"""Startwissen: alte, gemeinfreie Volks- und Kinderlieder als Noten (MIDI-Tonnummer, Dauer in Schlägen).
Tonart und Tempo sind egal: gespeichert wird später nur die Form (Schritte und Längenverhältnisse)."""

LIEDER = {
    "Alle meine Entchen": {
        "noten": [60, 62, 64, 65, 67, 67, 69, 69, 69, 69, 67, 69, 69, 69, 69, 67, 65, 65, 65, 65, 64, 64, 62, 62, 62, 62, 60],
        "dauer": [1, 1, 1, 1, 2, 2, 1, 1, 1, 1, 4, 1, 1, 1, 1, 4, 1, 1, 1, 1, 2, 2, 1, 1, 1, 1, 4],
        "text": "alle meine entchen schwimmen auf dem see köpfchen in das wasser schwänzchen in die höh"},
    "Bruder Jakob": {
        "noten": [60, 62, 64, 60, 60, 62, 64, 60, 64, 65, 67, 64, 65, 67, 67, 69, 67, 65, 64, 60, 67, 69, 67, 65, 64, 60, 60, 55, 60, 60, 55, 60],
        "dauer": [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2, .5, .5, .5, .5, 1, 1, .5, .5, .5, .5, 1, 1, 1, 1, 2, 1, 1, 2],
        "text": "bruder jakob bruder jakob schläfst du noch schläfst du noch hörst du nicht die glocken ding dang dong"},
    "Hänschen klein": {
        "noten": [67, 64, 64, 65, 62, 62, 60, 62, 64, 65, 67, 67, 67, 67, 64, 64, 65, 62, 62, 60, 64, 67, 67, 60],
        "dauer": [1, 1, 2, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2, 1, 1, 2, 1, 1, 1, 1, 4],
        "text": "hänschen klein ging allein in die weite welt hinein stock und hut steht ihm gut ist gar wohlgemut"},
    "Ode an die Freude": {
        "noten": [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62, 64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60],
        "dauer": [1] * 12 + [1.5, .5, 2] + [1] * 12 + [1.5, .5, 2],
        "text": "freude schöner götterfunken tochter aus elysium wir betreten feuertrunken himmlische dein heiligtum"},
    "Happy Birthday": {
        "noten": [55, 55, 57, 55, 60, 59, 55, 55, 57, 55, 62, 60, 55, 55, 67, 64, 60, 59, 57, 65, 65, 64, 60, 62, 60],
        "dauer": [.75, .25, 1, 1, 1, 2, .75, .25, 1, 1, 1, 2, .75, .25, 1, 1, 1, 1, 2, .75, .25, 1, 1, 1, 2],
        "text": "happy birthday to you happy birthday to you happy birthday zum geburtstag viel glück"},
    "Jingle Bells": {
        "noten": [64, 64, 64, 64, 64, 64, 64, 67, 60, 62, 64, 65, 65, 65, 65, 65, 64, 64, 64, 64, 62, 62, 64, 62, 67],
        "dauer": [1, 1, 2, 1, 1, 2, 1, 1, 1.5, .5, 4, 1, 1, 1.5, .5, 1, 1, 1, .5, .5, 1, 1, 1, 2, 2],
        "text": "jingle bells jingle bells jingle all the way oh what fun it is to ride in a one horse open sleigh"},
    "Stille Nacht": {
        "noten": [67, 69, 67, 64, 67, 69, 67, 64, 74, 74, 71, 72, 72, 67, 69, 69, 72, 71, 69, 67, 69, 67, 64],
        "dauer": [1.5, .5, 1, 3, 1.5, .5, 1, 3, 2, 1, 3, 2, 1, 3, 2, 1, 1.5, .5, 1, 1.5, .5, 1, 3],
        "text": "stille nacht heilige nacht alles schläft einsam wacht nur das traute hochheilige paar"},
    "Morgen kommt der Weihnachtsmann": {
        "noten": [60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60, 67, 67, 65, 65, 64, 64, 62, 67, 67, 65, 65, 64, 64, 62],
        "dauer": [1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2],
        "text": "morgen kommt der weihnachtsmann kommt mit seinen gaben trommel pfeife und gewehr fahn und säbel und noch mehr"},
}

for _n, _l in LIEDER.items():
    assert len(_l["noten"]) == len(_l["dauer"]), _n
