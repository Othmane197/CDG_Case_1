# BVC Data : cours et volumes de la Bourse de Casablanca

Application d'extraction, de visualisation et d'export Excel des cours de clôture et des volumes des valeurs cotées à la Bourse de Casablanca (BVC). Elle comprend une interface web Streamlit, un outil en ligne de commande et une collecte quotidienne automatisée par GitHub Actions.

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Structure du dépôt](#structure-du-dépôt)
- [Installation et lancement](#installation-et-lancement)
- [Utilisation en ligne de commande](#utilisation-en-ligne-de-commande)
- [Lancement avec Docker](#lancement-avec-docker)
- [Données exportées](#données-exportées)
- [Pipeline CI/CD et collecte automatisée](#pipeline-cicd-et-collecte-automatisée)
- [Déploiement](#déploiement)
- [Technologies](#technologies)

---

## Fonctionnalités

- **Catalogue de 82 valeurs cotées** (Attijariwafa Bank, Maroc Telecom, BCP, TGCC, Label Vie, Addoha, Marsa Maroc, Akdital, etc.), interrogées via l'API du site de la Bourse de Casablanca.
- **Données réelles uniquement** : si l'API ne renvoie rien, le résultat est vide. Des données simulées n'existent qu'en mode démo explicite ; elles sont alors marquées `SIMULÉ (démo)` dans la colonne `Source`.
- **Période au choix** : export de n'importe quelle période du `JJ/MM/AAAA` au `JJ/MM/AAAA`. Par défaut, les 12 derniers mois ; un bouton charge la période annuelle au 30 juin (du 30/06 de l'année x-1 au 30/06 de l'année x).
- **Export Excel (`.xlsx`)** : formats monétaires, mise en couleur des variations (hausse en vert, baisse en rouge).
- **Interface web Streamlit** : graphiques interactifs des cours de clôture et des volumes, indicateurs clés de la période.
- **Collecte quotidienne automatisée** : chaque jour de bourse, GitHub Actions récupère les dernières séances des 82 valeurs et les ajoute à `data/bvc_daily_prices.csv`.

---

## Structure du dépôt

```
├── app.py                  # application web Streamlit
├── bvc_scraper.py          # accès à l'API de la Bourse, catalogue des valeurs, export Excel
├── export_cli.py           # export Excel en ligne de commande
├── daily_collect.py        # collecte quotidienne des 82 valeurs
├── data/                   # historique collecté (bvc_daily_prices.csv)
├── tests/                  # tests hors ligne (pytest), aucune requête vers la Bourse
├── Dockerfile              # image de l'application
├── .devcontainer/          # environnement GitHub Codespaces (Docker inclus)
├── .github/workflows/      # ci-cd.yml (code) et scrape.yml (données)
├── requirements.txt        # dépendances de l'application
└── requirements-dev.txt    # dépendances de test
```

---

## Installation et lancement

Prérequis : Python 3.11.

```bash
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre dans le navigateur à l'adresse `http://localhost:8501`.

Tests :

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

---

## Utilisation en ligne de commande

```bash
# Attijariwafa Bank sur l'année 2024
python export_cli.py --company "ATTIJARIWAFA BANK" --start "01/01/2024" --end "31/12/2024" --output "export_attijari.xlsx"

# Maroc Telecom (IAM)
python export_cli.py --company "ITISSALAT AL-MAGHRIB" --start "01/01/2025" --end "10/02/2026" --output "export_iam.xlsx"

# Collecte des 10 derniers jours pour les 82 valeurs (ajout à data/bvc_daily_prices.csv)
python daily_collect.py --lookback-days 10
```

Le nom de l'entreprise doit être celui du catalogue (`bvc_scraper.get_companies_list()`) ; un nom inconnu est refusé, avec des suggestions.

---

## Lancement avec Docker

```bash
# Construire l'image (dépendances installées dans une couche mise en cache)
docker build -t bvc-data .

# Lancer l'application -> http://localhost:8501
docker run --rm -p 8501:8501 bvc-data

# Lancer les tests dans l'image, avec le même utilisateur non-root qu'en production
docker run --rm bvc-data sh -c "pip install -q --user -r requirements-dev.txt && python -m pytest -q tests"

# Collecte quotidienne dans un conteneur, l'historique étant écrit sur la machine hôte (volume)
docker run --rm -v "$(pwd)/data:/app/data" --user root bvc-data python daily_collect.py
```

L'image part de `python:3.11-slim`, s'exécute avec un utilisateur non administrateur et contient un `HEALTHCHECK`. `.dockerignore` exclut l'historique git, les données et tout fichier `.env`. Sans Docker installé, le dépôt s'ouvre dans GitHub Codespaces (`.devcontainer/`, Docker inclus).

---

## Données exportées

Le fichier Excel produit contient les colonnes suivantes :

| Colonne | Description |
| :--- | :--- |
| **Date** | Date de la séance boursière (`AAAA-MM-JJ`) |
| **Entreprise** | Nom de la société cotée |
| **Symbole** | Mnémonique boursier (ex. `ATW`, `IAM`, `BCP`) |
| **Secteur** | Secteur d'activité (Bancaire, Immobilier, etc.) |
| **Cours de Clôture (MAD)** | Cours du titre en dirhams à la clôture |
| **Volume (Titres/MAD)** | Volume des échanges de la séance |
| **Ouverture (MAD)** | Cours d'ouverture de la séance |
| **Plus Haut (MAD)** | Cours le plus haut de la séance |
| **Plus Bas (MAD)** | Cours le plus bas de la séance |
| **Variation (%)** | Variation par rapport au cours précédent |
| **Source** | `BVC API` (cours réels) ou `SIMULÉ (démo)` (mode démo uniquement) |

---

## Pipeline CI/CD et collecte automatisée

Deux chaînes GitHub Actions, reliées par le registre d'images : la chaîne du code y publie l'image testée, la chaîne des données l'y récupère.

### 1. Chaîne du code : `ci-cd.yml`, à chaque push

```
push ──► tests (CI) ──► image Docker (CI) ──────────► registre ghcr.io (CD) ──► branche deploy (CD)
         tests hors     construite, tests relancés     main uniquement :          avance jusqu'au
         ligne          dedans, conteneur démarré      l'image testée, étiquetée  commit testé
                        et vérifié                     avec le numéro du commit
```

- **Tests (CI)** : installation sur une machine vierge et exécution des tests hors ligne (`tests/`).
- **Image (CI)** : construction de l'image, tests relancés dans l'image avec l'utilisateur non-root, démarrage d'un conteneur et vérification que l'application répond (`/_stcore/health`).
- **Registre (CD)** : sur `main` uniquement, et seulement si toutes les étapes précédentes réussissent, l'image testée est publiée dans le registre privé de GitHub (`ghcr.io/othmane197/cdg_case_1`, étiquettes `<commit>` et `latest`). Chaque version validée est ainsi prête à être déployée (livraison continue). C'est cette image qu'exécute la chaîne des données.
- **Déploiement (CD)** : sur `main` uniquement, après le registre, la branche `deploy` avance jusqu'au commit testé. L'application Streamlit Cloud suit `deploy` (voir [Déploiement](#déploiement)) et ne reçoit donc que du code validé.

Lancer une image publiée (mot de passe demandé : un jeton GitHub avec le droit `read:packages`) :

```bash
docker login ghcr.io -u Othmane197
docker run --rm -p 8501:8501 ghcr.io/othmane197/cdg_case_1:latest
```

### 2. Chaîne des données : `scrape.yml`, planifiée

Elle est déclenchée par l'heure, pas par un push, et ses commits (faits avec le jeton du workflow) ne relancent pas `ci-cd.yml`. Elle n'exécute pas le code brut de `main` : elle télécharge depuis le registre la dernière image publiée (`latest`), c'est-à-dire la dernière version qui a passé les tests, et lance les scripts dans un conteneur créé à partir de cette image. Conséquences :

- une version qui échoue aux tests ne peut pas collecter de données ;
- une nouvelle version validée est utilisée automatiquement à l'exécution suivante (déploiement continu de la collecte) ;
- chaque commit de données indique l'image qui l'a produit (`(image <commit>)`) ;
- si le registre ne répond pas, l'exécution échoue au lieu de se rabattre sur du code non testé ; la collecte suivante rattrape les jours manqués (10 jours de recul).

```
18:00 UTC ──► machine neuve ──► téléchargement de l'image « latest » ──► conteneur : daily_collect.py ──► commit des cours
              (dépôt récupéré     depuis ghcr.io                          (dossier data/ du dépôt
               pour data/)                                                 monté en volume)
```

Modes de `scrape.yml` :

- **Collecte quotidienne** (planifiée du lundi au vendredi à 18:00 UTC, ou manuelle avec le mode `collecte_quotidienne`) : récupère les séances des 10 derniers jours pour les 82 valeurs, avec une seule session et une pause d'une seconde entre deux requêtes, puis commite `data/bvc_daily_prices.csv`. Une séance re-collectée à l'identique garde sa date de première collecte (colonne `Collecté le (UTC)`) : sans nouveau cours, le fichier ne change pas et rien n'est commité. Si moins de la moitié des valeurs renvoient des séances, l'exécution échoue et rien n'est commité.
- **Export Excel** (manuel, mode `export`) : une entreprise sur une période, téléchargeable comme artefact. Ce job ne récupère pas le dépôt : tout le code nécessaire est dans l'image.

---

## Déploiement

L'application est déployée sur Streamlit Cloud : <https://cdgcase1-2b4pqxj2864ujfcethtgzr.streamlit.app/> (accès restreint : connexion requise).

Elle suit la branche **`deploy`**, pas `main`. Personne ne pousse sur `deploy` manuellement : seule l'étape de déploiement de `ci-cd.yml` la fait avancer, après des tests réussis et la publication de l'image. Streamlit Cloud redéploie l'application à chaque commit sur `deploy` et installe lui-même `requirements.txt` ; il n'utilise pas l'image Docker.

L'application interroge la Bourse en direct : elle n'a besoin ni de l'historique collecté chaque jour (`data/`), ni d'aucun secret. Les commits de la collecte ne touchent donc pas `deploy`.

Paramètres de l'application sur [share.streamlit.io](https://share.streamlit.io/) : dépôt `Othmane197/CDG_Case_1`, branche `deploy`, fichier `app.py`, Python 3.11 (*Advanced settings*).

---

## Technologies

Python 3.11, Streamlit, Plotly, pandas, requests, BeautifulSoup, openpyxl, pytest, Docker, GitHub Actions, GitHub Container Registry.
