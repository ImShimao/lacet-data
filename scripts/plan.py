"""Le plan de fabrication : les zones de `zones.json`, réparties en lots.

    python scripts/plan.py lots [zones]       la matrice de GitHub Actions, en JSON
    python scripts/plan.py sources <zones>    les extraits à télécharger, un par ligne
    python scripts/plan.py zones <zones>      nom, emprise, bandes, extraits — séparés par des tabulations

`zones` : des noms séparés par des virgules. Vide ou absent, toutes.

Un lot réunit des zones qui partagent leurs extraits : c'est le téléchargement
qui prend le temps, pas le découpage. Un nom inconnu est une erreur — il
fabriquait sinon une archive vide, en silence.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def choisir(zones: list[dict], noms: str) -> list[dict]:
    voulues = [n.strip() for n in noms.split(",") if n.strip()]
    inconnues = set(voulues) - {z["nom"] for z in zones}
    if inconnues:
        raise SystemExit(f"zones inconnues : {', '.join(sorted(inconnues))}")
    return [z for z in zones if not voulues or z["nom"] in voulues]


def lots(zones: list[dict]) -> list[dict]:
    groupes: dict[str, list[str]] = {}
    for z in zones:
        groupes.setdefault(z["lot"], []).append(z["nom"])
    return [{"lot": lot, "zones": ",".join(noms)} for lot, noms in groupes.items()]


def main() -> None:
    quoi, noms = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    fichier = Path(__file__).parent.parent / "zones.json"
    zones = choisir(json.loads(fichier.read_text(encoding="utf-8")), noms)
    if quoi == "lots":
        print(json.dumps(lots(zones), ensure_ascii=False))
    elif quoi == "sources":
        print("\n".join(dict.fromkeys(s for z in zones for s in z["sources"])))
    else:
        for z in zones:
            print(z["nom"], z["bbox"], z["bandes"], " ".join(s.replace("/", "-") for s in z["sources"]), sep="\t")


if __name__ == "__main__":
    main()
