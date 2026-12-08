"""app.py - SkillTrack: Student Skill & Progress Tracker (Streamlit interface).

Run with:  streamlit run app.py
All database work lives in database.py; this file only builds the screens.

Redesign notes
- Premium SaaS look: dark navy sidebar, lavender canvas, white cards, purple/blue accents.
- Every database call still goes through database.py (the file is unchanged).
- Anything a user types is escaped (html.escape) before it is placed inside custom HTML.
"""
import json
from datetime import date, datetime
from html import escape as esc

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import database as db

# ---------- Page setup ----------
st.set_page_config(page_title="SkillTrack", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")
db.init_db()  # creates the database and tables on first run

# ---------- Design tokens ----------
NAVY, PURPLE, BLUE = "#171B3B", "#7655E9", "#3978F6"
INK, SLATE, GRID = "#1E2347", "#5B6482", "#ECEEF8"
BLUE_PURPLE_PALETTE = [PURPLE, BLUE, "#A38BF2", "#6FA2F9", "#C9BDF7", "#A9C6FB"]
FONT_STACK = '"Inter", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif'
NEEDS_IMPROVEMENT_GAP = 2  # RULE: a skill needs improvement when target - current >= 2

# Priority colours: (text colour, soft background) for chips, and a chart colour.
PRIORITY_STYLE = {
    "High": ("#B42332", "#FDECEE"), "Medium": ("#9A5B00", "#FEF3E0"),
    "Low": ("#0B7A53", "#E3F6EE"), "Achieved": ("#5A3BC4", "#EFEBFD"),
}
PRIORITY_COLORS = {"High": "#E5484D", "Medium": "#F5A524", "Low": "#2FB380", "Achieved": PURPLE}
PRIORITY_ORDER = ["High", "Medium", "Low", "Achieved"]

# Score bands: (minimum %, label, text colour, soft background, chart colour)
GRADES = [
    (85, "Excellent", "#0B7A53", "#E3F6EE", "#2FB380"),
    (70, "Good", "#2457C5", "#E7EFFE", BLUE),
    (60, "Fair", "#9A5B00", "#FEF3E0", "#F5A524"),
    (0, "Needs work", "#B42332", "#FDECEE", "#E5484D"),
]
CATEGORY_STYLE = {
    "Programming": ("#5A3BC4", "#EFEBFD"), "Web Development": ("#2457C5", "#E7EFFE"),
    "Database": ("#0B7280", "#E0F4F6"), "AI/ML": ("#A12E7E", "#FBE8F4"), "Other": ("#475069", "#EEF0F6"),
}
CATEGORY_ICON = {"Programming": "💻", "Web Development": "🌐", "Database": "🗄️", "AI/ML": "🤖", "Other": "🧩"}
LEVEL_GUIDE = [("1 - 3", "Beginner", "You know the basics and need guidance."),
               ("4 - 6", "Intermediate", "You can build small things on your own."),
               ("7 - 8", "Advanced", "You work confidently and solve new problems."),
               ("9 - 10", "Expert", "You could teach it and handle complex work.")]

NAV = {  # page name -> sidebar icon
    "Dashboard": ":material/dashboard:", "Skills": ":material/psychology:",
    "Assessments": ":material/assignment:", "Analytics": ":material/trending_up:",
    "Recommendations": ":material/lightbulb:", "Data & Export": ":material/database:",
}

# ---------- Global styling ----------
CSS = """<style>
:root{--navy:#171B3B;--purple:#7655E9;--blue:#3978F6;--bg:#F7F8FC;--ink:#1E2347;--slate:#5B6482;--line:#E6E8F4;
--shadow:0 1px 2px rgba(23,27,59,.04),0 10px 28px rgba(23,27,59,.06);}
body .stApp, body .stApp button, body .stApp input, body .stApp textarea{font-family:"Inter","Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;}
.stApp{background:var(--bg);color:var(--ink);}
[data-testid="stHeader"]{background:transparent;}
footer{visibility:hidden;}
.block-container{padding-top:1.6rem;padding-bottom:3rem;max-width:1280px;}

/* ----- Sidebar ----- */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#171B3B 0%,#12163A 100%);border-right:0;}
[data-testid="stSidebar"] .stButton>button{justify-content:flex-start;text-align:left;gap:.6rem;background:transparent;border:0;color:#C5CAEB;
padding:.62rem .85rem;border-radius:12px;font-weight:550;box-shadow:none;}
[data-testid="stSidebar"] .stButton>button:hover{background:rgba(255,255,255,.08);color:#fff;}
[data-testid="stSidebar"] .stButton>button[kind="primary"],[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"]{
background:linear-gradient(135deg,#7655E9,#5F5CF0);color:#fff;box-shadow:0 8px 18px rgba(118,85,233,.38);}
[data-testid="stSidebar"] .stButton>button p{color:inherit;}
[data-testid="stSidebar"] label p{color:#AEB4DC;}
[data-testid="stSidebar"] [data-baseweb="input"],[data-testid="stSidebar"] [data-baseweb="base-input"]{background:rgba(255,255,255,.07);border-radius:10px;}
[data-testid="stSidebar"] [data-baseweb="input"]{border:1px solid rgba(255,255,255,.16);}
[data-testid="stSidebar"] input{color:#fff;-webkit-text-fill-color:#fff;}
[data-testid="stSidebar"] input::placeholder{color:#8A91C4;-webkit-text-fill-color:#8A91C4;}
.brand{display:flex;align-items:center;gap:12px;padding:4px 4px 16px;}
.brand-logo{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#7655E9,#3978F6);display:flex;align-items:center;
justify-content:center;font-size:22px;box-shadow:0 8px 18px rgba(118,85,233,.5);}
.brand-name{color:#fff;font-size:1.28rem;font-weight:750;letter-spacing:-.02em;line-height:1.1;}
.brand-tag{color:#9AA1D0;font-size:.76rem;margin-top:2px;}
.nav-label{color:#8A91C4;font-size:.8rem;font-weight:600;padding:8px 6px 6px;}
.side-card{margin-top:18px;padding:14px 14px 12px;border-radius:14px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);}
.side-card-top{display:flex;justify-content:space-between;color:#C5CAEB;font-size:.84rem;margin-bottom:10px;}
.side-card-top b{color:#fff;}
.side-card-sub{color:#9AA1D0;font-size:.78rem;margin-top:8px;}

/* ----- Buttons, inputs, forms ----- */
.stApp button[kind="primary"],.stApp button[kind="primaryFormSubmit"],.stApp button[data-testid="stBaseButton-primary"],
.stApp button[data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(135deg,#7655E9,#5F5CF0);border:0;color:#fff;
border-radius:10px;font-weight:600;box-shadow:0 6px 14px rgba(118,85,233,.28);}
.stApp button[kind="primary"]:hover,.stApp button[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.07);color:#fff;}
[data-testid="stMain"] button[kind="secondary"],[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]{background:#fff;
border:1px solid #D9DDF0;color:var(--navy);border-radius:10px;font-weight:600;}
[data-testid="stMain"] button[kind="secondary"]:hover:not(:disabled),[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover:not(:disabled){
border-color:var(--purple);color:var(--purple);}
.stApp button:disabled{opacity:.5;}
.stApp button:focus-visible{outline:3px solid rgba(57,120,246,.55);outline-offset:2px;}
[class*="st-key-delete_"] button{background:#FDECEE!important;color:#B42332!important;border:1px solid #F6C6CC!important;}
[class*="st-key-delete_"] button:hover:not(:disabled){background:#FADADD!important;}
[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:1.4rem;box-shadow:var(--shadow);}
[data-testid="stMain"] [data-baseweb="input"],[data-testid="stMain"] [data-baseweb="select"]>div{border-radius:10px;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--shadow);}
[data-testid="stAlert"]{border-radius:12px;}

/* ----- Panels (Streamlit containers given a key that starts with "panel_") ----- */
[class*="st-key-panel_"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:1.15rem 1.25rem;box-shadow:var(--shadow);}
[class*="st-key-panel_danger"]{background:#FFFBFB;border-color:#F6C6CC;}
[class*="st-key-panel_reco_high"]{border-left:5px solid #E5484D;}
[class*="st-key-panel_reco_medium"]{border-left:5px solid #F5A524;}
[class*="st-key-panel_reco_low"]{border-left:5px solid #2FB380;}
[class*="st-key-panel_reco_achieved"]{border-left:5px solid #7655E9;}
.panel-title{color:var(--navy);font-size:1.05rem;font-weight:700;letter-spacing:-.01em;}
.panel-sub{color:var(--slate);font-size:.84rem;margin:2px 0 8px;}

/* ----- Page header and hero ----- */
.page-head{display:flex;align-items:center;gap:14px;margin:0 0 1.1rem;}
.page-icon{width:48px;height:48px;border-radius:14px;background:linear-gradient(135deg,rgba(118,85,233,.16),rgba(57,120,246,.16));
display:flex;align-items:center;justify-content:center;font-size:24px;flex:none;}
.page-title{color:var(--navy);font-size:1.7rem;font-weight:750;letter-spacing:-.02em;line-height:1.15;}
.page-sub{color:var(--slate);font-size:.95rem;margin-top:3px;}
.hero{display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap;padding:30px 34px;border-radius:20px;color:#fff;
background:radial-gradient(800px 280px at 100% 0%,rgba(57,120,246,.55),transparent 62%),linear-gradient(120deg,#171B3B 0%,#27236B 58%,#6A4DDB 130%);
box-shadow:0 18px 40px rgba(23,27,59,.22);margin-bottom:1.1rem;}
.hero-title{color:#fff;font-size:2rem;font-weight:760;letter-spacing:-.025em;line-height:1.15;}
.hero-text{color:#D3D7F6;margin-top:8px;max-width:540px;line-height:1.6;font-size:.98rem;}
.ring{width:118px;height:118px;border-radius:50%;display:grid;place-items:center;flex:none;}
.ring-in{width:92px;height:92px;border-radius:50%;background:#232470;display:flex;flex-direction:column;align-items:center;justify-content:center;}
.ring-num{color:#fff;font-size:1.45rem;font-weight:760;line-height:1.1;}
.ring-cap{color:#B9BEEA;font-size:.74rem;}

/* ----- Metric cards and stat strip ----- */
.metric{display:flex;gap:14px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 18px;box-shadow:var(--shadow);}
.metric-icon{width:46px;height:46px;border-radius:13px;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none;}
.metric-label{color:var(--slate);font-size:.86rem;font-weight:550;}
.metric-value{color:var(--navy);font-size:1.85rem;font-weight:760;letter-spacing:-.02em;line-height:1.15;}
.metric-sub{color:var(--slate);font-size:.78rem;margin-top:2px;}
.metric-sub.good{color:#0B7A53;} .metric-sub.warn{color:#9A5B00;}
.strip{display:flex;flex-wrap:wrap;background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);margin:0 0 1rem;}
.strip-item{flex:1 1 140px;padding:14px 20px;border-right:1px solid var(--line);}
.strip-item:last-child{border-right:0;}
.strip-value{color:var(--navy);font-size:1.35rem;font-weight:740;letter-spacing:-.01em;}
.strip-label{color:var(--slate);font-size:.8rem;}

/* ----- Chips, bars ----- */
.chip{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;font-size:.74rem;font-weight:650;white-space:nowrap;}
.bar{height:9px;border-radius:999px;background:#ECEEF8;overflow:hidden;}
.bar.sm{height:6px;}
.bar>span{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#7655E9,#3978F6);}
.bar.on-dark{background:rgba(255,255,255,.14);}
.lvl{position:relative;height:10px;border-radius:999px;background:#ECEEF8;margin:14px 0 10px;}
.lvl .tgt,.lvl .cur{position:absolute;left:0;top:0;height:100%;border-radius:999px;}
.lvl .tgt{background:#DAD3FA;}
.lvl .cur{background:linear-gradient(90deg,#7655E9,#3978F6);}
.lvl .mark{position:absolute;top:-4px;width:3px;height:18px;border-radius:2px;background:var(--navy);}

/* ----- Skill cards ----- */
.sk-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;}
.sk-name{color:var(--navy);font-size:1.12rem;font-weight:720;letter-spacing:-.01em;margin-top:12px;}
.sk-levels{display:flex;justify-content:space-between;align-items:baseline;margin-top:6px;}
.sk-big{color:var(--navy);font-size:1.75rem;font-weight:760;}
.sk-unit{color:var(--slate);font-size:.82rem;}
.sk-target{color:var(--purple);font-size:.88rem;font-weight:650;}
.sk-foot{display:flex;justify-content:space-between;color:var(--slate);font-size:.8rem;margin-bottom:6px;}

/* ----- List rows (recent activity, assessments, improvement list) ----- */
.row{display:flex;align-items:center;gap:12px;padding:11px 0;border-bottom:1px solid #F0F1F8;}
.row:last-child{border-bottom:0;}
.row-icon{width:38px;height:38px;border-radius:11px;background:#F1EEFD;display:flex;align-items:center;justify-content:center;font-size:18px;flex:none;}
.row-main{flex:1;min-width:0;}
.row-title{color:var(--navy);font-weight:650;font-size:.94rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.row-sub{color:var(--slate);font-size:.8rem;margin-top:2px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;}
.row-end{width:112px;flex:none;text-align:right;}
.row-meta{color:var(--slate);font-size:.78rem;margin-bottom:5px;}
.score{min-width:62px;text-align:center;padding:8px 10px;border-radius:12px;font-weight:760;font-size:.98rem;flex:none;}
.arow{display:flex;align-items:center;gap:14px;padding:13px 0;border-bottom:1px solid #F0F1F8;}
.arow:last-child{border-bottom:0;}
.arow-mid{width:190px;flex:none;}
.insight{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-bottom:1px solid #F0F1F8;}
.insight:last-child{border-bottom:0;}
.insight-icon{width:34px;height:34px;border-radius:10px;background:#EAF1FE;display:flex;align-items:center;justify-content:center;flex:none;}
.insight-label{color:var(--slate);font-size:.78rem;}
.insight-text{color:var(--navy);font-weight:650;font-size:.92rem;}

/* ----- Recommendation cards ----- */
.reco-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;}
.reco-name{color:var(--navy);font-size:1.12rem;font-weight:730;letter-spacing:-.01em;margin-bottom:6px;}
.reco-prog{margin:14px 0 8px;}
.reco-prog-label{display:flex;justify-content:space-between;color:var(--slate);font-size:.82rem;margin-bottom:6px;}
.reco-gap{color:var(--ink);font-size:.9rem;margin-bottom:10px;}
.tip{background:#F6F4FE;border-radius:12px;padding:12px 14px;color:var(--ink);font-size:.88rem;line-height:1.55;}
.tip-title{color:#5A3BC4;font-weight:700;font-size:.82rem;margin-bottom:3px;}
.reco-next{color:var(--slate);font-size:.82rem;margin-top:10px;}
.note{display:flex;gap:12px;align-items:flex-start;border-radius:14px;padding:14px 16px;margin:8px 0;font-size:.92rem;line-height:1.5;}
.note.warn{background:#FEF3E0;color:#7A4800;border:1px solid #F8DDA8;}

/* ----- Empty state, download cards, guides ----- */
.empty{text-align:center;padding:30px 12px;}
.empty-icon{font-size:34px;}
.empty-title{color:var(--navy);font-weight:700;font-size:1.05rem;margin-top:6px;}
.empty-text{color:var(--slate);font-size:.9rem;margin:4px auto 0;max-width:420px;}
.dl-icon{width:48px;height:48px;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:24px;margin-bottom:12px;}
.dl-title{color:var(--navy);font-weight:720;font-size:1.05rem;}
.dl-text{color:var(--slate);font-size:.86rem;margin:4px 0 12px;line-height:1.5;}
.guide-row{display:flex;gap:12px;padding:8px 0;border-bottom:1px solid #F0F1F8;font-size:.86rem;}
.guide-row:last-child{border-bottom:0;}
.guide-key{color:var(--purple);font-weight:700;min-width:48px;}
.guide-body{color:var(--slate);}
.guide-body b{color:var(--navy);}

@media (max-width:640px){
.hero{padding:22px;} .hero-title{font-size:1.5rem;} .ring{display:none;} .metric-value{font-size:1.5rem;}
.arow{flex-wrap:wrap;} .arow-mid{width:100%;} .page-title{font-size:1.4rem;} .row-end{width:84px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;}}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------- Small HTML helpers ----------
def html(markup):
    """Render custom HTML. Lines are joined so Markdown never mistakes indentation for a code block."""
    st.markdown(" ".join(line.strip() for line in markup.strip().splitlines()), unsafe_allow_html=True)


def panel(name):
    """A white rounded card. Everything written inside the `with` block lands in the card."""
    return st.container(key=f"panel_{name}")


def panel_header(title, sub=""):
    sub_html = f'<div class="panel-sub">{esc(sub)}</div>' if sub else ""
    html(f'<div class="panel-title" role="heading" aria-level="3">{esc(title)}</div>{sub_html}')


def page_header(title, subtitle, icon):
    html(f"""<div class="page-head"><div class="page-icon" aria-hidden="true">{icon}</div>
    <div><div class="page-title" role="heading" aria-level="1">{esc(title)}</div>
    <div class="page-sub">{esc(subtitle)}</div></div></div>""")
    show_flash()


def chip(text, fg, bg, prefix=""):
    return f'<span class="chip" style="color:{fg};background:{bg}">{prefix}{esc(text)}</span>'


def category_chip(category):
    fg, bg = CATEGORY_STYLE.get(category, CATEGORY_STYLE["Other"])
    return chip(category, fg, bg, f'<span aria-hidden="true">{CATEGORY_ICON.get(category, "🧩")}</span>')


def priority_chip(priority):
    fg, bg = PRIORITY_STYLE[priority]
    text = "Target reached" if priority == "Achieved" else f"{priority} priority"
    return chip(text, fg, bg, '<span aria-hidden="true">●</span>')


def grade(pct):
    """Return (label, text colour, soft background, chart colour) for a percentage score."""
    for minimum, label, fg, bg, chart in GRADES:
        if pct >= minimum:
            return label, fg, bg, chart
    return GRADES[-1][1:]


def parse_date(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return date.today()


def fmt_date(value):
    d = parse_date(value)
    return f"{d.day} {d:%b %Y}"


def days_ago_text(value):
    n = (date.today() - parse_date(value)).days
    return "today" if n <= 0 else "yesterday" if n == 1 else f"{n} days ago"


def card(label, value, icon, sub="", purple=False, tone=""):
    """Draw one metric card."""
    tint = "rgba(118,85,233,.14)" if purple else "rgba(57,120,246,.14)"
    html(f"""<div class="metric"><div class="metric-icon" style="background:{tint}" aria-hidden="true">{icon}</div>
    <div><div class="metric-label">{esc(label)}</div><div class="metric-value">{value}</div>
    <div class="metric-sub {tone}">{sub}</div></div></div>""")


def stat_strip(items):
    """A slim white bar with several small statistics. Values may contain pre-escaped HTML."""
    cells = "".join(f'<div class="strip-item"><div class="strip-value">{value}</div>'
                    f'<div class="strip-label">{esc(label)}</div></div>' for label, value in items)
    html(f'<div class="strip">{cells}</div>')


def flash(message, kind="success"):
    """Remember a message so it shows after the page reloads."""
    st.session_state["flash"] = (kind, message)


def show_flash():
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(st, kind)(message)


def empty_hint(what):
    html(f"""<div class="empty"><div class="empty-icon" aria-hidden="true">🌱</div>
    <div class="empty-title">No {esc(what)} yet</div>
    <div class="empty-text">Add one on its page, or load demo data from the Data &amp; Export page.</div></div>""")


def go(page, view_key=None, view=None):
    """Navigation callback: switch page (and optionally the view inside it)."""
    st.session_state["page"] = page
    if view_key:
        st.session_state[view_key + "_next"] = view


def queue_view(view_key, view):
    """Ask a page to switch to another view on the next run (used after saving a form)."""
    st.session_state[view_key + "_next"] = view


def sub_nav(key, options):
    """Pill-style view switcher that can be changed from code (replaces st.tabs)."""
    queued = st.session_state.pop(key + "_next", None)
    if queued in options:
        st.session_state[key] = queued
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]
    st.segmented_control("View", options, key=key, label_visibility="collapsed")
    return st.session_state.get(key) or options[0]


# ---------- Data helpers ----------
def with_gap(skills):
    """Add gap, progress % and priority columns to the skills table."""
    df = skills.copy()
    df["gap"] = df["target_level"] - df["current_level"]
    df["progress_pct"] = (df["current_level"] / df["target_level"] * 100).round(0)
    df["priority"] = pd.cut(df["gap"], bins=[-1, 0, 1, 3, 99], labels=["Achieved", "Low", "Medium", "High"]).astype(str)
    return df


def overall_progress(skills):
    """Total current levels divided by total target levels, as a percentage."""
    if skills.empty:
        return 0.0
    return round(skills["current_level"].sum() / skills["target_level"].sum() * 100, 1)


def level_up(skill_id):
    """Button callback: raise a skill's current level by one (never above its target)."""
    skills = db.get_skills()
    match = skills[skills["id"] == skill_id]
    if match.empty:
        return
    r = match.iloc[0]
    cur, tgt = int(r["current_level"]), int(r["target_level"])
    if cur >= tgt:
        flash(f"'{r['name']}' has already reached its target.", "info")
        return
    try:
        db.update_skill(skill_id, r["name"], r["category"], cur + 1, tgt)
        flash(f"'{r['name']}' is now level {cur + 1}.")
    except ValueError as e:
        flash(str(e), "error")


# ---------- Charts ----------
def style_chart(fig, height=340):
    """Apply one consistent look to every Plotly chart."""
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), colorway=BLUE_PURPLE_PALETTE,
        font=dict(family=FONT_STACK, color=SLATE, size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor=NAVY, font=dict(color="white", family=FONT_STACK), bordercolor=NAVY),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title_text=""),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=SLATE), title_font=dict(color=SLATE))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont=dict(color=SLATE), title_font=dict(color=SLATE))
    return fig


