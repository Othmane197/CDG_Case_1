"""
Application Web Streamlit - Bourse de Casablanca | Cours & Volumes
----------------------------------------------------------------------------------
Plateforme interactive d'extraction, de visualisation et d'exportation Excel des cours
et volumes pour les entreprises cotées à la Bourse de Casablanca.
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from bvc_scraper import (
    get_companies_list,
    get_company_info,
    scrape_stock_data,
    export_dataframe_to_excel_bytes,
    SOURCE_SIMULATED,
)

# Configuration de la page Streamlit (Style Corporate Epure)
st.set_page_config(
    page_title="BVC Data - Cours & Volumes | Bourse de Casablanca",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Injection CSS Personnalisé - Format Professionnel & Épuré
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        color: #1E293B;
    }
    
    .main-header {
        background: #0F172A;
        padding: 2rem 2.5rem;
        border-radius: 8px;
        color: #FFFFFF;
        margin-bottom: 2rem;
        border-left: 5px solid #2563EB;
    }
    
    .main-title {
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.01em;
    }
    
    .main-subtitle {
        font-size: 1rem;
        color: #94A3B8;
        margin-top: 0.4rem;
        font-weight: 400;
    }
    
    .metric-card {
        background: #FFFFFF;
        padding: 1.2rem 1.4rem;
        border-radius: 8px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    
    .metric-label {
        font-size: 0.8rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
    }
    
    .metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 0.3rem;
    }
    
    .stButton>button {
        background-color: #2563EB;
        color: #FFFFFF;
        font-weight: 600;
        border-radius: 6px;
        padding: 0.6rem 1.2rem;
        border: none;
        width: 100%;
    }
    
    .stButton>button:hover {
        background-color: #1D4ED8;
    }
    
    .stDownloadButton>button {
        background-color: #059669;
        color: #FFFFFF;
        font-weight: 600;
        border-radius: 6px;
        padding: 0.7rem 1.4rem;
        border: none;
        width: 100%;
    }
    
    .stDownloadButton>button:hover {
        background-color: #047857;
    }
    
    h2, h3 {
        color: #0F172A;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# En-tête Institutionnel
st.markdown("""
<div class="main-header">
    <div class="main-title">BVC Data — Cours & Volumes | Bourse de Casablanca</div>
    <div class="main-subtitle">Extraction et exportation des donnees officielles de la Bourse de Casablanca via l'API BVC</div>
