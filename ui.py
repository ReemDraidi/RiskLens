"""
RiskLens user interface building blocks: styles, cards, badges and headers.

All visual choices (colours, fonts, spacing) live here, so the look of the
whole application can be changed in one place. The pages in app.py only call
these helpers.

Look: light ivory paper, burgundy (wine red) as the main colour, and a small family
of soft tints (sage, peach, butter, sky, plum) used as gentle fills. High risk is
orange on purpose, so a warning never blends with the burgundy of the interface.
Shapes are round and friendly: soft cards, pill buttons and tags.
"""
from html import escape

import streamlit as st

# ---------------------------------------------------------------------
# Colour palette (ivory background, burgundy accent + soft tints)
# ---------------------------------------------------------------------
COLORS = {
    "bg": "#FAF7F0", "surface": "#FFFDF9", "surface2": "#F3EDE2", "border": "#EDE4D6",
    "text": "#2E2A23", "muted": "#6F6455",
    "primary": "#6E2639", "primary_dark": "#561C2C", "primary_soft": "#F2DFE3",
    "primary_light": "#B07583",
}
# Soft tints: (strong colour for text/dots, pastel fill)
TINTS = {
    "sage":   ("#4F6B44", "#E3EBDA"),   # first KPI card: kept green so it never looks like the peach Alerts card
    "peach":  ("#9A5230", "#F8E6D6"),
    "butter": ("#80650F", "#F7EDC9"),
    "rose":   ("#7E4E6E", "#EFE2EC"),   # plum, clearly apart from the burgundy
    "sky":    ("#3F6A80", "#DCEAF0"),
    "wine":   ("#6E2639", "#F2DFE3"),   # the burgundy itself
}
TINT_ORDER = ["sage", "peach", "butter", "sky", "rose"]

# Every alert category and review decision has one colour, used everywhere.
CATEGORY_STYLE = {
    "High risk": ("#9E3D0B", "#FFD3B3"),   # orange: stands out from the burgundy
    "Policy violation": ("#96531F", "#F8E5CF"),
    "Statistical anomaly": ("#7E6A1A", "#F6EDC6"),
    "Normal": ("#6B6B6B", "#ECECEC"),
}
STATUS_STYLE = {
    "Not reviewed": ("#6F6455", "#F0E9DD"),
    "Under investigation": ("#3F6A80", "#DCEAF0"),
    "Confirmed fraud": ("#9E3D0B", "#FFD3B3"),
    "False alarm": ("#4A6136", "#E3EBD6"),
}
CONFIDENCE_STYLE = {
    "High": ("#6E2639", "#F2DFE3"),
    "Medium": ("#80650F", "#F7EDC9"),
    "Low": ("#6F6455", "#F0E9DD"),
}

R_CARD, R_SOFT, R_PILL = "18px", "12px", "999px"
SHADOW = "0 2px 10px rgba(120, 95, 55, .07)"

# A soft wavy divider drawn as a tiny SVG (burgundy)
_WAVE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='8' "
         "viewBox='0 0 40 8'><path d='M0 4 Q10 0 20 4 T40 4' fill='none' stroke='%236E2639' "
         "stroke-opacity='.6' stroke-width='1.5'/></svg>\")")
# A small dotted pattern for the page-header corner
_DOTS = ("radial-gradient(circle, rgba(110,38,57,.25) 1.6px, transparent 1.8px)")


def _kpi_tints():
    """Each KPI card in a row gets its own gentle tint (by column position)."""
    rules = []
    for i, name in enumerate(TINT_ORDER[:4], 1):
        fg, bg = TINTS[name]
        rules.append(f'[data-testid="stColumn"]:nth-child({i}) .rl-kpi {{ background:{bg}; }}'
                     f'[data-testid="stColumn"]:nth-child({i}) .rl-kpi .rl-kpi-dot {{ background:{fg}; }}'
                     f'[data-testid="stColumn"]:nth-child({i}) .rl-kpi .rl-kpi-label {{ color:{fg}; }}')
    return "\n".join(rules)


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,650&family=Inter:wght@400;500;600&display=swap');