def show_chart(fig, key, height=340):
    st.plotly_chart(style_chart(fig, height), width="stretch", key=key, config={"displayModeBar": False})


def progress_bar_chart(skills_gap):
    data = skills_gap.sort_values("progress_pct")
    fig = px.bar(data, x="progress_pct", y="name", orientation="h", color="priority",
                 color_discrete_map=PRIORITY_COLORS, category_orders={"priority": PRIORITY_ORDER},
                 labels={"progress_pct": "Progress (%)", "name": "", "priority": "Priority"},
                 hover_data={"current_level": True, "target_level": True, "priority": False, "progress_pct": ":.0f"})
    fig.update_traces(texttemplate="%{x:.0f}%", textposition="outside", cliponaxis=False)
    fig.update_xaxes(range=[0, 115], tickvals=[0, 25, 50, 75, 100], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_layout(bargap=0.35)
    return fig


def category_chart(skills):
    """Radar chart of average levels per category (falls back to bars with fewer than 3 categories)."""
    by_cat = skills.groupby("category")[["current_level", "target_level"]].mean().round(1).reset_index()
    cats = by_cat["category"].tolist()
    if len(cats) < 3:
        long = by_cat.melt(id_vars="category", var_name="Level type", value_name="Average level")
        long["Level type"] = long["Level type"].map({"current_level": "Current", "target_level": "Target"})
        fig = px.bar(long, x="category", y="Average level", color="Level type", barmode="group",
                     color_discrete_map={"Current": BLUE, "Target": PURPLE}, labels={"category": ""})
        fig.update_yaxes(range=[0, db.MAX_LEVEL])
        return fig
    fig = go.Figure()
    for column, label, color, fill in [("target_level", "Target", PURPLE, "rgba(118,85,233,.12)"),
                                       ("current_level", "Current", BLUE, "rgba(57,120,246,.28)")]:
        values = by_cat[column].tolist()
        fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=cats + cats[:1], name=label, fill="toself",
                                      fillcolor=fill, line=dict(color=color, width=2.5),
                                      hovertemplate="%{theta}: %{r}<extra>" + label + "</extra>"))
    fig.update_layout(polar=dict(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(range=[0, db.MAX_LEVEL], tickvals=[2, 4, 6, 8, 10], gridcolor=GRID, linecolor=GRID, tickfont=dict(size=10)),
        angularaxis=dict(gridcolor=GRID, linecolor=GRID)))
    return fig


