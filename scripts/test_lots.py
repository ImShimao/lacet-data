"""Le découpage en lots et leur assemblage : `python -m unittest discover scripts`."""

import json
import tempfile
import unittest
from pathlib import Path

from fusionner import fusionner
from pack_tiles import pack, unpack
from plan import choisir, lots

ZONES = json.loads((Path(__file__).parent.parent / "zones.json").read_text(encoding="utf-8"))


class Plan(unittest.TestCase):
    def test_chaque_zone_est_dans_un_seul_lot(self):
        noms = [n for lot in lots(ZONES) for n in lot["zones"].split(",")]
        self.assertEqual(sorted(noms), sorted(z["nom"] for z in ZONES))

    def test_une_zone_seule_ne_lance_que_son_lot(self):
        self.assertEqual([lot["zones"] for lot in lots(choisir(ZONES, "Suisse"))], ["Suisse"])

    def test_un_nom_inconnu_arrete_tout(self):
        with self.assertRaises(SystemExit):
            choisir(ZONES, "Suise")


class Fusion(unittest.TestCase):
    def test_un_bloc_partage_garde_les_tuiles_de_tous_les_lots(self):
        with tempfile.TemporaryDirectory() as racine:
            publie, a, b, sortie = (Path(racine) / n for n in ("publie", "a", "b", "sortie"))
            for dossier, tuiles in (
                (publie, {(0, 0): b"vieux", (1, 0): b"vieux", (2, 0): b"vieux"}),
                (a, {(0, 0): b"a"}),
                (b, {(1, 0): b"b"}),
            ):
                dossier.mkdir()
                (dossier / "0_0.lct").write_bytes(pack(tuiles, 0, 1))
            # Un bloc qu'aucun lot n'a refait : le lot en échec garde ses rues.
            (publie / "5_5.lct").write_bytes(pack({(50, 50): b"seul"}, 0, 1))
            index = fusionner(sortie, [publie, a, b], 2)
            self.assertEqual(
                unpack((sortie / "0_0.lct").read_bytes()), {(0, 0): b"a", (1, 0): b"b", (2, 0): b"vieux"}
            )
            self.assertEqual(unpack((sortie / "5_5.lct").read_bytes()), {(50, 50): b"seul"})
            self.assertEqual([(x["x"], x["y"], x["tiles"]) for x in index["blocks"]], [(0, 0, 3), (5, 5, 1)])


if __name__ == "__main__":
    unittest.main()