/* ---------- Type ---------- */
html, body, [class*="css"], .stMarkdown, .stText, p, label, input, textarea, button {{
    font-family: 'Inter', system-ui, sans-serif;
}}
h1, h2, h3, .rl-title {{ font-family: 'Fraunces', Georgia, serif !important; letter-spacing: -0.01em; }}
h1 {{ font-weight: 650 !important; color: {COLORS['primary']}; }}
h2, h3 {{ font-weight: 500 !important; color: {COLORS['text']}; }}
/* section headings get a little soft wave underneath */
[data-testid="stHeading"] h2::after, [data-testid="stHeading"] h3::after,
[data-testid="stMarkdownContainer"] h2::after, [data-testid="stMarkdownContainer"] h3::after {{
    content:""; display:block; width:80px; height:8px; margin-top:.35rem; background:{_WAVE} repeat-x;
}}
.rl-kpi-value, .rl-metric-v, .rl-row-side, [data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}

/* Hide Streamlit branding */
#MainMenu, footer, [data-testid="stDecoration"] {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 2rem; max-width: 1180px; }}

/* ---------- Sidebar: rounded pill for the current page ---------- */
[data-testid="stSidebar"] {{ background: {COLORS['surface2']}; border-right: none; }}
[data-testid="stSidebarNav"] a {{ border-radius: {R_PILL}; margin: 1px 0; }}
[data-testid="stSidebarNav"] a:hover {{ background: rgba(110, 38, 57, .08); }}
[data-testid="stSidebarNav"] a[aria-current="page"] {{ background: {COLORS['primary']}; box-shadow: 0 2px 0 {COLORS['primary_dark']}; }}
[data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: {COLORS['surface']} !important; font-weight: 600; }}
[data-testid="stSidebarNav"] a[aria-current="page"] svg {{ fill: {COLORS['surface']}; color: {COLORS['surface']}; }}
[data-testid="stSidebar"] [data-testid="stHeading"] h2::after, [data-testid="stSidebar"] [data-testid="stHeading"] h3::after {{ display:none; }}

/* ---------- Buttons: soft pills ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
    border-radius: {R_PILL}; font-weight: 600; padding: .5rem .7rem;
    border: 1.5px solid {COLORS['border']}; background: {COLORS['surface']}; color: {COLORS['text']};
    transition: all .15s ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {{
    border-color: {COLORS['primary']}; color: {COLORS['primary']}; background: {COLORS['primary_soft']};
}}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
    background: {COLORS['primary']}; color: #fff; border: 1.5px solid {COLORS['primary']};
    box-shadow: 0 3px 0 {COLORS['primary_dark']};
}}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {{
    background: {COLORS['primary_dark']}; color: #fff;
}}
.stButton > button[kind="primary"]:active {{ transform: translateY(2px); box-shadow: 0 1px 0 {COLORS['primary_dark']}; }}

/* ---------- Inputs, expanders, tables, messages ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"] > div, textarea {{ border-radius: {R_SOFT} !important; }}
[data-testid="stExpander"] details {{ border: 1px solid {COLORS['border']}; border-radius: {R_SOFT};
    background: {COLORS['surface']}; }}
[data-testid="stExpander"] summary:hover {{ color: {COLORS['primary']}; }}
[data-testid="stDataFrame"] {{ border: 1px solid {COLORS['border']}; border-top: 3px solid {COLORS['primary']};
    border-radius: {R_SOFT}; overflow: hidden; }}
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"] > div:focus-within, textarea:focus {{
    border-color: {COLORS['primary']} !important; box-shadow: 0 0 0 2px {COLORS['primary_soft']}; }}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{ outline: 2px solid {COLORS['primary']}; outline-offset: 2px; }}
[data-testid="stExpander"] details[open] summary {{ color: {COLORS['primary']}; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: {R_CARD}; }}
[data-testid="stAlertContainer"] {{ border-radius: {R_SOFT}; }}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {{ background: {COLORS['primary_soft']}; }}
[data-testid="stAlertContentSuccess"], [data-testid="stAlertContentSuccess"] p {{ color: {COLORS['primary_dark']}; }}

/* ---------- RiskLens components ---------- */
.rl-brand {{ display:flex; align-items:center; gap:.6rem; margin:.2rem 0 1.2rem; }}
.rl-brand-mark {{ width:38px; height:38px; border-radius:50%; background:{COLORS['primary']};
    display:flex; align-items:center; justify-content:center; }}
