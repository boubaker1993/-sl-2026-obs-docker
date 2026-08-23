"""Tests de régression : les invariants SCD2, vérifiés avec pandas.

Sur un jeu de plusieurs établissements, l'historisation doit TOUJOURS respecter
ces trois invariants, et ce, quels que soient les changements du code !!

(D'où le nom de "tests de régression", ou "tests de non régression")

1. valid_from <= valid_to pour chaque version car une version ne finit pas avant de commencer.
2. Exactement une version courante (is_current) par établissement.
3. Pas de trou ni de chevauchement : le valid_to d'une version est le valid_from de la suivante.

Si un de ces tests casse un jour, c'est que l'historisation a régressé.

Pour exécuter tous les tests : python -m unittest
"""

import unittest

import pandas as pd

from observatoire_simple import historiser


def jeu_exemple():
    """Plusieurs établissements avec des cas variés.

    - A : un changement d'activité.
    - B : une activité qui change puis revient à l'origine (3 versions).
    - C : une seule période (une seule version courante).
    - D : une fermeture (etat A puis F).
    """
    return pd.DataFrame(
        [
            ("A", "2015-01-01", "70.22Z", "A", "69381"),
            ("A", "2017-06-06", "68.31Z", "A", "69381"),
            ("B", "2016-01-01", "43.99", "A", "69123"),
            ("B", "2018-01-01", "62.02", "A", "69123"),
            ("B", "2020-01-01", "43.99", "A", "69123"),
            ("C", "2015-01-01", "56.10A", "A", "69266"),
            ("D", "2014-01-01", "47.11B", "A", "69003"),
            ("D", "2021-03-05", "47.11B", "F", "69003"),
        ],
        columns=["siret", "dateDebut", "code_ape", "etat", "code_commune"],
    )


class TestInvariantsSCD2(unittest.TestCase):
    def setUp(self):
        self.fait = historiser(jeu_exemple())

    def test_valid_from_avant_valid_to(self):
        """valid_from <= valid_to pour toute version fermée (valid_to non nul)."""
        fermees = self.fait[self.fait["valid_to"].notna()]
        mauvaises = fermees[fermees["valid_from"] > fermees["valid_to"]]
        self.assertEqual(len(mauvaises), 0)

    def test_une_version_courante_par_siret(self):
        """Chaque établissement a exactement une version courante."""
        courantes_par_siret = self.fait[self.fait["is_current"]].groupby("siret").size()
        tous_les_siret = set(self.fait["siret"].unique())
        # tous les siret ont une version courante, et une seule
        self.assertEqual(set(courantes_par_siret.index), tous_les_siret)
        self.assertTrue((courantes_par_siret == 1).all())

    def test_pas_de_trou_ni_chevauchement(self):
        """Le valid_to d'une version est le valid_from de la suivante (continuité)."""
        f = self.fait.sort_values(["siret", "valid_from"]).copy()
        f["valid_from_suivant"] = f.groupby("siret")["valid_from"].shift(-1)
        avec_suivant = f[f["valid_from_suivant"].notna()]
        discontinues = avec_suivant[avec_suivant["valid_to"] != avec_suivant["valid_from_suivant"]]
        self.assertEqual(len(discontinues), 0)


if __name__ == "__main__":
    unittest.main()
