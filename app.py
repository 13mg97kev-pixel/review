"""
╔══════════════════════════════════════════════════════════════════════╗
║  IBD 197 Industry Group Rank Tracker                                ║
║  Production-grade Streamlit Dashboard for CAN SLIM / IBD Traders    ║
║                                                                      ║
║  Features:                                                           ║
║  • Upload weekly IBD 197 .txt export                                ║
║  • Interactive Rank Trajectory (Bump Chart) via Plotly              ║
║  • Timeframe filters: 1W / 3M / 6M                                 ║
║  • Direction filters: All / Improving / Declining                   ║
║  • Sort by Current Rank, Name, or Δ Rank                           ║
║  • Click any group → view constituent stocks                       ║
║  • Export chart as PNG / Download table as CSV                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import re
import io
import json
from datetime import datetime

# ─────────────────────────────────────────────────────────
# 1. PAGE CONFIG
# ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="IBD 197 Industry Group Rank Tracker",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────
# 2. DARK FINTECH THEME — CUSTOM CSS
# ─────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Import Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

/* ── Root Dark Theme ── */
:root {
    --bg-primary: #0B0F19;
    --bg-secondary: #111827;
    --bg-card: #151C2C;
    --bg-hover: #1C2640;
    --border: #1E293B;
    --text-primary: #E2E8F0;
    --text-secondary: #94A3B8;
    --text-muted: #64748B;
    --accent-green: #10B981;
    --accent-green-bg: rgba(16, 185, 129, 0.1);
    --accent-red: #EF4444;
    --accent-red-bg: rgba(239, 68, 68, 0.1);
    --accent-blue: #3B82F6;
    --accent-blue-bg: rgba(59, 130, 246, 0.12);
    --accent-purple: #8B5CF6;
    --accent-gold: #F59E0B;
}

/* ── Global ── */
.stApp, .main .block-container {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
    font-family: 'Inter', -apple-system, sans-serif !important;
}
section[data-testid="stSidebar"] {
    background-color: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1rem !important;
}

/* ── Hide Streamlit Defaults ── */
#MainMenu, footer, header[data-testid="stHeader"] { display: none !important; }
.stDeployButton { display: none !important; }

/* ── Sidebar Tweaks ── */
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: var(--text-primary) !important;
    font-size: 0.88rem;
}

/* ── Headers ── */
.main-title {
    font-family: 'Inter', sans-serif;
    font-weight: 900;
    font-size: 1.9rem;
    letter-spacing: -0.03em;
    background: linear-gradient(135deg, #60A5FA, #A78BFA, #F472B6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 0 2px 0;
    line-height: 1.2;
}
.main-sub {
    color: var(--text-muted);
    font-size: 0.82rem;
    letter-spacing: 0.02em;
    margin-bottom: 18px;
}

/* ── Metric Cards ── */
.metric-row {
    display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap;
}
.metric-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 16px;
    flex: 1; min-width: 120px;
    text-align: center;
}
.metric-card .label { color: var(--text-muted); font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }
.metric-card .value { font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: 1.35rem; }
.metric-card .value.green { color: var(--accent-green); }
.metric-card .value.red { color: var(--accent-red); }
.metric-card .value.blue { color: var(--accent-blue); }
.metric-card .value.gold { color: var(--accent-gold); }

/* ── Group Row in Sidebar ── */
.group-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 10px; margin: 2px 0;
    border-radius: 8px; border-left: 3px solid transparent;
    transition: all 0.15s;
    cursor: default;
    background: transparent;
}
.group-row:hover { background: var(--bg-hover); }
.group-row.selected { background: var(--accent-blue-bg); border-left-color: var(--accent-blue); }
.group-name { font-size: 0.78rem; font-weight: 500; color: var(--text-primary); line-height: 1.3; }
.group-meta { font-size: 0.65rem; color: var(--text-muted); margin-top: 1px; }
.group-rank {
    font-family: 'JetBrains Mono', monospace;
    font-weight: 700; font-size: 1.05rem;
    min-width: 36px; text-align: right;
}
.rank-top { color: var(--accent-green); }
.rank-mid { color: var(--text-primary); }
.rank-bot { color: var(--accent-red); }

/* ── Delta Badges ── */
.delta-badge {
    display: inline-flex; align-items: center; gap: 2px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem; font-weight: 600;
    padding: 1px 6px; border-radius: 4px;
    margin-right: 3px;
}
.delta-up { color: var(--accent-green); background: var(--accent-green-bg); }
.delta-down { color: var(--accent-red); background: var(--accent-red-bg); }
.delta-flat { color: var(--text-muted); background: rgba(100,116,139,0.1); }

/* ── Stock Cards ── */
.stock-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
    gap: 6px; margin-top: 8px;
}
.stock-chip {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    text-align: center;
    transition: border-color 0.15s;
}
.stock-chip:hover { border-color: var(--accent-blue); }
.stock-chip .ticker {
    font-family: 'JetBrains Mono', monospace;
    font-weight: 700; font-size: 0.85rem;
    color: var(--accent-blue);
}
.stock-chip .sname {
    font-size: 0.62rem; color: var(--text-muted);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    margin-top: 2px;
}

/* ── Empty state ── */
.empty-state {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    height: 420px; text-align: center;
    background: rgba(15,23,42,0.4);
    border: 1px dashed var(--border);
    border-radius: 16px;
}
.empty-state .icon { font-size: 3rem; margin-bottom: 12px; opacity: 0.3; }
.empty-state .msg { color: var(--text-muted); font-size: 0.95rem; }
.empty-state .hint { color: var(--text-muted); font-size: 0.75rem; opacity: 0.6; margin-top: 4px; }

/* ── Plotly chart container ── */
.chart-container {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 14px 10px;
}
.chart-header {
    font-size: 0.7rem; color: var(--text-muted);
    text-transform: uppercase; letter-spacing: 0.08em;
    margin-bottom: 6px; padding-left: 4px;
}

/* ── Data Table in expander ── */
.legend-table {
    width: 100%; border-collapse: collapse; font-size: 0.72rem;
}
.legend-table th {
    color: var(--text-muted); font-weight: 600;
    text-transform: uppercase; font-size: 0.62rem;
    letter-spacing: 0.06em;
    padding: 6px 8px; border-bottom: 1px solid var(--border);
    text-align: center;
}
.legend-table th:first-child { text-align: left; }
.legend-table td {
    padding: 5px 8px; border-bottom: 1px solid rgba(30,41,59,0.5);
    text-align: center; font-family: 'JetBrains Mono', monospace;
    color: var(--text-secondary);
}
.legend-table td:first-child {
    text-align: left; font-family: 'Inter', sans-serif;
    color: var(--text-primary); font-weight: 500;
}
.legend-table .ytd-pos { color: var(--accent-green); font-weight: 600; }
.legend-table .ytd-neg { color: var(--accent-red); font-weight: 600; }

/* ── Filter Buttons ── */
.filter-btn-row { display: flex; gap: 5px; margin-bottom: 10px; flex-wrap: wrap; }
.fbtn {
    padding: 4px 13px; border-radius: 18px; font-size: 0.7rem; font-weight: 600;
    border: 1px solid var(--border); cursor: pointer;
    color: var(--text-muted); background: var(--bg-card);
    transition: all 0.15s; text-transform: capitalize;
}
.fbtn.active { background: var(--accent-blue-bg); color: #93C5FD; border-color: rgba(59,130,246,0.3); }
.fbtn.active-green { background: var(--accent-green-bg); color: var(--accent-green); border-color: rgba(16,185,129,0.3); }
.fbtn.active-red { background: var(--accent-red-bg); color: var(--accent-red); border-color: rgba(239,68,68,0.3); }

/* ── Streamlit overrides ── */
div[data-testid="stExpander"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}
div[data-testid="stExpander"] summary {
    color: var(--text-primary) !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
}
.stTextInput > div > div > input {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 10px !important;
    font-size: 0.82rem !important;
}
.stMultiSelect > div { background: var(--bg-card) !important; border-color: var(--border) !important; border-radius: 10px !important; }
.stSelectbox > div > div { background: var(--bg-card) !important; color: var(--text-primary) !important; }
button[kind="secondary"], .stDownloadButton > button {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
    font-size: 0.75rem !important;
}
div[data-testid="stFileUploader"] {
    background: var(--bg-card) !important;
    border: 1px dashed var(--border) !important;
    border-radius: 10px !important;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────
# 3. MOCK CONSTITUENT STOCKS
#    Edit this dictionary to update stocks per group.
#    Key = exact IBD group Name, Value = list of (ticker, company) tuples.
#    Groups not listed here get an auto-generated placeholder.
# ─────────────────────────────────────────────────────────
CONSTITUENT_STOCKS = {
    "Telecom-Fiber Optics": [
        ("LITE", "Lumentum Holdings"), ("COHR", "Coherent Corp"), ("AAOI", "Applied Optoelectronics"),
        ("CIEN", "Ciena Corporation"), ("VIAV", "Viavi Solutions"), ("IIVI", "II-VI Inc"),
        ("FNSR", "Finisar Corp"), ("INFN", "Infinera Corp"),
    ],
    "Computer-Data Storage": [
        ("NTAP", "NetApp"), ("PSTG", "Pure Storage"), ("STX", "Seagate Technology"),
        ("WDC", "Western Digital"), ("SMCI", "Super Micro Computer"), ("VRNS", "Varonis Systems"),
        ("DTCY", "Data I/O Corp"), ("INSG", "Inseego Corp"), ("SOPH", "SOPHiA Genetics"), ("DDOG", "Datadog"),
    ],
    "Elec-Semiconductor Equip": [
        ("ASML", "ASML Holding"), ("AMAT", "Applied Materials"), ("LRCX", "Lam Research"),
        ("KLAC", "KLA Corporation"), ("TER", "Teradyne"), ("ENTG", "Entegris"),
        ("ONTO", "Onto Innovation"), ("ACLS", "Axcelis Technologies"), ("CAMT", "Camtek Ltd"),
        ("UCTT", "Ultra Clean Holdings"), ("MKSI", "MKS Instruments"),
    ],
    "Oil&Gas-Drilling": [
        ("HP", "Helmerich & Payne"), ("PTEN", "Patterson-UTI"), ("NBR", "Nabors Industries"),
        ("RIG", "Transocean"), ("VAL", "Valaris"), ("DO", "Diamond Offshore"),
        ("NE", "Noble Corp"), ("PDS", "Precision Drilling"), ("BORR", "Borr Drilling"),
    ],
    "Oil&Gas-Field Services": [
        ("SLB", "Schlumberger"), ("HAL", "Halliburton"), ("BKR", "Baker Hughes"),
        ("FTI", "TechnipFMC"), ("WHD", "Cactus Inc"), ("WFRD", "Weatherford"),
        ("OII", "Oceaneering Intl"), ("CLB", "Core Laboratories"), ("LBRT", "Liberty Energy"),
    ],
    "Oil&Gas-Intl Expl&Prod": [
        ("CNQ", "Canadian Natural Resources"), ("SU", "Suncor Energy"), ("EC", "Ecopetrol"),
        ("YPF", "YPF SA"), ("VTLE", "Vital Energy"), ("TOU", "Tourmaline Oil"),
        ("IMO", "Imperial Oil"), ("OVV", "Ovintiv"), ("ERF", "Enerplus"),
    ],
    "Oil&Gas-Integrated": [
        ("XOM", "Exxon Mobil"), ("CVX", "Chevron"), ("SHEL", "Shell"), ("TTE", "TotalEnergies"),
        ("BP", "BP"), ("COP", "ConocoPhillips"), ("ENB", "Enbridge"),
        ("PSX", "Phillips 66"), ("MPC", "Marathon Petroleum"),
    ],
    "Oil&Gas-Refining/Mktg": [
        ("VLO", "Valero Energy"), ("MPC", "Marathon Petroleum"), ("PSX", "Phillips 66"),
        ("DK", "Delek US Holdings"), ("PBF", "PBF Energy"), ("HFC", "HollyFrontier"),
        ("DINO", "HF Sinclair"), ("CVI", "CVR Energy"),
    ],
    "Mining-Gold/Silver/Gems": [
        ("NEM", "Newmont"), ("GOLD", "Barrick Gold"), ("AEM", "Agnico Eagle"),
        ("WPM", "Wheaton Precious Metals"), ("FNV", "Franco-Nevada"), ("GFI", "Gold Fields"),
        ("KGC", "Kinross Gold"), ("AU", "AngloGold Ashanti"), ("AGI", "Alamos Gold"),
        ("EGO", "Eldorado Gold"), ("RGLD", "Royal Gold"),
    ],
    "Mining-Metal Ores": [
        ("BHP", "BHP Group"), ("RIO", "Rio Tinto"), ("VALE", "Vale SA"),
        ("FCX", "Freeport-McMoRan"), ("SCCO", "Southern Copper"), ("TECK", "Teck Resources"),
        ("NUE", "Nucor"), ("AA", "Alcoa"), ("HBM", "Hudbay Minerals"),
    ],
    "Electrical-Power/Equipmt": [
        ("ETN", "Eaton Corp"), ("EMR", "Emerson Electric"), ("ROK", "Rockwell Automation"),
        ("AME", "Ametek"), ("POWL", "Powell Industries"), ("GE", "GE Vernova"),
        ("HUBB", "Hubbell"), ("AYI", "Acuity Brands"), ("GNRC", "Generac"),
        ("VRT", "Vertiv Holdings"),
    ],
    "Elec-Semicondctor Fablss": [
        ("NVDA", "NVIDIA"), ("AMD", "Advanced Micro Devices"), ("AVGO", "Broadcom"),
        ("QCOM", "Qualcomm"), ("MRVL", "Marvell Technology"), ("NXPI", "NXP Semiconductors"),
        ("MCHP", "Microchip Tech"), ("SWKS", "Skyworks Solutions"), ("QRVO", "Qorvo"),
    ],
    "Elec-Semiconductor Mfg": [
        ("TSM", "TSMC"), ("INTC", "Intel"), ("GFS", "GlobalFoundries"),
        ("UMC", "United Microelectronics"), ("ON", "ON Semiconductor"),
        ("STM", "STMicroelectronics"), ("TXN", "Texas Instruments"),
    ],
    "Electronic-Parts": [
        ("APH", "Amphenol"), ("TEL", "TE Connectivity"), ("GLW", "Corning"),
        ("FLEX", "Flex Ltd"), ("CLS", "Celestica"), ("BHE", "Benchmark Electronics"),
        ("TTMI", "TTM Technologies"), ("PLXS", "Plexus Corp"),
    ],
    "Medical-Biomed/Biotech": [
        ("AMGN", "Amgen"), ("GILD", "Gilead Sciences"), ("VRTX", "Vertex Pharma"),
        ("REGN", "Regeneron"), ("BIIB", "Biogen"), ("MRNA", "Moderna"),
        ("ALNY", "Alnylam Pharma"), ("SGEN", "Seagen"), ("BMRN", "BioMarin"),
        ("INCY", "Incyte Corp"), ("EXEL", "Exelixis"), ("HALO", "Halozyme"),
    ],
    "Computer Sftwr-Enterprse": [
        ("CRM", "Salesforce"), ("ORCL", "Oracle"), ("SAP", "SAP SE"),
        ("NOW", "ServiceNow"), ("WDAY", "Workday"), ("INTU", "Intuit"),
        ("ADSK", "Autodesk"), ("ANSS", "ANSYS"), ("CDNS", "Cadence Design"),
        ("SNPS", "Synopsys"), ("PLTR", "Palantir"),
    ],
    "Internet-Content": [
        ("GOOG", "Alphabet"), ("META", "Meta Platforms"), ("NFLX", "Netflix"),
        ("SNAP", "Snap Inc"), ("PINS", "Pinterest"), ("SPOT", "Spotify"),
        ("ROKU", "Roku"), ("BIDU", "Baidu"), ("TME", "Tencent Music"),
    ],
    "Retail-Internet": [
        ("AMZN", "Amazon"), ("BABA", "Alibaba"), ("JD", "JD.com"),
        ("PDD", "PDD Holdings"), ("SHOP", "Shopify"), ("MELI", "MercadoLibre"),
        ("SE", "Sea Limited"), ("ETSY", "Etsy"), ("W", "Wayfair"),
        ("CHWY", "Chewy"),
    ],
    "Transportation-Ship": [
        ("ZIM", "ZIM Integrated Shipping"), ("GOGL", "Golden Ocean Group"),
        ("SBLK", "Star Bulk Carriers"), ("EGLE", "Eagle Bulk Shipping"),
        ("DAC", "Danaos Corp"), ("GSL", "Global Ship Lease"),
        ("MATX", "Matson Inc"), ("KEX", "Kirby Corp"),
        ("GNK", "Genco Shipping"), ("DSX", "Diana Shipping"),
    ],
    "Telecom-Infrastructure": [
        ("AMT", "American Tower"), ("CCI", "Crown Castle"), ("SBAC", "SBA Communications"),
        ("UNIT", "Uniti Group"), ("LUMN", "Lumen Technologies"),
        ("USM", "US Cellular"), ("SHEN", "Shenandoah Telecom"),
    ],
    "Bldg-Heavy Construction": [
        ("PWR", "Quanta Services"), ("EME", "EMCOR Group"), ("MTZ", "MasTec"),
        ("FIX", "Comfort Systems"), ("GVA", "Granite Construction"),
        ("ROAD", "Construction Partners"), ("PRIM", "Primoris Services"),
    ],
    "Chemicals-Agricultural": [
        ("MOS", "Mosaic Company"), ("NTR", "Nutrien"), ("CF", "CF Industries"),
        ("FMC", "FMC Corp"), ("CTVA", "Corteva"), ("IPI", "Intrepid Potash"),
        ("ICL", "ICL Group"), ("UAN", "CVR Partners"),
    ],
    "Chemicals-Basic": [
        ("DOW", "Dow Inc"), ("LYB", "LyondellBasell"), ("CE", "Celanese"),
        ("EMN", "Eastman Chemical"), ("HUN", "Huntsman"), ("OLN", "Olin Corp"),
        ("TROX", "Tronox Holdings"), ("KRO", "Kronos Worldwide"),
    ],
    "Chemicals-Plastics": [
        ("WLK", "Westlake Corp"), ("IOSP", "Innospec"), ("KWR", "Quaker Chemical"),
        ("CBT", "Cabot Corp"), ("GCP", "GCP Applied Tech"),
    ],
    "Banks-Money Center": [
        ("JPM", "JPMorgan Chase"), ("BAC", "Bank of America"), ("WFC", "Wells Fargo"),
        ("C", "Citigroup"), ("GS", "Goldman Sachs"), ("MS", "Morgan Stanley"),
        ("USB", "US Bancorp"), ("PNC", "PNC Financial"),
    ],
    "Diversified Operations": [
        ("BRK.B", "Berkshire Hathaway"), ("GE", "GE Aerospace"), ("HON", "Honeywell"),
        ("MMM", "3M Company"), ("ITW", "Illinois Tool Works"),
        ("DHR", "Danaher"), ("ROP", "Roper Technologies"),
    ],
    "Aerospace/Defense": [
        ("LMT", "Lockheed Martin"), ("RTX", "RTX Corp"), ("BA", "Boeing"),
        ("NOC", "Northrop Grumman"), ("GD", "General Dynamics"),
        ("LHX", "L3Harris"), ("TDG", "TransDigm"), ("HWM", "Howmet Aerospace"),
        ("HEI", "HEICO"), ("AXON", "Axon Enterprise"),
    ],
    "Energy-Solar": [
        ("ENPH", "Enphase Energy"), ("FSLR", "First Solar"), ("SEDG", "SolarEdge"),
        ("RUN", "Sunrun"), ("NOVA", "Sunnova Energy"), ("ARRY", "Array Technologies"),
        ("SHLS", "Shoals Technologies"), ("MAXN", "Maxeon Solar"),
    ],
    "Energy-Alternative/Other": [
        ("NEE", "NextEra Energy"), ("PLUG", "Plug Power"), ("BE", "Bloom Energy"),
        ("BLDP", "Ballard Power"), ("FCEL", "FuelCell Energy"),
        ("STEM", "Stem Inc"), ("CHPT", "ChargePoint"), ("EVA", "Enviva"),
    ],
    "Telecom Svcs-Wireless": [
        ("T", "AT&T"), ("VZ", "Verizon"), ("TMUS", "T-Mobile US"),
        ("AMX", "America Movil"), ("TEF", "Telefonica"), ("TU", "Telus"),
        ("RCI", "Rogers Comm"),
    ],
    "Retail-Major Disc Chains": [
        ("WMT", "Walmart"), ("COST", "Costco"), ("TGT", "Target"),
        ("DG", "Dollar General"), ("DLTR", "Dollar Tree"),
    ],
    "Comp Sftwr-Spec Enterprs": [
        ("PANW", "Palo Alto Networks"), ("ZS", "Zscaler"), ("CRWD", "CrowdStrike"),
        ("FTNT", "Fortinet"), ("DDOG", "Datadog"), ("NET", "Cloudflare"),
        ("MDB", "MongoDB"), ("SNOW", "Snowflake"), ("BILL", "BILL Holdings"),
    ],
    "Computer Sftwr-Desktop": [
        ("MSFT", "Microsoft"), ("ADBE", "Adobe"), ("AAPL", "Apple"),
        ("TEAM", "Atlassian"), ("DBX", "Dropbox"), ("ZM", "Zoom Video"),
    ],
    "Machinery-Constr/Mining": [
        ("CAT", "Caterpillar"), ("DE", "Deere & Company"), ("CNH", "CNH Industrial"),
        ("TEX", "Terex Corp"), ("OSK", "Oshkosh"),
    ],
    "Oil&Gas-Transprt/Pipelne": [
        ("WMB", "Williams Companies"), ("KMI", "Kinder Morgan"), ("OKE", "ONEOK"),
        ("ET", "Energy Transfer"), ("MPLX", "MPLX LP"), ("EPD", "Enterprise Products"),
        ("PAA", "Plains All American"), ("AM", "Antero Midstream"),
    ],
    "Elec-Scientific/Msrng": [
        ("KEYS", "Keysight Technologies"), ("A", "Agilent Technologies"),
        ("GRMN", "Garmin"), ("FTV", "Fortive"), ("BIO", "Bio-Rad"),
        ("NOVT", "Novanta"), ("COHR", "Coherent"),
    ],
}


# ─────────────────────────────────────────────────────────
# 4. DATA PARSING
# ─────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def parse_ibd_file(raw_text: str) -> pd.DataFrame:
    """Parse IBD 197 Industry Groups .txt export into a clean DataFrame."""
    lines = raw_text.replace('\r', '').strip().split('\n')
    records = []
    for line in lines[1:]:  # skip header
        m = re.match(
            r'\s*(\d+)\s+(G\d+)\s+(.+?)\s{2,}(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(-?[\d.]+)\s+(\d+)',
            line
        )
        if m:
            records.append({
                "Order": int(m.group(1)),
                "Symbol": m.group(2),
                "Name": m.group(3).strip(),
                "NumStocks": int(m.group(4)),
                "RankNow": int(m.group(5)),
                "RankLastWeek": int(m.group(6)),
                "Rank3Mo": int(m.group(7)),
                "Rank6Mo": int(m.group(8)),
                "YTD": float(m.group(9)),
                "MktVal": int(m.group(10)),
            })
    df = pd.DataFrame(records)
    if len(df) == 0:
        return df
    # Compute deltas (positive = improved = moved toward rank 1)
    df["Δ1W"] = df["RankLastWeek"] - df["RankNow"]
    df["Δ3M"] = df["Rank3Mo"] - df["RankNow"]
    df["Δ6M"] = df["Rank6Mo"] - df["RankNow"]
    return df


def get_constituent_stocks(group_name: str):
    """Return list of (ticker, company) for a group. Falls back to placeholder."""
    if group_name in CONSTITUENT_STOCKS:
        return CONSTITUENT_STOCKS[group_name]
    # Auto-generate placeholder
    return [("—", f"Stock data not yet mapped for {group_name}")]


# ─────────────────────────────────────────────────────────
# 5. HELPER RENDERERS
# ─────────────────────────────────────────────────────────
def delta_html(val: int) -> str:
    """Render a delta badge."""
    if val > 0:
        return f'<span class="delta-badge delta-up">▲{val}</span>'
    elif val < 0:
        return f'<span class="delta-badge delta-down">▼{abs(val)}</span>'
    else:
        return '<span class="delta-badge delta-flat">—</span>'


def rank_color_class(rank: int) -> str:
    if rank <= 40:
        return "rank-top"
    elif rank >= 160:
        return "rank-bot"
    return "rank-mid"


PLOTLY_COLORS = [
    "#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
    "#EC4899", "#06B6D4", "#84CC16", "#F97316", "#6366F1",
    "#14B8A6", "#E11D48", "#2563EB", "#059669", "#D97706",
    "#7C3AED", "#DB2777", "#0891B2", "#65A30D", "#EA580C",
]


# ─────────────────────────────────────────────────────────
# 6. MAIN APP
# ─────────────────────────────────────────────────────────
def main():
    # ── Session state defaults ──
    if "selected_groups" not in st.session_state:
        st.session_state.selected_groups = []
    if "expanded_group" not in st.session_state:
        st.session_state.expanded_group = None

    # ── SIDEBAR ──
    with st.sidebar:
        st.markdown('<div class="main-title" style="font-size:1.3rem;">📊 IBD 197 Tracker</div>', unsafe_allow_html=True)
        st.markdown('<div class="main-sub">Upload weekly .txt → Track rotations</div>', unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Upload IBD 197 Industry Groups .txt",
            type=["txt", "csv", "tsv"],
            help="Export from MarketSurge → IBD Data Tables → 197 Industry Groups"
        )

        if uploaded is not None:
            raw = uploaded.read().decode("utf-8", errors="replace")
            df = parse_ibd_file(raw)
        else:
            # Try loading from the default file on disk
            try:
                with open("/mnt/user-data/uploads/197_Industry_Groups__1_.txt", "r", encoding="utf-8", errors="replace") as f:
                    raw = f.read()
                df = parse_ibd_file(raw)
            except FileNotFoundError:
                df = pd.DataFrame()

        if df.empty:
            st.warning("⬆ Upload your IBD 197 .txt file to get started.")
            st.stop()

        st.markdown("---")

        # ── Search ──
        search = st.text_input("🔍 Search groups", placeholder="e.g. Fiber, Oil, Semi...")

        # ── Timeframe for Delta Display ──
        st.markdown('<p style="font-size:0.72rem;color:#64748B;margin:8px 0 4px;">COMPARE TIMEFRAME</p>', unsafe_allow_html=True)
        tf_cols = st.columns(3)
        tf_key = "tf_select"
        if tf_key not in st.session_state:
            st.session_state[tf_key] = "6M"
        with tf_cols[0]:
            if st.button("1W", use_container_width=True, type="secondary" if st.session_state[tf_key]!="1W" else "primary"):
                st.session_state[tf_key] = "1W"
                st.rerun()
        with tf_cols[1]:
            if st.button("3M", use_container_width=True, type="secondary" if st.session_state[tf_key]!="3M" else "primary"):
                st.session_state[tf_key] = "3M"
                st.rerun()
        with tf_cols[2]:
            if st.button("6M", use_container_width=True, type="secondary" if st.session_state[tf_key]!="6M" else "primary"):
                st.session_state[tf_key] = "6M"
                st.rerun()
        timeframe = st.session_state[tf_key]
        delta_col_map = {"1W": "Δ1W", "3M": "Δ3M", "6M": "Δ6M"}
        active_delta = delta_col_map[timeframe]

        # ── Direction Filter ──
        st.markdown('<p style="font-size:0.72rem;color:#64748B;margin:10px 0 4px;">DIRECTION FILTER</p>', unsafe_allow_html=True)
        dir_key = "dir_filter"
        if dir_key not in st.session_state:
            st.session_state[dir_key] = "All"
        dir_cols = st.columns(3)
        with dir_cols[0]:
            if st.button("All", key="dir_all", use_container_width=True):
                st.session_state[dir_key] = "All"; st.rerun()
        with dir_cols[1]:
            if st.button(f"▲ Improving", key="dir_up", use_container_width=True):
                st.session_state[dir_key] = "Improving"; st.rerun()
        with dir_cols[2]:
            if st.button(f"▼ Declining", key="dir_dn", use_container_width=True):
                st.session_state[dir_key] = "Declining"; st.rerun()
        direction = st.session_state[dir_key]

        # ── Sort ──
        sort_by = st.selectbox("Sort by", ["Current Rank", "Name", f"Δ Rank ({timeframe})"], label_visibility="collapsed")

        # ── Apply filters ──
        fdf = df.copy()
        if search:
            s = search.lower()
            fdf = fdf[fdf["Name"].str.lower().str.contains(s) | fdf["Symbol"].str.lower().str.contains(s)]
        if direction == "Improving":
            fdf = fdf[fdf[active_delta] > 0]
        elif direction == "Declining":
            fdf = fdf[fdf[active_delta] < 0]

        # Sort
        if sort_by == "Current Rank":
            fdf = fdf.sort_values("RankNow")
        elif sort_by == "Name":
            fdf = fdf.sort_values("Name")
        else:
            fdf = fdf.sort_values(active_delta, ascending=False)

        st.markdown("---")

        # ── Group Multi-Select ──
        all_names = df["Name"].tolist()
        default_top10 = df.nsmallest(10, "RankNow")["Name"].tolist()

        # Smart default: if nothing selected yet, pre-select top 10
        if not st.session_state.selected_groups:
            st.session_state.selected_groups = default_top10

        st.markdown(f'<p style="font-size:0.72rem;color:#64748B;margin:0 0 4px;">GROUPS ({len(fdf)} shown) — check to plot</p>', unsafe_allow_html=True)

        # Quick-select presets
        pre_cols = st.columns(3)
        with pre_cols[0]:
            if st.button("Top 10", key="pre_top10", use_container_width=True):
                st.session_state.selected_groups = df.nsmallest(10, "RankNow")["Name"].tolist()
                st.rerun()
        with pre_cols[1]:
            if st.button(f"Top▲ {timeframe}", key="pre_rising", use_container_width=True):
                st.session_state.selected_groups = df.nlargest(10, active_delta)["Name"].tolist()
                st.rerun()
        with pre_cols[2]:
            if st.button(f"Top▼ {timeframe}", key="pre_falling", use_container_width=True):
                st.session_state.selected_groups = df.nsmallest(10, active_delta)["Name"].tolist()
                st.rerun()

        # Sector presets
        sec_cols = st.columns(3)
        with sec_cols[0]:
            if st.button("Oil&Gas", key="pre_oil", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.startswith("Oil&Gas")]["Name"].tolist()
                st.rerun()
        with sec_cols[1]:
            if st.button("Software", key="pre_sw", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.contains("Sftwr|Computer Sftwr")]["Name"].tolist()
                st.rerun()
        with sec_cols[2]:
            if st.button("Telecom", key="pre_tel", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.startswith("Telecom")]["Name"].tolist()
                st.rerun()

        sec2_cols = st.columns(3)
        with sec2_cols[0]:
            if st.button("Medical", key="pre_med", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.startswith("Medical")]["Name"].tolist()
                st.rerun()
        with sec2_cols[1]:
            if st.button("Banks", key="pre_bank", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.startswith("Banks")]["Name"].tolist()
                st.rerun()
        with sec2_cols[2]:
            if st.button("Retail", key="pre_ret", use_container_width=True):
                st.session_state.selected_groups = df[df["Name"].str.startswith("Retail")]["Name"].tolist()
                st.rerun()

        if st.button("✕ Clear All", key="clear_all", use_container_width=True):
            st.session_state.selected_groups = []
            st.rerun()

        # ── Scrollable Group List with Checkboxes ──
        st.markdown('<div style="max-height:380px; overflow-y:auto; margin-top:8px;">', unsafe_allow_html=True)
        for _, row in fdf.iterrows():
            name = row["Name"]
            is_sel = name in st.session_state.selected_groups

            col_chk, col_info, col_rank = st.columns([0.5, 4, 1.5])

            with col_chk:
                checked = st.checkbox("", value=is_sel, key=f"chk_{name}", label_visibility="collapsed")
                if checked and name not in st.session_state.selected_groups:
                    st.session_state.selected_groups.append(name)
                    st.rerun()
                elif not checked and name in st.session_state.selected_groups:
                    st.session_state.selected_groups.remove(name)
                    st.rerun()

            with col_info:
                # Clickable group name → toggle stock expander
                if st.button(name, key=f"btn_{name}", use_container_width=True):
                    if st.session_state.expanded_group == name:
                        st.session_state.expanded_group = None
                    else:
                        st.session_state.expanded_group = name
                    st.rerun()

                d1w = delta_html(row["Δ1W"])
                d3m = delta_html(row["Δ3M"])
                d6m = delta_html(row["Δ6M"])
                meta_text = f'{row["NumStocks"]} stocks · ${row["MktVal"]}B · YTD {row["YTD"]:+.1f}%'
                st.markdown(
                    f'<div class="group-meta">{meta_text}&nbsp;&nbsp;{d1w}{d3m}{d6m}</div>',
                    unsafe_allow_html=True,
                )

            with col_rank:
                rc = rank_color_class(row["RankNow"])
                st.markdown(
                    f'<div class="group-rank {rc}">#{row["RankNow"]}</div>',
                    unsafe_allow_html=True,
                )

            # Show constituent stocks if expanded
            if st.session_state.expanded_group == name:
                stocks = get_constituent_stocks(name)
                if stocks[0][0] == "—":
                    st.caption(stocks[0][1])
                else:
                    chips_html = '<div class="stock-grid">'
                    for ticker, company in stocks:
                        chips_html += f'<div class="stock-chip"><div class="ticker">{ticker}</div><div class="sname">{company}</div></div>'
                    chips_html += '</div>'
                    st.markdown(chips_html, unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

    # ── MAIN CONTENT AREA ──
    st.markdown('<div class="main-title">IBD 197 Industry Group Rank Tracker</div>', unsafe_allow_html=True)
    st.markdown('<div class="main-sub">Rank trajectory across 4 time snapshots · Click group name in sidebar to view constituent stocks</div>', unsafe_allow_html=True)

    # ── Summary Metrics ──
    improving_6m = len(df[df["Δ6M"] > 0])
    declining_6m = len(df[df["Δ6M"] < 0])
    top_riser = df.loc[df["Δ6M"].idxmax()]
    top_faller = df.loc[df["Δ6M"].idxmin()]

    st.markdown(f"""
    <div class="metric-row">
        <div class="metric-card">
            <div class="label">Total Groups</div>
            <div class="value blue">{len(df)}</div>
        </div>
        <div class="metric-card">
            <div class="label">Improving (6M)</div>
            <div class="value green">{improving_6m}</div>
        </div>
        <div class="metric-card">
            <div class="label">Declining (6M)</div>
            <div class="value red">{declining_6m}</div>
        </div>
        <div class="metric-card">
            <div class="label">Biggest Riser</div>
            <div class="value green" style="font-size:0.82rem;">{top_riser['Name']}<br/>▲{int(top_riser['Δ6M'])}</div>
        </div>
        <div class="metric-card">
            <div class="label">Biggest Faller</div>
            <div class="value red" style="font-size:0.82rem;">{top_faller['Name']}<br/>▼{abs(int(top_faller['Δ6M']))}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Chart Area ──
    selected = st.session_state.selected_groups
    sel_df = df[df["Name"].isin(selected)]

    if sel_df.empty:
        st.markdown("""
        <div class="empty-state">
            <div class="icon">📈</div>
            <div class="msg">Select groups from the sidebar to view Rank Trajectory</div>
            <div class="hint">Use checkboxes or preset buttons to pick groups</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="chart-header">RANK TRAJECTORY — {len(sel_df)} GROUP{"S" if len(sel_df) > 1 else ""} SELECTED &nbsp;&nbsp;·&nbsp;&nbsp; Lower rank = better (Rank #1 is top)</div>', unsafe_allow_html=True)

        # Build Plotly bump chart
        time_labels = ["6 Months Ago", "3 Months Ago", "Last Week", "Now"]

        fig = go.Figure()
        for i, (_, row) in enumerate(sel_df.iterrows()):
            ranks = [row["Rank6Mo"], row["Rank3Mo"], row["RankLastWeek"], row["RankNow"]]
            color = PLOTLY_COLORS[i % len(PLOTLY_COLORS)]
            fig.add_trace(go.Scatter(
                x=time_labels,
                y=ranks,
                mode="lines+markers",
                name=row["Name"],
                line=dict(color=color, width=2.5, shape="spline"),
                marker=dict(size=9, color=color, line=dict(width=2, color="#0B0F19")),
                hovertemplate=(
                    f"<b>{row['Name']}</b><br>"
                    "Time: %{x}<br>"
                    "Rank: #%{y}<br>"
                    "<extra></extra>"
                ),
            ))

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#151C2C",
            plot_bgcolor="#0F172A",
            height=500,
            margin=dict(l=60, r=30, t=30, b=50),
            font=dict(family="Inter, sans-serif", color="#94A3B8", size=12),
            yaxis=dict(
                title="Rank",
                autorange="reversed",  # Rank #1 at top!
                gridcolor="rgba(100,116,139,0.08)",
                zeroline=False,
                dtick=20,
                range=[0, 200],
                title_font=dict(size=11, color="#64748B"),
            ),
            xaxis=dict(
                gridcolor="rgba(100,116,139,0.06)",
                title_font=dict(size=11, color="#64748B"),
            ),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.12,
                xanchor="center",
                x=0.5,
                font=dict(size=10),
                bgcolor="rgba(0,0,0,0)",
            ),
            hovermode="x unified",
        )

        # Add reference zones
        for y_val, color_val, label in [(40, "rgba(16,185,129,0.08)", "Top Quartile"), (100, "rgba(148,163,184,0.06)", ""), (160, "rgba(239,68,68,0.08)", "Bottom Quartile")]:
            fig.add_hline(y=y_val, line_dash="dot", line_color=color_val.replace("0.08", "0.2").replace("0.06", "0.12"), line_width=1)

        st.plotly_chart(fig, use_container_width=True, config={
            "toImageButtonOptions": {"format": "png", "filename": "ibd_rank_trajectory", "height": 600, "width": 1200, "scale": 2},
            "displayModeBar": True,
            "modeBarButtonsToAdd": ["toImage"],
        })

        # ── Data Table for Selected Groups ──
        with st.expander(f"📋 Selected Groups Detail Table ({len(sel_df)})", expanded=False):
            table_rows = ""
            for _, row in sel_df.sort_values("RankNow").iterrows():
                ytd_cls = "ytd-pos" if row["YTD"] >= 0 else "ytd-neg"
                ytd_sign = "+" if row["YTD"] >= 0 else ""
                table_rows += f"""
                <tr>
                    <td>{row['Name']}</td>
                    <td>{row['Rank6Mo']}</td>
                    <td>{row['Rank3Mo']}</td>
                    <td>{row['RankLastWeek']}</td>
                    <td style="font-weight:700;color:{'#10B981' if row['RankNow']<=40 else '#EF4444' if row['RankNow']>=160 else '#E2E8F0'}">{row['RankNow']}</td>
                    <td>{delta_html(row['Δ1W'])}</td>
                    <td>{delta_html(row['Δ3M'])}</td>
                    <td>{delta_html(row['Δ6M'])}</td>
                    <td class="{ytd_cls}">{ytd_sign}{row['YTD']}%</td>
                    <td>{row['NumStocks']}</td>
                    <td>${row['MktVal']}B</td>
                </tr>"""

            st.markdown(f"""
            <table class="legend-table">
                <thead>
                    <tr>
                        <th>Group</th><th>6M Ago</th><th>3M Ago</th><th>Last Wk</th><th>Now</th>
                        <th>Δ1W</th><th>Δ3M</th><th>Δ6M</th><th>YTD%</th><th>#Stk</th><th>Mkt Val</th>
                    </tr>
                </thead>
                <tbody>{table_rows}</tbody>
            </table>
            """, unsafe_allow_html=True)

        # ── Export Buttons ──
        exp_cols = st.columns([1, 1, 4])
        with exp_cols[0]:
            csv_data = sel_df[["Name", "Symbol", "RankNow", "RankLastWeek", "Rank3Mo", "Rank6Mo", "Δ1W", "Δ3M", "Δ6M", "YTD", "NumStocks", "MktVal"]].to_csv(index=False)
            st.download_button(
                "⬇ Download CSV",
                csv_data,
                file_name=f"ibd_groups_selected_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with exp_cols[1]:
            full_csv = df[["Name", "Symbol", "RankNow", "RankLastWeek", "Rank3Mo", "Rank6Mo", "Δ1W", "Δ3M", "Δ6M", "YTD", "NumStocks", "MktVal"]].to_csv(index=False)
            st.download_button(
                "⬇ Full 197 CSV",
                full_csv,
                file_name=f"ibd_197_groups_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # ── Full Rotation Heatmap Overview (always shown) ──
    st.markdown("---")
    with st.expander("🗺 Full 197 Groups — Rotation Overview", expanded=False):
        st.markdown(f'<p style="font-size:0.75rem;color:#64748B;">Sorted by {timeframe} rank change (biggest improvers first)</p>', unsafe_allow_html=True)

        overview = df.sort_values(active_delta, ascending=False).head(50)
        overview_html = '<table class="legend-table"><thead><tr><th>Group</th><th>Rank Now</th>'
        overview_html += f'<th>Δ{timeframe}</th><th>YTD%</th><th>Mkt Val</th></tr></thead><tbody>'
        for _, r in overview.iterrows():
            ytd_cls = "ytd-pos" if r["YTD"] >= 0 else "ytd-neg"
            ytd_sign = "+" if r["YTD"] >= 0 else ""
            rc = "#10B981" if r["RankNow"] <= 40 else "#EF4444" if r["RankNow"] >= 160 else "#E2E8F0"
            overview_html += f'<tr><td>{r["Name"]}</td><td style="font-weight:700;color:{rc}">{r["RankNow"]}</td>'
            overview_html += f'<td>{delta_html(r[active_delta])}</td>'
            overview_html += f'<td class="{ytd_cls}">{ytd_sign}{r["YTD"]}%</td>'
            overview_html += f'<td>${r["MktVal"]}B</td></tr>'
        overview_html += '</tbody></table>'
        st.markdown(overview_html, unsafe_allow_html=True)
        if len(df) > 50:
            st.caption(f"Showing top 50 of {len(df)} groups. Download full CSV above for complete data.")


if __name__ == "__main__":
    main()
