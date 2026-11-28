"""
Collecte quotidienne des cours - Bourse de Casablanca
------------------------------------------------------
Interroge l'API officielle pour les 82 valeurs du catalogue (une seule session HTTP,
une pause entre deux requêtes) et ajoute les séances récentes à
data/bvc_daily_prices.csv, sans doublon (clé : Date + Symbole).

Cours réels uniquement : une valeur pour laquelle l'API ne renvoie rien est signalée
dans le résumé, jamais remplacée par des données simulées.

Usage :
    python daily_collect.py                       # 10 derniers jours, pause de 1 s
    python daily_collect.py --lookback-days 30
"""

import argparse
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

import bvc_scraper

DEFAULT_OUTPUT = Path("data") / "bvc_daily_prices.csv"
KEY_COLUMNS = ["Date", "Symbole"]
COLLECTED_AT = "Collecté le (UTC)"


def collect_recent_prices(lookback_days: int = 10, pause_seconds: float = 1.0, today: date | None = None):
    """Retourne (séances récupérées, liste des valeurs sans données sur la période)."""
    today = today or date.today()
    start = today - timedelta(days=lookback_days)
    companies = bvc_scraper.get_companies_list()

    session = bvc_scraper.open_bvc_session()
    if session is None:
        return pd.DataFrame(), companies

    frames, missing = [], []
    for i, name in enumerate(companies):
        df = bvc_scraper.fetch_bvc_stock_data(name, start, today, session=session)
        if df.empty:
            missing.append(name)
        else:
            frames.append(df)
        if pause_seconds and i < len(companies) - 1:
            time.sleep(pause_seconds)

    collected = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return collected, missing


def merge_into_history(new_rows: pd.DataFrame, path) -> pd.DataFrame:
    """Ajoute les séances à l'historique CSV ; pour un même (Date, Symbole), garde la plus récente.

    Une séance re-collectée à l'identique garde sa date de première collecte : sinon chaque
    exécution réécrirait la date de collecte de toute la fenêtre (10 jours) et produirait un
    commit même sans nouveau cours.
    """
    path = Path(path)
    if path.exists():
        history = pd.read_csv(path, dtype={"Symbole": str})
        combined = pd.concat([history, new_rows], ignore_index=True)
    else:
        combined = new_rows.copy()
    combined["Date"] = pd.to_datetime(combined["Date"]).dt.strftime("%Y-%m-%d")
    value_columns = [c for c in combined.columns if c != COLLECTED_AT]
    combined = combined.drop_duplicates(subset=value_columns, keep="first")  # identique : la ligne déjà connue reste
    combined = combined.drop_duplicates(subset=KEY_COLUMNS, keep="last")     # corrigée : la nouvelle remplace l'ancienne
    combined = combined.sort_values(["Date", "Symbole"], ascending=[False, True]).reset_index(drop=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(path, index=False)
    return combined


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Collecte quotidienne des cours (Bourse de Casablanca, cours réels uniquement)")
    parser.add_argument("--lookback-days", type=int, default=10, help="Jours calendaires récupérés (défaut : 10)")
    parser.add_argument("--pause", type=float, default=1.0, help="Pause entre deux requêtes, en secondes (défaut : 1)")
    parser.add_argument("--min-coverage", type=float, default=0.5,
                        help="Part minimale de valeurs avec des séances pour considérer la collecte réussie (défaut : 0.5)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    collected, missing = collect_recent_prices(args.lookback_days, args.pause)
    total = len(bvc_scraper.get_companies_list())
    covered = total - len(missing)
    print(f"=== Collecte BVC : {covered}/{total} valeurs avec des séances sur {args.lookback_days} jours ===")
    if missing:
        print("Sans données (aucune séance sur la période, valeur suspendue, ou API indisponible) :")
        print("  " + ", ".join(missing))

    if collected.empty:
        print("Échec : aucune donnée réelle récupérée. L'historique n'est pas modifié.")
        return 1
    if covered / total < args.min_coverage:
        print(f"Échec : couverture {covered / total:.0%} inférieure au minimum {args.min_coverage:.0%}. "
              "L'historique n'est pas modifié.")
        return 1

    collected[COLLECTED_AT] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    history = merge_into_history(collected, args.output)
    print(f"[OK] {len(collected)} séances collectées ; historique : {len(history)} lignes dans {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
