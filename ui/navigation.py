"""Sidebar navigation labels and page selection."""

import streamlit as st

PAGE_STORY = "Your Story"
PAGE_EXPLORE = "Explore Your Data"
PAGE_AI_ANALYST = "AI Analyst"
PAGE_PLAN = "Next-Year Plan"
PAGE_SHARE = "Share Your Review"
PAGE_UPLOAD = "Upload Data"
PAGE_PRIVACY = "Privacy"

PAGES: list[str] = [
    PAGE_STORY,
    PAGE_EXPLORE,
    PAGE_AI_ANALYST,
    PAGE_PLAN,
    PAGE_SHARE,
    PAGE_UPLOAD,
    PAGE_PRIVACY,
]


def select_page() -> str:
    """Render the sidebar navigation and return the selected page label."""
    return st.sidebar.radio("Go to", PAGES)