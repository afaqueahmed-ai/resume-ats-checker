# Resume ATS Checker

A free Streamlit web app that checks how well a CV matches a job description and whether
applicant tracking systems (ATS) can read it well.

## Features

- Upload a CV as PDF, DOCX or TXT, or paste the text
- Keyword match score against a pasted job description, with found and missing keywords
- CV structure checklist: contact details, standard sections, length, numbers in achievements,
  action verbs, weak phrases, and unnecessary personal details
- Overall score out of 100 with clear fixes
- No paid APIs and no stored data: everything is processed in memory

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run tests

```bash
pip install pytest
pytest
```

## Deploy for free on Streamlit Community Cloud

1. Push this repository to GitHub (public).
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click "Create app", select this repository, branch `main`, main file `app.py`.
4. Click "Deploy".

Free apps go to sleep after a period without visitors; opening the link and pressing the
wake-up button starts them again.

## How scoring works

- Keyword score: important terms are extracted from the job description (known skills are
  weighted higher) and checked against the CV.
- Structure score: weighted rule checks on the CV text.
- Overall score: 65% keyword match + 35% structure when a job description is given,
  otherwise the structure score alone.

Scores are estimates. Real ATS products differ, so use the result as guidance.

## Project layout

```
app.py             Streamlit interface
analyzer.py        Scoring and keyword logic
tests/             Unit tests
requirements.txt   Dependencies
```
