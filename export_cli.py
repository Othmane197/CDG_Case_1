"""
Script CLI - Exportateur Automatisé Bourse de Casablanca / LeBoursier
----------------------------------------------------------------------
Permet d'exécuter un export Excel des cours et volumes d'une entreprise depuis la ligne de commande.

Exemple d'utilisation :
python export_cli.py --company "ATTIJARIWAFA BANK" --start "01/01/2024" --end "31/12/2024" --output "attijari_2024.xlsx"
"""

import argparse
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
    parser = argparse.ArgumentParser(description="Exportateur CLI de Cours Boursiers BVC (LeBoursier)")
    parser.add_argument("--company", "-c", type=str, default="ATTIJARIWAFA BANK", help="Nom de l'entreprise cotée")
    parser.add_argument("--start", "-s", type=str, required=True, help="Date de début (JJ/MM/AAAA ou AAAA-MM-JJ)")
    parser.add_argument("--end", "-e", type=str, required=True, help="Date de fin (JJ/MM/AAAA ou AAAA-MM-JJ)")
    parser.add_argument("--output", "-o", type=str, default="export_bourse.xlsx", help="Nom du fichier Excel de sortie")

    args = parser.parse_args()

    start_date = parse_date(args.start)
    end_date = parse_date(args.end)

    print(f"=== Export BVC LeBoursier ===")
    print(f"Entreprise : {args.company}")
    print(f"Période    : {start_date} au {end_date}")

    df = scrape_stock_data(args.company, start_date, end_date)
    if df.empty:
        print("Erreur : Aucune donnée trouvée pour cette sélection.")
        return

    excel_bytes = export_dataframe_to_excel_bytes(df, args.company)
    with open(args.output, "wb") as f:
        f.write(excel_bytes)

    print(f"[OK] Export reussi : {len(df)} lignes enregistrees dans '{args.output}'")

if __name__ == "__main__":
    main()