# ---------- Reusable HTML blocks ----------
def skill_card_html(r):
    cur, tgt = int(r.current_level), int(r.target_level)
    pct = int(round(cur / tgt * 100))
    togo = "Target reached" if r.gap <= 0 else f"{int(r.gap)} level{'s' if r.gap != 1 else ''} to go"
    cur_w, tgt_w = cur / db.MAX_LEVEL * 100, tgt / db.MAX_LEVEL * 100
    return f"""<div class="sk-top">{category_chip(r.category)}{priority_chip(r.priority)}</div>
    <div class="sk-name">{esc(r.name)}</div>
    <div class="sk-levels"><div><span class="sk-big">{cur}</span><span class="sk-unit"> of {db.MAX_LEVEL} now</span></div>
    <div class="sk-target">Target {tgt}</div></div>
    <div class="lvl" role="img" aria-label="Current level {cur}, target level {tgt}, out of {db.MAX_LEVEL}">
    <div class="tgt" style="width:{tgt_w}%"></div><div class="cur" style="width:{cur_w}%"></div>
    <div class="mark" style="left:calc({tgt_w}% - 2px)"></div></div>
    <div class="sk-foot"><span>{togo}</span><span>{pct}% of target</span></div>"""


def skill_row_html(r):
    cur, tgt = int(r.current_level), int(r.target_level)
    pct = min(cur / tgt * 100, 100)
    icon = CATEGORY_ICON.get(r.category, "🧩")
    return f"""<div class="row"><div class="row-icon" aria-hidden="true">{icon}</div>
    <div class="row-main"><div class="row-title">{esc(r.name)}</div><div class="row-sub">{esc(r.category)}</div></div>
    <div class="row-end"><div class="row-meta">Level {cur} of {tgt}</div><div class="bar sm"><span style="width:{pct}%"></span></div></div></div>"""


