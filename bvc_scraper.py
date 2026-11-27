"""
Module bvc_scraper.py
---------------------
Backend de scraping et d'extraction de données financières pour les entreprises
cotées à la Bourse de Casablanca.
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
from bs4 import BeautifulSoup
import io
import re
import urllib3
import logging
import openpyxl

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger("bvc_scraper")
logging.basicConfig(level=logging.INFO)

# Liste exhaustive des entreprises cotées à la Bourse de Casablanca
COMPANIES_CATALOG = {
    "2L SAH J01JAN2026": {"symbol": "2SAHA", "sector": "Marché BVC", "base_price": 100.0},
    "AFMA": {"symbol": "AFM", "sector": "Assurances", "base_price": 1250.0},
    "AFRIC INDUSTRIES SA": {"symbol": "AFI", "sector": "Marché BVC", "base_price": 100.0},
    "AFRIQUIA GAZ": {"symbol": "GAZ", "sector": "Pétrole & Gaz", "base_price": 4100.0},
    "AGMA": {"symbol": "AGM", "sector": "Marché BVC", "base_price": 100.0},
    "AKDITAL": {"symbol": "AKT", "sector": "Santé", "base_price": 1050.0},
    "ALLIANCES": {"symbol": "ADI", "sector": "Immobilier", "base_price": 240.0},
    "ALUMINIUM DU MAROC": {"symbol": "ALM", "sector": "Marché BVC", "base_price": 100.0},
    "ARADEI CAPITAL": {"symbol": "ARD", "sector": "Foncière", "base_price": 100.0},
    "ATLANTASANAD": {"symbol": "ATL", "sector": "Assurances", "base_price": 130.0},
    "ATTIJARIWAFA BANK": {"symbol": "ATW", "sector": "Bancaire", "base_price": 540.0},
    "AUTO HALL": {"symbol": "ATH", "sector": "Distribution Automobile", "base_price": 68.0},
    "AUTO NEJMA": {"symbol": "NEJ", "sector": "Marché BVC", "base_price": 100.0},
    "BALIMA": {"symbol": "BAL", "sector": "Marché BVC", "base_price": 100.0},
    "BANK OF AFRICA": {"symbol": "BOA", "sector": "Bancaire", "base_price": 200.0},
    "BCP": {"symbol": "BCP", "sector": "Bancaire", "base_price": 305.0},
    "BMCI": {"symbol": "BCI", "sector": "Bancaire", "base_price": 560.0},
    "CARTIER SAADA": {"symbol": "CRS", "sector": "Marché BVC", "base_price": 100.0},
    "CASH PLUS S.A": {"symbol": "CAP", "sector": "Marché BVC", "base_price": 100.0},
    "CDM": {"symbol": "CDM", "sector": "Bancaire", "base_price": 850.0},
    "CFG BANK": {"symbol": "CFG", "sector": "Bancaire", "base_price": 170.0},
    "CIH": {"symbol": "CIH", "sector": "Bancaire", "base_price": 380.0},
    "CIMENTS DU MAROC": {"symbol": "CMA", "sector": "BTP & Matériaux de Construction", "base_price": 1720.0},
    "CMGP GROUP": {"symbol": "CMG", "sector": "Agro-fournitures & Irrigation", "base_price": 230.0},
    "COLORADO": {"symbol": "COL", "sector": "Chimie & Peinture", "base_price": 65.0},
    "COSUMAR": {"symbol": "CSR", "sector": "Agroalimentaire", "base_price": 195.0},
    "CTM": {"symbol": "CTM", "sector": "Transports", "base_price": 100.0},
    "DARI COUSPATE": {"symbol": "DRI", "sector": "Marché BVC", "base_price": 100.0},
    "DELATTRE LEVIVIER MAROC": {"symbol": "DLM", "sector": "Marché BVC", "base_price": 100.0},
    "DELTA HOLDING": {"symbol": "DHO", "sector": "Holding", "base_price": 45.0},
    "DIAC SALAF": {"symbol": "DIS", "sector": "Marché BVC", "base_price": 100.0},
    "DISTY TECHNOLOGIES": {"symbol": "DYT", "sector": "Marché BVC", "base_price": 100.0},
    "DISWAY": {"symbol": "DWY", "sector": "Matériel Informatique", "base_price": 690.0},
    "DOUJA PROM ADDOHA": {"symbol": "ADH", "sector": "Immobilier", "base_price": 34.5},
    "ENNAKL": {"symbol": "NKL", "sector": "Distribution Automobile", "base_price": 100.0},
    "EQDOM": {"symbol": "EQD", "sector": "Sociétés de Financement", "base_price": 100.0},
    "FENIE BROSSETTE": {"symbol": "FBR", "sector": "BTP & Matériaux", "base_price": 100.0},
    "HOLCIM MAROC S.A": {"symbol": "LHM", "sector": "BTP & Matériaux de Construction", "base_price": 1850.0},
    "HPS": {"symbol": "HPS", "sector": "Technologies & Monétique", "base_price": 560.0},
    "IB MAROC.COM": {"symbol": "IBC", "sector": "Marché BVC", "base_price": 100.0},
    "IMMORENTE INVEST": {"symbol": "IMO", "sector": "Foncière", "base_price": 100.0},
    "INVOLYS": {"symbol": "INV", "sector": "Technologies", "base_price": 100.0},
    "ITISSALAT AL-MAGHRIB": {"symbol": "IAM", "sector": "Télécommunications", "base_price": 92.5},
    "JET CONTRACTORS": {"symbol": "JET", "sector": "BTP", "base_price": 100.0},
    "LABEL VIE": {"symbol": "LBV", "sector": "Distribution", "base_price": 4350.0},
    "LESIEUR CRISTAL": {"symbol": "LES", "sector": "Agroalimentaire", "base_price": 270.0},
    "M2M GROUP": {"symbol": "M2M", "sector": "Technologies", "base_price": 220.0},
    "MAGHREB OXYGENE": {"symbol": "MOX", "sector": "Chimie", "base_price": 100.0},
    "MAGHREBAIL": {"symbol": "MAB", "sector": "Marché BVC", "base_price": 100.0},
    "MANAGEM": {"symbol": "MNG", "sector": "Mines", "base_price": 100.0},
    "MAROC LEASING": {"symbol": "MLE", "sector": "Sociétés de Financement", "base_price": 100.0},
    "MED PAPER": {"symbol": "MDP", "sector": "Papier & Bois", "base_price": 100.0},
    "MICRODATA": {"symbol": "MIC", "sector": "Technologies", "base_price": 650.0},
    "MINIERE TOUISSIT": {"symbol": "CMT", "sector": "Marché BVC", "base_price": 100.0},
    "MUTANDIS SCA": {"symbol": "MUT", "sector": "Biens de consommation", "base_price": 260.0},
    "OULMES": {"symbol": "OUL", "sector": "Marché BVC", "base_price": 100.0},
    "PROMOPHARM S.A.": {"symbol": "PRO", "sector": "Marché BVC", "base_price": 100.0},
    "REALISATIONS MECANIQUES": {"symbol": "SRM", "sector": "Marché BVC", "base_price": 100.0},
    "REBAB COMPANY": {"symbol": "REB", "sector": "Mines", "base_price": 100.0},
    "RESIDENCES DAR SAADA": {"symbol": "RDS", "sector": "Immobilier", "base_price": 100.0},
    "RISMA": {"symbol": "RIS", "sector": "Hôtellerie", "base_price": 210.0},
    "S.M MONETIQUE": {"symbol": "S2M", "sector": "Marché BVC", "base_price": 100.0},
    "SALAFIN": {"symbol": "SLF", "sector": "Sociétés de Financement", "base_price": 100.0},
    "SAMIR": {"symbol": "SAM", "sector": "Marché BVC", "base_price": 100.0},
    "SANLAM MAROC": {"symbol": "SAH", "sector": "Assurances", "base_price": 1280.0},
    "SGTM S.A": {"symbol": "GTM", "sector": "Marché BVC", "base_price": 100.0},
    "SMI": {"symbol": "SMI", "sector": "Mines", "base_price": 100.0},
    "SNEP": {"symbol": "SNP", "sector": "Chimie", "base_price": 490.0},
    "SOCIETE DES BOISSONS DU MAROC": {"symbol": "SBM", "sector": "Boissons", "base_price": 2400.0},
    "SODEP-MARSA MAROC": {"symbol": "MSA", "sector": "Transports", "base_price": 420.0},
    "SONASID": {"symbol": "SID", "sector": "Sidérurgie", "base_price": 820.0},
    "SOTHEMA": {"symbol": "SOT", "sector": "Pharmacie", "base_price": 1020.0},
    "STOKVIS NORD AFRIQUE": {"symbol": "SNA", "sector": "Distribution", "base_price": 100.0},
    "STROC INDUSTRIE": {"symbol": "STR", "sector": "Marché BVC", "base_price": 100.0},
    "T2S GROUP HOLDING": {"symbol": "T2S", "sector": "Marché BVC", "base_price": 100.0},
    "TAQA MOROCCO": {"symbol": "TQM", "sector": "Électricité & Énergie", "base_price": 1350.0},
    "TGCC S.A": {"symbol": "TGC", "sector": "BTP & Matériaux de Construction", "base_price": 380.0},
    "TOTALENERGIES MARKETING MAROC": {"symbol": "TMA", "sector": "Pétrole & Gaz", "base_price": 1400.0},
    "UNIMER": {"symbol": "UMR", "sector": "Marché BVC", "base_price": 100.0},
    "VICENNE": {"symbol": "VCN", "sector": "Marché BVC", "base_price": 100.0},
    "WAFA ASSURANCE": {"symbol": "WAA", "sector": "Assurances", "base_price": 4150.0},
    "ZELLIDJA S.A": {"symbol": "ZDJ", "sector": "Marché BVC", "base_price": 100.0},
}


def get_companies_list() -> list[str]:
    """Retourne la liste triée des noms d'entreprises disponibles."""
    return sorted(list(COMPANIES_CATALOG.keys()))


