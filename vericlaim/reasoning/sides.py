"""Which sides of the vehicle a free text names: left/right and front/rear (French and English).

A word only counts next to a vehicle part or damage word: "avant de partir", "I left the car"
and "tourné à gauche" are not places on the vehicle.
"""
import re
import unicodedata

_CANONICAL = {"gauche": "gauche", "left": "gauche", "droit": "droite", "droite": "droite", "right": "droite",
              "avant": "avant", "front": "avant", "arriere": "arriere", "rear": "arriere"}
_SIDES = frozenset({"gauche", "droite"})
_ENDS = frozenset({"avant", "arriere"})

_FR_PART = (r"(?:portes?|portieres?|ailes?|pare[- ]?chocs?|pare[- ]?brise|phares?|feux?|optiques?|retroviseurs?|"
            r"vitres?|roues?|pneus?|jantes?|cote|flanc|coffre|capot|hayon|baguettes?|panneau|bouclier|"
            r"choc|impact|degats?|dommages?|enfoncement|lateral(?:e)?)")
_FR_WORD = r"(?:lateral(?:e)?|avant|arriere|gauche|droite?)"
_FR = re.compile(rf"\b{_FR_PART}\b((?:[ ,]+(?:a l'|a la |a |sur l'|sur le |cote )?{_FR_WORD}\b)+)")

_EN_WORD = r"(?:front|rear|left|right)"
_EN_PART = (r"(?:door|wing|fender|bumper|side|headlight|tail ?light|mirror|window|windscreen|windshield|wheel|"
            r"quarter|panel|corner|impact|end|lateral)")
_EN = re.compile(rf"\b((?:{_EN_WORD}[ -](?:hand[ -])?)+)(?={_EN_PART})")


def vehicle_sides(text: object, only_places: bool = False) -> tuple[frozenset[str], frozenset[str]]:
    """(left/right, front/rear) named in the text; empty sets when nothing is said.

    only_places: the text is a damaged-zone field, so every such word is a place on the vehicle.
    """
    if not isinstance(text, str):
        return frozenset(), frozenset()
    plain = unicodedata.normalize("NFKD", text.replace("’", "'")).encode("ascii", "ignore").decode().lower()
    parts = [plain] if only_places else [m.group(1) for pattern in (_FR, _EN) for m in pattern.finditer(plain)]
    found = {_CANONICAL[word] for part in parts for word in re.findall(r"[a-z]+", part) if word in _CANONICAL}
    return frozenset(found & _SIDES), frozenset(found & _ENDS)


def sides_conflict(description: object, zone: object) -> bool:
    """The description and the zone field both name a side (or an end) and have none in common."""
    pairs = zip(vehicle_sides(description), vehicle_sides(zone, only_places=True))
    return any(a and b and not a & b for a, b in pairs)
