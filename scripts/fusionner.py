"""Assemble les archives fabriquées par lots, par-dessus celles déjà publiées.

    python scripts/fusionner.py sortie publiees lot-a lot-b …

Un bloc d'un demi-degré peut être à cheval sur deux lots : chacun n'en a que ses
tuiles, et le bloc publié doit les avoir toutes. La dernière source qui a une
tuile l'emporte — un lot neuf sur la publication, et entre deux lots neufs la
même tuile, refaite deux fois.

Partir de ce qui est publié sert aussi quand un lot échoue : ses rues restent
celles du mois d'avant, au lieu de disparaître.
"""

from __future__ import annotations

import json
import shutil
import struct
import sys
import time
from pathlib import Path

from pack_tiles import BLOCK_DEG, ENTRY, HEADER, MAGIC, TILE_DEG, pack, unpack

# En deçà de cette part du poids publié, on ne publie pas : le mois d'avant vaut
# mieux qu'une France où il manque des rues.
PERTE_MAX = 0.9


def cles(fichier: Path) -> set[tuple[int, int]]:
    """Les tuiles d'une archive, lues dans son répertoire, sans rien décompresser."""
    with fichier.open("rb") as f:
        tete = f.read(HEADER)
        if tete[:8] != MAGIC:
            raise ValueError(f"{fichier} n'est pas une archive Lacet")
        nombre = struct.unpack_from("<I", tete, 20)[0]
        repertoire = f.read(ENTRY * nombre)
    return {struct.unpack_from("<ii", repertoire, ENTRY * i) for i in range(nombre)}


def fusionner(sortie: Path, sources: list[Path], maintenant: int) -> dict:
    """Écrit les archives réunies dans `sortie`, et rend leur index."""
    sortie.mkdir(parents=True, exist_ok=True)
    liste = []
    for nom in sorted({p.name for s in sources for p in s.glob("*.lct")}):
        presentes = [s / nom for s in sources if (s / nom).exists()]
        toutes = set().union(*(cles(p) for p in presentes))
        if cles(presentes[-1]) == toutes:
            # La dernière a tout : la recopier, sans la recompresser.
            shutil.copyfile(presentes[-1], sortie / nom)
        else:
            tuiles: dict[tuple[int, int], bytes] = {}
            for p in presentes:
                tuiles.update(unpack(p.read_bytes()))
            (sortie / nom).write_bytes(pack(tuiles, 0, maintenant))
        bx, by = (int(v) for v in nom.removesuffix(".lct").split("_"))
        liste.append({"x": bx, "y": by, "tiles": len(toutes), "bytes": (sortie / nom).stat().st_size})
    liste.sort(key=lambda b: (b["x"], b["y"]))
    return {
        "v": 1,
        "name": "Europe de l'Ouest",
        "builtAt": maintenant,
        "tileDeg": TILE_DEG,
        "blockDeg": BLOCK_DEG,
        "level": 0,
        "blocks": liste,
    }


def main() -> None:
    sortie, publiees, *lots = (Path(a) for a in sys.argv[1:])
    if not lots:
        raise SystemExit("aucun lot fabriqué : rien à publier")
    index = fusionner(sortie, [publiees, *lots], int(time.time() * 1000))
    avant = sum(p.stat().st_size for p in publiees.glob("*.lct"))
    apres = sum(b["bytes"] for b in index["blocks"])
    if apres < PERTE_MAX * avant:
        raise SystemExit(f"{apres / 1e6:.0f} Mo contre {avant / 1e6:.0f} publiés : on garde ce qui est en ligne")
    (sortie / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    print(
        f"{len(lots)} lots : {len(index['blocks'])} blocs, {sum(b['tiles'] for b in index['blocks'])} tuiles, "
        f"{apres / 1e6:.1f} Mo (avant : {avant / 1e6:.1f})"
    )


if __name__ == "__main__":
    main()