.rl-brand-name {{ font-family:'Fraunces',Georgia,serif; font-size:1.45rem; font-weight:650; color:{COLORS['text']}; line-height:1; }}
.rl-brand-tag {{ font-size:.72rem; color:{COLORS['muted']}; letter-spacing:.04em; text-transform:uppercase; margin-top:.2rem; }}

/* Page header: a soft tinted panel with a leaf blob and dots in the corner */
.rl-header {{ position:relative; overflow:hidden; margin-bottom:1.6rem; padding:1.4rem 1.6rem 1.3rem;
    background:{COLORS['surface']}; border-radius:{R_CARD}; box-shadow:{SHADOW}; }}
.rl-header::before {{ content:""; position:absolute; right:-40px; top:-50px; width:210px; height:170px;
    background:{COLORS['primary_soft']}; border-radius: 62% 38% 55% 45% / 55% 48% 52% 45%; }}
.rl-header::after {{ content:""; position:absolute; right:150px; top:18px; width:90px; height:54px;
    background-image:{_DOTS}; background-size:12px 12px; opacity:.9; }}
.rl-header > * {{ position:relative; z-index:1; }}
.rl-header-leaf {{ position:absolute; right:34px; top:24px; z-index:1; }}
.rl-eyebrow {{ display:inline-block; font-size:.72rem; font-weight:600; letter-spacing:.07em; text-transform:uppercase;
    color:{COLORS['primary']}; background:{COLORS['primary_soft']}; padding:.2rem .7rem; border-radius:{R_PILL}; }}
.rl-title {{ font-size:2.15rem; font-weight:650; color:{COLORS['primary']}; margin:.45rem 0 .3rem; line-height:1.15; }}
.rl-subtitle {{ color:{COLORS['muted']}; font-size:.97rem; max-width:720px; line-height:1.55; }}

/* Cards: soft and round */
.rl-card {{ background:{COLORS['surface']}; border:1px solid {COLORS['border']}; border-radius:{R_CARD};
    padding:1.1rem 1.25rem; box-shadow:{SHADOW}; margin-bottom:.8rem; }}
.rl-card + .rl-card {{ margin-top:.8rem; }}
.rl-card:not(.rl-kpi) {{ border-top:3px solid {COLORS['primary']}; }}
.rl-card-accent {{ border:1.5px solid {COLORS['primary']}; background:linear-gradient(180deg, {COLORS['primary_soft']} 0, {COLORS['primary_soft']} 6px, {COLORS['surface']} 6px); }}
.rl-card-title {{ font-weight:600; color:{COLORS['text']}; font-size:1rem; margin-bottom:.4rem; }}
.rl-card-text {{ color:{COLORS['muted']}; font-size:.9rem; line-height:1.55; }}

/* KPI cards: each one a different soft tint, with a small round dot */
.rl-kpi {{ border:none; border-top:none; background:{TINTS['sage'][1]}; }}
.rl-kpi-top {{ display:flex; align-items:center; gap:.45rem; }}
.rl-kpi-dot {{ width:10px; height:10px; border-radius:50%; background:{COLORS['primary']}; flex-shrink:0; }}
.rl-kpi-label {{ font-size:.74rem; color:{COLORS['primary']}; font-weight:600; text-transform:uppercase; letter-spacing:.06em; }}
.rl-kpi-value {{ font-family:'Fraunces',Georgia,serif; font-size:2.15rem; font-weight:650; color:{COLORS['text']};
    line-height:1.1; margin-top:.4rem; }}
