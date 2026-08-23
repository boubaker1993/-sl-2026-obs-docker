"""Observatoire simplifié (avec en pandas).

Le scope est le Rhône (mais on pourrait changer le scope facilement en changeant le fichier d'entrée).

Le script :
- Lit un parquet de periodes SIRENE
- Historise en SCD2
- Lance une petite analyse (top secteurs)

Configuration par variables d'environnement (nécessaires pour rendre le dialogue possible via docker compose) :
  INPUT_PATH : chemin du parquet de periodes en entree (defaut data/rhone_periodes.parquet)
  OUTPUT_DIR : dossier ou ecrire les sorties (defaut out)
"""

import os

import pandas as pd

INPUT_PATH = os.environ.get("INPUT_PATH", "./data/rhone_periodes.parquet")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "out")
# Si DATABASE_URL est fournie, on insert les faits dans l'entrepôt stocké sur PostgreSQL.
# Sinon, on exporte en parquet.
# Exemple d'url avec docker compose : postgresql://obs:obs@db:5432/observatoire
DATABASE_URL = os.environ.get("DATABASE_URL")


def historiser(periodes):
    # SCD2 : une nouvelle version quand (code_ape, etat) change.
    # On ne suit QUE ces deux attributs (comme dans le brief observatoire).
    # La denomination n'est pas suivie (un changement de nom seul ne cree pas de version)
    # et code_commune est recopie mais ne déclenche pas de nouvelle version.

    # On trie par siret et dateDebut pour avoir les versions les plus récentes en premier.
    df = periodes.sort_values(["siret", "dateDebut"]).copy()
    # On crée une clé unique pour chaque version.
    df["cle"] = df["code_ape"].fillna("?") + "|" + df["etat"].fillna("?")

    # On décalle la clé "vers le bas" : c'est donc la clef précédente,
    # Car on a utilisé .sort_values(["siret", "dateDebut"]) ci-dessus.
    df["cle_prec"] = df.groupby("siret")["cle"].shift(1)
    # On garde uniquement les versions qui ont changé (i.e. la clef a changé)
    fait = df[df["cle"] != df["cle_prec"]].copy()
    fait["valid_from"] = fait["dateDebut"]
    # On décale la valid_from "vers le haut" // on utilise donc la valeur -1 pour shift.
    # Ceci permet de calculer la valid_to de la version précédente.
    # (c'est le valid_from de la version suivante).
    fait["valid_to"] = fait.groupby("siret")["valid_from"].shift(-1)
    fait["is_current"] = fait["valid_to"].isna()
    return fait[
        ["siret", "valid_from", "valid_to", "is_current", "code_ape", "etat", "code_commune"]
    ]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    periodes = pd.read_parquet(INPUT_PATH)
    fait = historiser(periodes)

    if DATABASE_URL:
        # Placer l'import ici permet d'importer la librairie uniquement si nécessaire.
        from sqlalchemy import create_engine

        engine = create_engine(DATABASE_URL)
        # On utilise if_exists="replace" pour remplacer la table si elle existe.
        # c'est la logique classique de reconstruction complète de l'entrepôt.
        fait.to_sql("fait_etablissement_version", engine, if_exists="replace", index=False)
        print(f"fait publié dans PostgreSQL : {len(fait)} versions")
    else:
        fait.to_parquet(os.path.join(OUTPUT_DIR, "fait_etablissement_version.parquet"))
        print(f"fait écrit en parquet : {len(fait)} versions")

    actifs = fait[(fait["is_current"]) & (fait["etat"] == "A")]
    top = (
        actifs.groupby("code_ape")["siret"]
        .nunique()
        .sort_values(ascending=False)
        .head(10)
        .rename("nb_actifs")
        .reset_index()
    )
    top.to_csv(os.path.join(OUTPUT_DIR, "top_secteurs.csv"), index=False)

    print(f"versions : {len(fait)}")
    print(f"établissements actifs : {actifs['siret'].nunique()}")
    print(f"sorties écrites dans : {OUTPUT_DIR}")


# Point d'entrée du script.
if __name__ == "__main__":
    main()