def assessment_row_html(r):
    label, fg, bg, _ = grade(r.percentage)
    return f"""<div class="arow"><div class="score" style="color:{fg};background:{bg}">{r.percentage:.0f}%</div>
    <div class="row-main"><div class="row-title">{esc(r.name)}</div>
    <div class="row-sub">{chip(r.subject, '#475069', '#EEF0F6')}<span>{fmt_date(r.taken_on)}</span></div></div>
    <div class="arow-mid"><div class="row-meta">{r.score:g} / {r.max_marks:g} marks</div>
    <div class="bar sm"><span style="width:{min(r.percentage, 100)}%;background:{fg}"></span></div></div>
    {chip(label, fg, bg)}</div>"""


def compact_assessment_row_html(r):
    label, fg, bg, _ = grade(r.percentage)
    return f"""<div class="row"><div class="score" style="color:{fg};background:{bg};min-width:56px">{r.percentage:.0f}%</div>
    <div class="row-main"><div class="row-title">{esc(r.name)}</div>
    <div class="row-sub">{esc(r.subject)}<span>{fmt_date(r.taken_on)}</span></div></div></div>"""


def insight_html(icon, label, text):
    return (f'<div class="insight"><div class="insight-icon" aria-hidden="true">{icon}</div>'
            f'<div><div class="insight-label">{esc(label)}</div><div class="insight-text">{text}</div></div></div>')


# ---------- Forms ----------
def skill_form(key, defaults=None):
    """Reusable skill form. Returns (submitted, values)."""
    d = defaults or {"name": "", "category": db.CATEGORIES[0], "current_level": 1, "target_level": 5}
    with st.form(key):
        c1, c2 = st.columns(2)
        name = c1.text_input("Skill name", value=d["name"], placeholder="e.g. Python")
        category = c2.selectbox("Category", db.CATEGORIES, index=db.CATEGORIES.index(d["category"]))
        cur = c1.slider("Current level", 1, db.MAX_LEVEL, int(d["current_level"]))
        tgt = c2.slider("Target level", 1, db.MAX_LEVEL, int(d["target_level"]))
        submitted = st.form_submit_button("Save skill", type="primary")
    return submitted, (name, category, cur, tgt)


def assessment_form(key, d=None):
    d = d or {"name": "", "subject": "", "score": 0.0, "max_marks": 100.0, "taken_on": date.today()}
    with st.form(key):
        c1, c2 = st.columns(2)
        name = c1.text_input("Assessment name", value=d["name"], placeholder="e.g. Python Quiz 1")
        subject = c2.text_input("Subject", value=d["subject"], placeholder="e.g. Python")
        score = c1.number_input("Score", min_value=0.0, value=float(d["score"]), step=1.0)
        mx = c2.number_input("Maximum marks", min_value=1.0, value=float(d["max_marks"]), step=1.0)
        taken = st.date_input("Assessment date", value=d["taken_on"])
        submitted = st.form_submit_button("Save assessment", type="primary")
    return submitted, (name, subject, score, mx, taken)


