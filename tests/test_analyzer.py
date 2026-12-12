import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer import analyze, extract_keywords, keyword_match

GOOD_CV = """
Ali Khan
ali@example.com | +92 300 1234567 | github.com/ali

Education
BS Artificial Intelligence, 2025

Experience
Built a Python data pipeline that cut report time by 40%.
Developed a machine learning model with 92% accuracy.
Led a team of 5 interns and automated 12 weekly tasks.
Designed SQL dashboards used by 30 staff.

Skills
Python, SQL, machine learning, pandas, git

Projects
Streamlit resume checker deployed for 200 users.
""" + ("Delivered results across many projects. " * 40)

JD = "We need a Python developer with SQL, machine learning and Tableau. Python and SQL required."


def test_keywords_include_skills():
    kw = extract_keywords(JD)
    assert "python" in kw and "sql" in kw and "machine learning" in kw


def test_match_and_missing():
    km = keyword_match(GOOD_CV, JD)
    assert "python" in km["matched"]
    assert "tableau" in km["missing"]


def test_score_range_and_structure():
    rep = analyze(GOOD_CV, JD)
    assert 0 <= rep.score <= 100
    assert rep.structure_score >= 70


def test_personal_details_flagged():
    rep = analyze("CNIC 12345 father name Ahmed " + GOOD_CV)
    failed = [c.label for c in rep.checks if not c.passed]
    assert "No unnecessary personal details" in failed


def test_no_jd_still_works():
    rep = analyze(GOOD_CV)
    assert rep.keyword_score == 0 and rep.score == rep.structure_score
