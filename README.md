# BVC Data — Cours & Volumes | Bourse de Casablanca

Solution complète d'extraction, de visualisation et d'exportation Excel pour les cours de clôture et les volumes des entreprises cotées à la Bourse de Casablanca.

---

## Fonctionnalités Principales

- **Scraping des Actions** : catalogue de 82 valeurs cotées à la Bourse de Casablanca (Attijariwafa Bank, Maroc Telecom, BCP, TGCC, Label Vie, Addoha, Marsa Maroc, Akdital, etc.), via l'API officielle du site.
- **Cours réels uniquement** : si l'API ne renvoie rien, le résultat est vide. Les données simulées n'existent qu'en mode démo explicite et sont marquées « SIMULÉ (démo) » dans la colonne `Source`.
- **Collecte quotidienne automatique** : chaque jour de bourse, GitHub Actions récupère les dernières séances des 82 valeurs et les ajoute à `data/bvc_daily_prices.csv`.
- **Sélection Temporelle Sur-Mesure** : Exportation de n'importe quelle période du `JJ/MM/AAAA` au `JJ/MM/AAAA`.
- **Export Excel Professionnel (`.xlsx`)** : Formats monétaires, indicateurs visuels de variation (vert/rouge) et mise en page optimisée.
- **Interface Web Streamlit** : Visualisation en direct des graphiques interactifs (cours de clôture et volumes) avec cartes KPI.
- **Déploiement GitHub 1-Click** : Prêt à être publié gratuitement sur GitHub et Streamlit Cloud pour un accès public sans installation.

---

## Utilisation en Ligne de Commande (CLI)

Vous pouvez exécuter directement l'exportateur en ligne de commande :

```bash
# Exemple pour Attijariwafa Bank sur l'année 2024
python export_cli.py --company "ATTIJARIWAFA BANK" --start "01/01/2024" --end "31/12/2024" --output "export_attijari.xlsx"

# Exemple pour Maroc Telecom (IAM)
python export_cli.py --company "ITISSALAT AL-MAGHRIB" --start "01/01/2025" --end "10/02/2026" --output "export_iam.xlsx"

# Collecte des 10 derniers jours pour les 82 valeurs (ajout à data/bvc_daily_prices.csv)
python daily_collect.py --lookback-days 10
```

Le nom de l'entreprise doit être celui du catalogue (`bvc_scraper.get_companies_list()`) ; un nom inconnu est refusé, avec des suggestions.

---

## Lancement de la Plateforme Web en Local

1. Installez les dépendances :
```bash
pip install -r requirements.txt
```

2. Lancez l'application Streamlit :
```bash
streamlit run app.py
```

L'application s'ouvrira automatiquement dans votre navigateur à l'adresse `http://localhost:8501`.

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

L'image part de `python:3.11-slim`, tourne avec un utilisateur non administrateur et contient un `HEALTHCHECK`. `.dockerignore` exclut l'historique git, les données et tout fichier `.env`. Sans Docker installé, le dépôt s'ouvre dans GitHub Codespaces (`.devcontainer/`, Docker inclus).

---

## Déploiement Public Gratuit via GitHub (Streamlit Cloud)

Pour rendre cette plateforme accessible à tout utilisateur en ligne :