def level_guide_panel():
    with panel("level_guide"):
        panel_header("How to rate yourself", f"Levels run from 1 to {db.MAX_LEVEL}.")
        rows = "".join(f'<div class="guide-row"><div class="guide-key">{k}</div>'
                       f'<div class="guide-body"><b>{t}</b><br>{esc(b)}</div></div>' for k, t, b in LEVEL_GUIDE)
        html(rows)


def grade_guide_panel():
    with panel("grade_guide"):
        panel_header("How scores are labelled", "Based on the percentage you scored.")
        ranges = ["85% and above", "70% to 84%", "60% to 69%", "Below 60%"]
        rows = "".join(f'<div class="guide-row"><div class="guide-key" style="min-width:110px">{chip(g[1], g[2], g[3])}</div>'
                       f'<div class="guide-body">{rng}</div></div>' for g, rng in zip(GRADES, ranges))
        html(rows)


# ---------- Pages ----------
def page_dashboard():
    skills, assessments = db.get_skills(), db.get_assessments()
    gap_df = with_gap(skills)
    avg = round(assessments["percentage"].mean(), 1) if not assessments.empty else 0
    overall = overall_progress(skills)
    achieved = int((gap_df["gap"] <= 0).sum()) if not skills.empty else 0
    needs = int((gap_df["gap"] >= NEEDS_IMPROVEMENT_GAP).sum()) if not skills.empty else 0

    hour = datetime.now().hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    who = st.session_state.get("user_name", "").strip()
    title = f"{greet}, {esc(who)}" if who else greet
    if skills.empty:
        message = "Add your first skills and assessments to start building a picture of your progress."
    else:
        message = (f"You are {overall:g}% of the way to your targets across {len(skills)} skills. "
                   f"{achieved} {'has' if achieved == 1 else 'have'} reached the target already.")
    html(f"""<div class="hero"><div><div class="hero-title" role="heading" aria-level="1">{title}</div>
    <div class="hero-text">{esc(message)}</div></div>
    <div class="ring" role="img" aria-label="Overall progress {overall:g} percent"
    style="background:conic-gradient(#fff {min(overall, 100)}%, rgba(255,255,255,.2) 0)">
    <div class="ring-in"><div class="ring-num">{overall:g}%</div><div class="ring-cap">overall</div></div></div></div>""")
    show_flash()

    q1, q2, q3, _ = st.columns([1, 1, 1.2, 2])
    q1.button("Add skill", icon=":material/add:", width="stretch", on_click=go, args=("Skills", "skills_view", "Add skill"), key="qa_skill")
    q2.button("Log assessment", icon=":material/edit_note:", width="stretch", on_click=go,
              args=("Assessments", "assess_view", "Add assessment"), key="qa_assess")
    q3.button("See recommendations", icon=":material/lightbulb:", width="stretch", on_click=go, args=("Recommendations",), key="qa_reco")
    st.write("")

    last_assessment = f"Last one {days_ago_text(assessments['taken_on'].max())}" if not assessments.empty else "None logged yet"
    avg_grade = grade(avg)[0] if not assessments.empty else "No scores yet"
    c1, c2, c3, c4 = st.columns(4)
    with c1: card("Skills tracked", len(skills), "🧠", f"{achieved} at target" if len(skills) else "Add your first skill")
    with c2: card("Assessments done", len(assessments), "📝", last_assessment, True)
    with c3: card("Average score", f"{avg}%", "🎯", avg_grade, tone="good" if avg >= 70 else "")
    with c4: card("Overall progress", f"{overall:g}%", "🚀", f"{needs} need improvement" if needs else "On track", True,
                  "warn" if needs else "good")
    st.write("")

    if skills.empty and assessments.empty:
        with panel("dash_empty"):
            empty_hint("data")
            _, mid, _ = st.columns([1, 1, 1])
            if mid.button("Load demo data", icon=":material/auto_awesome:", width="stretch", key="dash_demo", type="primary"):
                db.load_demo_data()
                flash("Demo data loaded.")
                st.rerun()
        return

    left, right = st.columns([7, 5])
    with left, panel("dash_progress"):
        panel_header("Skill progress", "How close each skill is to its target. Bars show current level as a share of target.")
        if skills.empty:
            empty_hint("skills")
        else:
            show_chart(progress_bar_chart(gap_df), "dash_progress_chart", max(340, 34 * len(skills) + 70))
    with right, panel("dash_profile"):
        panel_header("Skill profile", "Average current and target level by category.")
        if skills.empty:
            empty_hint("skills")
        else:
            show_chart(category_chart(skills), "dash_profile_chart", max(340, 34 * len(skills) + 70))
    st.write("")

    a, b, c = st.columns(3)
    with a, panel("dash_recent_skills"):
        panel_header("Recently added skills")
        if skills.empty:
            empty_hint("skills")
        else:
            html("".join(skill_row_html(r) for r in skills.head(5).itertuples()))
    with b, panel("dash_recent_assessments"):
        panel_header("Recent assessments")
        if assessments.empty:
            empty_hint("assessments")
        else:
            html("".join(compact_assessment_row_html(r) for r in assessments.head(5).itertuples()))
    with c, panel("dash_insights"):
        panel_header("Insights", "Simple observations from your data.")
        items = []
        if not skills.empty:
            focus = gap_df.sort_values("gap", ascending=False).iloc[0]
            if focus["gap"] > 0:
                items.append(insight_html("🎯", "Focus next", f"{esc(focus['name'])} ({int(focus['gap'])} levels to go)"))
            top = skills.sort_values("current_level", ascending=False).iloc[0]
            items.append(insight_html("💪", "Strongest skill", f"{esc(top['name'])} (level {int(top['current_level'])})"))
            items.append(insight_html("🏁", "Targets reached", f"{achieved} of {len(skills)} skills"))
        if not assessments.empty:
            subj = assessments.groupby("subject")["percentage"].mean().sort_values(ascending=False)
            items.append(insight_html("📈", "Best subject", f"{esc(subj.index[0])} ({subj.iloc[0]:.0f}% average)"))
        if items:
            html("".join(items))
        else:
            empty_hint("data")