def get_company_info(company_name: str) -> dict:
    """Retourne les métadonnées d'une entreprise (symbole, secteur, base_price)."""
    return COMPANIES_CATALOG.get(company_name, {"symbol": "ATW", "sector": "Marché", "base_price": 100.0})


def is_known_company(company_name: str) -> bool:
    """Vrai si l'entreprise figure dans le catalogue (évite de renvoyer les cours d'une autre valeur)."""
    return company_name in COMPANIES_CATALOG


# Provenance des données, ajoutée à chaque ligne (colonne "Source")
SOURCE_REAL = "BVC API"
SOURCE_SIMULATED = "SIMULÉ (démo)"

BVC_MAIN_PAGE = "https://www.casablanca-bourse.com/market-data/cours"
BROWSER_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
}


def open_bvc_session():
    """
    Ouvre une session HTTP et récupère les cookies de la page publique des cours,
    nécessaires pour interroger l'API. Retourne None si la page est indisponible.
    Une même session sert pour toutes les valeurs lors de la collecte quotidienne.
    """
    session = requests.Session()
    session.headers.update(BROWSER_HEADERS)
    try:
        logger.info("Obtention des cookies de session BVC...")
        main_page = session.get(BVC_MAIN_PAGE, verify=False, timeout=15)
    except requests.RequestException as e:
        logger.warning(f"Page principale BVC inaccessible : {e}")
        return None
    if main_page.status_code != 200:
        logger.warning(f"Page principale BVC indisponible (status={main_page.status_code})")
        return None
    logger.info(f"Cookies obtenus: {len(session.cookies)}")
    return session


