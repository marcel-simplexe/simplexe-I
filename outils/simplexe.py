"""simplexe.py : les calculs de Simplexe I (Marcel Simplexe) qui doivent donner, dans le dépôt,
exactement ce que donne la page dans le navigateur.

- cle_heure(debut)     : clé de l'heure de tirage (jour et heure de Paris, chiffres seuls), comme cleHeure() de la page ;
- empreinte(texte)     : la graine, comme empreinte() de la page (FNV-1a sur les points de code, modulo 100 000) ;
- nuit_de(graine)      : la nuit des Légendes rustiques tirée par la graine, comme chromation() de la page
                         (premier tirage du générateur mulberry32 amorcé par graine × 31).
Toute modification de ces fonctions doit être faite des deux côtés, page et dépôt, sans quoi l'archive ne
décrit plus les tirages que la page montre.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

VERSION = "1.1.0"
# Versions : 1.0.0 graine avec la classe de Kp ; 1.1.0 graine sans Kp, épreuve de l'heure, comme la page 1.4.0.

PARIS = ZoneInfo("Europe/Paris")
M32 = 0xFFFFFFFF
DECALAGE = 120          # secondes : une heure de tirage commence à hh:02 (UTC), comme DECALAGE de la page
NUITS = sorted([
    "les laveuses de nuit", "le meneu' de loups", "la Grand'Bête", "les flambettes",
    "le moine des étangs", "les fades", "les morts qui reviennent",
])


def cle_heure(debut_utc: datetime) -> str:
    """Clé de l'heure de tirage qui commence à debut_utc (heure ronde UTC)."""
    d = debut_utc.astimezone(PARIS)
    return f"{d:%Y-%m-%d}|{d:%H}"


def empreinte(texte: str) -> int:
    h = 2166136261
    for ch in texte:
        h ^= ord(ch)
        h = (h * 16777619) & M32
    return h % 100000


def _mulberry32(graine: int):
    a = graine & M32

    def suivant() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & M32
        t = (t ^ ((t + (((t ^ (t >> 7)) * (t | 61)) & M32)) & M32)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return suivant


def nuit_de(graine: int) -> str:
    return NUITS[int(_mulberry32(graine * 31)() * len(NUITS))]


def graine_de(cle: str, titre: str) -> int:
    """Graine de l'heure de tirage : la clé et l'article de tête, comme dans la page (depuis la version 1.4.0, le Kp n'y entre plus)."""
    return empreinte(f"{cle}|{titre}")


def epreuve_de(graine: int) -> int:
    """Rang (1 à 1000) de l'épreuve de l'heure, comme dans la page : graine modulo 1000, plus 1."""
    return graine % 1000 + 1


def maintenant() -> datetime:
    return datetime.now(timezone.utc)
