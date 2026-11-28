"""Test hors ligne de la page Streamlit (app.py), exécutée comme un vrai utilisateur l'ouvrirait.

L'extraction est remplacée par des séances fixes : aucune requête vers la Bourse.
Ce test complète la vérification de l'image, qui prouve seulement que le serveur démarre :
ici, le script de la page s'exécute en entier (indicateurs, graphique, export Excel).
"""
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

import bvc_scraper

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _recent_sessions(days=5):
    today = date.today()
    return pd.DataFrame([{
        "Date": today - timedelta(days=i), "Entreprise": "ATTIJARIWAFA BANK", "Symbole": "ATW",
        "Secteur": "Bancaire", "Cours de Clôture (MAD)": 675.0 - i, "Volume (Titres/MAD)": 1000.0,
        "Ouverture (MAD)": 670.0, "Plus Haut (MAD)": 680.0, "Plus Bas (MAD)": 660.0,
        "Variation (%)": 0.5, "Source": bvc_scraper.SOURCE_REAL,
    } for i in range(days)])


def test_page_runs_and_default_period_ends_today(monkeypatch):
    requested = []

    def fake_scrape(company_name, start_date, end_date, allow_simulated=False):
        requested.append((start_date, end_date))
        return _recent_sessions()

    monkeypatch.setattr(bvc_scraper, "scrape_stock_data", fake_scrape)

    at = AppTest.from_file(APP).run(timeout=60)

    assert not at.exception, at.exception
    start, end = requested[0]
    # La période par défaut se termine aujourd'hui : le dernier cours affiché est celui de la dernière séance
    assert end == date.today()
    assert end - start == timedelta(days=365)


def test_june_button_requests_30_june_of_year_x_minus_1_to_30_june_of_year_x(monkeypatch):
    requested = []

    def fake_scrape(company_name, start_date, end_date, allow_simulated=False):
        requested.append((start_date, end_date))
        return _recent_sessions()

    monkeypatch.setattr(bvc_scraper, "scrape_stock_data", fake_scrape)
    year_x = date.today().year - 1

    at = AppTest.from_file(APP).run(timeout=60)
    at.selectbox(key="june_year").select(year_x).run(timeout=60)
    at.button(key="june_button").click().run(timeout=60)

    assert not at.exception, at.exception
    assert requested[-1] == (date(year_x - 1, 6, 30), date(year_x, 6, 30))
    assert at.date_input(key="start_date_input").value == date(year_x - 1, 6, 30)
    assert at.date_input(key="end_date_input").value == date(year_x, 6, 30)