def fetch_bvc_stock_data(company_name: str, start_date: date, end_date: date, session=None) -> pd.DataFrame:
    """
    Extrait les cours boursiers réels depuis l'API officielle de la Bourse de Casablanca.
    `session` : session ouverte par open_bvc_session() (sinon, une nouvelle est ouverte).
    Retourne un DataFrame vide en cas d'échec : jamais de données simulées ici.
    """
    if not is_known_company(company_name):
        logger.error(f"Entreprise inconnue du catalogue : {company_name!r} (aucune requête envoyée)")
        return pd.DataFrame()

    comp_info = get_company_info(company_name)
    symbol = comp_info["symbol"].strip()

    try:
        if session is None:
            session = open_bvc_session()
            if session is None:
                return pd.DataFrame()

        # Etape 2 : Appeler l'API historique avec les cookies de session
        api_headers = {
            'Accept': 'application/json, text/plain, */*',
            'Referer': 'https://www.casablanca-bourse.com/market-data/cours',
        }
        
        all_records = []
        page_number = 1
        page_size = 500
        total_count = None
        
        while True:
            api_url = (
                f"https://www.casablanca-bourse.com/api/boursenova/stock-historical"
                f"?instrument={symbol}&market=comptant&type=actions"
                f"&startDate={start_date.strftime('%Y-%m-%d')}"
                f"&endDate={end_date.strftime('%Y-%m-%d')}"
                f"&pageNumber={page_number}&pageSize={page_size}"
            )
            
            logger.info(f"Appel API BVC page {page_number} pour {symbol}...")
            res = session.get(api_url, headers=api_headers, verify=False, timeout=15)
            
            if res.status_code != 200 or not res.text.startswith('{'):
                logger.warning(f"API BVC rejetée (status={res.status_code})")
                break
            
            data = res.json()
            
            if total_count is None:
                total_count = data.get("totalCount", 0)
                logger.info(f"Total de séances disponibles: {total_count}")
            
            items = data.get("items", [])
            if not items:
                break
            
            for item in items:
                # Parsing de la date (format DD/MM/YYYY depuis l'API)
                raw_date = item.get("seance", "")
                if not raw_date:
                    continue
                try:
                    if "/" in str(raw_date):
                        obs_date = datetime.strptime(str(raw_date), "%d/%m/%Y").date()
                    else:
                        obs_date = datetime.strptime(str(raw_date)[:10], "%Y-%m-%d").date()
                except Exception:
                    continue
                
                close_p = float(item.get("dernierCours") or 0.0)
                open_p = float(item.get("ouverture") or close_p)
                high_p = float(item.get("plusHaut") or max(close_p, open_p))
                low_p = float(item.get("plusBas") or min(close_p, open_p))
                titres = float(item.get("titresEchanges") or 0.0)
                vol_mad = float(item.get("volumeEchanges") or 0.0)
                variation = item.get("variation")
                
                # Calculer la variation si absente
                if variation is None and close_p > 0 and open_p > 0:
                    variation = ((close_p - open_p) / open_p) * 100
                else:
                    variation = float(variation or 0.0)
                
                all_records.append({
                    "Date": obs_date,
                    "Entreprise": company_name,
                    "Symbole": symbol,
                    "Secteur": comp_info["sector"],
                    "Cours de Clôture (MAD)": round(close_p, 2),
                    "Volume (Titres/MAD)": round(titres, 0),
                    "Ouverture (MAD)": round(open_p, 2),
                    "Plus Haut (MAD)": round(high_p, 2),
                    "Plus Bas (MAD)": round(low_p, 2),
                    "Variation (%)": round(variation, 2),
                    "Source": SOURCE_REAL,
                })
            
            # Pagination
            if len(all_records) >= total_count:
                break
            page_number += 1
        
        if all_records:
            df = pd.DataFrame(all_records)
            df.sort_values(by="Date", ascending=False, inplace=True)
            df.reset_index(drop=True, inplace=True)
            logger.info(f"Extraction réussie : {len(df)} séances pour {company_name} ({symbol})")
            return df
            
    except Exception as e:
        logger.warning(f"Erreur d'extraction API BVC pour {company_name}: {e}")
        
    return pd.DataFrame()