def page_skills():
    page_header("Skills", "Track how strong each skill is today and where you want it to be.", "🧠")
    skills = db.get_skills()
    view = sub_nav("skills_view", ["All skills", "Add skill", "Edit or delete"])

    if view == "All skills":
        if skills.empty:
            with panel("skills_empty"):
                empty_hint("skills")
            return
        data = with_gap(skills)
        stat_strip([("Skills tracked", len(data)), ("Targets reached", int((data["gap"] <= 0).sum())),
                    ("Need improvement", int((data["gap"] >= NEEDS_IMPROVEMENT_GAP).sum())),
                    ("Average level", f"{data['current_level'].mean():.1f}")])
        f1, f2, f3, f4 = st.columns([2.2, 1.4, 1.4, 1.2])
        text = f1.text_input("Search skills", placeholder="Search skills", label_visibility="collapsed", key="skill_q")
        cat = f2.selectbox("Category filter", ["All categories"] + db.CATEGORIES, label_visibility="collapsed", key="skill_cat")
        sort = f3.selectbox("Sort skills", ["Newest first", "Name A to Z", "Biggest gap", "Highest progress"],
                            label_visibility="collapsed", key="skill_sort")
        layout = f4.segmented_control("Layout", ["Cards", "Table"], default="Cards", key="skill_layout",
                                      label_visibility="collapsed") or "Cards"
        if text.strip():
            data = data[data["name"].str.contains(text.strip(), case=False, regex=False)]
        if cat != "All categories":
            data = data[data["category"] == cat]
        if sort == "Name A to Z":
            data = data.sort_values("name", key=lambda s: s.str.lower())
        elif sort == "Biggest gap":
            data = data.sort_values("gap", ascending=False)
        elif sort == "Highest progress":
            data = data.sort_values("progress_pct", ascending=False)
        if data.empty:
            with panel("skills_nomatch"):
                html('<div class="empty"><div class="empty-icon" aria-hidden="true">🔍</div>'
                     '<div class="empty-title">No skills match</div>'
                     '<div class="empty-text">Try a different search or choose All categories.</div></div>')
            return
        if layout == "Table":
            st.dataframe(
                data[["id", "name", "category", "current_level", "target_level", "progress_pct", "priority", "created_at"]],
                hide_index=True, width="stretch",
                column_config={"id": "ID", "name": "Skill", "category": "Category",
                               "current_level": st.column_config.NumberColumn("Current", format="%d"),
                               "target_level": st.column_config.NumberColumn("Target", format="%d"),
                               "progress_pct": st.column_config.ProgressColumn("Progress to target", min_value=0, max_value=100, format="%d%%"),
                               "priority": "Priority", "created_at": "Added"})
            return
        rows = list(data.itertuples())
        for i in range(0, len(rows), 3):
            cols = st.columns(3)
            for col, r in zip(cols, rows[i:i + 3]):
                with col, panel(f"skill_{r.id}"):
                    html(skill_card_html(r))
                    st.button("Level up +1", key=f"lvl_{r.id}", icon=":material/trending_up:", width="stretch",
                              disabled=r.gap <= 0, on_click=level_up, args=(int(r.id),),
                              help="Raise the current level by one" if r.gap > 0 else "Target already reached")

    elif view == "Add skill":
        form_col, guide_col = st.columns([3, 2])
        with form_col:
            submitted, v = skill_form("add_skill")
            if submitted:
                try:
                    db.add_skill(*v)
                    flash(f"Added skill '{v[0].strip()}'.")
                    queue_view("skills_view", "All skills")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with guide_col:
            level_guide_panel()

    else:  # Edit or delete
        if skills.empty:
            with panel("skills_empty_edit"):
                empty_hint("skills")
            return
        labels = {int(r.id): f"{r.name} ({r.category})" for r in skills.itertuples()}
        sid = st.selectbox("Choose a skill", list(labels), format_func=labels.get)
        row = skills[skills["id"] == sid].iloc[0].to_dict()
        form_col, side_col = st.columns([3, 2])
        with form_col:
            submitted, v = skill_form(f"edit_skill_{sid}", row)
            if submitted:
                try:
                    db.update_skill(sid, *v)
                    flash("Skill updated.")
                    queue_view("skills_view", "All skills")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with side_col:
            with panel("skill_preview"):
                panel_header("Current entry")
                html(skill_card_html(next(with_gap(skills[skills["id"] == sid]).itertuples())))
            with panel("danger_skill"):
                panel_header("Delete this skill", "This cannot be undone.")
                confirm = st.checkbox("I want to delete this skill", key=f"confirm_skill_{sid}")
                if st.button("Delete skill", disabled=not confirm, key="delete_skill", icon=":material/delete:"):
                    db.delete_skill(sid)
                    flash("Skill deleted.")
                    queue_view("skills_view", "All skills")
                    st.rerun()


def page_assessments():
    page_header("Assessments", "Log quizzes and tests, and see how your scores change over time.", "📝")
    df = db.get_assessments()
    view = sub_nav("assess_view", ["History", "Add assessment", "Edit or delete"])

    if view == "History":
        if df.empty:
            with panel("assess_empty"):
                empty_hint("assessments")
            return
        best = df.sort_values("percentage", ascending=False).iloc[0]
        stat_strip([("Assessments", len(df)), ("Average score", f"{df['percentage'].mean():.1f}%"),
                    ("Highest score", f"{best['percentage']:.0f}%"), ("Latest", fmt_date(df["taken_on"].max()))])
        f1, f2, f3 = st.columns([1.6, 1.6, 1.2])
        subject = f1.selectbox("Subject filter", ["All subjects"] + sorted(df["subject"].unique()), label_visibility="collapsed", key="asm_subject")
        sort = f2.selectbox("Sort assessments", ["Newest first", "Oldest first", "Highest score", "Lowest score"],
                            label_visibility="collapsed", key="asm_sort")
        layout = f3.segmented_control("Layout", ["Cards", "Table"], default="Cards", key="asm_layout",
                                      label_visibility="collapsed") or "Cards"
        data = df if subject == "All subjects" else df[df["subject"] == subject]
        if sort == "Oldest first":
            data = data.sort_values(["taken_on", "id"])
        elif sort == "Highest score":
            data = data.sort_values("percentage", ascending=False)
        elif sort == "Lowest score":
            data = data.sort_values("percentage")
        if layout == "Table":
            st.dataframe(data[["id", "name", "subject", "score", "max_marks", "percentage", "taken_on"]],
                         hide_index=True, width="stretch",
                         column_config={"id": "ID", "name": "Assessment", "subject": "Subject", "score": "Score",
                                        "max_marks": "Out of",
                                        "percentage": st.column_config.ProgressColumn("Percentage", min_value=0, max_value=100, format="%.1f%%"),
                                        "taken_on": "Date"})
        else:
            with panel("assess_history"):
                panel_header("Assessment history", f"{len(data)} result{'s' if len(data) != 1 else ''}")
                html("".join(assessment_row_html(r) for r in data.itertuples()))

    elif view == "Add assessment":
        form_col, guide_col = st.columns([3, 2])
        with form_col:
            submitted, v = assessment_form("add_assessment")
            if submitted:
                try:
                    db.add_assessment(*v)
                    flash(f"Added assessment '{v[0].strip()}'.")
                    queue_view("assess_view", "History")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with guide_col:
            grade_guide_panel()

    else:  # Edit or delete
        if df.empty:
            with panel("assess_empty_edit"):
                empty_hint("assessments")
            return
        labels = {int(r.id): f"{r.name} - {r.taken_on}" for r in df.itertuples()}
        aid = st.selectbox("Choose an assessment", list(labels), format_func=labels.get)
        row = df[df["id"] == aid].iloc[0].to_dict()
        row["taken_on"] = parse_date(row["taken_on"])
        form_col, side_col = st.columns([3, 2])
        with form_col:
            submitted, v = assessment_form(f"edit_assessment_{aid}", row)
            if submitted:
                try:
                    db.update_assessment(aid, *v)
                    flash("Assessment updated.")
                    queue_view("assess_view", "History")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
        with side_col:
            with panel("assess_preview"):
                panel_header("Current entry")
                html(assessment_row_html(next(df[df["id"] == aid].itertuples())))
            with panel("danger_assessment"):
                panel_header("Delete this assessment", "This cannot be undone.")
                confirm = st.checkbox("I want to delete this assessment", key=f"confirm_asm_{aid}")
                if st.button("Delete assessment", disabled=not confirm, key="delete_assessment", icon=":material/delete:"):
                    db.delete_assessment(aid)
                    flash("Assessment deleted.")
                    queue_view("assess_view", "History")
                    st.rerun()