.rl-kpi-note {{ font-size:.82rem; color:{COLORS['muted']}; margin-top:.25rem; }}
{_kpi_tints()}

/* Tags: soft pills */
.rl-badge {{ display:inline-block; padding:.2rem .7rem; border-radius:{R_PILL}; font-size:.76rem; font-weight:600;
    white-space:nowrap; margin-right:.3rem; }}
.rl-chip {{ display:inline-block; padding:.22rem .7rem; border-radius:{R_PILL}; font-size:.8rem; margin:0 .35rem .35rem 0;
    background:{TINTS['sky'][1]}; color:{TINTS['sky'][0]}; font-weight:500; }}

/* Steps: round coloured badges */
.rl-step {{ display:flex; align-items:center; gap:.75rem; margin:2rem 0 .8rem; }}
.rl-step-num {{ width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center;
    font-family:'Fraunces',Georgia,serif; font-weight:650; font-size:1rem; flex-shrink:0; }}
.rl-step-title {{ font-family:'Fraunces',Georgia,serif; font-size:1.3rem; font-weight:500; color:{COLORS['text']}; }}

/* Reasons: soft rounded notes with a coloured dot tag */
.rl-reason {{ border-radius:{R_SOFT}; padding:.7rem .95rem; margin-bottom:.55rem; font-size:.92rem; line-height:1.5;
    border-left:4px solid; }}
.rl-reason-tag {{ display:block; font-size:.7rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; margin-bottom:.15rem; }}

/* Rows with a soft rounded meter */
.rl-row {{ display:flex; justify-content:space-between; align-items:center; padding:.55rem 0;
    border-bottom:1px dashed {COLORS['border']}; font-size:.92rem; }}
.rl-row:last-child {{ border-bottom:none; }}
.rl-row-main {{ font-weight:600; color:{COLORS['text']}; }}
.rl-row-side {{ color:{COLORS['muted']}; font-size:.85rem; text-align:right; }}
.rl-meter {{ height:8px; border-radius:{R_PILL}; background:{COLORS['surface2']}; overflow:hidden; margin-top:.4rem; }}
.rl-meter > div {{ height:100%; border-radius:{R_PILL};
    background:linear-gradient(90deg, {COLORS['primary_light']}, {COLORS['primary']}); }}

.rl-metric-row {{ display:flex; gap:1.2rem; margin-top:.55rem; }}
.rl-metric {{ flex:1; }}
.rl-metric-v {{ font-family:'Fraunces',Georgia,serif; font-size:1.35rem; font-weight:650; color:{COLORS['text']}; }}
.rl-metric-l {{ font-size:.72rem; color:{COLORS['muted']}; text-transform:uppercase; letter-spacing:.05em; }}
.rl-best {{ border:2px solid {COLORS['primary']}; background:{COLORS['primary_soft']}; }}
.rl-note {{ font-size:.82rem; color:{COLORS['muted']}; margin-top:.6rem; }}
.rl-demo {{ background:{TINTS['peach'][1]}; color:{COLORS['text']}; border-radius:{R_SOFT};
    padding:.55rem .95rem; font-size:.88rem; margin-bottom:1rem; border-left:4px solid {TINTS['peach'][0]}; }}
</style>
"""

LOGO = """<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#FFFDF8" stroke-width="2.2"
stroke-linecap="round" stroke-linejoin="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>
<path d="M7.5 11.5l2 2 3.5-4"/></svg>"""

# A little burgundy lens (magnifying glass), same shape as the RiskLens logo (sits in the header corner)
LEAF = """<svg class="rl-header-leaf" width="46" height="46" viewBox="0 0 48 48" fill="none">
<circle cx="21" cy="21" r="12" fill="#FFFCF6" fill-opacity=".7" stroke="#6E2639" stroke-width="4"/>
<path d="M15.5 17.5a7 7 0 0 1 5-3.5" stroke="#B07583" stroke-width="2.5" stroke-linecap="round"/>
<path d="M30 30l9 9" stroke="#6E2639" stroke-width="5" stroke-linecap="round"/></svg>"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def brand():
    html(f"""<div class="rl-brand"><div class="rl-brand-mark">{LOGO}</div>
    <div><div class="rl-brand-name">RiskLens</div>
    <div class="rl-brand-tag">Operational fraud detection</div></div></div>""")


