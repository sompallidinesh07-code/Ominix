"""Omnix design layer.

Colour, type and radius live in ``.streamlit/config.toml`` — Streamlit applies
those natively, so they cannot be cancelled out by stray selectors. This module
holds only what native theming can't express: the vertical rhythm of the page,
the shape of a user's message bubble, and a handful of shared components.

Two rules keep the styling honest:

1. Every custom rule is scoped to a ``st.container(key=...)``, which Streamlit
   renders as a ``.st-key-<key>`` class. This is the supported hook.
2. No rule targets a bare ``<div>`` written into ``st.markdown``. Streamlit puts
   each element in its own container, so an unclosed wrapper div never actually
   wraps the widgets that follow it — which is why the previous stylesheet had
   almost no effect.
"""

from __future__ import annotations

import streamlit as st

# ── Tokens ───────────────────────────────────────────────────
# Mirrors config.toml. Referenced only by the rules below.
BG = "#09090B"
SURFACE = "#18181D"
SURFACE_RAISED = "#202027"
BORDER = "#27272A"
BORDER_SOFT = "#202024"
TEXT = "#FAFAFA"
MUTED = "#A1A1AA"
FAINT = "#71717A"
ACCENT = "#DC2626"
ACCENT_HOVER = "#F87171"
ACCENT_SOFT = "#FCA5A5"

MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
DISPLAY = "'Outfit', 'Inter', sans-serif"


