"""True Hearing: der menschliche Hörweg als Programm, Station für Station, nach dem Vorbild des Gehirns.

Ohr -> Schnecke -> Hörnerv -> Hirnstamm -> Thalamus -> Hörrinde links (WAS: Takt, Silben) und rechts
(WIE: Tonhöhe, Melodie, Klangfarbe, Satzmelodie). Nur numpy, läuft auf dem Prozessor.
"""
from .hoerweg import Hoerweg, hoeren

__all__ = ["Hoerweg", "hoeren"]
__version__ = "0.1.0"
