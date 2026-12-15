"""Hörnerv: etwa 30.000 Fasern je Ohr. Fasern unterscheiden sich in der Empfindlichkeit: viele feuern schon bei leisen
Tönen und sind bei mittlerer Lautstärke voll (hohe Grundaktivität), wenige erst bei lauten Tönen (niedrige
Grundaktivität). So bleibt auch bei Lärm der Unterschied hörbar. Hier: je Ort drei Fasertypen mit verschiedenen
Schwellen als weiche Stufenkurven über dem Pegel."""
import numpy as np

from ..signal import db

TYPEN = {"leise": (-35.0, 6.0), "mittel": (-20.0, 8.0), "laut": (-8.0, 10.0)}   # Schwelle dB, Breite dB


class Hoernerv:
    def __init__(self, typen=None):
        self.typen = typen or TYPEN

    def __call__(self, huellen):
        """huellen (kanaele, zeit) -> {typ: Feuerrate 0..1 (kanaele, zeit)}"""
        p = db(huellen ** 2 + 1e-12)
        p = p - np.percentile(p, 99)  # Bezug: lautester Teil = 0 dB
        return {k: (1 / (1 + np.exp(-(p - s) / b))).astype(np.float32) for k, (s, b) in self.typen.items()}