def _stylesheet(narrow: bool) -> str:
    measure = (
        ".stMainBlockContainer{max-width:860px}" if narrow else ""
    )
    return f"""
<style>
/* ── Page rhythm ─────────────────────────────────────────── */
.stMainBlockContainer{{
    padding-top:1.6rem;
    padding-bottom:6.5rem;
}}
{measure}

[data-testid="stSidebar"]{{
    background:{ "#111114" };
    border-right:1px solid {BORDER};
}}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{{
    padding-top:1.1rem;
}}
[data-testid="stHeader"]{{
    background:rgba(9,9,11,.92);
    border-bottom:1px solid {BORDER_SOFT};
    backdrop-filter:blur(12px);
}}
[data-testid="stAppViewContainer"]{{
    background:
        radial-gradient(circle at 82% -12%, rgba(220,38,38,.09), transparent 28rem),
        {BG};
}}

/* ── Native controls ───────────────────────────────────────── */
.stButton > button, .stDownloadButton > button, .stLinkButton > button{{
    min-height:40px;
    border-radius:8px !important;
    font-weight:600 !important;
    transition:background-color .16s ease,border-color .16s ease,transform .16s ease,box-shadow .16s ease;
}}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"]{{
    background:linear-gradient(135deg,{ACCENT},{ "#7F1D1D" }) !important;
    border:1px solid {ACCENT} !important;
    color:#fff !important;
    box-shadow:0 8px 22px rgba(220,38,38,.16);
}}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover{{
    background:linear-gradient(135deg,{ACCENT_HOVER},{ACCENT}) !important;
    border-color:{ACCENT_HOVER} !important;
    transform:translateY(-1px);
}}
.stButton > button[kind="secondary"], .stDownloadButton > button[kind="secondary"]{{
    background:{SURFACE} !important;
    border:1px solid {BORDER} !important;
}}
.stButton > button[kind="secondary"]:hover, .stButton > button[kind="tertiary"]:hover{{
    border-color:{ACCENT} !important;
    color:{TEXT} !important;
}}
.stTextInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"] > div{{
    background:{SURFACE} !important;
}}
.stTextInput input:focus, .stTextArea textarea:focus{{
    border-color:{ACCENT} !important;
    box-shadow:0 0 0 1px {ACCENT} !important;
}}
.stTabs [data-baseweb="tab-list"]{{
    border-bottom:1px solid {BORDER};
    gap:.35rem;
}}
.stTabs [data-baseweb="tab"]{{
    height:44px;
    font-weight:600;
}}
.stTabs [aria-selected="true"]{{
    border-bottom-color:{ACCENT} !important;
}}
[data-testid="stFileUploader"]{{
    border:1px dashed {BORDER};
    border-radius:10px;
    background:{SURFACE};
}}
[data-testid="stFileUploader"]:hover{{
    border-color:{ACCENT};
}}
[data-testid="stChatInput"] textarea{{
    background:{SURFACE_RAISED} !important;
    border:1px solid {BORDER} !important;
}}

/* Conversation messages are plain text rows, never chat bubbles. */
[class*="st-key-omnix-user-message-"],
[class*="st-key-omnix-assistant-message-"]{{
    background:transparent !important;
    border:0 !important;
    box-shadow:none !important;
    border-radius:0 !important;
}}
[class*="st-key-omnix-user-message-"]{{
    max-width:85%;
    margin-left:auto;
}}
[class*="st-key-omnix-assistant-message-"]{{
    max-width:85%;
    margin-right:auto;
}}

/* ── Eyebrow: monospace label with a rule running to the edge.
      Marks section boundaries without the weight of a divider. ── */
.omnix-eyebrow{{
    display:flex; align-items:center; gap:.7rem;
    font-family:{MONO};
    font-size:10.5px; font-weight:500; letter-spacing:.15em;
    text-transform:uppercase; color:{FAINT};
    margin:.2rem 0 .7rem;
}}
.omnix-eyebrow::after{{
    content:""; flex:1; height:1px; background:{BORDER_SOFT};
}}

/* ── Page header ─────────────────────────────────────────── */
[class*="st-key-omnix-head-"]{{
    border-bottom:1px solid {BORDER_SOFT};
    padding-bottom:.85rem;
    margin-bottom:1.15rem;
}}
[class*="st-key-omnix-mark-"]{{
    background:linear-gradient(135deg,rgba(220,38,38,.24),rgba(127,29,29,.12));
    border:1px solid rgba(239,68,68,.34);
    border-radius:10px;
    width:40px; min-width:40px; height:40px;
    display:flex; align-items:center; justify-content:center;
}}
[class*="st-key-omnix-mark-"] p{{ color:{ACCENT_SOFT}; margin:0; line-height:1; }}
.omnix-head-title{{
    font-family:{DISPLAY};
    font-size:19px; font-weight:600; letter-spacing:-.01em;
    color:{TEXT}; margin:0; line-height:1.25;
}}
.omnix-head-sub{{
    font-size:12.5px; color:{MUTED}; margin:2px 0 0; line-height:1.4;
}}

/* ── Welcome hero ────────────────────────────────────────── */
.omnix-hero-title{{
    font-family:{DISPLAY};
    font-size:36px; font-weight:600; letter-spacing:-.03em;
    color:{TEXT}; margin:.2rem 0 .35rem; line-height:1.05;
}}
.omnix-hero-sub{{
    font-size:14.5px; color:{MUTED}; margin:0 0 .2rem;
    line-height:1.55; max-width:46ch;
}}

/* ── Workspace switcher ──────────────────────────────────── */
.st-key-omnix-nav{{ margin-bottom:.4rem; }}

/* ── Suggestion chips: buttons that read as quiet prompts ── */
.st-key-omnix-suggest button{{
    border-color:{BORDER} !important;
    background:transparent !important;
    color:{MUTED} !important;
    font-size:13px !important;
    font-weight:400 !important;
    padding:.28rem .7rem !important;
}}
.st-key-omnix-suggest button:hover{{
    border-color:{ACCENT} !important;
    color:{TEXT} !important;
    background:{SURFACE} !important;
}}

/* ── Stat tiles: figures set in mono so columns line up ──── */
.omnix-stat-val{{
    font-family:{MONO};
    font-size:21px; font-weight:500; color:{TEXT};
    line-height:1.15; letter-spacing:-.02em;
}}
.omnix-stat-lbl{{
    font-size:10.5px; font-weight:500; letter-spacing:.09em;
    text-transform:uppercase; color:{FAINT}; margin-top:3px;
}}

/* ── Document / code reading pane ────────────────────────── */
.omnix-reader{{
    background:{BG};
    border:1px solid {BORDER};
    border-radius:10px;
    padding:1rem 1.15rem;
    height:430px; overflow-y:auto;
    font-size:13.5px; line-height:1.65; color:#CDD3DB;
    white-space:pre-wrap; word-wrap:break-word;
}}
.omnix-reader::-webkit-scrollbar{{ width:9px; }}
.omnix-reader::-webkit-scrollbar-thumb{{
    background:#2A3140; border-radius:9px;
}}

/* ── Search results ─────────────────────────────────────── */
.omnix-result-host{{
    font-family:{MONO}; font-size:10.5px; letter-spacing:.04em;
    color:{ACCENT_SOFT}; margin-bottom:.3rem;
    overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
}}
.omnix-result-title{{
    font-size:14.5px; font-weight:600; color:{TEXT};
    margin:0 0 .3rem; line-height:1.35;
}}
.omnix-result-body{{
    font-size:13px; color:{MUTED}; margin:0; line-height:1.55;
}}

/* ── Sidebar conversation list ────────────────────────────────
   Titles should read as a list, not as a stack of buttons: labels
   flush left, one line each, overflow trimmed rather than wrapped. ── */
.st-key-omnix-chatlist .stButton button{{
    justify-content:flex-start;
    font-weight:400;
    padding-left:.55rem; padding-right:.55rem;
}}
.st-key-omnix-chatlist .stButton button p{{
    max-width:100%; margin:0;
    overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
}}

.st-key-omnix-chatlist .stButton button[kind="secondary"]{{
    border-color:rgba(220,38,38,.42) !important;
    background:rgba(220,38,38,.09) !important;
}}
.st-key-omnix-nav [aria-selected="true"]{{
    background:rgba(220,38,38,.16) !important;
    color:{TEXT} !important;
}}

@media (max-width:768px){{
    .stMainBlockContainer{{
        padding-left:1rem;
        padding-right:1rem;
        padding-top:1rem;
    }}
    [data-testid="stSidebar"]{{
        max-width:86vw;
    }}
    [class*="st-key-omnix-user-message-"],
    [class*="st-key-omnix-assistant-message-"]{{
        max-width:100%;
    }}
    .omnix-hero-title{{
        font-size:30px;
    }}
}}

/* The element holding this stylesheet has no visual content — collapse it so
   it doesn't leave a gap above the first real element. */
.stHtml:has(> style){{ display:none; }}

/* Respect reduced-motion preferences. */
@media (prefers-reduced-motion:reduce){{
    *{{ animation:none !important; transition:none !important; }}
}}
</style>
"""


