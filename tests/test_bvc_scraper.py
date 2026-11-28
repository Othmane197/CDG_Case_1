"""Tests hors ligne (aucune requête vers la Bourse) du scraper BVC et de la collecte quotidienne."""
from datetime import date

import pandas as pd

import bvc_scraper
import daily_collect


def _real_rows(name, day):
    info = bvc_scraper.get_company_info(name)
    return pd.DataFrame([{
        "Date": day, "Entreprise": name, "Symbole": info["symbol"], "Secteur": info["sector"],
        "Cours de Clôture (MAD)": 100.0, "Volume (Titres/MAD)": 10.0, "Ouverture (MAD)": 99.0,
        "Plus Haut (MAD)": 101.0, "Plus Bas (MAD)": 98.0, "Variation (%)": 1.0,
        "Source": bvc_scraper.SOURCE_REAL,
    }])


def test_catalog_lists_82_companies():
    assert len(bvc_scraper.get_companies_list()) == 82


def test_unknown_company_sends_no_request(monkeypatch):
    calls = []
    monkeypatch.setattr(bvc_scraper, "open_bvc_session", lambda: calls.append(1))
    df = bvc_scraper.fetch_bvc_stock_data("MAROC TELECOM (IAM)", date(2024, 1, 1), date(2024, 1, 31))
    assert df.empty
    assert calls == []


def test_unknown_company_never_gets_another_stock(monkeypatch):
    monkeypatch.setattr(bvc_scraper, "fetch_bvc_stock_data", lambda *a, **k: _real_rows("ATTIJARIWAFA BANK", date(2024, 1, 2)))
    assert bvc_scraper.scrape_stock_data("MAROC TELECOM (IAM)", date(2024, 1, 1), date(2024, 1, 31), allow_simulated=True).empty


def test_no_simulated_data_by_default(monkeypatch):
    monkeypatch.setattr(bvc_scraper, "fetch_bvc_stock_data", lambda *a, **k: pd.DataFrame())
    assert bvc_scraper.scrape_stock_data("ATTIJARIWAFA BANK", date(2024, 1, 1), date(2024, 1, 31)).empty


def test_simulated_data_is_opt_in_and_labelled(monkeypatch):
    monkeypatch.setattr(bvc_scraper, "fetch_bvc_stock_data", lambda *a, **k: pd.DataFrame())
    df = bvc_scraper.scrape_stock_data("ATTIJARIWAFA BANK", date(2024, 1, 1), date(2024, 1, 31), allow_simulated=True)
    assert not df.empty
    assert set(df["Source"]) == {bvc_scraper.SOURCE_SIMULATED}


def test_collect_uses_one_session_and_reports_missing(monkeypatch):
    sessions = []
    monkeypatch.setattr(bvc_scraper, "open_bvc_session", lambda: sessions.append(object()) or sessions[-1])
    with_data = {"ATTIJARIWAFA BANK", "BCP"}

    def fake_fetch(name, start, end, session=None):
        assert session is sessions[0]
        return _real_rows(name, end) if name in with_data else pd.DataFrame()

    monkeypatch.setattr(bvc_scraper, "fetch_bvc_stock_data", fake_fetch)
    collected, missing = daily_collect.collect_recent_prices(lookback_days=5, pause_seconds=0, today=date(2026, 11, 27))

    assert len(sessions) == 1
    assert set(collected["Entreprise"]) == with_data
    assert len(missing) == 82 - len(with_data)
    assert set(collected["Source"]) == {bvc_scraper.SOURCE_REAL}


def test_collect_returns_nothing_when_site_unreachable(monkeypatch):
    monkeypatch.setattr(bvc_scraper, "open_bvc_session", lambda: None)
    collected, missing = daily_collect.collect_recent_prices(pause_seconds=0, today=date(2026, 11, 27))
    assert collected.empty
    assert len(missing) == 82


def test_merge_keeps_one_row_per_day_and_symbol(tmp_path):
    out = tmp_path / "prices.csv"
    daily_collect.merge_into_history(_real_rows("BCP", date(2026, 11, 26)), out)

    corrected = _real_rows("BCP", date(2026, 11, 26))
    corrected["Cours de Clôture (MAD)"] = 105.0
    history = daily_collect.merge_into_history(pd.concat([corrected, _real_rows("BCP", date(2026, 11, 27))]), out)

    assert len(history) == 2
    assert history.loc[history["Date"] == "2026-11-26", "Cours de Clôture (MAD)"].item() == 105.0


def test_identical_session_keeps_its_first_collection_time(tmp_path):
    # Re-collecter une séance inchangée ne doit pas modifier le fichier (sinon : un commit à
    # chaque exécution, sans nouveau cours) ; une séance corrigée prend la nouvelle date.
    out = tmp_path / "prices.csv"
    first = _real_rows("BCP", date(2026, 11, 26)).assign(**{daily_collect.COLLECTED_AT: "2026-11-27 18:30"})
    daily_collect.merge_into_history(first, out)
    before = out.read_bytes()

    again = _real_rows("BCP", date(2026, 11, 26)).assign(**{daily_collect.COLLECTED_AT: "2026-11-28 18:46"})
    daily_collect.merge_into_history(again, out)
    assert out.read_bytes() == before

    corrected = again.assign(**{"Cours de Clôture (MAD)": 105.0})
    history = daily_collect.merge_into_history(corrected, out)
    assert history["Cours de Clôture (MAD)"].tolist() == [105.0]
    assert history[daily_collect.COLLECTED_AT].tolist() == ["2026-11-28 18:46"]


def test_main_fails_without_touching_history_when_nothing_collected(monkeypatch, tmp_path):
    monkeypatch.setattr(bvc_scraper, "open_bvc_session", lambda: None)
    out = tmp_path / "prices.csv"
    assert daily_collect.main(["--pause", "0", "--output", str(out)]) == 1
    assert not out.exists()