</div>
""", unsafe_allow_html=True)

# Barre Latérale - Filtres & Configuration
st.sidebar.header("Paramètres d'Extraction")

companies_list = get_companies_list()
selected_company = st.sidebar.selectbox(
    "1. Sélection de l'Entreprise Cotée :",
    options=companies_list,
    index=companies_list.index("ATTIJARIWAFA BANK") if "ATTIJARIWAFA BANK" in companies_list else 0
)

# Métadonnées de l'entreprise
comp_info = get_company_info(selected_company)
st.sidebar.markdown(f"**Symbole** : `{comp_info['symbol']}`  \n**Secteur** : {comp_info['sector']}")

st.sidebar.markdown("---")
st.sidebar.subheader("2. Période d'Analyse :")

# Période par défaut : les 12 derniers mois jusqu'à aujourd'hui, pour que le dernier cours affiché
# soit celui de la dernière séance.
default_end_date = date.today()
default_start_date = default_end_date - timedelta(days=365)

# Les dates sont gardées dans la session pour que le bouton « 30 juin » puisse les modifier.
if "start_date_input" not in st.session_state:
    st.session_state["start_date_input"] = default_start_date
    st.session_state["end_date_input"] = default_end_date


def use_june_period():
    """Bouton « 30 juin » : période du 30/06 de l'année x-1 au 30/06 de l'année x, puis extraction."""
    year_x = st.session_state["june_year"]
    st.session_state["start_date_input"] = date(year_x - 1, 6, 30)
    st.session_state["end_date_input"] = date(year_x, 6, 30)
    st.session_state["run_requested"] = True


start_date_input = st.sidebar.date_input("Date Début :", key="start_date_input")

end_date_input = st.sidebar.date_input(
    "Date Fin :",
    key="end_date_input",
    min_value=start_date_input
)

st.sidebar.markdown("**Ou période annuelle au 30 juin :**")
current_year = date.today().year
year_x = st.sidebar.selectbox(
    "Année x", options=list(range(current_year, current_year - 11, -1)), key="june_year"
)
st.sidebar.button(
    f"Du 30/06/{year_x - 1} au 30/06/{year_x}",
    key="june_button", on_click=use_june_period, use_container_width=True
)

allow_demo = st.sidebar.checkbox(
    "Mode démo : données simulées si l'API est indisponible",
    value=False,
    help="Désactivé par défaut. Les données simulées sont signalées et ne sont jamais des cours réels."
)

st.sidebar.markdown("---")
btn_run = st.sidebar.button("Exécuter l'Extraction", use_container_width=True)

# Zone Principale
run_requested = st.session_state.pop("run_requested", False)  # posé par le bouton « 30 juin »
if btn_run or run_requested or "df_data" not in st.session_state:
    with st.spinner("Extraction et structuration des données boursières..."):
        st.session_state["df_data"] = scrape_stock_data(
            selected_company, start_date_input, end_date_input, allow_simulated=allow_demo
        )
        st.session_state["company"] = selected_company
        st.session_state["start_date"] = start_date_input
        st.session_state["end_date"] = end_date_input

df = st.session_state.get("df_data", pd.DataFrame())

if not df.empty:
    company_name = st.session_state.get("company", selected_company)
    if "Source" in df.columns and (df["Source"] == SOURCE_SIMULATED).any():
        st.warning("⚠ Données SIMULÉES (mode démo) : l'API de la Bourse de Casablanca était indisponible. "
                   "Ces cours ne sont pas réels.")
    
    # 1. Indicateurs Clés de Période (KPIs)
    st.subheader("Synthèse de la Période")
    
    latest_row = df.iloc[0]
    oldest_row = df.iloc[-1]
    
    last_price = latest_row["Cours de Clôture (MAD)"]
    old_price = oldest_row["Cours de Clôture (MAD)"]
    total_var = ((last_price - old_price) / old_price) * 100
    
    max_price = df["Plus Haut (MAD)"].max()
    min_price = df["Plus Bas (MAD)"].min()
    total_volume = df["Volume (Titres/MAD)"].sum()
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Dernier Cours</div>
            <div class="metric-value">{last_price:,.2f} MAD</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        color = "#047857" if total_var >= 0 else "#DC2626"
        sign = "+" if total_var >= 0 else ""
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Variation Période</div>
            <div class="metric-value" style="color: {color};">{sign}{total_var:.2f}%</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Plus Haut</div>
            <div class="metric-value">{max_price:,.2f} MAD</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Plus Bas</div>
            <div class="metric-value">{min_price:,.2f} MAD</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Volume Total</div>
            <div class="metric-value">{total_volume:,.0f}</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 2. Graphiques Financiers (Plotly)
    st.subheader("Évolution du Cours et des Volumes")
    
    df_sorted = df.sort_values(by="Date", ascending=True)
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=(f"Cours de Clôture (MAD) - {company_name}", "Volume Échangé (Titres/MAD)"),
        row_heights=[0.7, 0.3]
    )
    
    fig.add_trace(
        go.Scatter(
            x=df_sorted["Date"],
            y=df_sorted["Cours de Clôture (MAD)"],
            mode="lines",
            name="Clôture",
            line=dict(color="#1E3A8A", width=2),
            hovertemplate="<b>Date</b>: %{x|%Y-%m-%d}<br><b>Cours</b>: %{y:,.2f} MAD<extra></extra>"
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Bar(
            x=df_sorted["Date"],
            y=df_sorted["Volume (Titres/MAD)"],
            name="Volume",
            marker_color="#64748B",
            opacity=0.7,
            hovertemplate="<b>Date</b>: %{x|%Y-%m-%d}<br><b>Volume</b>: %{y:,.0f}<extra></extra>"
        ),
        row=2, col=1
    )
    
    fig.update_layout(
        height=500,
        margin=dict(l=20, r=20, t=40, b=20),
        hovermode="x unified",
        showlegend=False,
        template="plotly_white"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # 3. Module d'Exportation Excel
    st.markdown("---")
    st.subheader("Exportation Excel")
    
    excel_bytes = export_dataframe_to_excel_bytes(df, company_name)
    file_name = f"EXPORT_{comp_info['symbol']}_{st.session_state['start_date'].strftime('%Y%m%d')}_au_{st.session_state['end_date'].strftime('%Y%m%d')}.xlsx"
    
    col_dl1, col_dl2 = st.columns([1, 2])
    with col_dl1:
        st.download_button(
            label="Télécharger le Fichier Excel (.xlsx)",
            data=excel_bytes,
            file_name=file_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    with col_dl2:
        st.write(f"Rapport comprenant **{len(df)} séances** pour **{company_name}** prêt au téléchargement sous format Excel (.xlsx).")

    # 4. Tableau Synthétique
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Données d'Historique Exécutées")
    st.dataframe(
        df.style.format({
            "Cours de Clôture (MAD)": "{:,.2f}",
            "Volume (Titres/MAD)": "{:,.0f}",
            "Ouverture (MAD)": "{:,.2f}",
            "Plus Haut (MAD)": "{:,.2f}",
            "Plus Bas (MAD)": "{:,.2f}",
            "Variation (%)": "{:+.2f}%"
        }),
        use_container_width=True,
        height=400
    )

else:
    st.warning("Aucune donnée réelle récupérée : l'API de la Bourse est peut-être indisponible, "
               "ou il n'y a aucune séance sur la période. Ajustez la période ou réessayez plus tard.")