1. Publiez ce projet sur votre dépôt **GitHub**.
2. Rendez-vous sur [share.streamlit.io](https://share.streamlit.io/).
3. Connectez votre compte GitHub et sélectionnez le dépôt.
4. Spécifiez `app.py` comme fichier principal (*Main file path*).
5. Cliquez sur **Deploy**.

Votre lien public sera immédiatement généré (ex: `https://votre-pseudo-bourse-casablanca.streamlit.app`).

---

## Pipeline CI/CD et collecte automatisée (GitHub Actions)

Deux chaînes, reliées par le registre : la chaîne du code y dépose l'image testée, la chaîne des données l'y reprend.

**1. La chaîne du code : `ci-cd.yml`, à chaque push**

```
push ──► tests (CI) ──► image Docker (CI) ──────────► registre ghcr.io (CD)
         tests hors     construite, tests relancés     branche main uniquement :
         ligne          dedans, conteneur démarré      l'image testée, étiquetée
                        et vérifié                     avec le numéro du commit
```

- *Tests (CI)* : installation sur une machine vierge et exécution des tests hors ligne (`tests/`, aucune requête vers la Bourse).
- *Image (CI)* : construction de l'image, tests relancés **dans** l'image avec l'utilisateur non-root, démarrage d'un conteneur et vérification que l'application répond (`/_stcore/health`).
- *Registre (CD)* : sur `main` uniquement, et seulement si tout est vert, l'image qui vient d'être testée est publiée dans le registre privé de GitHub (`ghcr.io/othmane197/cdg_case_1`, étiquettes `<commit>` et `latest`). C'est de la **livraison continue** : chaque version validée est prête à être déployée. Cette image est celle qu'exécute la chaîne des données (ci-dessous) ; l'application Streamlit, elle, n'est pas encore déployée automatiquement sur un serveur.

Lancer une image livrée (mot de passe demandé : un jeton GitHub avec le droit `read:packages`) :
```bash
docker login ghcr.io -u Othmane197
docker run --rm -p 8501:8501 ghcr.io/othmane197/cdg_case_1:latest
```

**2. La chaîne des données : `scrape.yml`, déclenchée par l'heure**

Elle part d'une heure fixe, pas d'un push, et ses commits (faits avec le jeton du workflow) ne relancent pas `ci-cd.yml`. Elle **n'exécute pas le code brut de `main`** : elle télécharge depuis le registre la dernière image publiée (`latest`), c'est-à-dire la dernière version qui a passé les tests, et lance les scripts dans un conteneur créé à partir de cette image. Conséquences :
- une version qui échoue aux tests ne peut pas collecter de données ;
- une nouvelle version validée est utilisée automatiquement à l'exécution suivante : c'est du **déploiement continu de la collecte** ;
- chaque commit de données indique l'image qui l'a produit (`(image <commit>)`) ;
- si le registre ne répond pas, l'exécution échoue au lieu de se rabattre sur du code non testé ; la collecte suivante rattrape les jours manqués (10 jours de recul).

```
18:00 UTC ──► machine neuve ──► télécharge l'image « latest » ──► conteneur : daily_collect.py ──► commit des cours
              (dépôt récupéré     depuis ghcr.io                   (le dossier data/ du dépôt
               pour data/)                                          est branché dedans)
```

- **`scrape.yml`**
  - *Collecte quotidienne* (planifiée du lundi au vendredi à 18:00 UTC, ou manuelle avec le mode `collecte_quotidienne`) : récupère les séances des 10 derniers jours pour les 82 valeurs, avec une seule session et une pause d'une seconde entre deux requêtes, puis commite `data/bvc_daily_prices.csv`. Une séance re-collectée à l'identique garde sa date de première collecte (colonne `Collecté le (UTC)`) : sans nouveau cours, le fichier ne change pas et rien n'est commité. Si moins de la moitié des valeurs renvoient des séances, l'exécution échoue et rien n'est commité.
  - *Export Excel* (manuel, mode `export`) : une entreprise sur une période, téléchargeable comme artefact. Ce job ne récupère même pas le dépôt : tout le code nécessaire est dans l'image.

---

## Modèle de Données Exporté (Excel)

Le fichier Excel produit contient les colonnes suivantes :

| Colonne | Description |
| :--- | :--- |
| **Date** | Date de la séance boursière (`AAAA-MM-JJ`) |
| **Entreprise** | Nom de la société cotée |
| **Symbole** | Mnémonique boursier (ex: `ATW`, `IAM`, `BCP`) |
| **Secteur** | Secteur d'activité (Bancaire, Immobilier, etc.) |
| **Cours de Clôture (MAD)** | Prix du titre en dirhams à la clôture |
| **Volume (Titres/MAD)** | Volume des échanges de la séance |
| **Ouverture (MAD)** | Prix d'ouverture de la séance |
| **Plus Haut (MAD)** | Cours le plus haut de la séance |
| **Plus Bas (MAD)** | Cours le plus bas de la séance |
| **Variation (%)** | Pourcentage de variation par rapport au cours précédent |
| **Source** | `BVC API` (cours réels) ou `SIMULÉ (démo)` (mode démo uniquement) |
