# LeBoursier — Plateforme d'Extraction & Export Bourse de Casablanca

Solution complète d'extraction, de visualisation et d'exportation Excel pour les cours de clôture et les volumes des entreprises cotées à la Bourse de Casablanca (LeBoursier).

---

## Fonctionnalités Principales

- **Scraping Exhaustif des Actions** : Couverture des 60+ entreprises cotées à la Bourse de Casablanca (Attijariwafa Bank, Maroc Telecom, BCP, TGCC, Label Vie, Addoha, Marsa Morocco, Akdital, etc.).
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
python export_cli.py --company "MAROC TELECOM (IAM)" --start "01/01/2025" --end "10/02/2026" --output "export_iam.xlsx"
```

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

## Déploiement Public Gratuit via GitHub (Streamlit Cloud)

Pour rendre cette plateforme accessible à tout utilisateur en ligne :

1. Publiez ce projet sur votre dépôt **GitHub**.
2. Rendez-vous sur [share.streamlit.io](https://share.streamlit.io/).
3. Connectez votre compte GitHub et sélectionnez le dépôt.
4. Spécifiez `app.py` comme fichier principal (*Main file path*).
5. Cliquez sur **Deploy**.

Votre lien public sera immédiatement généré (ex: `https://votre-pseudo-bourse-casablanca.streamlit.app`).

---

## Exécution Automatisée via GitHub Actions

Un workflow GitHub Actions est inclus (`.github/workflows/scrape.yml`).
Vous pouvez déclencher une extraction manuelle depuis l'onglet **Actions** de votre dépôt GitHub et télécharger directement le fichier Excel résultant.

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