def apply_chrome(narrow: bool = False) -> None:
    """Inject the scoped stylesheet. Call once per run, before content.

    ``narrow`` caps the measure for conversation view; workspaces need the
    full width for their three-column layouts.
    """
    st.html(_stylesheet(narrow))


# ─────────────────────────────────────────────────────────────
#  Shared components
# ─────────────────────────────────────────────────────────────

def eyebrow(label: str) -> None:
    """A small uppercase section label with a trailing hairline."""
    st.html(f'<div class="omnix-eyebrow">{_escape(label)}</div>')


def page_header(icon: str, title: str, subtitle: str = "") -> None:
    """Header for a workspace or settings page.

    ``icon`` is a Material Symbol name, e.g. ``"description"``. Rendered
    through Streamlit's own icon syntax rather than raw HTML so it always
    matches the icon font the app actually loads. The icon also seeds the
    container keys, keeping them unique if two headers ever share a run.
    """
    with st.container(
        key=f"omnix-head-{icon}", horizontal=True, vertical_alignment="center"
    ):
        with st.container(key=f"omnix-mark-{icon}"):
            st.markdown(f":material/{icon}:")
        with st.container(gap=None):
            st.html(f'<p class="omnix-head-title">{_escape(title)}</p>')
            if subtitle:
                st.html(f'<p class="omnix-head-sub">{_escape(subtitle)}</p>')


def empty_state(icon: str, title: str, body: str) -> None:
    """Shown when a workspace has nothing to work with yet.

    An empty screen is an invitation to act, so this always names the next
    step rather than only reporting the absence.
    """
    with st.container(border=True, horizontal_alignment="center"):
        st.space("small")
        st.markdown(f":material/{icon}:")
        st.markdown(f"**{title}**", text_alignment="center")
        st.caption(body, text_alignment="center")
        st.space("small")


def stat(value: object, label: str) -> None:
    """A single figure with its label. Values are set in mono to align."""
    st.html(
        f'<div class="omnix-stat-val">{_escape(str(value))}</div>'
        f'<div class="omnix-stat-lbl">{_escape(label)}</div>'
    )


def reader(text: str) -> None:
    """A fixed-height scrolling pane for document and file text."""
    st.html(f'<div class="omnix-reader">{_escape(text)}</div>')


def hero(title: str, subtitle: str) -> None:
    """The opening statement on an empty conversation."""
    st.html(
        f'<p class="omnix-hero-title">{_escape(title)}</p>'
        f'<p class="omnix-hero-sub">{_escape(subtitle)}</p>'
    )


def result_card(host: str, title: str, snippet: str, url: str = "") -> None:
    """One web search result: source, headline, extract, then the link."""
    with st.container(border=True):
        st.html(
            f'<div class="omnix-result-host">{_escape(host)}</div>'
            f'<p class="omnix-result-title">{_escape(title)}</p>'
            f'<p class="omnix-result-body">{_escape(snippet)}</p>'
        )
        if url:
            st.link_button("Open", url, icon=":material/open_in_new:")


def _escape(text: object) -> str:
    """Escape text bound for raw HTML.

    Uploaded documents, model output and search results all end up here, and
    any of them can contain ``<`` or ``&``. Without this they break the
    surrounding layout — or inject markup.
    """
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