def page_analytics():
    page_header("Progress Analytics", "Charts that show where you are strong and where to focus.", "📈")
    skills, assessments = db.get_skills(), db.get_assessments()
    if skills.empty and assessments.empty:
        with panel("analytics_empty"):
            empty_hint("data")
        return

    gap_df = with_gap(skills)
    strip = []
    if not skills.empty:
        cat_progress = skills.groupby("category")[["current_level", "target_level"]].sum()
        strongest = (cat_progress["current_level"] / cat_progress["target_level"]).idxmax()
        strip += [("Targets reached", f"{int((gap_df['gap'] <= 0).sum())} of {len(skills)}"),
                  ("Average gap", f"{gap_df['gap'].mean():.1f} levels"), ("Strongest category", esc(strongest))]
    if not assessments.empty:
        strip.append(("Average score", f"{assessments['percentage'].mean():.1f}%"))
    stat_strip(strip)

    if not skills.empty:
        left, right = st.columns([3, 2])
        with left, panel("an_levels"):
            panel_header("Skill proficiency: current vs target", "Each pair of bars shows where you are and where you want to be.")
            long = skills.melt(id_vars="name", value_vars=["current_level", "target_level"],
                               var_name="Level type", value_name="Level")
            long["Level type"] = long["Level type"].map({"current_level": "Current", "target_level": "Target"})
            fig = px.bar(long, x="name", y="Level", color="Level type", barmode="group",
                         color_discrete_map={"Current": BLUE, "Target": PURPLE}, labels={"name": ""})
            fig.update_yaxes(range=[0, db.MAX_LEVEL])
            fig.update_layout(bargap=0.3)
            show_chart(fig, "an_levels_chart", 360)
        with right, panel("an_priority"):
            panel_header("Priority mix", "How your skills split by size of gap.")
            counts = gap_df["priority"].value_counts().reindex(PRIORITY_ORDER).dropna().reset_index()
            counts.columns = ["priority", "skills"]
            fig = px.pie(counts, names="priority", values="skills", hole=0.64, color="priority", color_discrete_map=PRIORITY_COLORS,
                         category_orders={"priority": PRIORITY_ORDER})
            fig.update_traces(textinfo="value", sort=False, marker=dict(line=dict(color="white", width=3)))
            fig.add_annotation(text=f"<b>{len(skills)}</b><br>skills", showarrow=False, font=dict(size=20, color=NAVY))
            fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5))
            show_chart(fig, "an_priority_chart", 360)
        st.write("")

        left, right = st.columns(2)
        with left, panel("an_category"):
            panel_header("Progress by category", "Current levels as a share of target levels.")
            by_cat = skills.groupby("category")[["current_level", "target_level"]].sum()
            by_cat["progress_pct"] = (by_cat["current_level"] / by_cat["target_level"] * 100).round(1)
            fig = px.bar(by_cat.reset_index(), x="category", y="progress_pct", text="progress_pct",
                         color_discrete_sequence=[PURPLE], labels={"progress_pct": "Progress (%)", "category": ""})
            fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside", cliponaxis=False)
            fig.update_yaxes(range=[0, 115], tickvals=[0, 25, 50, 75, 100])
            fig.update_layout(bargap=0.4)
            show_chart(fig, "an_category_chart", 340)
        with right, panel("an_radar"):
            panel_header("Skill profile", "Average level per category, current against target.")
            show_chart(category_chart(skills), "an_radar_chart", 340)
        st.write("")

        with panel("an_weak"):
            panel_header("Skills that need improvement")
            st.caption(f"Rule: a skill needs improvement when the target is at least {NEEDS_IMPROVEMENT_GAP} levels above the current level.")
            weak = gap_df.query("gap >= @NEEDS_IMPROVEMENT_GAP").sort_values("gap", ascending=False)
            if weak.empty:
                st.success("No skills need improvement right now. Nice work!")
            else:
                html("".join(
                    f"""<div class="row"><div class="row-icon" aria-hidden="true">{CATEGORY_ICON.get(r.category, "🧩")}</div>
                    <div class="row-main"><div class="row-title">{esc(r.name)}</div><div class="row-sub">{esc(r.category)}</div></div>
                    <div class="row-end" style="width:auto"><div class="row-meta">Level {int(r.current_level)} of {int(r.target_level)}, gap {int(r.gap)}</div></div>
                    {priority_chip(r.priority)}</div>""" for r in weak.itertuples()))
                with st.expander("View as a table"):
                    st.dataframe(weak[["name", "category", "current_level", "target_level", "gap", "priority"]],
                                 hide_index=True, width="stretch")
        st.write("")

    if not assessments.empty:
        left, right = st.columns([3, 2])
        with left, panel("an_trend"):
            panel_header("Assessment performance", "Your score on every assessment, in date order. The dotted line marks 60%.")
            trend = assessments.sort_values("taken_on").copy()
            trend["taken_on"] = pd.to_datetime(trend["taken_on"])
            fig = px.line(trend, x="taken_on", y="percentage", markers=True, hover_data=["name", "subject"],
                          color_discrete_sequence=[PURPLE], labels={"taken_on": "Date", "percentage": "Score (%)"})
            fig.update_traces(line=dict(width=3), marker=dict(size=9, line=dict(color="white", width=2)),
                              fill="tozeroy", fillcolor="rgba(118,85,233,.10)")
            fig.add_hline(y=60, line_dash="dot", line_color="#9AA1D0", annotation_text="60%", annotation_position="bottom right")
            fig.update_yaxes(range=[0, 105])
            show_chart(fig, "an_trend_chart", 340)
        with right, panel("an_subject"):
            panel_header("Average score by subject", "Colour shows the score band.")
            by_subject = assessments.groupby("subject")["percentage"].mean().round(1).reset_index()
            by_subject["Band"] = by_subject["percentage"].map(lambda p: grade(p)[0])
            band_colors = {g[1]: g[4] for g in GRADES}
            fig = px.bar(by_subject, x="subject", y="percentage", text="percentage", color="Band", color_discrete_map=band_colors,
                         labels={"percentage": "Average (%)", "subject": ""})
            fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside", cliponaxis=False)
            fig.update_yaxes(range=[0, 115], tickvals=[0, 25, 50, 75, 100])
            fig.update_layout(bargap=0.4)
            show_chart(fig, "an_subject_chart", 340)


# Practical tips for each category (simple rules, no AI predictions)
TIPS = {
    "Programming": "Solve 2-3 small problems a day on a practice site and rebuild one small project from scratch.",
    "Web Development": "Build one small page or app each week and copy a layout you like to practise.",
    "Database": "Write 5 SQL queries a day (SELECT, JOIN, GROUP BY) on a sample database.",
    "AI/ML": "Follow one beginner course, then train a simple model on a free dataset (for example Iris or Titanic).",
    "Other": "Practise a little every day and write short notes about what you learned.",
}
CADENCE = {"High": "Aim for 5 short practice sessions a week.", "Medium": "Aim for 3 practice sessions a week.",
           "Low": "One or two sessions a week will close the gap."}