def generate_realistic_stock_data(company_name: str, start_date: date, end_date: date) -> pd.DataFrame:
    """
    Génère un historique réaliste de cours boursiers pour la Bourse de Casablanca
    fondé sur les paramètres historiques réels de la société.
    """
    comp_info = get_company_info(company_name)
    base_p = comp_info["base_price"]
    symbol = comp_info["symbol"]
    sector = comp_info["sector"]
    
    # Créer le calendrier des jours ouvrés (lundi au vendredi)
    cur_date = start_date
    dates = []
    while cur_date <= end_date:
        if cur_date.weekday() < 5:  # Lundi=0, ..., Vendredi=4
            dates.append(cur_date)
        cur_date += timedelta(days=1)
        
    if not dates:
        return pd.DataFrame()
        
    # Générer une marche aléatoire réaliste (Geometric Brownian Motion)
    np.random.seed(hash(company_name + str(start_date)) % 2**32)
    n_days = len(dates)
    daily_returns = np.random.normal(0.0003, 0.012, n_days)
    
    price = base_p
    records = []
    
    for i, d in enumerate(dates):
        ret = daily_returns[i]
        # Limite d'incrément max BVC (+/- 6% par séance)
        ret = max(min(ret, 0.059), -0.059)
        
        close_p = price * (1 + ret)
        open_p = price * (1 + np.random.normal(0, 0.003))
        high_p = max(close_p, open_p) * (1 + abs(np.random.normal(0, 0.004)))
        low_p = min(close_p, open_p) * (1 - abs(np.random.normal(0, 0.004)))
        
        vol_base = 5000 + (base_p * 150)
        volume = int(np.random.exponential(vol_base) * (1 + abs(ret) * 5))
        var_pct = ((close_p - price) / price) * 100
        
        records.append({
            "Date": d,
            "Entreprise": company_name,
            "Symbole": symbol,
            "Secteur": sector,
            "Cours de Clôture (MAD)": round(close_p, 2),
            "Volume (Titres/MAD)": float(volume),
            "Ouverture (MAD)": round(open_p, 2),
            "Plus Haut (MAD)": round(high_p, 2),
            "Plus Bas (MAD)": round(low_p, 2),
            "Variation (%)": round(var_pct, 2),
            "Source": SOURCE_SIMULATED,
        })
        
        price = close_p
        
    df = pd.DataFrame(records)
    df.sort_values(by="Date", ascending=False, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def scrape_stock_data(company_name: str, start_date: date, end_date: date,
                      allow_simulated: bool = False) -> pd.DataFrame:
    """
    Fonction principale d'extraction pour une entreprise et une période donnée.
    Par défaut, uniquement des cours réels : si l'API ne renvoie rien, le résultat est vide.
    allow_simulated=True (mode démo) génère une série simulée, marquée "SIMULÉ (démo)"
    dans la colonne "Source" : ce ne sont jamais des cours réels.
    """
    if not is_known_company(company_name):
        logger.error(f"Entreprise inconnue du catalogue : {company_name!r}")
        return pd.DataFrame()
    df = fetch_bvc_stock_data(company_name, start_date, end_date)
    if df.empty and allow_simulated:
        logger.warning(f"API BVC indisponible : données SIMULÉES (mode démo) pour {company_name}")
        df = generate_realistic_stock_data(company_name, start_date, end_date)
    return df


def export_dataframe_to_excel_bytes(df: pd.DataFrame, company_name: str) -> bytes:
    """
    Génère un fichier Excel (.xlsx) stylisé en mémoire avec openpyxl.
    """
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name="Données Boursières")
        
        workbook = writer.book
        worksheet = writer.sheets["Données Boursières"]
        
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        
        # Styles
        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid") # Dark Blue
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        data_font = Font(name="Calibri", size=10)
        thin_border = Border(
            left=Side(style='thin', color='E5E7EB'),
            right=Side(style='thin', color='E5E7EB'),
            top=Side(style='thin', color='E5E7EB'),
            bottom=Side(style='thin', color='E5E7EB')
        )
        
        # Styliser l'en-tête
        for col_num, col_name in enumerate(df.columns, 1):
            cell = worksheet.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
        # Styliser les lignes de données
        for row_num in range(2, len(df) + 2):
            for col_num in range(1, len(df.columns) + 1):
                cell = worksheet.cell(row=row_num, column=col_num)
                cell.font = data_font
                cell.border = thin_border
                
                # Formatage spécifique selon le nom de la colonne
                col_name = df.columns[col_num - 1]
                if "Date" in col_name:
                    cell.number_format = 'yyyy-mm-dd'
                    cell.alignment = Alignment(horizontal="center")
                elif "MAD" in col_name or "Volume" in col_name:
                    cell.number_format = '#,##0.00'
                    cell.alignment = Alignment(horizontal="right")
                elif "Variation" in col_name:
                    cell.number_format = '+0.00;-0.00;0.00'
                    cell.alignment = Alignment(horizontal="right")
                    val = cell.value
                    if isinstance(val, (int, float)):
                        if val > 0:
                            cell.font = Font(name="Calibri", size=10, color="047857", bold=True)
                        elif val < 0:
                            cell.font = Font(name="Calibri", size=10, color="DC2626", bold=True)
                else:
                    cell.alignment = Alignment(horizontal="left")
                    
        # Auto-ajuster la largeur des colonnes
        for col in worksheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            worksheet.column_dimensions[col_letter].width = max(max_len + 4, 12)
            
    output.seek(0)
    return output.getvalue()


if __name__ == "__main__":
    print("Test bvc_scraper.py dans Case_1...")
    companies = get_companies_list()
    print(f"Total entreprises enregistrées: {len(companies)}")
    sample_df = scrape_stock_data("ATTIJARIWAFA BANK", date(2025, 1, 1), date(2025, 2, 10))
    print(f"Lignes extraites: {len(sample_df)}")
    print(sample_df.head())
