import html
import io

import streamlit as st

from analyzer import analyze

st.set_page_config(page_title="Resume ATS Checker", page_icon="📄", layout="centered")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 880px; }

.hero {
  background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #06B6D4 100%);
  border-radius: 24px; padding: 2.6rem 2.2rem; color: #fff; margin-bottom: 1.6rem;
  box-shadow: 0 18px 40px -18px rgba(79,70,229,.55);
}
.hero h1 { font-size: 2.3rem; font-weight: 800; margin: 0 0 .5rem; letter-spacing: -.02em; color:#fff; }
.hero p { font-size: 1.05rem; opacity: .92; margin: 0; max-width: 560px; line-height: 1.55; }
.pills { margin-top: 1.1rem; display: flex; gap: .5rem; flex-wrap: wrap; }
.pill { background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.3);
  padding: .3rem .8rem; border-radius: 999px; font-size: .82rem; font-weight: 500; }

.card { background:#fff; border-radius: 18px; padding: 1.4rem 1.5rem; margin-bottom: 1rem;
  border: 1px solid #E8E9F3; box-shadow: 0 6px 20px -12px rgba(30,27,58,.18); }
.card h3 { margin: 0 0 .8rem; font-size: 1.05rem; font-weight: 700; color:#1E1B3A; }

.score-wrap { display:flex; align-items:center; gap:2rem; flex-wrap:wrap; }
.ring { width:150px; height:150px; flex-shrink:0; }
.verdict h2 { margin:0 0 .3rem; font-size:1.5rem; font-weight:800; }
.verdict p { margin:0; color:#5B5877; line-height:1.5; }
.stats { display:flex; gap:.8rem; margin-top:1rem; flex-wrap:wrap; }
.stat { background:#F3F2FF; border-radius:12px; padding:.6rem 1rem; min-width:120px; }
.stat b { display:block; font-size:1.3rem; color:#4F46E5; }
.stat span { font-size:.78rem; color:#6B6890; text-transform:uppercase; letter-spacing:.05em; }

.chip { display:inline-block; padding:.28rem .75rem; margin:.2rem .25rem .2rem 0;
  border-radius:999px; font-size:.84rem; font-weight:500; }
.chip.ok { background:#DCFCE7; color:#166534; }
.chip.miss { background:#FEE2E2; color:#991B1B; }

.check { display:flex; gap:.8rem; padding:.7rem 0; border-bottom:1px solid #F0F0F7; }
.check:last-child { border-bottom:none; }
.dot { width:24px; height:24px; border-radius:50%; flex-shrink:0; display:flex;
  align-items:center; justify-content:center; font-size:.8rem; font-weight:700; color:#fff; }
.dot.ok { background:#22C55E; } .dot.bad { background:#EF4444; }
.check .t { font-weight:600; color:#1E1B3A; }
.check .tip { font-size:.88rem; color:#6B6890; margin-top:.15rem; }

div.stButton > button[kind="primary"] { background: linear-gradient(135deg,#4F46E5,#7C3AED);
  border:none; border-radius:14px; padding:.8rem 1rem; font-weight:700; font-size:1.05rem;
  box-shadow: 0 10px 22px -10px rgba(79,70,229,.7); transition: transform .15s; }
div.stButton > button[kind="primary"]:hover { transform: translateY(-2px); }
[data-testid="stFileUploader"] section { border-radius:14px; border:2px dashed #C7C4F5; background:#FAFAFF; }
textarea { border-radius:12px !important; }
.foot { text-align:center; color:#8F8CAB; font-size:.82rem; margin:2rem 0 1rem; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def read_resume(upload) -> str:
    name = upload.name.lower()
    data = upload.read()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    if name.endswith(".docx"):
        import docx
        d = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in d.paragraphs)
    return data.decode("utf-8", errors="ignore")


def ring_svg(score: int) -> str:
    color = "#22C55E" if score >= 75 else "#F59E0B" if score >= 50 else "#EF4444"
    r = 62
    circ = 2 * 3.14159 * r
    off = circ * (1 - score / 100)
    return (
        f'<svg class="ring" viewBox="0 0 150 150">'
        f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="#ECEBF8" stroke-width="12"/>'
        f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="{color}" stroke-width="12" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" '
        f'transform="rotate(-90 75 75)"/>'
        f'<text x="75" y="72" text-anchor="middle" font-size="36" font-weight="800" fill="#1E1B3A">{score}</text>'
        f'<text x="75" y="95" text-anchor="middle" font-size="12" fill="#8F8CAB">out of 100</text>'
        f"</svg>"
    )


def chips(items, kind) -> str:
    if not items:
        return '<span style="color:#8F8CAB">None</span>'
    return "".join(f'<span class="chip {kind}">{html.escape(i)}</span>' for i in items)


st.markdown(
    """
<div class="hero">
  <h1>Resume ATS Checker</h1>
  <p>See how well your CV matches a job post and whether hiring software can read it.
  Get a score and clear fixes in seconds.</p>
  <div class="pills"><span class="pill">100% free</span><span class="pill">No sign-up</span>
  <span class="pill">Your CV is never stored</span></div>
</div>
""",
    unsafe_allow_html=True,
)

col1, col2 = st.columns(2, gap="medium")
with col1:
    st.markdown("**1. Your CV**")
    upload = st.file_uploader("Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"],
                              label_visibility="collapsed")
    pasted = st.text_area("Or paste your CV text", height=160, placeholder="Paste your CV text here...")
with col2:
    st.markdown("**2. Job description**")
    jd = st.text_area("Job post", height=255, label_visibility="collapsed",
                      placeholder="Paste the job post here. Needed for the keyword match score.")

if st.button("Analyze my CV", type="primary", use_container_width=True):
    resume = ""
    if upload is not None:
        try:
            resume = read_resume(upload)
        except Exception:
            st.error("Could not read that file. Try a text-based PDF or paste the text.")
            st.stop()
    resume = resume or pasted
    if len(resume.split()) < 30:
        st.warning("Please upload or paste your CV first. The text looks too short or empty. "
                   "Scanned image PDFs cannot be read, so paste the text instead.")
        st.stop()

    rep = analyze(resume, jd)
    has_jd = bool(jd.strip())

    if rep.score >= 75:
        title, msg = "Strong CV", "You are in good shape. Polish the small items below."
    elif rep.score >= 50:
        title, msg = "Decent start", "A few fixes will raise your chances noticeably."
    else:
        title, msg = "Needs work", "Start with the red items in the checklist below."

    kw_stat = f"{rep.keyword_score}%" if has_jd else "n/a"
    st.markdown(
        f"""<div class="card"><div class="score-wrap">{ring_svg(rep.score)}
        <div class="verdict"><h2>{title}</h2><p>{msg}</p>
        <div class="stats"><div class="stat"><b>{kw_stat}</b><span>Keyword match</span></div>
        <div class="stat"><b>{rep.structure_score}%</b><span>CV structure</span></div></div>
        </div></div></div>""",
        unsafe_allow_html=True,
    )

    if has_jd:
        st.markdown(
            f"""<div class="card"><h3>Keywords from the job post</h3>
            <p style="margin:.2rem 0 .3rem;font-weight:600;color:#166534">Found in your CV</p>
            {chips(rep.matched, "ok")}
            <p style="margin:1rem 0 .3rem;font-weight:600;color:#991B1B">Missing (add only if true)</p>
            {chips(rep.missing, "miss")}</div>""",
            unsafe_allow_html=True,
        )

    rows = "".join(
        f'<div class="check"><div class="dot {"ok" if c.passed else "bad"}">{"✓" if c.passed else "✕"}</div>'
        f'<div><div class="t">{html.escape(c.label)}</div>'
        + ("" if c.passed else f'<div class="tip">{html.escape(c.tip)}</div>')
        + "</div></div>"
        for c in rep.checks
    )
    st.markdown(f'<div class="card"><h3>CV checklist</h3>{rows}</div>', unsafe_allow_html=True)

st.markdown(
    '<div class="foot">Scores are estimates based on keyword matching and common CV rules. '
    "Real ATS systems differ, so use this as guidance, not a guarantee.</div>",
    unsafe_allow_html=True,
)
