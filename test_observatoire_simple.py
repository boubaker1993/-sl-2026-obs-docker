"""Tests unitaires de l'historisation SCD2 sur 3 établissements.


Rappels :
On ne suit QUE code_ape et etat.
La dénomination n'est pas suivie, code_commune est recopié mais ne déclenche pas de version.
Pour faciliter la lecture, chaque test précise les données exactes en entrée et en sortie sous forme de table markdown.

Pour exécuter tous les tests, la commande est `python -m unittest`
"""

import os
import unittest

import pandas as pd

from observatoire_simple import historiser

# Chemin du fichier complet (le parquet du Rhône). Le test correspondant est ignoré
# si le fichier n'est pas là, pour que les tests rapides puissent tourner seuls.
CHEMIN_FICHIER_COMPLET = os.environ.get("INPUT_PATH", "data/rhone_periodes.parquet")


class TestHistorisation(unittest.TestCase):
    def test_changement_activite(self):
        """Établissement A : un seul changement d'activité (70.22Z -> 68.31Z).

        Entrée (donc les périodes brutes) :

        | siret | dateDebut  | code_ape | etat | code_commune |
        |-------|------------|----------|------|--------------|
        | A     | 2015-01-01 | 70.22Z   | A    | 69381        |
        | A     | 2017-06-06 | 68.31Z   | A    | 69381        |

        Sortie attendue (on doit obtenir ces exactes 2 versions) :

        | siret | valid_from | valid_to   | is_current | code_ape | etat |
        |-------|------------|------------|------------|----------|------|
        | A     | 2015-01-01 | 2017-06-06 | False      | 70.22Z   | A    |
        | A     | 2017-06-06 | None       | True       | 68.31Z   | A    |
        """
        entree = pd.DataFrame(
            [
                ("A", "2015-01-01", "70.22Z", "A", "69381"),
                ("A", "2017-06-06", "68.31Z", "A", "69381"),
            ],
            columns=["siret", "dateDebut", "code_ape", "etat", "code_commune"],
        )
        fait = historiser(entree)

        self.assertEqual(len(fait), 2)
        self.assertEqual(list(fait["code_ape"]), ["70.22Z", "68.31Z"])
        self.assertEqual(list(fait["valid_from"]), ["2015-01-01", "2017-06-06"])
        self.assertEqual(fait["valid_to"].iloc[0], "2017-06-06")
        self.assertTrue(pd.isna(fait["valid_to"].iloc[1]))
        self.assertEqual(list(fait["is_current"]), [False, True])

    def test_retour_valeur_origine(self):
        """Établissement B : l'activité change puis revient à l'origine (43.99 -> 62.02 -> 43.99).

        Le retour à 43.99 est une VRAIE nouvelle version, pas un doublon à fusionner.

        Entrée :

        | siret | dateDebut  | code_ape | etat | code_commune |
        |-------|------------|----------|------|--------------|
        | B     | 2016-01-01 | 43.99    | A    | 69123        |
        | B     | 2018-01-01 | 62.02    | A    | 69123        |
        | B     | 2020-01-01 | 43.99    | A    | 69123        |

        Sortie attendue (ces 3 exactes versions) :

        | siret | valid_from | valid_to   | is_current | code_ape | etat |
        |-------|------------|------------|------------|----------|------|
        | B     | 2016-01-01 | 2018-01-01 | False      | 43.99    | A    |
        | B     | 2018-01-01 | 2020-01-01 | False      | 62.02    | A    |
        | B     | 2020-01-01 | None       | True       | 43.99    | A    |
        """
        entree = pd.DataFrame(
            [
                ("B", "2016-01-01", "43.99", "A", "69123"),
                ("B", "2018-01-01", "62.02", "A", "69123"),
                ("B", "2020-01-01", "43.99", "A", "69123"),
            ],
            columns=["siret", "dateDebut", "code_ape", "etat", "code_commune"],
        )
        fait = historiser(entree)

        self.assertEqual(len(fait), 3)
        self.assertEqual(list(fait["code_ape"]), ["43.99", "62.02", "43.99"])
        self.assertEqual(list(fait["valid_to"])[:2], ["2018-01-01", "2020-01-01"])
        self.assertTrue(pd.isna(fait["valid_to"].iloc[2]))
        self.assertEqual(list(fait["is_current"]), [False, False, True])

    def test_denomination_non_suivie(self):
        """Établissement C : la dénomination change, mais pas code_ape ni etat.

        - Comme on ne suit PAS la dénomination, un changement de nom seul ne crée pas de version :
        C doit rester en une seule version.

        - La colonne denomination est présente en entrée pour le montrer, elle est simplement ignorée.

        Entrée :

        | siret | dateDebut  | code_ape | etat | code_commune | denomination  |
        |-------|------------|----------|------|--------------|---------------|
        | C     | 2015-01-01 | 56.10A   | A    | 69266        | PIZZA DURAND  |
        | C     | 2019-01-01 | 56.10A   | A    | 69266        | PIZZA MARTIN  |

        Sortie attendue (1 seule version, la dénomination n'a rien déclenché) :

        | siret | valid_from | valid_to | is_current | code_ape | etat |
        |-------|------------|----------|------------|----------|------|
        | C     | 2015-01-01 | None     | True       | 56.10A   | A    |
        """
        entree = pd.DataFrame(
            [
                ("C", "2015-01-01", "56.10A", "A", "69266", "PIZZA DURAND"),
                ("C", "2019-01-01", "56.10A", "A", "69266", "PIZZA MARTIN"),
            ],
            columns=["siret", "dateDebut", "code_ape", "etat", "code_commune", "denomination"],
        )
        fait = historiser(entree)

        self.assertEqual(len(fait), 1)
        self.assertEqual(fait["code_ape"].iloc[0], "56.10A")
        self.assertEqual(fait["valid_from"].iloc[0], "2015-01-01")
        self.assertTrue(pd.isna(fait["valid_to"].iloc[0]))
        self.assertTrue(fait["is_current"].iloc[0])
        self.assertNotIn("denomination", fait.columns)


class TestFichierComplet(unittest.TestCase):
    # Safe guard : le test est ignoré si le fichier complet n'est pas là.
    @unittest.skipUnless(
        os.path.exists(CHEMIN_FICHIER_COMPLET),
        f"fichier complet absent ({CHEMIN_FICHIER_COMPLET}), test ignoré",
    )
    def test_fichier_complet(self):
        """Sur tout le parquet du Rhône, on retrouve les ordres de grandeur attendus.

        - Environ 2,42 M de versions
        - Environ 430 000 établissements actifs
        - 68.20B (location immobilière) en tête des secteurs
        """
        periodes = pd.read_parquet(CHEMIN_FICHIER_COMPLET)
        fait = historiser(periodes)

        actifs = fait[(fait["is_current"]) & (fait["etat"] == "A")]
        nb_actifs = actifs["siret"].nunique()
        top_secteur = actifs.groupby("code_ape")["siret"].nunique().idxmax()

        self.assertGreater(len(fait), 2_400_000)
        self.assertGreater(nb_actifs, 425_000)
        self.assertLess(nb_actifs, 435_000)
        self.assertEqual(top_secteur, "68.20B")


if __name__ == "__main__":
    unittest.main()