def header(title, subtitle="", eyebrow=""):
    html(f"""<div class="rl-header">{LEAF}{f'<div class="rl-eyebrow">{escape(eyebrow)}</div>' if eyebrow else ''}
    <div class="rl-title">{escape(title)}</div>
    {f'<div class="rl-subtitle">{subtitle}</div>' if subtitle else ''}</div>""")


def step(number, title):
    html(f"""<div class="rl-step"><div class="rl-step-num" style="color:{COLORS['surface']};background:{COLORS['primary']};
    box-shadow:0 2px 0 {COLORS['primary_dark']};">{number}</div>
    <div class="rl-step-title">{escape(title)}</div></div>""")


def badge(text, style_map=CATEGORY_STYLE):
    fg, bg = style_map.get(text, ("#555", "#eee"))
    return f'<span class="rl-badge" style="color:{fg};background:{bg};">{escape(str(text))}</span>'


def demo_notice(text_html):
    """A calm notice shown on every page of the online demo."""
    html(f'<div class="rl-demo">{text_html}</div>')


def kpi(label, value, note="", accent=False):
    html(f"""<div class="rl-card rl-kpi"><div class="rl-kpi-top"><span class="rl-kpi-dot"></span>
    <span class="rl-kpi-label">{escape(label)}</span></div>
    <div class="rl-kpi-value">{escape(str(value))}</div>
    {f'<div class="rl-kpi-note">{note}</div>' if note else ''}</div>""")


def card(title, body_html, accent=False, extra_class=""):
    html(f"""<div class="rl-card {'rl-card-accent' if accent else ''} {extra_class}">
    {f'<div class="rl-card-title">{title}</div>' if title else ''}<div class="rl-card-text">{body_html}</div></div>""")


def list_rows(rows):
    """rows = [(main, side, share 0..1 or None)] -> one card body with tidy rows."""
    out = []
    for main, side, share in rows:
        meter = f'<div class="rl-meter"><div style="width:{max(2, min(100, share * 100)):.0f}%"></div></div>' \
            if share is not None else ""
        out.append(f'<div class="rl-row"><div style="flex:1"><div class="rl-row-main">{main}</div>{meter}</div>'
                   f'<div class="rl-row-side" style="margin-left:1rem">{side}</div></div>')
    return "".join(out)


REASON_STYLE = {
    "Policy violation": ("#96531F", "#FBEBDD"),
    "Risk indicator": ("#8A6C14", "#FBF3D9"),
    "Indicator": ("#6E2639", "#F7ECEE"),
}


def reasons(explanation):
    """Turns '[Policy violation SAL-04] text' lines into coloured reason cards."""
    blocks = []
    for line in str(explanation or "").splitlines():
        tag, text = "Indicator", line
        if line.startswith("[") and "]" in line:
            tag_full, text = line[1:].split("]", 1)
            tag = next((k for k in REASON_STYLE if tag_full.startswith(k)), "Indicator")
            rule_id = tag_full[len(tag):].strip()
            tag_label = f"{tag} · {rule_id}" if rule_id else ("Model finding" if tag == "Indicator" else tag)
        else:
            tag_label = "Model finding"
        fg, bg = REASON_STYLE[tag]
        blocks.append(f'<div class="rl-reason" style="border-color:{fg};background:{bg};">'
                      f'<span class="rl-reason-tag" style="color:{fg};">{escape(tag_label)}</span>'
                      f'{escape(text.strip())}</div>')
    html("".join(blocks))
