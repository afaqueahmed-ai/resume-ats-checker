"""Core logic for the Resume ATS Checker. Pure Python, no paid APIs."""
import re
from collections import Counter
from dataclasses import dataclass, field

STOPWORDS = set(
    """a an the and or of to in for on with as at by from is are be been being this that these
    those it its we you your our their they he she i will can should must may have has had do does
    did not no but if than then so such via per etc using use used able including within across
    over into out up about more most other any all each who whom which what when where while also
    well strong good excellent ability experience years year work working team role position
    candidate looking required requirements preferred responsibilities responsible job knowledge
    skills skill understanding new make ensure like need needs plus least minimum bonus
    opportunity company join apply based""".split()
)

# Skills get extra weight when they appear in a job description.
SKILLS = set(
    """python java javascript typescript c++ c# sql mysql postgresql mongodb excel powerpoint word
    tableau power bi powerbi pandas numpy scikit-learn tensorflow pytorch keras nlp opencv
    machine learning deep learning data analysis data science data analytics statistics
    react angular vue node.js nodejs django flask fastapi streamlit html css git github docker
    aws azure gcp linux api rest agile scrum figma photoshop seo marketing sales accounting
    communication leadership teamwork research reporting autocad matlab r sap quickbooks
    customer service project management excel""".split()
) | {
    "machine learning", "deep learning", "data analysis", "data science", "data analytics",
    "power bi", "project management", "customer service",
}

ACTION_VERBS = set(
    """built developed designed led managed created implemented improved increased reduced
    launched analyzed delivered automated optimized organized trained achieved established
    coordinated conducted engineered deployed mentored negotiated generated streamlined
    researched presented supported maintained resolved""".split()
)

WEAK_PHRASES = [
    "responsible for", "duties included", "worked on", "helped with", "tasked with",
    "hard working", "hardworking", "team player", "quick learner",
]

SECTION_ALIASES = {
    "Education": ["education", "academic", "qualification"],
    "Experience": ["experience", "employment", "work history", "internship"],
    "Skills": ["skills", "technical skills", "competencies", "technologies"],
    "Projects": ["projects", "project"],
}

TOKEN_RE = re.compile(r"[a-z][a-z0-9+#.\-]*")


def tokenize(text: str) -> list[str]:
    tokens = []
    for tok in TOKEN_RE.findall(text.lower()):
        tok = tok.rstrip(".-")
        if len(tok) >= 1:
            tokens.append(tok)
    return tokens


def extract_keywords(job_description: str, limit: int = 30) -> dict[str, float]:
    """Return {keyword: weight} for the most important terms in the job description."""
    tokens = tokenize(job_description)
    counts: Counter = Counter()
    for tok in tokens:
        if tok in STOPWORDS or len(tok) < 2 or tok.isdigit():
            continue
        counts[tok] += 1
    for a, b in zip(tokens, tokens[1:]):
        if a in STOPWORDS or b in STOPWORDS:
            continue
        phrase = f"{a} {b}"
        if phrase in SKILLS:
            counts[phrase] += 2
    weights: dict[str, float] = {}
    for term, freq in counts.items():
        w = freq * (3 if term in SKILLS else 1)
        if term not in SKILLS and freq < 2:
            # Single-mention generic words are mostly noise.
            w = 0.5
        weights[term] = w
    ranked = sorted(weights.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    return dict(ranked)


def contains_term(resume_tokens_text: str, term: str) -> bool:
    return f" {term} " in resume_tokens_text


def keyword_match(resume: str, job_description: str) -> dict:
    keywords = extract_keywords(job_description)
    if not keywords:
        return {"score": 0, "matched": [], "missing": [], "keywords": {}}
    normalized = " " + " ".join(tokenize(resume)) + " "
    matched, missing = [], []
    total = got = 0.0
    for term, w in keywords.items():
        total += w
        if contains_term(normalized, term):
            matched.append(term)
            got += w
        else:
            missing.append(term)
    return {
        "score": round(100 * got / total) if total else 0,
        "matched": matched,
        "missing": missing,
        "keywords": keywords,
    }


@dataclass
class Check:
    label: str
    passed: bool
    tip: str
    points: int


@dataclass
class Report:
    score: int = 0
    keyword_score: int = 0
    structure_score: int = 0
    matched: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    checks: list = field(default_factory=list)


def structure_checks(resume: str) -> list[Check]:
    low = resume.lower()
    words = len(resume.split())
    checks = []

    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", resume))
    checks.append(Check("Email address present", has_email,
                        "Add a professional email (name@gmail.com) at the top.", 10))

    has_phone = bool(re.search(r"(\+?\d[\d\s\-()]{8,}\d)", resume))
    checks.append(Check("Phone number present", has_phone,
                        "Add a phone number recruiters can call or WhatsApp.", 8))

    has_link = any(k in low for k in ("linkedin.com", "github.com", "portfolio"))
    checks.append(Check("LinkedIn / GitHub / portfolio link", has_link,
                        "Add your LinkedIn or GitHub link. Employers check these.", 7))

    for name, aliases in SECTION_ALIASES.items():
        found = any(re.search(rf"(^|\n)\s*{a}\b", low) for a in aliases)
        checks.append(Check(f"'{name}' section found", found,
                            f"Add a clear heading called '{name}'. ATS software looks for standard headings.",
                            8))

    checks.append(Check("Length is 250-900 words", 250 <= words <= 900,
                        f"Your CV has {words} words. Aim for 1-2 pages (about 350-700 words).", 10))

    numbers = re.findall(r"\b\d+(?:\.\d+)?\s*%|\b\d{2,}\b|\$\s?\d+|rs\.?\s?\d+", low)
    checks.append(Check("Achievements include numbers", len(numbers) >= 3,
                        "Quantify results: 'increased sales by 20%' beats 'improved sales'.", 8))

    tokens = set(tokenize(resume))
    verbs = tokens & ACTION_VERBS
    checks.append(Check("Uses strong action verbs", len(verbs) >= 4,
                        "Start bullets with verbs like built, led, designed, improved, automated.", 7))

    weak = [p for p in WEAK_PHRASES if p in low]
    checks.append(Check("Avoids weak / cliche phrases", not weak,
                        "Replace these phrases: " + ", ".join(weak) + "." if weak else "", 5))

    personal = [p for p in ("cnic", "father name", "father's name", "date of birth", "marital status",
                            "religion", "domicile") if p in low]
    checks.append(Check("No unnecessary personal details", not personal,
                        "Remove: " + ", ".join(personal) + ". Modern CVs leave these out."
                        if personal else "", 5))
    return checks


def analyze(resume: str, job_description: str = "") -> Report:
    checks = structure_checks(resume)
    total_pts = sum(c.points for c in checks)
    earned = sum(c.points for c in checks if c.passed)
    structure = round(100 * earned / total_pts) if total_pts else 0

    report = Report(structure_score=structure, checks=checks)
    if job_description.strip():
        km = keyword_match(resume, job_description)
        report.keyword_score = km["score"]
        report.matched = km["matched"]
        report.missing = km["missing"]
        report.score = round(0.65 * km["score"] + 0.35 * structure)
    else:
        report.score = structure
    return report
