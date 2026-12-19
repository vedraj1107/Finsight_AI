"""FinSight AI look: brutalist, red on black. Injected once from streamlit_app.py."""
import streamlit as st

CONTOUR = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='600' height='300' viewBox='0 0 600 300'>"
    "<g fill='none' stroke='%23B3121B' stroke-opacity='0.16' stroke-width='1'>"
    + "".join(
        f"<path d='M0 {20 + i * 18} C 100 {i * 18 - 10}, 200 {50 + i * 18}, 300 {20 + i * 18} "
        f"S 500 {-10 + i * 18}, 600 {20 + i * 18}'/>" for i in range(18)
    )
    + "</g></svg>"
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orelega+One&family=Archivo:wght@400;500;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root { --red:#B3121B; --ink:#0B0909; --paper:#E9E4DA; --panel:#151010; --line:#3a1416; }

html, body, .stApp, [class*="css"] { font-family:'Archivo', sans-serif; }
.stApp { background:var(--ink); }
.stApp::before {
  content:"10-K"; position:fixed; right:-2vw; bottom:-6vw; z-index:0; pointer-events:none;
  font-family:'Orelega One', serif; font-size:30vw; line-height:1; color:rgba(179,18,27,.07);
}
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] { display:none !important; }
.block-container { padding-top:2.2rem; max-width:1180px; position:relative; z-index:1; }

h1, h2, h3, [data-testid="stSidebar"] h1 { font-family:'Orelega One', serif !important; font-weight:400 !important;
  letter-spacing:.01em; text-transform:uppercase; color:var(--paper); }
h2 { font-size:2.3rem !important; border-bottom:1px solid var(--line); padding-bottom:.3rem; }

.hero { padding:1.2rem 0 1.6rem; background-image:url("__CONTOUR__"); background-repeat:repeat-x; background-position:left bottom; }
.hero .kicker { font-family:'JetBrains Mono', monospace; font-size:.78rem; letter-spacing:.18em; color:var(--red); text-transform:uppercase; }
.hero .big { font-family:'Orelega One', serif; font-size:clamp(3rem, 9vw, 7.4rem); line-height:.92; color:var(--paper); text-transform:uppercase; margin:.4rem 0 .8rem; }
.hero .big em { font-style:normal; color:var(--red); }
.hero .sub { max-width:44rem; color:#bdb6a8; font-size:1.02rem; }

[data-testid="stSidebar"] { background:var(--panel); border-right:1px solid var(--line); }

[data-testid="stTextInput"] input { background:transparent; border:0; border-bottom:2px solid var(--red); border-radius:0;
  font-size:1.5rem; padding:.7rem .2rem; color:var(--paper); }
[data-testid="stTextInput"] input:focus { box-shadow:none; border-bottom-color:var(--paper); }
[data-testid="stTextInput"] label p { font-family:'JetBrains Mono', monospace; font-size:.75rem; letter-spacing:.16em; text-transform:uppercase; color:#9a9285; }

button[kind="primary"] { background:var(--red); color:var(--paper); border:1px solid var(--red); border-radius:0;
  font-family:'Orelega One', serif; letter-spacing:.08em; text-transform:uppercase; padding:.55rem 2.2rem; }
button[kind="primary"]:hover { background:var(--paper); color:var(--ink); border-color:var(--paper); }

[data-baseweb="tab-list"] { gap:0; border-bottom:1px solid var(--line); }
button[data-baseweb="tab"] { font-family:'Orelega One', serif; font-size:1.1rem; letter-spacing:.08em; text-transform:uppercase; border-radius:0; }
[data-baseweb="tab-highlight"] { background:var(--red) !important; height:3px !important; }

[data-testid="stVerticalBlockBorderWrapper"] { border:1px solid var(--line) !important; border-radius:0 !important; background:var(--panel); }
[data-testid="stExpander"] { border:1px solid var(--line); border-radius:0; }
[data-testid="stAlert"] { border-radius:0; border:1px solid var(--red); background:rgba(179,18,27,.12); }
[data-testid="stDataFrame"] { border:1px solid var(--line); }

blockquote { border-left:0 !important; border-top:1px solid var(--red); background:rgba(233,228,218,.04); padding:.8rem 1rem !important;
  font-family:'JetBrains Mono', monospace; font-size:.86rem; color:var(--paper); }
code { font-family:'JetBrains Mono', monospace; color:#e8b4b4; background:transparent; }

.stamp { display:inline-block; font-family:'Orelega One', serif; letter-spacing:.14em; text-transform:uppercase; font-size:.95rem;
  padding:.15rem .7rem; border:2px solid; transform:rotate(-2deg); margin-right:.6rem; }
.stamp.ok { color:var(--paper); border-color:var(--paper); }
.stamp.bad { color:var(--red); border-color:var(--red); }
.claimno { font-family:'Orelega One', serif; font-size:2.6rem; color:var(--red); line-height:1; margin-right:.5rem; }

@keyframes rise { from { opacity:0; transform:translateY(14px); } to { opacity:1; transform:none; } }
[data-testid="stVerticalBlockBorderWrapper"], .stAlert { animation:rise .45s ease both; }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; } }
</style>
""".replace("__CONTOUR__", CONTOUR)


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


HERO = """
<div class="hero">
  <div class="kicker">SEC 10-K filings / Microsoft + Apple / every claim quoted</div>
  <div class="big">Ask the<br><em>filings.</em></div>
  <div class="sub">Answers come only from retrieved filing text. Each claim carries the exact quote it relies on, checked by code before you see it. Research assistant, not investment advice.</div>
</div>
"""
