"""
Script CLI - Exportateur Automatise Bourse de Casablanca (BVC Data)
----------------------------------------------------------------------
Permet d'exécuter un export Excel des cours et volumes d'une entreprise depuis la ligne de commande.
Cours réels uniquement : si l'API ne renvoie rien, le script s'arrête en erreur (aucun fichier produit).
Les données simulées ne sont produites qu'avec --allow-simulated et sont marquées dans la colonne "Source".

Exemple d'utilisation :
python export_cli.py --company "ATTIJARIWAFA BANK" --start "01/01/2024" --end "31/12/2024" --output "attijari_2024.xlsx"
"""

import argparse
import difflib
import sys
from datetime import datetime
from bvc_scraper import get_companies_list, scrape_stock_data, export_dataframe_to_excel_bytes

def parse_date(date_str: str):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Format de date non valide: {date_str}. Utilisez JJ/MM/AAAA ou AAAA-MM-JJ.")

def main():
    parser = argparse.ArgumentParser(description="Exportateur CLI de Cours Boursiers - Bourse de Casablanca")
    parser.add_argument("--company", "-c", type=str, default="ATTIJARIWAFA BANK", help="Nom exact de l'entreprise cotée (voir le catalogue)")
    parser.add_argument("--start", "-s", type=str, required=True, help="Date de début (JJ/MM/AAAA ou AAAA-MM-JJ)")
    parser.add_argument("--end", "-e", type=str, required=True, help="Date de fin (JJ/MM/AAAA ou AAAA-MM-JJ)")
    parser.add_argument("--output", "-o", type=str, default="export_bourse.xlsx", help="Nom du fichier Excel de sortie")
    parser.add_argument("--allow-simulated", action="store_true",
                        help="Mode démo : produire des données SIMULÉES si l'API est indisponible (marquées dans la colonne Source)")

    args = parser.parse_args()

    companies = get_companies_list()
    if args.company not in companies:
        suggestions = difflib.get_close_matches(args.company.upper(), companies, n=3, cutoff=0.4)
        print(f"Erreur : entreprise inconnue « {args.company} ».")
        if suggestions:
            print("Vouliez-vous dire : " + ", ".join(suggestions) + " ?")
        sys.exit(2)

    start_date = parse_date(args.start)
    end_date = parse_date(args.end)

    print(f"=== Export BVC Data ===")
    print(f"Entreprise : {args.company}")
    print(f"Période    : {start_date} au {end_date}")

    df = scrape_stock_data(args.company, start_date, end_date, allow_simulated=args.allow_simulated)
    if df.empty:
        print("Erreur : aucune donnée réelle récupérée (API BVC indisponible, ou aucune séance sur la période).")
        sys.exit(1)

    excel_bytes = export_dataframe_to_excel_bytes(df, args.company)
    with open(args.output, "wb") as f:
        f.write(excel_bytes)

    sources = ", ".join(sorted(df["Source"].unique())) if "Source" in df.columns else "inconnue"
    print(f"[OK] Export reussi : {len(df)} lignes enregistrees dans '{args.output}' (source : {sources})")

if __name__ == "__main__":
    main()
