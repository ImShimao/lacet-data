"""Le découpage en lots et leur assemblage : `python -m unittest discover scripts`."""

import json
import tempfile
import unittest
from pathlib import Path

from fusionner import fusionner
from pack_tiles import pack, unpack
from plan import choisir, lots
from region_tiles import covered_tiles, is_green, kept_node, tiles_in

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


class Tuiles(unittest.TestCase):
    """`region_tiles.py` est recopié du dépôt de l'app, à la main. Une ancienne copie
    a tourné jusqu'en décembre 2026 : ni bois, ni sentiers, ni portails, et aucune erreur."""

    def test_un_bois_et_un_portail_ferme_sont_gardes(self):
        self.assertTrue(is_green({"landuse": "forest"}))
        self.assertTrue(kept_node({"barrier": "gate", "locked": "yes"}))
        self.assertFalse(kept_node({"barrier": "gate"}))

    def test_une_tuile_porte_ses_bois_et_ses_sentiers_balises(self):
        with tempfile.TemporaryDirectory() as racine:
            tri = Path(racine) / "0_0.tsv"
            tri.write_text("1\t2\tw\t7\t[7]\n1\t2\tg\t-8\t[-8]\n1\t2\tr\t7\t7\n", encoding="utf-8")
            tuiles = [(ix, iy, json.loads(texte)) for ix, iy, texte in tiles_in(tri)]
        self.assertEqual(tuiles, [(1, 2, {"w": [[7]], "l": [], "c": [], "g": [[-8]], "r": [7]})])


class Contours(unittest.TestCase):
    """Le 22 décembre 2026, 381 carrés de frontière n'avaient que les rues du voisin : 2 sur 1 853 près de Siegen."""

    def test_un_carre_a_cheval_sur_une_frontiere_attend_ses_deux_pays(self):
        # Deux contours qui se chevauchent un peu, comme ceux de Geofabrik ; l'enclave est un trou du premier.
        trou = [(0.02, 0.06), (0.04, 0.06), (0.04, 0.09), (0.02, 0.09)]
        ouest = ([[(-0.01, -0.01), (0.13, -0.01), (0.13, 0.11), (-0.01, 0.11)]], [trou])
        est = ([[(0.12, -0.01), (0.21, -0.01), (0.21, 0.11), (0.12, 0.11)]], [])
        enclave = ([[(0.01, 0.05), (0.05, 0.05), (0.05, 0.1), (0.01, 0.1)]], [])
        carres = {(x, y) for x in range(5) for y in range(2)}
        self.assertEqual(covered_tiles(carres, [ouest]), {(0, 0), (1, 0), (1, 1)})
        self.assertEqual(covered_tiles(carres, [ouest, est, enclave]), {(x, y) for x in range(4) for y in range(2)})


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