def page_recommendations():
    page_header("Learning Recommendations", "Practical next steps, ordered by the size of each gap.", "💡")
    skills, assessments = db.get_skills(), db.get_assessments()
    if skills.empty:
        with panel("reco_empty"):
            empty_hint("skills")
        return
    data = with_gap(skills).sort_values("gap", ascending=False)
    counts = data["priority"].value_counts()
    stat_strip([("High priority", int(counts.get("High", 0))), ("Medium priority", int(counts.get("Medium", 0))),
                ("Low priority", int(counts.get("Low", 0))), ("Targets reached", int(counts.get("Achieved", 0)))])
    st.caption("These suggestions come from simple rules: the bigger the gap between current and target level, the higher the priority.")
    todo = data[data["gap"] > 0]
    if todo.empty:
        st.success("All skills have reached their targets. Consider raising some targets!")
    else:
        choice = st.segmented_control("Priority filter", ["All", "High", "Medium", "Low"], default="All", key="reco_filter",
                                      label_visibility="collapsed") or "All"
        shown = todo if choice == "All" else todo[todo["priority"] == choice]
        if shown.empty:
            st.info(f"No skills with {choice.lower()} priority right now.")
        rows = list(shown.itertuples())
        for i in range(0, len(rows), 2):
            cols = st.columns(2)
            for col, r in zip(cols, rows[i:i + 2]):
                color = PRIORITY_COLORS[r.priority]
                with col, panel(f"reco_{r.priority.lower()}_{r.id}"):
                    html(f"""<div class="reco-top"><div><div class="reco-name">{esc(r.name)}</div>{category_chip(r.category)}</div>
                    {priority_chip(r.priority)}</div>
                    <div class="reco-prog"><div class="reco-prog-label"><span>Level {int(r.current_level)} of {int(r.target_level)}</span>
                    <span>{r.progress_pct:.0f}%</span></div>
                    <div class="bar"><span style="width:{min(r.progress_pct, 100)}%;background:{color}"></span></div></div>
                    <div class="reco-gap">You are {int(r.gap)} level(s) away from your target.</div>
                    <div class="tip"><div class="tip-title">Suggested practice</div>{esc(TIPS[r.category])}</div>
                    <div class="reco-next">Next milestone: level {int(r.current_level) + 1}. {CADENCE[r.priority]}</div>""")
                    st.button("Mark progress +1", key=f"reco_up_{r.id}", icon=":material/trending_up:", width="stretch",
                              on_click=level_up, args=(int(r.id),), help="Raise the current level by one")
    if not assessments.empty:  # extra tip from low assessment scores
        low = assessments.groupby("subject")["percentage"].mean()
        low = low[low < 60]
        for subject, pct in low.items():
            html(f"""<div class="note warn"><span aria-hidden="true">📉</span><div>Your average in <b>{esc(subject)}</b> is {pct:.0f}%.
            Revise the weak topics and retake a practice test.</div></div>""")


def download_card(slot, icon, tint, title, text, count, label, data, file_name, mime):
    with slot, panel(f"download_{file_name.split('.')[0]}"):
        html(f"""<div class="dl-icon" style="background:{tint}" aria-hidden="true">{icon}</div>
        <div class="dl-title">{esc(title)}</div><div class="dl-text">{esc(text)}<br><b>{count}</b> {esc(label)}</div>""")
        st.download_button(f"Download {file_name.split('.')[-1].upper()}", data, file_name, mime, disabled=count == 0,
                           width="stretch", icon=":material/download:", key=f"dl_{file_name}")


def page_data():
    page_header("Data & Export", "Download your records or load sample data to explore the app.", "🗂️")
    skills, assessments = db.get_skills(), db.get_assessments()
    skills_out, assessments_out = skills.drop(columns=["is_demo"]), assessments.drop(columns=["is_demo"])
    backup = json.dumps({"exported_at": datetime.now().isoformat(timespec="seconds"),
                         "skills": json.loads(skills_out.to_json(orient="records")),
                         "assessments": json.loads(assessments_out.to_json(orient="records"))}, indent=2)
    c1, c2, c3 = st.columns(3)
    download_card(c1, "🧠", "rgba(118,85,233,.14)", "Skills", "Every skill with its category, current level and target level.",
                  len(skills), "rows", skills_out.to_csv(index=False), "skills.csv", "text/csv")
    download_card(c2, "📝", "rgba(57,120,246,.14)", "Assessments", "Every assessment with its score, maximum marks, percentage and date.",
                  len(assessments), "rows", assessments_out.to_csv(index=False), "assessments.csv", "text/csv")
    download_card(c3, "📦", "rgba(47,179,128,.16)", "Full backup", "Skills and assessments together in one JSON file.",
                  len(skills) + len(assessments), "records", backup, "skilltrack_backup.json", "application/json")
    st.write("")

    demo_rows = int((skills["is_demo"] == 1).sum()) + int((assessments["is_demo"] == 1).sum())
    has_demo = db.has_demo_data()
    stat_strip([("Demo rows in database", demo_rows), ("Your own entries", len(skills) + len(assessments) - demo_rows)])
    left, right = st.columns(2)
    with left, panel("data_load"):
        panel_header("Load demo data", "Adds sample skills and assessments so you can explore every page.")
        html(chip("Demo data is loaded" if has_demo else "No demo data loaded", *(("#5A3BC4", "#EFEBFD") if has_demo else ("#475069", "#EEF0F6"))))
        st.write("")
        if st.button("Load demo data", width="stretch", icon=":material/auto_awesome:", type="primary", disabled=has_demo,
                     help="Demo data is already loaded" if has_demo else None):
            db.load_demo_data()
            flash("Demo data loaded.")
            st.rerun()
    with right, panel("data_clear"):
        panel_header("Clear demo data", "Removes only the demo rows. Your own entries are kept.")
        confirm = st.checkbox("Yes, clear demo data", key="confirm_demo")
        if st.button("Clear demo data", disabled=not confirm or not has_demo, width="stretch",
                     icon=":material/delete_sweep:", key="delete_demo"):
            db.clear_demo_data()
            flash("Demo data cleared. Your own entries were kept.")
            st.rerun()


# ---------- Navigation ----------
PAGE_FUNCTIONS = {
    "Dashboard": page_dashboard, "Skills": page_skills, "Assessments": page_assessments,
    "Analytics": page_analytics, "Recommendations": page_recommendations, "Data & Export": page_data,
}
if st.session_state.get("page") not in PAGE_FUNCTIONS:
    st.session_state["page"] = "Dashboard"

with st.sidebar:
    html("""<div class="brand"><div class="brand-logo" aria-hidden="true">🎯</div>
    <div><div class="brand-name">SkillTrack</div><div class="brand-tag">Student Skill &amp; Progress Tracker</div></div></div>
    <div class="nav-label">Menu</div>""")
    for page_name, page_icon in NAV.items():
        st.button(page_name, key=f"nav_{page_name}", icon=page_icon, width="stretch", on_click=go, args=(page_name,),
                  type="primary" if st.session_state["page"] == page_name else "secondary")
    side_skills = db.get_skills()
    side_pct = overall_progress(side_skills)
    html(f"""<div class="side-card"><div class="side-card-top"><span>Overall progress</span><b>{side_pct:g}%</b></div>
    <div class="bar sm on-dark"><span style="width:{min(side_pct, 100)}%"></span></div>
    <div class="side-card-sub">{len(side_skills)} skills tracked</div></div>""")
    st.write("")
    st.text_input("Your name", key="user_name", placeholder="Shown in your welcome message")

PAGE_FUNCTIONS[st.session_state["page"]]()