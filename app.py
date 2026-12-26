"""The reference desk: ask a question, read the answer, open the page it came from."""
import html
import re
from datetime import date

import streamlit as st

from src import config
from src.answer import Generator, ask
from src.ingest import Describer, DocumentError, KnowledgeBase, NeedsConfirmation, describe_figures, parse
from src.ranking import Reranker
from src.schemas import Identity
from src.search import ServiceError
from src.trace import record, save

st.set_page_config(page_title="Ask the documents", page_icon="📎", layout="wide")

DEMO_QUESTIONS = [
    "What is included in the Growth Retainer?",
    "What does the Growth Retainer cost?",
    "Do you offer 24/7 on-site hardware repair?",
    "Is there a nonprofit discount on the Growth Retainer?",
]

REFUSALS = {
    "relevance": ("Nothing in the documents is about this.",
                  "The search found no passage close enough to the question, so the model was never asked."),
    "sufficiency": ("The documents don't say.",
                    "The closest pages are on the same subject but don't answer the question."),
    "verification": ("The draft answer could not be checked.",
                     "None of its statements matched a quote in the sources, so it was withheld."),
}

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=Public+Sans:wght@400;500;600&display=swap');
:root { --ink:#121B33; --muted:#5A6580; --paper:#F6F7F9; --s1:8px; --s2:16px; --s3:24px; --s4:32px; --slip:#FFFFFF; --rule:#DCE2F0; --wash:#EAEFFB;
        --teal:#2B4ACB; --ok:#0B7A75; --marker:#FFE58A; --amber:#8F5A00; --amber-bg:#FFF5DD; --red:#B3261E; --red-bg:#FDECEA; }
.stApp { background:var(--paper); }
html, body, .stApp, .stApp button, .stApp input, .stApp label, .stApp p { font-family:'Public Sans', system-ui, sans-serif; }
span[data-testid="stIconMaterial"] { font-family:'Material Symbols Rounded' !important; }
.block-container { max-width:1200px; padding:var(--s3) var(--s3) var(--s4) !important; }
header[data-testid="stHeader"] { background: transparent; }

.stApp h1.desk-title { font-family:'Source Serif 4', Georgia, serif; font-size:1.4rem; font-weight:600; line-height:1.2;
              margin:var(--s3) 0 var(--s1); padding:0; color:var(--ink); letter-spacing:-0.01em; }
.desk-sub { color:var(--muted); margin:0 0 var(--s3); max-width:50ch; line-height:1.5; font-size:.95rem; }
.desk-sub b { color:var(--ink); font-weight:600; }

/* The composer: one surface holding the question, the version switch and the send button. */
.st-key-composer div[data-testid="stForm"] { background:var(--slip); border:1px solid var(--rule); border-radius:18px; padding:.55rem 1.05rem .85rem;
                            box-shadow:0 1px 2px rgba(18,27,51,.05), 0 18px 36px -20px rgba(43,74,203,.30);
                            transition:border-color .15s, box-shadow .15s; }
.st-key-composer div[data-testid="stForm"]:focus-within { border-color:var(--teal); box-shadow:0 0 0 4px rgba(43,74,203,.13), 0 18px 36px -20px rgba(43,74,203,.30); }
.st-key-composer div[data-testid="stForm"] [data-testid="stTextInputRootElement"] { background:transparent; border:0; box-shadow:none; }
.st-key-composer div[data-testid="stForm"] [data-testid="InputInstructions"] { display:none; }   /* it prints over a long question */
.st-key-composer div[data-testid="stForm"] input { font-size:1.12rem; padding-left:0; }
.st-key-composer div[data-testid="stForm"] [data-testid="stHorizontalBlock"] { align-items:center; border-top:1px dashed var(--rule); padding-top:.7rem; }
div[data-testid="stFormSubmitButton"] { display:flex; justify-content:flex-end; }
div[data-testid="stFormSubmitButton"] button { border-radius:999px; padding:.3rem 1.1rem; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] { gap:.35rem; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label { border:1px solid var(--rule); border-radius:999px; padding:.15rem .75rem; margin:0; background:transparent;
                               cursor:pointer; transition:background .12s, color .12s; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label p { font-size:.85rem; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label[data-selected="true"] { background:var(--ink); border-color:var(--ink); }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label[data-selected="true"] p { color:#fff; }
.st-key-composer div[data-testid="stForm"] div[role="radiogroup"] label:has(input:focus-visible) { outline:2px solid var(--teal); outline-offset:2px; }

.chip { display:inline-flex; align-items:center; gap:.45rem; font-size:.8rem; font-weight:600; padding:.18rem .65rem;
        border-radius:999px; border:1px solid currentColor; margin:0 0 .2rem; }
.chip::before { content:""; width:.5rem; height:.5rem; border-radius:50%; background:currentColor; }
.chip.ok { color:var(--ok); background:#E6F5F3; } .chip.warn { color:var(--amber); background:var(--amber-bg); } .chip.stop { color:var(--muted); } .chip.error { color:var(--red); }

.asked { font-family:'Source Serif 4', Georgia, serif; font-style:italic; font-size:1.05rem; color:var(--muted);
         margin:1.8rem 0 .55rem; }
.stApp p.claim { font-family:'Source Serif 4', Georgia, serif; font-size:1.3rem; line-height:1.5; color:var(--ink);
         margin:1.1rem 0 .35rem; max-width:62ch; }

.slip-text { font-family:'Source Serif 4', Georgia, serif; font-size:1.02rem; line-height:1.6; white-space:pre-wrap;
             color:var(--ink); overflow-wrap:anywhere; }
.slip-text mark { color:var(--ink); padding:.05em .15em; border-radius:2px; background:linear-gradient(var(--marker), var(--marker)) no-repeat;
                  background-size:100% 100%; animation:mark .5s .12s ease-out backwards; }
@keyframes mark { from { background-size:0 100%; } }

.notice { border-left:4px solid var(--amber); background:var(--amber-bg); padding:.7rem .95rem; margin:.5rem 0 0;
          border-radius:2px; max-width:68ch; line-height:1.5; font-size:.95rem; color:var(--ink); }
.notice b { display:block; color:var(--amber); font-size:.82rem; font-weight:600; margin-bottom:.15rem; }
.read { padding:.5rem 0; border-bottom:1px solid var(--rule); } .read small { color:var(--muted); } .read p { margin:.2rem 0 0; font-size:.9rem; overflow-wrap:anywhere; }
.read .scroll { overflow-x:auto; } .read table { border-collapse:collapse; font-size:.86rem; margin:.3rem 0; } .read th, .read td { text-align:left; padding:.22rem .7rem .22rem 0; border-bottom:1px solid var(--rule); }
.notice.refusal { border-color:var(--muted); background:#E9EDF7; }
.notice.refusal b { color:var(--ink); font-size:1.05rem; font-family:'Source Serif 4', Georgia, serif; }
.notice.error { border-color:var(--red); background:var(--red-bg); }
.notice.error b { color:var(--red); }
.left-out { color:var(--muted); font-size:.85rem; margin-top:.8rem; }

.empty { border:1px dashed var(--rule); padding:1.6rem 1.4rem; border-radius:2px; color:var(--muted); max-width:56ch;
         line-height:1.55; margin-top:1.4rem; }
.empty b { color:var(--ink); font-family:'Source Serif 4', Georgia, serif; font-size:1.15rem; display:block; margin-bottom:.3rem; }

.grid-wrap { overflow-x:auto; border:1px solid var(--rule); border-radius:10px; background:var(--slip); }
table.grid { border-collapse:collapse; width:100%; font-size:.74rem; }
table.grid th { text-align:left; font-weight:600; color:var(--muted); padding:.4rem .3rem; border-bottom:1px solid var(--rule); cursor:help;
                vertical-align:bottom; line-height:1.2; }
table.grid td { padding:.35rem .3rem; border-bottom:1px solid #EAEEF7; vertical-align:top; color:var(--muted); }
table.grid td.num { text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }
table.grid tr.used td { color:var(--ink); }
table.grid tr.used td:first-child { font-weight:600; color:var(--ok); }

.trace { list-style:none; margin:0 0 1rem; padding:0; font-size:.86rem; }
.trace li { position:relative; padding:0 0 .75rem 1.6rem; color:var(--muted); line-height:1.45; }
.trace li::before { content:""; position:absolute; left:.28rem; top:.35rem; width:.55rem; height:.55rem; border-radius:50%; background:var(--teal); }
.trace li::after { content:""; position:absolute; left:.52rem; top:1rem; bottom:-.1rem; width:1px; background:var(--rule); }
.trace li:last-child::after { display:none; }
.trace li.stop::before { background:var(--red); } .trace li.skip::before { background:var(--rule); }
.trace b { color:var(--ink); font-weight:600; } .trace .time { float:right; font-variant-numeric:tabular-nums; }
.trace .stopword { color:var(--red); font-weight:600; }

.version { display:flex; justify-content:space-between; gap:.8rem; padding:.55rem 0; border-bottom:1px solid var(--rule);
           font-size:.92rem; }
.version small { color:var(--muted); display:block; }
.state { font-weight:600; white-space:nowrap; }
.state.current { color:var(--ok); } .state.scheduled { color:var(--amber); } .state.superseded { color:var(--muted); }

button[kind="primary"] { background:linear-gradient(180deg,#3558DA,#2543BA); border:0; box-shadow:0 6px 14px -6px rgba(43,74,203,.55); }
button[kind="primary"]:hover { background:linear-gradient(180deg,#3E63E6,#2B4ACB); }
button[kind="secondary"] { border-radius:999px; height:auto; min-height:2.2rem; padding:.2rem .9rem; border-color:var(--rule);
                           background:transparent; transition:border-color .12s, background .12s; }
button[kind="secondary"]:hover { border-color:var(--teal); background:var(--slip); color:var(--teal); }
button[kind="secondary"] p { white-space:normal; text-align:left; font-size:.85rem; }
div[data-testid="stCaptionContainer"] { margin-top:.8rem; }
div[data-testid="stForm"] div[data-testid="stCaptionContainer"] { margin-top:-.55rem; }
.stApp form[data-testid="stForm"] div[data-testid="stCaptionContainer"] p { font-size:.78rem; }

/* Footnotes: each source has a number and a tone, shared by the badge, the underline and its card. */
.c1 { --tone:#2B4ACB; } .c2 { --tone:#0B7A75; } .c3 { --tone:#8B3FA8; } .c4 { --tone:#B35A00; } .c5 { --tone:#C0356B; } .c6 { --tone:#3A6F9E; }
.srcline { display:flex; align-items:center; gap:.5rem; color:var(--muted); font-size:.85rem; margin:.9rem 0 .2rem; }
.srcline svg { width:1.05rem; height:1.05rem; }
.srcline .dots i { display:inline-block; width:.5rem; height:.5rem; border-radius:50%; background:var(--tone); margin-right:.2rem; }
.cite { text-decoration:underline; text-decoration-thickness:2px; text-underline-offset:.22em; border-radius:2px;
         text-decoration-color:color-mix(in srgb, var(--tone) 40%, transparent); transition:background .15s, text-decoration-color .15s; }
.fn { display:inline-flex; align-items:center; justify-content:center; min-width:1.15rem; height:1.15rem; margin-left:.25rem; padding:0 .2rem;
       font:600 .68rem/1 'Public Sans', sans-serif; color:var(--tone); vertical-align:.3em; cursor:pointer; border-radius:999px;
       border:1px solid color-mix(in srgb, var(--tone) 55%, transparent); background:color-mix(in srgb, var(--tone) 11%, white); }
.fn:focus-visible { outline:2px solid var(--tone); outline-offset:2px; }

.src { background:var(--slip); border:1px solid var(--rule); border-radius:14px;
        box-shadow:0 1px 2px rgba(18,27,51,.04); padding:.8rem .95rem .85rem; margin:0 0 .7rem;
        transition:border-color .15s, box-shadow .15s; }
.src header { display:flex; align-items:center; gap:.5rem; font-size:.8rem; color:var(--muted); margin-bottom:.45rem; }
.src header .fn { margin:0; vertical-align:0; cursor:default; }
.src header b { color:var(--ink); font-weight:600; overflow-wrap:anywhere; }
.src .where { font-family:'Source Serif 4', Georgia, serif; font-weight:600; font-size:1.02rem; line-height:1.3; color:var(--ink); margin-bottom:.45rem; }
.src .slip-text { border-left:3px solid color-mix(in srgb, var(--tone) 55%, transparent); padding:.1rem 0 .1rem .75rem; font-size:.95rem; }
.src .ref { font-size:.74rem; color:var(--muted); margin-top:.55rem; overflow-wrap:anywhere; }

/* The run card: what is happening now, and what has finished. */
.run { background:var(--slip); border:1px solid var(--rule); border-radius:16px; padding:.35rem; margin:1.4rem 0 .4rem; max-width:34rem;
        box-shadow:0 14px 30px -18px rgba(43,74,203,.35); }
.run .row { display:flex; align-items:center; gap:.7rem; padding:.5rem .65rem; font-size:.9rem; color:var(--muted); border-radius:8px; }
.run .row.now { background:var(--wash); color:var(--ink); }
.run .row .time { margin-left:auto; font-variant-numeric:tabular-nums; font-size:.8rem; }
.run .row svg { width:1rem; height:1rem; flex:none; color:var(--teal); }
.run .row .sub { display:block; font-size:.76rem; color:var(--muted); }
.grid3 { display:grid; grid-template-columns:repeat(3,4px); gap:3px; padding:7px; border-radius:50%; background:#fff; flex:none; box-shadow:inset 0 0 0 1px var(--rule); }
.grid3 i { width:4px; height:4px; border-radius:50%; background:var(--teal); opacity:.25; animation:dot 1.2s ease-in-out infinite; }
.grid3 i:nth-child(1) { animation-delay:0s; }
.grid3 i:nth-child(2) { animation-delay:0.1s; }
.grid3 i:nth-child(3) { animation-delay:0.2s; }
.grid3 i:nth-child(4) { animation-delay:0.1s; }
.grid3 i:nth-child(5) { animation-delay:0.2s; }
.grid3 i:nth-child(6) { animation-delay:0.3s; }
.grid3 i:nth-child(7) { animation-delay:0.2s; }
.grid3 i:nth-child(8) { animation-delay:0.3s; }
.grid3 i:nth-child(9) { animation-delay:0.4s; }
@keyframes dot { 40% { opacity:1; transform:scale(1.25); } }
.shimmer { font-weight:600; background:linear-gradient(90deg, var(--ink) 35%, #93a0ad 50%, var(--ink) 65%) 0 0 / 220% 100%;
            -webkit-background-clip:text; background-clip:text; color:transparent; animation:shim 1.7s linear infinite; }
@keyframes shim { to { background-position:-120% 0; } }

[data-testid="stMain"]:has(.fn[data-n="1"]:not(.old):is(:hover,:focus-visible)) .src[data-n="1"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="1"]:hover) .cite[data-n="1"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }
[data-testid="stMain"]:has(.fn[data-n="2"]:not(.old):is(:hover,:focus-visible)) .src[data-n="2"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="2"]:hover) .cite[data-n="2"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }
[data-testid="stMain"]:has(.fn[data-n="3"]:not(.old):is(:hover,:focus-visible)) .src[data-n="3"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="3"]:hover) .cite[data-n="3"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }
[data-testid="stMain"]:has(.fn[data-n="4"]:not(.old):is(:hover,:focus-visible)) .src[data-n="4"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="4"]:hover) .cite[data-n="4"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }
[data-testid="stMain"]:has(.fn[data-n="5"]:not(.old):is(:hover,:focus-visible)) .src[data-n="5"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="5"]:hover) .cite[data-n="5"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }
[data-testid="stMain"]:has(.fn[data-n="6"]:not(.old):is(:hover,:focus-visible)) .src[data-n="6"] { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 16%, transparent); }
[data-testid="stMain"]:has(.src[data-n="6"]:hover) .cite[data-n="6"]:not(.old) { text-decoration-color:var(--tone); background:color-mix(in srgb, var(--tone) 9%, transparent); }

/* App header and sidebar */
.brand { display:flex; align-items:center; gap:12px; padding:0 0 var(--s2); }
.brand .logo { width:34px; height:34px; border-radius:9px; background:linear-gradient(180deg,#3558DA,#2543BA); color:#fff; display:grid; place-items:center;
                box-shadow:0 6px 14px -8px rgba(43,74,203,.7); flex:none; }
.brand .logo svg { width:19px; height:19px; }
.brand .name { font-weight:600; font-size:1rem; color:var(--ink); line-height:1.1; }
.brand .name small { display:block; font-weight:400; font-size:.76rem; color:var(--muted); margin-top:2px; }
.status { display:flex; align-items:center; gap:8px; font-size:.8rem; font-weight:500; color:var(--ok); background:#E6F5F3; border-radius:10px;
          padding:8px 12px; margin:0 0 var(--s3); }
.status::before { content:""; width:7px; height:7px; border-radius:50%; background:currentColor; }
.status.warn { color:var(--amber); background:var(--amber-bg); }
section[data-testid="stSidebar"] { background:var(--slip); border-right:1px solid var(--rule); width:248px !important; min-width:248px !important; }
section[data-testid="stSidebar"] > div { width:248px !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding:var(--s3) var(--s2); }
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { display:none; }
div[data-testid="stSidebar"] div[role="radiogroup"], section[data-testid="stSidebar"] div[role="radiogroup"] { flex-direction:column; gap:2px; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] { width:100%; padding:8px 12px; border-radius:8px; cursor:pointer; margin:0;
                                                                   transition:background .12s; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover { background:#F1F4FA; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] { background:var(--wash); }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p { font-size:.92rem; font-weight:500; color:var(--muted); }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p { color:var(--teal); font-weight:600; }
.side-h { font-size:.74rem; font-weight:600; color:var(--muted); letter-spacing:.04em; text-transform:uppercase; margin:var(--s3) 0 var(--s1) 12px; }
.coll { display:flex; gap:var(--s1); margin:0 0 var(--s2) 12px; }
.coll div { flex:1; } .coll b { display:block; font-size:1.25rem; font-weight:600; color:var(--ink); line-height:1.1; font-variant-numeric:tabular-nums; }
.coll span { font-size:.76rem; color:var(--muted); }
.docrow { display:flex; align-items:center; gap:10px; padding:6px 12px; font-size:.84rem; color:var(--ink); line-height:1.3; }
.docrow i { width:7px; height:7px; border-radius:50%; flex:none; background:var(--ok); }
.docrow i.superseded { background:#B6BED0; } .docrow i.scheduled { background:var(--amber); }
.docrow small { display:block; color:var(--muted); font-size:.74rem; }
@media (max-width: 900px) { .block-container { padding:var(--s4) var(--s2) var(--s3) !important; } }

/* Chat thread */
.bubble-row { display:flex; justify-content:flex-end; margin:var(--s3) 0 var(--s1); scroll-margin-top:var(--s2); }
.bubble { max-width:80%; background:var(--ink); color:#fff; padding:10px 16px; border-radius:18px 18px 4px 18px; line-height:1.45; font-size:.98rem;
          overflow-wrap:anywhere; }
div[data-testid="stLayoutWrapper"]:has(> .st-key-composer) { position:sticky; bottom:0; z-index:20; }
.st-key-composer { margin-top:var(--s3); padding:var(--s2) 0 var(--s1);
                   background:linear-gradient(180deg, rgba(246,247,249,0) 0, var(--paper) 18px); }
.st-key-composer div[data-testid="stCaptionContainer"] { margin-top:var(--s1); }
div[data-testid="stColumn"]:has(.st-key-evidence) { align-self:stretch; }
div[data-testid="stLayoutWrapper"]:has(> .st-key-evidence) { position:sticky; top:var(--s2); z-index:5; }
.st-key-evidence { max-height:calc(100vh - 2*var(--s2)); overflow-y:auto; scrollbar-width:none; padding-bottom:var(--s4);
                   -webkit-mask-image:linear-gradient(180deg,#000 calc(100% - 32px),transparent); mask-image:linear-gradient(180deg,#000 calc(100% - 32px),transparent); }
.st-key-evidence::-webkit-scrollbar { display:none; }
div[data-testid="stPopoverBody"] { min-width:min(440px, 88vw); }
div[data-testid="stPopover"] button p { white-space:nowrap; font-size:.88rem; font-weight:500; }
.stElementContainer:has(iframe), div[data-testid="stIFrame"] { position:absolute !important; height:0 !important; width:0 !important; overflow:hidden; margin:0 !important; visibility:hidden; }
.viewing { color:var(--muted); font-size:.8rem; margin:0 0 var(--s1); overflow-wrap:anywhere; }
.viewing b { color:var(--ink); font-weight:600; }
.empty-chat { margin:var(--s4) 0 var(--s2); } .empty-chat b { display:block; font-family:'Source Serif 4', Georgia, serif; font-size:1.25rem; color:var(--ink); margin-bottom:6px; }
.empty-chat span { color:var(--muted); line-height:1.5; }
.turn-gap { height:var(--s2); }

/* Documents: one folder per document, one sheet per version */
.folders { display:grid; grid-template-columns:repeat(auto-fill, minmax(270px, 1fr)); gap:56px var(--s3); margin:var(--s4) 0 var(--s3); }
.folder { position:relative; height:214px; outline:0; }
.folder .back { position:absolute; inset:0; border-radius:14px; background:#DCE3F6; }
.folder .tab { position:absolute; top:-13px; left:18px; height:14px; padding:0 12px; border-radius:8px 8px 0 0; background:#DCE3F6;
               font-size:.68rem; line-height:14px; font-weight:600; color:#4A5A8C; max-width:60%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.folder .sheet { position:absolute; left:12px; right:12px; height:132px; padding:4px 12px; background:#fff; border:1px solid var(--rule); border-radius:10px;
                 display:flex; flex-wrap:wrap; align-items:baseline; gap:2px 8px; align-content:flex-start; font-size:.74rem; color:var(--ink);
                 transition:transform .38s cubic-bezier(.2,.8,.2,1); }
.folder .sheet b { font-weight:600; } .folder .sheet small { flex-basis:100%; color:var(--muted); font-size:.72rem; overflow-wrap:anywhere; }
.folder .sheet em { font-style:normal; font-weight:600; font-size:.7rem; }
.folder .sheet em.current { color:var(--ok); } .folder .sheet em.superseded { color:var(--muted); } .folder .sheet em.scheduled { color:var(--amber); }
.folder .sheet.s0 { top:48px; z-index:3; } .folder .sheet.s1 { top:27px; z-index:2; } .folder .sheet.s2 { top:6px; z-index:1; }
.folder:hover .s0, .folder:focus-visible .s0 { transform:translateY(-26px); }
.folder:hover .s1, .folder:focus-visible .s1 { transform:translateY(-40px) rotate(-1.2deg); }
.folder:hover .s2, .folder:focus-visible .s2 { transform:translateY(-52px) rotate(1.4deg); }
.folder .front { position:absolute; left:0; right:0; bottom:0; height:122px; z-index:5; padding:14px 16px; border-radius:14px; background:#fff; border:1px solid var(--rule);
                 box-shadow:0 -6px 16px -12px rgba(18,27,51,.25), 0 14px 28px -20px rgba(43,74,203,.4); display:flex; flex-direction:column; transition:box-shadow .2s; }
.folder:hover .front { box-shadow:0 -6px 16px -12px rgba(18,27,51,.25), 0 22px 34px -20px rgba(43,74,203,.5); }
.folder .front .ftitle { font-family:'Source Serif 4', Georgia, serif; font-size:1.1rem; font-weight:600; line-height:1.2; margin:0 0 4px; color:var(--ink); }
.folder .front p { margin:0; color:var(--muted); font-size:.8rem; line-height:1.4; }
.folder .front .foot { margin-top:auto; display:flex; align-items:center; gap:8px; font-size:.78rem; font-weight:600; }
.folder .front .foot i { width:8px; height:8px; border-radius:50%; background:var(--ok); }
.folder .front .foot.current { color:var(--ok); }
.folder .front .foot.superseded { color:var(--muted); } .folder .front .foot.superseded i { background:#B6BED0; }
.folder .front .foot.scheduled { color:var(--amber); } .folder .front .foot.scheduled i { background:var(--amber); }
.folder .more { margin-left:auto; font-weight:400; color:var(--muted); }
.panel-h { font-size:1rem; font-weight:600; color:var(--ink); margin:0 0 4px; }

.passages { list-style:none; margin:0; padding:0; }
.passages li { padding:10px 0; border-bottom:1px solid var(--rule); }
.passages li:last-child { border-bottom:0; }
.passages .pl { display:flex; justify-content:space-between; gap:var(--s1); align-items:baseline; }
.passages .pl b { font-size:.86rem; font-weight:500; color:var(--muted); overflow-wrap:anywhere; }
.passages li.used .pl b { color:var(--ink); font-weight:600; }
.passages .pl em { font-style:normal; font-size:.72rem; font-weight:600; color:var(--muted); white-space:nowrap; }
.passages li.used .pl em { color:var(--ok); }
.passages .metrics { display:flex; flex-wrap:wrap; gap:4px 12px; margin-top:4px; font-size:.76rem; color:var(--ink); font-variant-numeric:tabular-nums; }
.passages .metrics i { font-style:normal; color:var(--muted); }

a.fn { text-decoration:none; } a.fn:hover { background:var(--tone); color:#fff; }
.rail-h { font-weight:600; color:var(--ink); margin:0 0 var(--s2); font-size:.95rem; }
.rail-h small { display:block; font-weight:400; color:var(--muted); font-size:.78rem; margin-top:2px; }
.src { scroll-margin-top:var(--s2); }
.src:target { border-color:var(--tone); box-shadow:0 0 0 3px color-mix(in srgb, var(--tone) 18%, transparent); animation:pulse .9s ease-out; }
@keyframes pulse { from { box-shadow:0 0 0 8px color-mix(in srgb, var(--tone) 30%, transparent); } }
.src header { flex-wrap:wrap; row-gap:4px; }
.src .ftype { font-size:.64rem; font-weight:700; letter-spacing:.04em; color:var(--tone); background:color-mix(in srgb, var(--tone) 10%, white); border-radius:4px; padding:2px 6px; }
.src header em.state { margin-left:auto; font-style:normal; font-size:.7rem; font-weight:600; padding:2px 8px; border-radius:999px; background:#E6F5F3; color:var(--ok); }
.src header em.state.superseded { background:#EDEFF5; color:var(--muted); } .src header em.state.scheduled { background:var(--amber-bg); color:var(--amber); }
.src header em.state.removed { background:var(--red-bg); color:var(--red); }
.src .facts { font-size:.76rem; color:var(--muted); margin:-.25rem 0 .6rem; }
@media (prefers-reduced-motion: reduce) { * { transition:none !important; animation:none !important; }
  .slip-text mark { background-size:100% 100% !important; }
  .grid3 i { opacity:.7; } .shimmer { color:var(--ink); background:none; } }
</style>
"""


@st.cache_resource(show_spinner="Opening the knowledge base. The first start can take a minute or two.")
def services():
    return KnowledgeBase(), Reranker(), Generator()          # one shared copy for every click


def esc(text) -> str:
    return html.escape(str(text), quote=False)     # only ever placed in element text


def marked(text: str, quote: str) -> str:
    """The passage with the quoted words highlighted. Falls back to plain text if they cannot be located."""
    words = quote.split()
    if words:
        found = re.search(r"\s+".join(map(re.escape, words)), text, re.I)
        if found:
            return f"{esc(text[:found.start()])}<mark>{esc(found.group())}</mark>{esc(text[found.end():])}"
    return esc(text)


def notice(label: str, body: str, kind: str = "") -> str:
    return f'<div class="notice {kind}" role="note"><b>{esc(label)}</b>{esc(body)}</div>'


# ---------- Answer ----------

CHIPS = {"answered": ("ok", "Answered from the documents"),
         "answered_with_conflict": ("warn", "Answered, documents disagree"),
         "insufficient_evidence": ("stop", "Not in the documents"),
         "service_error": ("error", "Service problem")}


BOOK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true"><path d="M3 5.5C5.5 4.3 8.5 4.3 12 6c3.5-1.7 6.5-1.7 9-.5v13c-2.5-1.2-5.5-1.2-9 .5-3.5-1.7-6.5-1.7-9-.5z"/><path d="M12 6v13"/></svg>')
CHECK = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
         'aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')


def numbering(answer) -> dict[str, int]:
    """Source numbers in the order the answer first uses them. One passage keeps one number."""
    return {chunk_id: n for n, chunk_id in enumerate(dict.fromkeys(c.chunk_id for c in answer.claims), start=1)}


def place(found, chunk_id: str) -> str:
    """Where a passage is, in words: file, page and section."""
    chunk = found.chunks[chunk_id]
    parts = (found.library.revisions[chunk.revision_id].file_name, f"page {chunk.page}" if chunk.page else None, chunk.section)
    return ", ".join(part for part in parts if part)


def tone(n: int) -> str:
    return f"c{(n - 1) % 6 + 1}"


def run_card(done: list[tuple[str, float]], current: str) -> str:
    """What is happening now and what has finished. Rendered again as each step starts."""
    rows = "".join(f'<div class="row">{CHECK}<span>{esc(label)}</span><span class="time">{seconds:.1f}s</span></div>'
                   for label, seconds in done)
    spinner = '<span class="grid3" aria-hidden="true">' + "<i></i>" * 9 + "</span>"
    now = f'<div class="row now">{spinner}<span class="shimmer">{esc(current)}</span></div>'
    return f'<div class="run" role="status" aria-live="polite">{now}{rows}</div>'


STEPS = {"search": ("Searching the documents", "Searched the documents"),
         "model": ("Reading the passages", "Read the passages"),
         "check": ("Checking each statement against its source", "Checked each statement")}


def answer_panel(kb, answer, old: bool = False):
    kind, label = CHIPS[answer.status]
    chip = f'<span class="chip {kind}">{label}</span>' if kind in ("ok", "warn") else ""   # refusals and errors explain themselves
    if chip:
        st.markdown(chip, unsafe_allow_html=True)
    if answer.status == "service_error":
        half = answer.retrieval and answer.retrieval.degraded
        retry = "" if "for today" in answer.message else " Try again in a moment."
        st.markdown(notice("Only part of the search is working." if half else "The answer service is not responding.",
                           f"{answer.message} This does not mean the answer is missing from the documents.{retry}",
                           "error"), unsafe_allow_html=True)
        return
    if not old and set(answer.retrieval.library.revisions) != {r.revision_id for r in kb.registry.revisions()}:
        st.caption("The documents have changed since this answer. Ask again to refresh it.")
    if answer.retrieval.degraded:
        st.markdown(notice("Searched by matching words only.",
                           f"{answer.retrieval.degraded} The answer is checked as usual, but other pages may be relevant too."),
                    unsafe_allow_html=True)
    if answer.looked_back:
        st.caption("You asked about an earlier version, so replaced documents were searched too.")
    if answer.status == "insufficient_evidence":
        label, body = REFUSALS[answer.refusal_stage]
        if answer.refusal_stage == "sufficiency":            # let the reader check for themselves
            body += f" The nearest is {place(answer.retrieval, answer.retrieval.hits[0].chunk_id)}."
        st.markdown(notice(label, body, "refusal"), unsafe_allow_html=True)
    numbers = numbering(answer)
    if numbers:
        dots = "".join(f'<i class="{tone(n)}"></i>' for n in numbers.values())
        plural = "source" if len(numbers) == 1 else "sources"
        st.markdown(f'<div class="srcline">{BOOK}<span>{len(numbers)} {plural}</span><span class="dots">{dots}</span></div>',
                    unsafe_allow_html=True)
    for claim in answer.claims:
        n = numbers[claim.chunk_id]
        st.markdown(f'<p class="claim"><span class="cite {tone(n)}{" old" if old else ""}" data-n="{n}">{esc(claim.text)}</span>'
                    + (f'<span class="fn {tone(n)} old" data-n="{n}" aria-label="Source {n}">{n}</span></p>' if old else
                     f'<a class="fn {tone(n)}" data-n="{n}" href="#src-{n}" aria-label="Go to source {n}">{n}</a></p>'),
                    unsafe_allow_html=True)
    for text in answer.notices:
        label = "Updated" if text.split(": ", 1)[-1].startswith("updated") else "Documents disagree"
        st.markdown(notice(label, text), unsafe_allow_html=True)
    for label, text in answer.cautions:
        st.markdown(notice(label, text), unsafe_allow_html=True)
    if answer.dropped:
        st.markdown('<div class="left-out">One or more statements could not be matched to a source and were left out.</div>',
                    unsafe_allow_html=True)


def sources_panel(answer):
    """The source rail: one card per passage the answer rests on, numbered like the footnotes."""
    numbers = numbering(answer)
    if not numbers:
        st.caption("This answer has no sources. Open How it was found to see which pages were searched.")
        return
    found = answer.retrieval
    plural = "source" if len(numbers) == 1 else "sources"
    st.markdown(f'<p class="rail-h">{len(numbers)} {plural} behind this answer<small>Click a footnote in the answer to jump to its card.</small></p>',
                unsafe_allow_html=True)
    for chunk_id, n in numbers.items():
        chunk = found.chunks[chunk_id]
        claim = next(c for c in answer.claims if c.chunk_id == chunk_id)
        revision = found.library.revisions[chunk.revision_id]    # still there if since removed
        state = states.get(chunk.revision_id, "removed")
        kind = revision.file_name.rsplit(".", 1)[-1].upper() if "." in revision.file_name else "FILE"
        facts = " · ".join(x for x in (f"Page {chunk.page}" if chunk.page else None, f"Version {revision.version}",
                                       f"Effective {revision.effective_date:%d %B %Y}") if x)
        st.markdown(
            f'<article class="src {tone(n)}" data-n="{n}" id="src-{n}"><header><span class="fn">{n}</span>'
            f'<span class="ftype">{esc(kind)}</span><b>{esc(revision.file_name)}</b><em class="state {state}">{state}</em></header>'
            f'<div class="where">{esc(chunk.section or revision.title)}</div>'
            f'<div class="facts">{esc(facts)}</div>'
            f'<div class="slip-text">{marked(chunk.text, claim.quote)}</div>'
            f'<div class="ref">{esc(claim.citation)}</div></article>', unsafe_allow_html=True)


# ---------- Inspector ----------

def grid(rows: list[dict]) -> str:
    """Every passage the search considered, one short entry each. They wrap, so nothing scrolls sideways."""
    parts = (("Vec #", "Vector", "Rank in vector search, #{}"), ("Sim.", "Similarity", "Vector similarity to the question, {:.3f}"),
             ("Key #", "Keyword", "Rank in keyword (BM25) search, #{}"), ("Fused", "Fused", "Reciprocal rank fusion of the two ranks, {:.4f}"),
             ("Rerank", "Rerank", "Raw cross-encoder score, {:.2f}"))
    shown = {"Vec #": "#{}", "Sim.": "{:.3f}", "Key #": "#{}", "Fused": "{:.4f}", "Rerank": "{:.2f}"}
    items = []
    for row in rows:
        chips = "".join(f'<span title="{esc(hint.format(row[n]))}"><i>{label}</i> {shown[n].format(row[n])}</span>'
                        for n, label, hint in parts if row[n] is not None)
        state = "Sent to the model" if row["Used"] else "Not sent"
        items.append(f'<li class="{"used" if row["Used"] else ""}"><div class="pl"><b>{esc(row["Passage"])}</b>'
                     f'<em>{state}</em></div><div class="metrics">{chips}</div></li>')
    return f'<p class="panel-h">Passages considered</p><ul class="passages">{"".join(items)}</ul>'


def trace(answer) -> str:
    """What happened to the question, step by step, in the order it happened."""
    found, took = answer.retrieval, answer.seconds
    hits = found.hits
    closest = max((h.dense_score or 0) for h in hits)
    best = max(h.rerank for h in hits)
    sent = sum(h.kept for h in hits)

    def step(kind, title, body, seconds=None):
        time = f'<span class="time">{seconds:.1f}s</span>' if seconds is not None else ""
        return f'<li class="{kind}">{time}<b>{esc(title)}</b><br>{body}</li>'

    steps = [step("", "Search", f"{len(hits)} passages ranked, {sent} kept." + (" Matching words only." if found.degraded else ""), took.get("search")),
             step("stop" if answer.refusal_stage == "relevance" else "", "Relevance check",
                  f"Best similarity {closest:.3f} (cutoff {config.DENSE_CUTOFF}), best reranker score {best:.2f} "
                  f"(cutoff {config.RERANK_CUTOFF}). Refused only when both are below. "
                  + ('<span class="stopword">Refused here.</span>' if answer.refusal_stage == "relevance" else "Passed."))]
    if answer.refusal_stage == "relevance":
        steps.append(step("skip", "Model", "Not asked."))
        return f'<ol class="trace">{"".join(steps)}</ol>'
    if answer.status == "service_error":
        steps.append(step("stop", "Model", '<span class="stopword">The service did not respond.</span>'))
        return f'<ol class="trace">{"".join(steps)}</ol>'
    steps.append(step("stop" if answer.refusal_stage == "sufficiency" else "", "Sufficiency check",
                      '<span class="stopword">The model found no answer in the passages.</span>'
                      if answer.refusal_stage == "sufficiency" else "The model found an answer in the passages.",
                      took.get("model")))
    if answer.refusal_stage != "sufficiency":
        left = "".join(f"<br>Left out: {esc(c.text)} ({esc(why)})" for c, why in answer.dropped)
        verdict = ('<span class="stopword">No statement matched its source.</span>' if answer.refusal_stage == "verification"
                   else f"{len(answer.claims)} statement{'s' if len(answer.claims) != 1 else ''} matched a quote in its source.")
        steps.append(step("stop" if answer.refusal_stage == "verification" else "", "Source check", verdict + left))
    return f'<ol class="trace">{"".join(steps)}</ol>'


def inspector(answer):
    found = answer.retrieval
    if not found or not found.hits:
        st.caption("Nothing was found to rank. Add a document first.")
        return
    st.markdown(trace(answer), unsafe_allow_html=True)
    rows = []
    for h in found.hits:
        rows.append({
            "Used": "yes" if h.kept else "", "Passage": place(found, h.chunk_id),
            "Vec #": h.dense_rank, "Sim.": h.dense_score, "Key #": h.bm25_rank, "Fused": h.rrf, "Rerank": h.rerank})
    st.markdown(grid(rows), unsafe_allow_html=True)
    if answer.prompt:
        with st.expander("Exact text sent to the model"):
            st.code(answer.prompt, language=None, wrap_lines=True)
    if answer.output:
        with st.expander("The model's own reply, before the checks"):
            st.code(answer.output.model_dump_json(indent=2), language="json", wrap_lines=True)
    st.caption("Is this answer wrong? Run `manage.py why --expect 'words from the right answer'` to find the step that caused it.")


# ---------- Documents ----------

def folders_html(versions) -> str:
    """One folder per document. Its versions are the sheets inside, newest nearest the front."""
    by_doc: dict[str, list] = {}
    for r in versions:
        by_doc.setdefault(r.doc_id, []).append(r)
    cards = []
    for rs in by_doc.values():
        rs.sort(key=lambda r: (r.effective_date, r.version), reverse=True)
        sheets = "".join(
            f'<div class="sheet s{i}"><b>Version {esc(r.version)}</b><em class="{states[r.revision_id]}">{states[r.revision_id]}</em>'
            f'<small>effective {r.effective_date:%d %B %Y}, {esc(r.file_name)}</small></div>'
            for i, r in list(enumerate(rs))[:3])
        top = rs[0]
        state = states[top.revision_id]
        count = f"{len(rs)} version{'s' if len(rs) != 1 else ''}"
        cards.append(
            f'<article class="folder" tabindex="0" aria-label="{esc(top.title)}, {count}"><div class="back"><span class="tab">{esc(top.category)}</span></div>'
            f'{sheets}<div class="front"><div class="ftitle">{esc(top.title)}</div><p>{count}, newest is version {esc(top.version)}</p>'
            f'<div class="foot {state}"><i></i>{state}</div></div></article>')
    return f'<div class="folders">{"".join(cards)}</div>'


def remove_panel(kb):
    versions = kb.registry.revisions()
    if not versions:
        st.caption("There is nothing to remove yet.")
        return
    st.caption("The version stops answering questions. Other versions of the same document stay.")
    choice = st.selectbox("Version to remove", versions, label_visibility="collapsed",
                          format_func=lambda r: f"{r.title}, version {r.version} ({r.file_name})")
    sure = st.checkbox("Yes, remove this version from the knowledge base", key="confirm-remove")

    def remove_chosen():
        kb.remove(choice.revision_id)
        st.session_state["confirm-remove"] = False         # one confirmation removes one version

    st.button("Remove version", disabled=not sure, on_click=remove_chosen)


def counted(number: int, one: str) -> str:
    return f"{number} {one}{'' if number == 1 else 's'}"


def read_file(file):
    """Parse an upload once. The page reruns on every click, and a scan takes seconds a page."""
    if st.session_state.get("parsed", (None,))[0] != file.file_id:
        bar = st.empty()

        def progress(page, pages, scanned):
            if scanned or pages > 20:
                bar.progress((page - 1) / pages, f"{'Reading the scan' if scanned else 'Reading'}, page {page} of {pages}")

        try:
            st.session_state.parsed = file.file_id, parse(file.getvalue(), file.name, progress)
        finally:
            bar.empty()
    return st.session_state.parsed[1]


def reading_report(document):
    """What was found in the file, so a bad scan or a broken table is seen before it is indexed."""
    kinds = [b.kind for b in document.blocks]
    links = sum(len(b.links) for b in document.blocks)
    found = [counted(kinds.count("text"), "paragraph")]
    found += [counted(n, name) for n, name in ((kinds.count("table"), "table"), (kinds.count("figure"), "picture"), (links, "link")) if n]
    st.caption(f"Found {', '.join(found)}.")
    if document.scanned:
        pages = ", ".join(map(str, document.scanned[:8])) + (" and more" if len(document.scanned) > 8 else "")
        st.info(f"Read from a scan: page {pages}. Check names and numbers below before you index it.")
    if document.unread:
        st.warning(f"No words were found on page {', '.join(map(str, document.unread))}. Only a description could make "
                   f"{'it' if len(document.unread) == 1 else 'them'} searchable.")
    with st.expander("See what was read", expanded=bool(document.scanned)):
        with st.container(height=280, border=False):
            for block in document.blocks[:80]:
                place = ", ".join(str(p) for p in (f"page {block.page}" if block.page else None, block.section) if p)
                body = "".join(f"<p>{esc(part)}</p>" for part in (block.caption, block.text, *block.notes, *(f"Link: {x}" for x in block.links)) if part)
                if block.kind == "table":
                    head = "".join(f"<th>{esc(c)}</th>" for c in block.columns)
                    rows = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in block.rows)
                    body = f'<div class="scroll"><table>{f"<tr>{head}</tr>" if any(block.columns) else ""}{rows}</table></div>' + body
                st.markdown(f'<div class="read"><small>{esc(place)}</small>{body}</div>', unsafe_allow_html=True)
            if len(document.blocks) > 80:
                st.caption(f"And {len(document.blocks) - 80} more.")


def upload_panel(kb):
    file = st.file_uploader(f"PDF, TXT or MD, up to {config.MAX_FILE_BYTES // 1024 ** 2} MB", type=["pdf", "txt", "md"],
                            key=f"upload-{st.session_state.get('uploads', 0)}")
    if not file:
        return
    try:
        document = read_file(file)
    except DocumentError as error:
        st.error(str(error))
        return
    reading_report(document)
    found = document.found
    stem = re.sub(r"[^a-z0-9]+", "-", file.name.rsplit(".", 1)[0].lower()).strip("-")
    try:
        found_date = date.fromisoformat(str(found.get("effective_date", "")))
    except ValueError:
        found_date = date.today()
    with st.form("identity", border=False):
        st.markdown("**Check these details before indexing**")
        st.caption("We filled in what we could read from the file. Change anything that is wrong.")
        values = {}
        values["title"] = st.text_input("Title", found.get("title") or stem.replace("-", " ").title(),
                                        help="The name people will see next to answers from this document.")
        left, right = st.columns(2)
        with left:
            values["doc_id"] = st.text_input("Document ID", found.get("doc_id") or stem,
                                             help="Groups the versions of one document. Use the same ID for every version of it, "
                                                  "and a new ID for a different document.")
            st.caption("Same ID, different versions.")
            values["version"] = st.text_input("Version", found.get("version") or "1",
                                              help="A number such as 2 or 2.1. The highest version in force is the current one; "
                                                   "older versions are kept but no longer answer questions.")
            st.caption("The highest number wins.")
        with right:
            values["category"] = st.text_input("Category", found.get("category") or "general",
                                               help="What kind of document this is, such as pricing, policies or faq. "
                                                    "When documents disagree, the category helps decide which one to trust.")
            st.caption("Pricing, policies, faq and so on.")
            values["effective_date"] = st.date_input("Effective date", found_date, format="YYYY-MM-DD",
                                                     help="The day this version becomes valid. A date in the future keeps it "
                                                          "scheduled: it will not answer questions until then.")
            st.caption("Valid from this day.")
        replace = st.checkbox("Replace this version if it already exists with different content",
                              help="Leave this off unless you are uploading a corrected copy of a version that is already indexed.")
        pictures = min(len(document.figures), config.MAX_DESCRIBED_FIGURES)
        describe = bool(pictures) and st.checkbox(
            f"Describe {counted(pictures, 'picture')} with AI",
            help="Makes charts and diagrams answer questions. It sends the pictures to Gemini in one request. "
                 "Answers that use a description say so. Without it, only captions and words inside pictures are searched.")
        if not st.form_submit_button("Index document", type="primary"):
            return
    try:
        with st.spinner("Reading and indexing the document"):
            identity = Identity(**values)                # checked first, so a typing slip costs no request
            if describe and kb.situation(document, identity) != "unchanged":
                document = describe_figures(document, Describer())
            result = kb.add(document, identity, replace=replace)
    except ValueError as error:                              # includes pydantic's ValidationError
        problems = error.errors() if hasattr(error, "errors") else []
        st.error("; ".join(f"{p['loc'][0]}: {p['msg']}" for p in problems) or str(error))
    except (NeedsConfirmation, ServiceError) as error:
        st.warning(str(error))
    else:
        st.session_state.uploads = st.session_state.get("uploads", 0) + 1
        st.session_state.flash = ("The same file is already indexed. Nothing changed." if result.situation == "unchanged"
                                  else f"Added {result.revision.title}, version {result.revision.version}: {result.chunks} passages.")
        st.rerun()


# ---------- Page ----------

st.markdown(STYLE, unsafe_allow_html=True)

try:
    kb, reranker, generate = services()
except ServiceError as error:
    st.error(str(error))
    st.stop()

revisions = kb.registry.revisions()
states = {r.revision_id: kb.registry.label(r) for r in revisions}
documents = len({r.doc_id for r in revisions})

status = ('<div class="status warn">Needs reindexing</div>' if kb.needs_reindex
          else f'<div class="status">Ready, {documents} documents</div>')

with st.sidebar:
    st.markdown(f'<div class="brand"><span class="logo">{BOOK}</span><span class="name">BrandStory<small>Knowledge desk</small></span></div>'
                f'{status}', unsafe_allow_html=True)
    page = st.radio("Go to", ["Ask", "Documents"], label_visibility="collapsed", key="nav")
    st.markdown('<div class="side-h">Collection</div>', unsafe_allow_html=True)
    current = sum(1 for v in states.values() if v == "current")
    st.markdown(f'<div class="coll"><div><b>{documents}</b><span>documents</span></div>'
                f'<div><b>{current}</b><span>current</span></div></div>', unsafe_allow_html=True)
    for r in revisions:
        st.markdown(f'<div class="docrow"><i class="{states[r.revision_id]}"></i>'
                    f'<span>{esc(r.title)}<small>version {esc(r.version)}, {states[r.revision_id]}</small></span></div>',
                    unsafe_allow_html=True)

if kb.needs_reindex:
    st.warning("Some documents were indexed with different settings, so searches may miss them. "
               "Close the app and run: python manage.py reindex")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))


def use_question(text: str):
    st.session_state.q = text          # fills the box only; nothing is searched until the person presses Ask


def turn(kb, index: int, question: str, answer, old: bool, latest: bool):
    """One exchange: the question as a bubble, then the answer under it."""
    st.markdown(f'<div class="bubble-row"><div class="bubble{" latest" if latest else ""}">{esc(question)}</div></div>',
                unsafe_allow_html=True)
    answer_panel(kb, answer, old)
    if old and answer.retrieval is not None:
        st.button("Show its sources", key=f"view-{index}", icon=":material/subdirectory_arrow_right:",
                  on_click=lambda i=index: st.session_state.update(view=i))


SCROLL = ("<script>const m=window.parent.document.querySelector('[data-testid=\"stMain\"]');"
          "const t=[...window.parent.document.querySelectorAll('.bubble-row')].pop();"
          "if(t){setTimeout(()=>t.scrollIntoView({behavior:'smooth',block:'start'}),120);}</script>")


def ask_page():
    history = st.session_state.setdefault("history", [])
    st.markdown('<h1 class="desk-title">Ask the documents</h1>', unsafe_allow_html=True)
    desk, side = st.columns([3, 2], gap="large")
    with desk:
        turns = st.container()                       # filled below, once the new answer (if any) exists
        with st.container(key="composer"):
            with st.form("question", border=False, clear_on_submit=True):
                st.text_input("Your question", key="q", placeholder="Ask about a plan, a price or a policy",
                              label_visibility="collapsed")
                pick, send = st.columns([5, 2], vertical_alignment="center")
                with pick:
                    mode_label = st.radio("Which versions to search", ["Current versions", "All versions"],
                                          horizontal=True, label_visibility="collapsed",
                                          help="Current versions ignores documents that a newer version replaced. "
                                               "All versions includes them, so you can compare old and new.")
                with send:
                    asked_now = st.form_submit_button("Ask", type="primary", icon=":material/arrow_upward:")
            st.caption("Each question is answered on its own. Earlier questions are not remembered.")

        question = " ".join(str(st.session_state.get("q", "")).split()) if asked_now else ""
        previous = len(history)
        with turns:
            if history:
                _, clear = st.columns([5, 2])
                clear.button("Clear conversation", key="clear", width="stretch",
                             on_click=lambda: st.session_state.update(history=[], view=None))
            if not history and not asked_now:
                st.markdown(f'<div class="empty-chat"><b>What would you like to know?</b><span>Answers come only from '
                            f'<b style="display:inline;font-size:inherit;font-family:inherit">{documents} company documents</b> '
                            f'({len(revisions)} versions), each with the page it was read from. If they don\'t say, you get a '
                            'refusal, not a guess.</span></div>', unsafe_allow_html=True)
            viewed = st.session_state.get("view")
            viewed = len(history) - 1 if viewed is None or viewed >= len(history) else viewed
            for i, (asked, answer) in enumerate(history):
                turn(kb, i, asked, answer, old=asked_now or i != viewed, latest=False)
            if asked_now:
                mode = "current" if mode_label == "Current versions" else "audit"
                try:
                    if not question:
                        raise ValueError("Type a question first.")
                    st.markdown(f'<div class="bubble-row"><div class="bubble latest">{esc(question)}</div></div>', unsafe_allow_html=True)
                    slot = st.empty()

                    def show_progress(step, seconds):
                        done = [(STEPS[name][1], seconds[name]) for name in STEPS if name in seconds]
                        slot.markdown(run_card(done, STEPS[step][0]), unsafe_allow_html=True)

                    answer = ask(kb, reranker, generate, question, mode, progress=show_progress)
                except ValueError as error:
                    st.warning(str(error))
                else:
                    slot.empty()
                    history.append((question, answer))
                    save(record(question, answer, mode))
                    st.session_state.view = None
                    answer_panel(kb, answer, False)
                    st.iframe(SCROLL, height=1)          # scrolls the new question into view
            if not history:
                if not revisions:
                    st.markdown('<div class="empty"><b>The desk is empty.</b>Add a document on the Documents page, '
                                'then ask about it here.</div>', unsafe_allow_html=True)
                st.caption("Not sure what to ask? Pick one to fill the box, then press Ask.")
                for pair in (DEMO_QUESTIONS[:2], DEMO_QUESTIONS[2:]):
                    for column, text in zip(st.columns(2, gap="small"), pair):
                        column.button(text, key=f"demo-{text}", on_click=use_question, args=(text,), width="stretch")

    with side:
        with st.container(key="evidence"):
            shown = None
            if history:
                at = st.session_state.get("view")
                at = len(history) - 1 if at is None or at >= len(history) else at
                shown = history[at]
            sources_tab, inspect_tab = st.tabs(["Sources", "How it was found"],
                                               key=f"side-{len(history)}-{st.session_state.get('view')}")
            with sources_tab:
                if shown:
                    st.markdown(f'<p class="viewing">For: <b>{esc(shown[0])}</b></p>', unsafe_allow_html=True)
                    sources_panel(shown[1])
                else:
                    st.caption("Sources appear here. Each statement in an answer is footnoted to the passage it was read from, "
                               "with the quoted words marked.")
            with inspect_tab:
                if shown:
                    inspector(shown[1])
                else:
                    st.caption("Ask a question to see how the passages were found and ranked.")


def documents_page():
    superseded = sum(1 for v in states.values() if v == "superseded")
    head, actions = st.columns([4, 6], gap="large", vertical_alignment="bottom")
    with head:
        st.markdown('<h1 class="desk-title">Documents</h1>', unsafe_allow_html=True)
        st.markdown(f'<p class="desk-sub">{documents} documents, {len(revisions)} versions'
                    f'{f", {superseded} replaced by a newer version" if superseded else ""}. '
                    'Hover a folder to see its versions. Only the current version answers questions.</p>', unsafe_allow_html=True)
    with actions:                                    # the two things people do here, always in reach
        add, remove = st.columns(2, gap="small")
        with add:
            with st.popover("Add a document", icon=":material/upload_file:", width="stretch"):
                upload_panel(kb)
        with remove:
            with st.popover("Remove a version", icon=":material/delete:", width="stretch"):
                remove_panel(kb)
    if revisions:
        st.markdown(folders_html(revisions), unsafe_allow_html=True)
    else:
        st.markdown('<div class="empty"><b>No documents yet.</b>Use Add a document to index your first one.</div>', unsafe_allow_html=True)


if page == "Ask":
    ask_page()
else:
    documents_page()
