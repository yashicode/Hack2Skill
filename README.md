# Year-in-Review Analyst

An evidence-backed reflection on your year. Upload your records (CSV or text), and the app tells the story of your year using calculated facts first, with AI interpretation that has to cite the records behind it.

## Vertical

Personal reflection and self-review. The app is aimed at people who keep records of their year (journal entries, calendar events, expenses and project work) and want an honest picture of what those records show, including what they don't show.

## Approach

- **Python calculates, Gemini interprets.** Totals, monthly counts, categories, expenses, gaps and turning points are computed in Python. Gemini receives an evidence list and writes claims about it.
- **Every AI claim is checked.** Each claim must cite evidence IDs that exist. Any number or ISO date in the claim must appear in the cited evidence. Claims that fail are removed and counted, never shown.
- **Privacy first.** Records are private by default. Private records are excluded from shareable reports and are only sent to Gemini after you tick the consent box.
- **Gaps are not events.** A month with no records means nothing was logged. It is never read as inactivity, and a drop to zero is not counted as a turning point.

## How it works

1. **Upload Data:** CSV or text entries are validated row by row. Invalid rows are listed with the reason. Duplicates are flagged, not removed.
2. **Your Story:** a year selector, a cover, an AI opening reflection (optional), a year-in-numbers strip, quarterly chapters, and a turning-point timeline.
3. **Explore Your Data:** monthly charts, categories, projects, expenses per currency, and AI insights with their evidence.
4. **AI Analyst:** answers questions using only the records retrieved for that question, and can reconsider its own conclusions.
5. **Next-Year Plan:** editable recommendations, each tied to evidence. Download as Markdown.
6. **Share Your Review:** a Markdown report built only from shareable records.
7. **Privacy:** set each record to private or shareable, or delete records.

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your key to `.env`:

```
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.0-flash
```

Run the app:

```powershell
streamlit run app.py
```

Run the tests (these do not call Gemini):

```powershell
python -m pytest -q
```

A sample dataset for a full year is in `sample_data/full_year_2026.csv`. Upload it with source type "calendar".

## Assumptions

- Dates are ISO (`2026-05-01`) or a few unambiguous written forms. Slash dates such as `05/30/2026` are rejected because they can't be read reliably.
- Amounts are plain decimals (`125.50`). Amounts with thousands separators are rejected.
- Undated records are kept, but they are excluded from charts and turning points.
- A turning point is a change of at least 50% between two months that both have records.
- The validator checks numbers and dates only. It does not check every word in a claim.

## Limits

- Gemini's interpretations are checked for evidence, not for truth. Read them as suggestions.
- "Recorded events" measures logging, not the activity itself. A person who logs less may look less active.
- The story is calculated from one year at a time. It does not compare years.
- The tests cover the analysis, validation and privacy logic. They do not test the visual layout.
- Deployment and the final design pass are still in progress.