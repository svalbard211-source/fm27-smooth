"""How fast a graphics card is, compared with the one of the test PC (Radeon 780M = 1).

Only the 780M was measured with this program: the others are rough figures, good enough for a first
choice of the 3D resolution. The switch makes that choice in the game, for the screen in use.
"""
import re

_CARDS = {
    "1050": 0.6, "1060": 1.5, "1070": 2.1, "1080": 2.7, "1650": 1.3, "1660": 2.0,
    "2050": 1.2, "2060": 2.7, "2070": 3.2, "2080": 3.9, "3050": 2.1, "3060": 3.1, "3070": 4.8, "3080": 6.3, "3090": 7.0,
    "4050": 3.0, "4060": 3.7, "4070": 6.3, "4080": 10, "4090": 13, "5050": 3.5, "5060": 4.8, "5070": 7.8, "5080": 11,
    "5090": 17,
    "570": 1.4, "580": 1.5, "590": 1.6, "5500": 1.7, "5600": 2.6, "5700": 3.2, "6400": 1.2, "6500": 1.7, "6600": 2.9,
    "6650": 3.2, "6700": 4.3, "6750": 4.6, "6800": 5.5, "6900": 6.8, "6950": 7.2, "7600": 3.9, "7700": 6.0, "7800": 7.0,
    "7900": 9.0, "9060": 5.0, "9070": 9.0,
    "A380": 1.6, "A580": 3.5, "A750": 4.3, "A770": 4.7, "B570": 4.3, "B580": 5.0,
}
_INTEGRATED = (  # built into the processor
    (r"\b[78]90M\b|\b880M\b", 1.2), (r"\b(780|860)M\b", 1.0), (r"\b[67][68]0M\b", 0.8), (r"\b\d{3}M\b", 0.5),
    (r"Radeon(\(TM\))? (Vega|Graphics)", 0.45), (r"\bIris\b", 0.5), (r"\bUHD\b|\bHD Graphics", 0.15), (r"\bArc\b", 1.0),
)


def speed_of(card, memory_gb):
    model = re.search(r"\b(?:RTX|GTX|RX|Arc(?:\(TM\))?) ?([AB]?\d{3,4})(.*)", card, re.I)
    if model and model[1].upper() in _CARDS:
        laptop = re.match(r"[MS]\b", model[2]) or "laptop" in model[2].lower() or "max-q" in model[2].lower()
        return _CARDS[model[1].upper()] * (0.75 if laptop else 1)
    for pattern, speed in _INTEGRATED:
        if re.search(pattern, card, re.I):
            return speed
    return 1 if memory_gb < 3.5 else 2 if memory_gb < 9 else 5  # a card made after this list
