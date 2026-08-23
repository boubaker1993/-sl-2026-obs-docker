# Dockeriser l'observatoire et son entrepôt

Ce projet historise (en SCD2) des périodes d'établissements SIRENE Rhone et publie le
résultat dans un entrepôt PostgreSQL, le tout via Docker Compose.

## Prérequis

- Docker et Docker Compose installés
- Un fichier parquet de périodes en entrée, placé dans `data/rhone_periodes.parquet`
  (le dossier `data/` est monté dans le conteneur `worker`)

## Structure du projet

```
.
├── Dockerfile                   # image du worker (Python + dépendances)
├── docker-compose.yml           # orchestration db + worker
├── requirements.txt             # dépendances Python
├── observatoire_simple.py       # script principal (historisation SCD2 + analyse)
├── test_observatoire_simple.py  # tests unitaires de l'historisation
├── test_regression.py           # tests de non-régression (invariants SCD2)
└── data/
    └── rhone_periodes.parquet   # données en entrée (à fournir)
```

## Services

- **db** : PostgreSQL, stocke l'entrepôt (table `fait_etablissement_version`)
- **worker** : exécute `observatoire_simple.py`, qui lit le parquet, historise
  les périodes et publie le résultat dans `db`

## Lancer le projet

Depuis la racine du projet (là où se trouve `docker-compose.yml`) :

```bash
docker compose up --build
```

Cette commande :

1. construit l'image du worker,
2. démarre PostgreSQL et attend qu'il soit prêt (healthcheck),
3. lance le worker, qui historise les données et écrit dans PostgreSQL,
4. écrit `out/top_secteurs.csv` (top 10 des secteurs par nombre d'établissements actifs).

Pour arrêter et supprimer les conteneurs :

```bash
docker compose down
```

Pour supprimer aussi les données PostgreSQL persistées :

```bash
docker compose down -v
```

## Exécuter les tests

Les tests sont lancés dans le conteneur worker :

```bash
docker compose run --rm worker python test_observatoire_simple.py
docker compose run --rm worker python test_regression.py
```

- `test_observatoire_simple.py` : vérifie l'historisation sur des cas précis
  (changement d'activité, retour à une valeur d'origine, dénomination non suivie).
- `test_regression.py` : vérifie les invariants SCD2 (pas de trou, pas de
  chevauchement, une seule version courante par établissement).

Un test supplémentaire (`test_fichier_complet`, dans `test_observatoire_simple.py`)
tourne uniquement si le fichier complet `data/rhone_periodes.parquet` est
présent ; sinon il est automatiquement ignoré.

## Résultats attendus

- Table PostgreSQL `fait_etablissement_version` (une ligne par version SCD2)
- `out/top_secteurs.csv` : top 10 des codes APE par nombre d'établissements actifs