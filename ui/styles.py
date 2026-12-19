"""Design tokens and global CSS for the Year-in-Review Analyst."""

import streamlit as st

COLORS: dict[str, str] = {
    "primary": "#245B57",
    "navy": "#17212B",
    "muted_teal": "#5C8D84",
    "background": "#F5F7F6",
    "card": "#FFFFFF",
    "secondary_background": "#EDF2F0",
    "text_secondary": "#596574",
    "text_muted": "#697783",
    "positive": "#2E7D64",
    "attention": "#B7791F",
    "information": "#356B9A",
    "error": "#B54747",
    "border": "#E2E8E5",
}

FONT_STACK = 'Inter, "Segoe UI", system-ui, -apple-system, sans-serif'
READING_WIDTH = "100%"


def _build_css() -> str:
    c = COLORS
    return f"""
<style>
:root {{
    --yir-primary: {c['primary']};
    --yir-navy: {c['navy']};
    --yir-border: {c['border']};
    --yir-card: {c['card']};
}}

/* Scale every rem-based size with the window: about 18px on a laptop, up to 20px on large screens. */
html {{
    font-size: clamp(16px, 0.6vw + 10px, 20px);
}}

html, body, .stApp {{
    font-family: {FONT_STACK};
}}
.stApp {{
    background-color: {c['background']};
    color: {c['navy']};
}}

/* Reading column: centred, with a comfortable line length. */
.block-container {{
    max-width: {READING_WIDTH};
    padding-top: 2.5rem;
    padding-bottom: 4rem;
    padding-left: clamp(1.25rem, 3vw, 5rem);
    padding-right: clamp(1.25rem, 3vw, 5rem);
}}

h1, h2, h3, h4 {{
    color: {c['navy']};
    letter-spacing: -0.01em;
    line-height: 1.2;
    margin-top: 1.75rem;
    margin-bottom: 0.75rem;
}}
h1 {{ font-size: clamp(2.25rem, 1.6rem + 2.5vw, 3rem); }}
h2 {{ font-size: clamp(1.6875rem, 1.4rem + 1.2vw, 2.125rem); }}
h3 {{ font-size: clamp(1.3125rem, 1.15rem + 0.8vw, 1.625rem); }}
h4 {{ font-size: clamp(1.0625rem, 1rem + 0.3vw, 1.25rem); }}

/* Body text rendered by Streamlit. The selector is specific enough to beat Streamlit's own rule. */
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {{
    font-size: 1.1875rem;
    line-height: 1.65;
}}

/* Cover hero: a teal panel that opens the story. */
.yir-hero {{
    background: linear-gradient(135deg, {c['primary']} 0%, {c['navy']} 100%);
    border-radius: 18px;
    padding: 3rem 3.5rem;
    margin-bottom: 1rem;
}}
.yir-hero h1 {{
    color: #FFFFFF;
    margin-top: 0.25rem;
}}
.yir-hero p {{
    color: #E6EFEC;
    font-size: 1.3125rem;
    max-width: 42rem;
}}
.yir-eyebrow {{
    text-transform: uppercase;
    letter-spacing: 0.14em;
    font-size: 0.9rem !important;
    color: #CFE3DD !important;
    margin-bottom: 0 !important;
}}

/* Captions and small print: secondary colour for contrast. */
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {{
    color: {c['text_secondary']};
    font-size: 1.0625rem;
    line-height: 1.5;
}}

/* Metric cards. */
[data-testid="stMetric"] {{
    background-color: {c['card']};
    border: 1px solid {c['border']};
    border-radius: 14px;
    padding: 1.25rem 1.5rem;
}}
[data-testid="stMetricValue"] {{
    font-size: 2.5rem;
    color: {c['primary']};
    line-height: 1.2;
}}
[data-testid="stMetricLabel"] p {{
    font-size: 1.0625rem;
    color: {c['text_secondary']};
}}

/* Bordered containers (chapters, timeline, AI results) become cards with an accent edge. */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {c['card']};
    border-radius: 14px;
    border-left: 4px solid {c['primary']};
}}

/* Sidebar: a clear panel, with readable labels. */
[data-testid="stSidebar"] {{
    background-color: {c['secondary_background']};
    border-right: 1px solid {c['border']};
}}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {{
    font-size: 1.0625rem;
}}

[data-testid="stExpander"] {{
    background-color: {c['card']};
    border-radius: 10px;
}}

a {{
    color: {c['information']};
}}
.yir-muted {{
    color: {c['text_secondary']};
    font-size: 1.0625rem;
}}
:focus-visible {{
    outline: 3px solid {c['information']};
    outline-offset: 2px;
}}

/* Tablet and phone: tighter margins, metrics wrap into two per row. */
@media (max-width: 768px) {{
    html {{
        font-size: 16px;
    }}
    .block-container {{
        padding-left: 1rem;
        padding-right: 1rem;
    }}
    .yir-hero {{
        padding: 2rem 1.5rem;
        border-radius: 14px;
    }}
    [data-testid="stHorizontalBlock"] {{
        flex-wrap: wrap;
        gap: 0.75rem;
    }}
    [data-testid="stColumn"] {{
        min-width: 45%;
        flex: 1 1 45%;
    }}
}}

@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
        animation: none !important;
        transition: none !important;
        scroll-behavior: auto !important;
    }}
}}
</style>
"""


def inject_global_styles() -> None:
    """Apply the global design tokens and typography to the current page."""
    st.markdown(_build_css(), unsafe_allow_html=True)