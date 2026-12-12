"""KiddoMind AI : suggestions d'activités éducatives pour les enfants de 2 à 6 ans.

Deux espaces :
- Espace parent : décrire un enfant et obtenir 3 idées d'activités.
- Espace crèche : importer un fichier (CSV ou Excel) ou saisir plusieurs enfants et obtenir des activités collectives.
"""
from __future__ import annotations

import html
import io
import re
import unicodedata
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

from utils import LEVELS, recommend

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="KiddoMind AI", page_icon="🧩", layout="wide", initial_sidebar_state="expanded")

BRAND, DARK, MUTED, LINE = "#7156d9", "#2a2347", "#6a6387", "#e7e0f8"
GROUP_COLORS = ["#7156d9", "#e05d8f", "#2f9e6b", "#e0a030", "#3b8fd9", "#8e6b4f", "#6b7a8f", "#c0507a"]
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# ════════════════════════════════ Style ════════════════════════════════
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap');
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp td, .stApp th,
.stApp button, .stApp input, .stApp textarea, .stApp [data-testid="stMarkdownContainer"] { font-family: 'Nunito', sans-serif; }
.stApp { background: radial-gradient(1100px 480px at 95% -8%, #efe9fd 0%, rgba(239,233,253,0) 62%), #f8f5ff; color: #2a2347; }
.block-container { padding-top: 1.6rem; padding-bottom: 4rem; max-width: 1180px; }
h1, h2, h3, h4 { color: #2a2347; font-weight: 800; letter-spacing: -.01em; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, .stAppDeployButton, [data-testid="stAppDeployButton"] { visibility: hidden; display: none; }

/* barre latérale */
section[data-testid="stSidebar"] { background: #fff; border-right: 1px solid #e7e0f8; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label { padding: .55rem .8rem; border-radius: 14px; margin-bottom: .2rem; transition: background .15s, transform .15s; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover { background: #f3effd; transform: translateX(2px); }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) { background: #efe9fd; font-weight: 800; }
.brand { display: flex; align-items: center; gap: .65rem; margin: .2rem 0 1rem; }
.brand .logo { width: 40px; height: 40px; border-radius: 12px; background: #7156d9; display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 900; font-size: 1.4rem; position: relative; }
.brand .logo:after { content: ""; position: absolute; top: 7px; right: 7px; width: 7px; height: 7px; border-radius: 50%; background: #ffd25e; }
.brand .name { font-weight: 900; font-size: 1.25rem; line-height: 1.1; }
.brand .name b { color: #7156d9; } .brand .name small { color: #6a6387; font-weight: 700; font-size: .72rem; }
.side-note { color: #6a6387; font-size: .8rem; margin-top: 1.2rem; padding: .8rem; border-radius: 14px; background: #f8f5ff; }

/* composants */
.hero { border-radius: 28px; padding: 2.2rem 2.3rem; color: #fff; margin-bottom: 1.4rem; position: relative; overflow: hidden;
        background: linear-gradient(120deg, #3b2f86 0%, #7156d9 58%, #a58df0 100%); box-shadow: 0 18px 40px -22px #5a41bd; }
.hero:before { content: ""; position: absolute; right: -60px; top: -70px; width: 260px; height: 260px; border-radius: 50%; background: rgba(255,255,255,.10); }
.hero:after { content: ""; position: absolute; right: 120px; bottom: -90px; width: 190px; height: 190px; border-radius: 50%; background: rgba(255,210,94,.18); }
.hero h1 { color: #fff; font-size: 2.6rem; margin: 0 0 .35rem; font-weight: 900; position: relative; z-index: 1; }
.hero p { color: #ece8ff; margin: 0 0 1rem; font-size: 1.1rem; max-width: 640px; position: relative; z-index: 1; }
.hero .pills { position: relative; z-index: 1; }
.hero .pill { background: rgba(255,255,255,.2); color: #fff; margin-right: .4rem; }
.pagehead { margin: .2rem 0 1.2rem; } .pagehead h1 { font-size: 2rem; margin: 0; } .pagehead p { color: #6a6387; margin: .15rem 0 0; }
.pill { display: inline-block; background: #efe9fd; color: #5a41bd; padding: .25rem .75rem; border-radius: 99px; font-size: .8rem; font-weight: 800; }
.kpi { background: #fff; border: 1px solid #e7e0f8; border-radius: 20px; padding: 1rem 1.15rem; box-shadow: 0 8px 26px -16px rgba(90,65,189,.35); height: 100%; }
.kpi .k-label { font-size: .82rem; color: #6a6387; font-weight: 700; } .kpi .k-value { font-size: 2rem; font-weight: 900; color: #5a41bd; line-height: 1.15; }
.kpi .k-sub { font-size: .76rem; color: #6a6387; }
.card { background: #fff; border: 1px solid #e7e0f8; border-radius: 22px; padding: 1.3rem 1.4rem; box-shadow: 0 8px 26px -16px rgba(90,65,189,.3); height: 100%; transition: transform .15s, box-shadow .15s; }
.card:hover { transform: translateY(-2px); box-shadow: 0 14px 30px -16px rgba(90,65,189,.45); }
.card.tall { min-height: 150px; }
.card h3 { margin: 0 0 .35rem; font-size: 1.2rem; } .card p { color: #6a6387; margin: 0; }
.step { background: #fff; border: 1px solid #e7e0f8; border-radius: 20px; padding: 1rem 1.1rem; height: 100%; box-shadow: 0 8px 26px -18px rgba(90,65,189,.35); }
.step .n { display: inline-flex; width: 30px; height: 30px; border-radius: 50%; background: #7156d9; color: #fff; align-items: center; justify-content: center; font-weight: 900; font-size: .9rem; margin-bottom: .4rem; }
.step b { display: block; font-size: 1.02rem; } .step span { color: #6a6387; font-size: .88rem; }
.rec { display: flex; gap: 1rem; align-items: center; background: #fff; border: 1px solid #e7e0f8; border-radius: 20px; padding: .95rem 1.1rem; margin-bottom: .7rem; box-shadow: 0 8px 22px -16px rgba(90,65,189,.4); transition: transform .15s; }
.rec:hover { transform: translateY(-2px); }
.rec.first { border: 2px solid #7156d9; background: linear-gradient(120deg, #fff 55%, #f6f2ff); }
.rec .emo { font-size: 2.2rem; width: 58px; height: 58px; border-radius: 18px; background: #efe9fd; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.rec .rank { font-size: .72rem; font-weight: 900; color: #7156d9; text-transform: uppercase; letter-spacing: .06em; }
.rec .title { font-size: 1.25rem; font-weight: 900; line-height: 1.2; } .rec .tip { color: #6a6387; font-size: .88rem; }
.rec .src { font-size: .8rem; color: #5a41bd; font-weight: 700; margin-top: .15rem; }
.bar { height: 9px; border-radius: 99px; background: #efe9fd; overflow: hidden; margin-top: .35rem; } .bar span { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, #7156d9, #a58df0); }
.arow { display: grid; grid-template-columns: 34px 1fr auto; gap: .1rem .6rem; align-items: center; margin: .5rem 0; }
.arow .emo { font-size: 1.4rem; } .arow .nm { font-weight: 800; } .arow .val { font-size: .8rem; color: #6a6387; font-weight: 700; } .arow .bar { grid-column: 2 / 4; margin-top: 0; }
.chip { display: inline-block; padding: .12rem .6rem; border-radius: 99px; font-size: .78rem; font-weight: 800; margin: 0 .25rem .25rem 0; color: #fff; }
.chipsoft { display: inline-block; padding: .12rem .6rem; border-radius: 99px; font-size: .78rem; font-weight: 700; margin: 0 .25rem .25rem 0; background: #f3effd; color: #5a41bd; }
.profile { display: flex; align-items: center; gap: .8rem; background: #fff; border: 1px dashed #cbbdf5; border-radius: 18px; padding: .75rem 1rem; margin-bottom: 1rem; }
.profile .lab { font-size: .78rem; color: #6a6387; font-weight: 700; } .profile .desc { color: #6a6387; font-size: .85rem; }
.note { padding: .85rem 1.05rem; border-radius: 16px; background: #fff6e6; border: 1px solid #f5e0b3; color: #7a5513; font-size: .92rem; }
.okbox { padding: .85rem 1.05rem; border-radius: 16px; background: #dff5e7; border: 1px solid #bfe6cd; color: #1f6a3f; font-size: .92rem; }
.empty { text-align: center; padding: 2.4rem 1rem; border: 2px dashed #d9cff7; border-radius: 22px; color: #6a6387; background: rgba(255,255,255,.6); }
.empty .big { font-size: 2.6rem; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] { background: #7156d9; border-color: #7156d9; border-radius: 99px; font-weight: 800; }
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover { background: #5a41bd; border-color: #5a41bd; }
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button { border-radius: 99px; font-weight: 800; }
button[data-baseweb="tab"] { font-weight: 800; }
div[data-testid="stExpander"] { background: #fff; border-radius: 16px; border: 1px solid #e7e0f8; }
div[data-testid="stFileUploader"] section { border-radius: 18px; border: 2px dashed #cbbdf5; background: #fff; }
div[data-testid="stForm"] { background: #fff; border: 1px solid #e7e0f8; border-radius: 22px; }

/* thème clair forcé : évite les champs sombres quand le navigateur est en mode sombre */
:root { color-scheme: light; }
.stApp label, .stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stWidgetLabel"] label { color: #2a2347 !important; }
section[data-testid="stSidebar"] label p, section[data-testid="stSidebar"] div[role="radiogroup"] p { color: #2a2347 !important; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { background-color: #f3effd !important; border-color: #e7e0f8 !important; color: #2a2347 !important; }
div[data-baseweb="select"] span, div[data-baseweb="select"] div, div[data-baseweb="select"] input { color: #2a2347 !important; }
div[data-baseweb="select"] svg { fill: #2a2347 !important; }
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li, div[data-baseweb="menu"] { background-color: #ffffff !important; color: #2a2347 !important; }
div[data-baseweb="popover"] li:hover { background-color: #efe9fd !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ════════════════════════════ Petits outils ════════════════════════════
def md(s: str) -> None:
    """HTML compact (les retours à la ligne indentés casseraient le rendu Markdown)."""
    st.markdown(re.sub(r"\n\s*", "", s), unsafe_allow_html=True)


def stretch(fn, *args, **kwargs):
    """Largeur maximale : compatible avec les anciennes et les nouvelles versions de Streamlit."""
    try:
        return fn(*args, width="stretch", **kwargs)
    except TypeError:
        return fn(*args, use_container_width=True, **kwargs)


def pct(x: float, d: int = 0) -> str:
    return f"{x * 100:.{d}f} %".replace(".", ",")


def esc(x) -> str:
    return html.escape(str(x))


def page_head(title: str, sub: str) -> None:
    md(f'<div class="pagehead"><h1>{title}</h1><p>{sub}</p></div>')


def kpi(label: str, value: str, sub: str = "") -> str:
    return f'<div class="kpi"><div class="k-label">{label}</div><div class="k-value">{value}</div><div class="k-sub">{sub}</div></div>'


def style_chart(c):
    return (c.configure(background="transparent").configure_view(strokeWidth=0)
            .configure_axis(labelFont="Nunito", titleFont="Nunito", gridColor="#eee9fa", domainColor=LINE, tickColor=LINE, labelColor=MUTED, titleColor=MUTED)
            .configure_legend(labelFont="Nunito", titleFont="Nunito", labelColor=MUTED, titleColor=MUTED)
            .configure_title(font="Nunito", color=DARK, anchor="start", fontSize=14))


def show(c) -> None:
    stretch(st.altair_chart, style_chart(c), theme=None)


def to_excel(df: pd.DataFrame, sheet: str = "Feuille1") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet)
        ws = writer.sheets[sheet]
        for i, col in enumerate(df.columns, 1):
            width = max(len(str(col)), *(len(str(v)) for v in df[col])) + 3
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(width, 60)
    return buf.getvalue()


def download_table(df: pd.DataFrame, label: str, name: str, key: str) -> None:
    """Bouton de téléchargement Excel (CSV si Excel n'est pas disponible)."""
    try:
        st.download_button(label, to_excel(df), f"{name}.xlsx", XLSX_MIME, key=key)
    except Exception:
        st.download_button(label + " (CSV)", df.to_csv(index=False, sep=";").encode("utf-8-sig"), f"{name}.csv", "text/csv", key=key)


# ═══════════════════════════ Chargement des fichiers ═══════════════════════════
@st.cache_resource(show_spinner=False)
def load_models():
    return joblib.load(ROOT / "modele_association.joblib"), joblib.load(ROOT / "modele_clustering.joblib")


@st.cache_data(show_spinner=False)
def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(ROOT / name, **kw)


try:
    ASSOC, CLUSTER = load_models()
    KIDS = read("children_candidates.csv").set_index("child_id")
    GROUP_COUNTS = read("resultats/04_groupe_x_activite.csv").set_index("groupe")
    GROUP_PROFILE = read("resultats/04_profil_des_groupes.csv").set_index("groupe")
except Exception as exc:  # fichier manquant ou modèle illisible
    st.error(f"Impossible de charger les modèles ou les données : {exc}")
    st.info("Vérifiez que les fichiers .joblib, les .csv et le dossier resultats/ sont bien présents à côté de app.py.")
    st.stop()

COLS = CLUSTER["columns"]  # les 4 intérêts utilisés pour former les groupes
K = int(CLUSTER["k"])
ACT_SHARE = GROUP_COUNTS.div(GROUP_COUNTS.sum(axis=1), axis=0)  # part de chaque activité dans chaque groupe

# ═══════════════════════════ Vocabulaire français ═══════════════════════════
ACTIVITIES = {
    "Storytelling": ("Histoires", "📚", "Lire ou inventer une histoire, puis demander à l'enfant de raconter la suite."),
    "Outdoor_Games": ("Jeux d’extérieur", "🏃", "Parcours, ballon, chat perché : de l'espace pour bouger et dépenser son énergie."),
    "Drawing": ("Dessin", "🎨", "Grandes feuilles, feutres, crayons : laisser l'enfant raconter son dessin."),
    "Dancing": ("Danse", "💃", "Une chanson, des mouvements libres, puis « statue » quand la musique s'arrête."),
    "Puzzles": ("Puzzles", "🧩", "Commencer par peu de pièces et grandir ensemble : observer, essayer, réussir."),
    "Pretend_Play": ("Jeux d’imitation", "🎭", "Marchande, docteur, cuisine : jouer des rôles et inventer des scènes."),
    "Sorting_Games": ("Jeux de tri", "🔷", "Trier par couleur, forme ou taille avec des objets du quotidien."),
    "Building_Blocks": ("Jeux de construction", "🧱", "Tours, ponts, maisons : construire, tester, recommencer."),
}


def _key(a: str) -> str:
    return str(a).replace("preferred_activity=", "")


def act_name(a: str) -> str:
    return ACTIVITIES.get(_key(a), (_key(a).replace("_", " "),))[0]


def act_emoji(a: str) -> str:
    return ACTIVITIES.get(_key(a), ("", "⭐"))[1]


def act_tip(a: str) -> str:
    return ACTIVITIES.get(_key(a), ("", "", ""))[2]


SCALE3 = [("Low", "Faible"), ("Moderate", "Moyen"), ("High", "Élevé")]
FIELDS = [  # (colonne, libellé, [(valeur, libellé), ...])
    ("age_group", "Tranche d’âge", [("2-3", "2 – 3 ans"), ("3-4", "3 – 4 ans"), ("4-5", "4 – 5 ans"), ("5-6", "5 – 6 ans")]),
    ("activity_level", "Niveau d’activité", [("Low", "Calme"), ("Moderate", "Équilibré"), ("High", "Très actif")]),
    ("play_preference", "Façon de jouer", [("Individual", "Individuel"), ("Social", "Social"), ("Creative", "Créatif"), ("Physical", "Physique"), ("Imaginative", "Imaginatif")]),
    ("social_play", "Jeu social", [("Alone", "Seul"), ("With_One_Child", "Avec un enfant"), ("In_Group", "En groupe")]),
    ("attention_during_play", "Attention pendant le jeu", [("Short", "Courte"), ("Moderate", "Moyenne"), ("Long", "Longue")]),
    ("creative_interest", "Intérêt créatif", SCALE3),
    ("motor_activities", "Activités motrices", SCALE3),
    ("storytelling_interest", "Intérêt pour les histoires", SCALE3),
    ("frustration_response", "Réaction à la frustration", [("Asks_For_Help", "Demande de l’aide"), ("Tries_Again", "Réessaie"), ("Takes_A_Break", "Fait une pause"), ("Changes_Activity", "Change d’activité")]),
]

# ═════════════════════════ Groupes d'enfants : noms lisibles ═════════════════════════
TRAIT = {"attention_during_play": ("attentifs", "attention"), "creative_interest": ("créatifs", "créativité"),
         "motor_activities": ("moteurs", "motricité"), "storytelling_interest": ("conteurs", "goût des histoires")}
Z = (GROUP_PROFILE[COLS] - KIDS[COLS].mean()) / KIDS[COLS].std()  # écart à la moyenne des enfants de référence


def group_name(g: int) -> str:
    high = [c for c in Z.loc[g].sort_values(ascending=False).index if Z.loc[g, c] >= 0.5]
    if not high:
        return "profil discret"
    return "touche-à-tout" if len(high) >= 3 else " & ".join(TRAIT[c][0] for c in high)


def group_desc(g: int) -> str:
    low = [TRAIT[c][1] for c in Z.columns if Z.loc[g, c] <= -0.7]
    high = [TRAIT[c][1] for c in Z.columns if Z.loc[g, c] >= 0.5]
    parts = ([f"fort : {', '.join(high)}"] if high else []) + ([f"faible : {', '.join(low)}"] if low else [])
    return " · ".join(parts) or "intérêts proches de la moyenne"


def gcolor(g: int) -> str:
    return GROUP_COLORS[int(g) % len(GROUP_COLORS)]


def group_chip(g: int) -> str:
    return f'<span class="chip" style="background:{gcolor(g)}">Groupe {int(g)} · {group_name(int(g))}</span>'


def predict_group(values: dict) -> int:
    arr = np.array([[float(values[c]) for c in COLS]])
    scaler = CLUSTER["scaler"]
    return int(CLUSTER["clusterer"].predict(scaler.transform(arr) if scaler is not None else arr)[0])


def group_ranking(g: int) -> list[str]:
    """Activités classées par popularité dans le groupe."""
    row = GROUP_COUNTS.loc[g].sort_values(ascending=False, kind="stable")
    return ["preferred_activity=" + a for a in row.index]


def act_rows(g: int, n: int = 3) -> str:
    """Lignes « activité + barre » : part des choix du groupe pour chaque activité."""
    s = ACT_SHARE.loc[int(g)].sort_values(ascending=False).head(n)
    out = ""
    for a, v in s.items():
        out += (f'<div class="arow"><span class="emo">{act_emoji(a)}</span><span class="nm">{act_name(a)}</span>'
                f'<span class="val">{pct(v)}</span><div class="bar"><span style="width:{v * 100:.0f}%"></span></div></div>')
    return out


# ══════════════════════════ Navigation ══════════════════════════
PAGES = ["🏠 Accueil", "👨‍👩‍👧 Espace parent", "🏫 Espace crèche"]
st.session_state.setdefault("page", PAGES[0])


def goto(p: str) -> None:
    st.session_state.page = p


with st.sidebar:
    md('<div class="brand"><div class="logo">K</div><div class="name">Kiddo<b>Mind</b> <small>AI</small></div></div>')
    page = st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    md('<div class="side-note">💡 Des idées d’activités pour les enfants de 2 à 6 ans, adaptées à leur profil de jeu.</div>')

DISCLAIMER = ('<div class="note"><b>Important :</b> les activités proposées sont des idées éducatives à adapter par un adulte, '
              "jamais un diagnostic ni un avis médical.</div>")


# ════════════════════════════════ ACCUEIL ════════════════════════════════
def page_home():
    md('<div class="hero"><h1>KiddoMind AI</h1><p>Des idées d’activités éducatives pour les enfants de 2 à 6 ans, '
       "proposées à partir de leur profil de jeu : pour un parent, ou pour toute une crèche.</p>"
       '<div class="pills"><span class="pill">👨‍👩‍👧 Parents</span><span class="pill">🏫 Crèches</span><span class="pill">⚡ Résultat immédiat</span></div></div>')

    st.subheader("Comment ça marche ?")
    c = st.columns(3)
    for col, (n, t, s) in zip(c, [("1", "Décrivez", "Répondez à quelques questions sur l’enfant, ou importez un fichier pour une crèche."),
                                  ("2", "Lancez", "Un clic sur « Proposer des activités » suffit."),
                                  ("3", "Découvrez", "Recevez des idées d’activités claires, avec des conseils pour les mettre en place.")]):
        col.markdown(f'<div class="step"><div class="n">{n}</div><b>{t}</b><span>{s}</span></div>', unsafe_allow_html=True)

    st.write("")
    st.subheader("Deux espaces, deux usages")
    a, b = st.columns(2)
    with a:
        md('<div class="card tall"><h3>👨‍👩‍👧 Espace parent</h3><p>Décrivez votre enfant (9 questions, toutes facultatives) '
           "et recevez trois idées d’activités.</p></div>")
        st.write("")
        st.button("Ouvrir l’espace parent →", on_click=goto, args=(PAGES[1],), type="primary", key="go_parent")
    with b:
        md('<div class="card tall"><h3>🏫 Espace crèche</h3><p>Importez un fichier Excel ou CSV (ou saisissez plusieurs enfants) '
           "et obtenez des activités collectives.</p></div>")
        st.write("")
        st.button("Ouvrir l’espace crèche →", on_click=goto, args=(PAGES[2],), type="primary", key="go_creche")

    st.write("")
    md(DISCLAIMER)


# ═══════════════════════════════ ESPACE PARENT ═══════════════════════════════
PRESETS = {
    "🎨 Petit créatif": dict(age_group="4-5", activity_level="Moderate", play_preference="Creative", social_play="Alone", attention_during_play="Moderate",
                              creative_interest="High", motor_activities="Moderate", storytelling_interest="Low", frustration_response="Tries_Again"),
    "🏃 Petit énergique": dict(age_group="3-4", activity_level="High", play_preference="Physical", social_play="In_Group", attention_during_play="Short",
                                creative_interest="Low", motor_activities="High", storytelling_interest="Low", frustration_response="Changes_Activity"),
    "📚 Petit conteur": dict(age_group="3-4", activity_level="Low", play_preference="Imaginative", social_play="With_One_Child", attention_during_play="Moderate",
                              creative_interest="Moderate", motor_activities="Low", storytelling_interest="High", frustration_response="Asks_For_Help"),
    "⬜ Profil vide": {k: None for k, _, _ in FIELDS},
}


def apply_preset() -> None:
    for k, v in PRESETS[st.session_state.preset].items():
        st.session_state[f"p_{k}"] = v


def parent_reco(values: dict):
    items = {f"{k}={v}" for k, v in values.items() if v}
    known4 = all(values.get(c) for c in COLS)
    group = predict_group({c: LEVELS[values[c]] for c in COLS}) if known4 else None
    pop = group_ranking(group) if group is not None else ASSOC["popularity"]
    top, matched = recommend(items, ASSOC["rules"], pop, k=3)
    best = {}
    for ant, act, conf, lift in ASSOC["rules"]:
        if ant <= items and (act not in best or conf > best[act][0]):
            best[act] = (conf, lift, ant)
    return top, matched, best, group


def page_parent():
    page_head("👨‍👩‍👧 Espace parent", "Décrivez l’enfant : l’application propose trois activités adaptées.")
    if "p_age_group" not in st.session_state:
        st.session_state.preset = list(PRESETS)[0]
        apply_preset()

    st.selectbox("Partir d’un exemple", list(PRESETS), key="preset", on_change=apply_preset,
                 help="Remplit le formulaire avec un profil type. Vous pouvez ensuite modifier chaque réponse.")
    left, right = st.columns([5, 7], gap="large")
    with left:
        with st.form("parent_form"):
            values = {}
            for key, lab, opts in FIELDS:
                values[key] = st.selectbox(lab, [None] + [v for v, _ in opts], key=f"p_{key}",
                                           format_func=lambda v, m=dict(opts): "— Non renseigné" if v is None else m[v])
            submitted = stretch(st.form_submit_button, "✨ Proposer des activités", type="primary")

    with right:
        if not submitted and "parent_done" not in st.session_state:
            md('<div class="empty"><div class="big">🧸</div><b>Prêt ?</b><br>Choisissez un exemple ou remplissez le formulaire, '
               "puis cliquez sur « Proposer des activités ».</div>")
            return
        st.session_state.parent_done = True
        if not any(values.values()):
            st.warning("Renseignez au moins une information sur l’enfant.")
            return
        top, matched, best, group = parent_reco(values)
        st.subheader("Activités suggérées")
        for i, act in enumerate(top, 1):
            if act in best:
                conf = best[act][0]
                src = f"Compatibilité avec le profil : {pct(conf)}"
                bar = f'<div class="bar"><span style="width:{conf * 100:.0f}%"></span></div>'
            else:
                src = ("Très appréciée par les enfants au profil proche" if group is not None else "Activité très appréciée en général")
                bar = ""
            md(f'<div class="rec {"first" if i == 1 else ""}"><div class="emo">{act_emoji(act)}</div><div style="flex:1">'
               f'<div class="rank">Suggestion {i}</div><div class="title">{act_name(act)}</div><div class="tip">{act_tip(act)}</div>'
               f'<div class="src">{src}</div>{bar}</div></div>')
        if not matched:
            st.info("Profil peu courant : les suggestions reposent sur les activités les plus appréciées des enfants.")
        st.write("")
        md(DISCLAIMER)


# ═══════════════════════════════ ESPACE CRÈCHE ═══════════════════════════════
NAME_COL = "Enfant"
UI_COLS = {"attention_during_play": "Attention", "creative_interest": "Créativité", "motor_activities": "Motricité", "storytelling_interest": "Histoires"}
ID_COLS = ["child_id", "enfant", "prenom", "nom", "surnom", "name", "id"]
# Noms de colonnes acceptés (sans accents, en minuscules) : les noms du jeu de données et les noms français
COL_ALIASES = {"attention_during_play": ["attention_during_play", "attention"],
               "creative_interest": ["creative_interest", "creativite", "creativity"],
               "motor_activities": ["motor_activities", "motricite"],
               "storytelling_interest": ["storytelling_interest", "histoires", "histoire", "storytelling"]}

# Niveaux 0 / 1 / 2 : même encodage que dans les notebooks (faible = 0, moyen = 1, élevé = 2)
LEVEL_WORDS = {"low": 0, "short": 0, "faible": 0, "court": 0, "courte": 0, "bas": 0, "basse": 0,
               "moderate": 1, "medium": 1, "moyen": 1, "moyenne": 1, "modere": 1, "moderee": 1,
               "high": 2, "long": 2, "eleve": 2, "elevee": 2, "longue": 2, "haut": 2, "haute": 2, "fort": 2, "forte": 2}
LEVEL_LABELS = {  # libellés affichés dans le tableau de l'application
    "attention_during_play": ["Courte", "Moyenne", "Longue"],
    "creative_interest": ["Faible", "Moyen", "Élevé"],
    "motor_activities": ["Faible", "Moyen", "Élevé"],
    "storytelling_interest": ["Faible", "Moyen", "Élevé"],
}


def _norm(x) -> str:
    s = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().strip().lower()
    return re.sub(r"[\s\-]+", "_", s)


def to_level(v):
    """Valeur d'une case -> niveau 0 / 1 / 2 (None si vide). Accepte les mots (Low, Faible...) et les nombres (arrondis)."""
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    t = str(v).strip()
    if t == "" or t.lower() in ("nan", "none", "nat", "<na>"):
        return None
    try:
        return int(np.floor(min(max(float(t.replace(",", ".")), 0.0), 2.0) + 0.5))
    except ValueError:
        pass
    k = _norm(t)
    if k in LEVEL_WORDS:
        return LEVEL_WORDS[k]
    raise ValueError(t)


def level_label(col: str, level) -> str | None:
    return None if level is None or pd.isna(level) else LEVEL_LABELS[col][int(level)]


def empty_table() -> pd.DataFrame:
    return pd.DataFrame({NAME_COL: pd.Series(dtype="object"), **{v: pd.Series(dtype="object") for v in UI_COLS.values()}})


def read_xlsx_basic(file) -> pd.DataFrame:
    """Lecture simple d'un .xlsx (première feuille) sans dépendance : filet de sécurité si openpyxl n'est pas installé."""
    import xml.etree.ElementTree as ET
    import zipfile

    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(file) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si"):
                shared.append("".join(t.text or "" for t in si.iter(ns + "t")))
        sheets = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if not sheets:
            raise ValueError("fichier Excel illisible")
        sheet = "xl/worksheets/sheet1.xml" if "xl/worksheets/sheet1.xml" in names else sheets[0]
        rows = []
        for row in ET.fromstring(z.read(sheet)).iter(ns + "row"):
            cells = {}
            for c in row.iter(ns + "c"):
                letters = re.match(r"[A-Z]+", c.get("r", "A")).group()
                idx = 0
                for ch in letters:
                    idx = idx * 26 + ord(ch) - 64
                v, t = c.find(ns + "v"), c.get("t")
                if t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(ns + "t"))
                elif v is None or v.text is None:
                    val = None
                elif t == "s":
                    val = shared[int(v.text)]
                elif t in ("str", "b", "e"):
                    val = v.text
                else:
                    val = float(v.text)
                cells[idx - 1] = val
            if cells:
                rows.append([cells.get(i) for i in range(max(cells) + 1)])
    if len(rows) < 2:
        raise ValueError("le fichier Excel est vide")
    width = max(len(r) for r in rows)
    rows = [r + [None] * (width - len(r)) for r in rows]
    return pd.DataFrame(rows[1:], columns=[str(h) for h in rows[0]])


def parse_upload(file) -> tuple[pd.DataFrame, str]:
    name = file.name.lower()
    if name.endswith(".xlsx"):
        try:
            raw = pd.read_excel(file)
        except ImportError:  # openpyxl absent : lecture de secours
            file.seek(0)
            raw = read_xlsx_basic(file)
    elif name.endswith(".xls"):
        try:
            raw = pd.read_excel(file)
        except ImportError:
            raise ValueError("le format .xls n’est pas pris en charge ici : enregistrez le fichier en .xlsx ou en .csv")
    else:
        raw = pd.read_csv(file, sep=None, engine="python", encoding="utf-8-sig")
    raw.columns = [_norm(c) for c in raw.columns]
    found, missing = {}, []
    for c in COLS:
        hit = next((a for a in COL_ALIASES[c] if a in raw.columns), None)
        found[c] = hit
        if hit is None:
            missing.append(c)
    if missing:
        raise ValueError("Colonnes manquantes : " + ", ".join(missing))
    bad, levels = [], {}
    for c in COLS:
        vals = []
        for v in raw[found[c]]:
            try:
                vals.append(to_level(v))
            except ValueError as bad_value:
                bad.append(str(bad_value))
                vals.append(None)
        levels[c] = pd.to_numeric(pd.Series(vals, dtype="object"), errors="coerce")
    if bad:
        shown = ", ".join(f"« {b} »" for b in list(dict.fromkeys(bad))[:4])
        raise ValueError(f"valeurs non reconnues : {shown}. Valeurs acceptées : Low / Moderate / High (ou Faible / Moyen / Élevé) ; "
                         "pour l’attention : Short / Moderate / Long (ou Courte / Moyenne / Longue)")
    lv = pd.DataFrame(levels)
    idc = next((c for c in ID_COLS if c in raw.columns), None)
    names = raw[idc].astype(str).str.strip() if idc else pd.Series([f"Enfant {i + 1}" for i in range(len(raw))])
    note = ""
    if idc and names.duplicated().any():  # plusieurs lignes pour un même enfant : moyenne par enfant, comme dans le notebook 02
        n_rows = len(names)
        lv = lv.groupby(names.to_numpy(), sort=False).mean()
        names = pd.Series(lv.index)
        lv = np.floor(lv.reset_index(drop=True) + 0.5)
        note = f" ({n_rows} lignes regroupées par enfant : moyenne arrondie au niveau le plus proche)"
    out = pd.DataFrame({NAME_COL: names.to_numpy()})
    for c in COLS:
        out[UI_COLS[c]] = [level_label(c, x) for x in lv[c]]
    return out.astype(object), note


def assign_groups(df: pd.DataFrame) -> pd.DataFrame:
    clean = df.copy()
    clean[NAME_COL] = [str(n) if str(n).strip() not in ("", "nan", "None", "<NA>") else f"Enfant {i + 1}" for i, n in enumerate(clean[NAME_COL])]

    def safe(v):
        try:
            return to_level(v)
        except ValueError:
            return None

    lv = pd.DataFrame({c: pd.to_numeric(pd.Series([safe(v) for v in clean[UI_COLS[c]]], index=clean.index, dtype="object"), errors="coerce") for c in COLS})
    ok = lv.notna().all(axis=1)
    clean, lv = clean[ok].copy(), lv[ok]
    if len(clean) == 0:
        return clean
    arr = lv.to_numpy(float)
    scaler = CLUSTER["scaler"]
    clean["Groupe"] = CLUSTER["clusterer"].predict(scaler.transform(arr) if scaler is not None else arr).astype(int)
    return clean


def _toggle_add_form() -> None:
    st.session_state.show_add = not st.session_state.get("show_add", False)


def add_child_form() -> None:
    """Bouton « Ajouter un enfant » : ajoute une ligne à la liste (par exemple un enfant oublié après l'import du fichier)."""
    opened = st.session_state.get("show_add", False)
    st.button("✖ Fermer le formulaire" if opened else "➕ Ajouter un enfant", key="btn_add_child", on_click=_toggle_add_form)
    msg = st.session_state.pop("add_msg", None)
    if msg:
        st.success(msg)
    if not opened:
        return
    with st.form("add_child_form", clear_on_submit=True):
        name = st.text_input("Prénom ou surnom de l’enfant", placeholder="ex. Amina")
        picks = {}
        for col, (c, label) in zip(st.columns(4), UI_COLS.items()):
            picks[c] = col.selectbox(label, LEVEL_LABELS[c], index=None, placeholder="Choisir…", key=f"add_{c}")
        submitted = stretch(st.form_submit_button, "✅ Ajouter à la liste", type="primary")
    if not submitted:
        return
    if any(v is None for v in picks.values()):
        st.warning("Choisissez une valeur pour chacun des quatre intérêts.")
        return
    base = st.session_state.get("creche_latest", st.session_state.creche_df)  # liste actuelle, modifications du tableau comprises
    name = name.strip() or f"Enfant {len(base) + 1}"
    row = pd.DataFrame([{NAME_COL: name, **{UI_COLS[c]: v for c, v in picks.items()}}])
    st.session_state.creche_df = pd.concat([base.astype(object), row.astype(object)], ignore_index=True)
    st.session_state.ver += 1
    st.session_state.add_msg = f"✅ {name} a été ajouté(e) à la liste."
    st.rerun()


def page_creche():
    page_head("🏫 Espace crèche", "Importez vos enfants et obtenez des activités collectives adaptées à votre groupe.")
    if "creche_df" not in st.session_state:
        st.session_state.creche_df, st.session_state.ver = empty_table(), 0

    st.markdown("#### 1 · Importer un fichier Excel ou CSV")
    left, right = st.columns([3, 2], gap="large")
    with left:
        up = st.file_uploader("Choisir un fichier Excel (.xlsx) ou CSV", type=["xlsx", "xls", "csv"], key="file_up")
        if up is not None:
            sig = (up.name, up.size)
            if st.session_state.get("last_sig") != sig:
                try:
                    df, note = parse_upload(up)
                    st.session_state.creche_df, st.session_state.ver = df, st.session_state.ver + 1
                    st.session_state.pop("creche_latest", None)
                    st.session_state.last_sig = sig
                    st.session_state.upload_msg = f"✅ {len(df)} enfant(s) importé(s) depuis « {up.name} »{note}."
                    st.rerun()
                except Exception as exc:
                    st.error(f"Impossible de lire le fichier : {exc}")
        if st.session_state.get("upload_msg") and up is not None:
            st.success(st.session_state.upload_msg)
    with right:
        md('<div class="card" style="height:auto"><b>📄 Format du fichier</b>'
           '<p style="margin-top:.3rem;font-size:.88rem">Une ligne par enfant, avec les vraies valeurs observées :<br>'
           "<code>attention_during_play</code> : Short · Moderate · Long<br>"
           "<code>creative_interest</code>, <code>motor_activities</code>, <code>storytelling_interest</code> : Low · Moderate · High<br>"
           "Optionnel : une colonne <code>prenom</code> ou <code>child_id</code>. "
           "Les mots français (Faible, Moyen, Élevé, Courte, Moyenne, Longue) sont aussi acceptés.</p></div>")

    st.write("")
    st.markdown("#### 2 · Vérifier ou compléter la liste")
    st.caption("Niveau de chaque enfant pour ses quatre intérêts. Choisissez une valeur dans chaque liste ou ajoutez des lignes.")
    cfg = {NAME_COL: st.column_config.TextColumn(NAME_COL)}
    for c, v in UI_COLS.items():
        cfg[v] = st.column_config.SelectboxColumn(v, options=LEVEL_LABELS[c])
    add_child_form()
    edited = stretch(st.data_editor, st.session_state.creche_df, num_rows="dynamic", hide_index=True, column_config=cfg, key=f"editor_{st.session_state.ver}")
    st.session_state.creche_latest = edited
    if st.button("🗑️ Vider le tableau"):
        st.session_state.creche_df = empty_table()
        st.session_state.ver += 1
        st.session_state.pop("upload_msg", None)
        st.session_state.pop("creche_latest", None)
        st.rerun()

    res = assign_groups(edited) if len(edited) else edited.iloc[0:0]
    st.write("")
    if len(res) == 0:
        md('<div class="empty"><div class="big">👶</div>Importez un fichier ou ajoutez au moins un enfant avec ses quatre valeurs pour voir les résultats.</div>')
    else:
        if len(res) < len(edited):
            st.warning(f"{len(edited) - len(res)} ligne(s) incomplète(s) ignorée(s).")
        creche_results(res)


def creche_results(res: pd.DataFrame) -> None:
    n, groups = len(res), sorted(int(g) for g in res["Groupe"].unique())
    shares = ACT_SHARE.loc[res["Groupe"].tolist()].mean().sort_values(ascending=False)  # score collectif = part moyenne des groupes présents
    biggest = int(res["Groupe"].value_counts().idxmax())

    st.markdown("#### 3 · Résultats")
    c = st.columns(3)
    c[0].markdown(kpi("Enfants analysés", str(n), "profils complets"), unsafe_allow_html=True)
    c[1].markdown(kpi("Groupes représentés", f"{len(groups)} / {K}", "profils de jeu différents"), unsafe_allow_html=True)
    c[2].markdown(kpi("Groupe majoritaire", f"Groupe {biggest}", f"{group_name(biggest)} · {int((res['Groupe'] == biggest).sum())} enfant(s)"), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([6, 5], gap="large")
    with left:
        st.subheader("Activités collectives proposées")
        for i, (a, v) in enumerate(shares.head(3).items(), 1):
            md(f'<div class="rec {"first" if i == 1 else ""}"><div class="emo">{act_emoji(a)}</div><div style="flex:1"><div class="rank">Pour toute la crèche · n° {i}</div>'
               f'<div class="title">{act_name(a)}</div><div class="tip">{act_tip(a)}</div>'
               f'<div class="src">Adéquation estimée : {pct(v)}</div><div class="bar"><span style="width:{min(v * 250, 100):.0f}%"></span></div></div></div>')
        st.caption("Estimation moyenne pour l’ensemble de la crèche : ce n’est pas une certitude pour chaque enfant.")
    with right:
        st.subheader("Répartition par groupe")
        cnt = res["Groupe"].value_counts().reindex(range(K), fill_value=0).rename_axis("g").reset_index(name="Enfants")
        cnt["Groupe"] = [f"G{g}" for g in cnt["g"]]
        ch = alt.Chart(cnt).mark_bar(cornerRadiusEnd=5).encode(
            x=alt.X("Groupe:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("Enfants:Q", axis=alt.Axis(tickMinStep=1)),
            color=alt.Color("g:N", scale=alt.Scale(domain=list(range(K)), range=[gcolor(g) for g in range(K)]), legend=None),
            tooltip=["Groupe", "Enfants"]).properties(height=230)
        show(ch)

    st.subheader("Activités par sous-groupe")
    cols = st.columns(2)
    for i, g in enumerate(groups):
        members = res.loc[res["Groupe"] == g, NAME_COL].tolist()
        chips = "".join(f'<span class="chipsoft">{esc(m)}</span>' for m in members[:14]) + (f'<span class="chipsoft">+{len(members) - 14}</span>' if len(members) > 14 else "")
        with cols[i % 2]:
            md(f'<div class="card" style="height:auto;margin-bottom:.8rem">{group_chip(g)}<span class="chipsoft">{len(members)} enfant(s)</span>'
               f'<p style="margin:.2rem 0 .5rem;font-size:.85rem">{group_desc(g)}</p>{act_rows(g, 3)}<div style="margin-top:.5rem">{chips}</div></div>')

    st.subheader("Résultat par enfant")
    table = pd.DataFrame({
        NAME_COL: res[NAME_COL].values,
        "Groupe": res["Groupe"].astype(int).values,
        "Profil de jeu": [group_name(int(g)) for g in res["Groupe"]],
        "Activités conseillées": [", ".join(act_name(a) for a in ACT_SHARE.loc[int(g)].sort_values(ascending=False).head(3).index) for g in res["Groupe"]],
    })
    stretch(st.dataframe, table, hide_index=True)
    download_table(table, "⬇️ Télécharger les résultats", "resultats_creche", key="dl_results")
    st.write("")
    md(DISCLAIMER)


{PAGES[0]: page_home, PAGES[1]: page_parent, PAGES[2]: page_creche}[page]()
