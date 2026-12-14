from __future__ import annotations

import io
import re
import unicodedata
from datetime import datetime
from typing import Any

import streamlit as st
from groq import Groq
from fpdf import FPDF
from pypdf import PdfReader


# ============================================================
# REASON AI — complete replacement app.py
# Based on the user's original purple/blue REASON interface.
# ============================================================

st.set_page_config(
    page_title="Reason | Health Information Companion",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- Session state -------------------------
DEFAULTS = {
    "messages": [],
    "last_report": "",
    "last_symptoms": "",
    "chat_history": [],
    "report_history": [],
    "emergency_active": False,
    "emergency_reasons": [],
    "emergency_number": "1122",
    "temporary_api_key": "",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# -------------------- Styling -------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
      --ink: #142b3b;
      --muted: #718494;
      --blue: #2477d4;
      --blue-dark: #155da9;
      --teal: #18a99b;
      --line: #e5edf2;
      --surface: #ffffff;
      --canvas: #f4f8fb;
    }

    html, body, [class*="css"] {
      font-family: 'DM Sans', sans-serif !important;
      color: var(--ink);
    }
    .stApp {
      background:
        radial-gradient(circle at 5% 0%, rgba(36,119,212,.07), transparent 27rem),
        radial-gradient(circle at 95% 5%, rgba(24,169,155,.06), transparent 24rem),
        var(--canvas);
    }
    #MainMenu, footer { visibility: hidden; }
    [data-testid="stHeader"] { background: rgba(244,248,251,.82); }
    .block-container {
      max-width: 1240px;
      padding: 1.35rem 2rem 3rem;
    }

    [data-testid="stSidebar"] {
      background: #fff;
      border-right: 1px solid var(--line);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.3rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
      color: var(--muted);
    }
    [data-testid="stSidebar"] .stRadio > label {
      font-size: .76rem;
      color: #8a9aa6;
      font-weight: 800;
      letter-spacing: .09em;
      text-transform: uppercase;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] {
      gap: .35rem;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
      padding: .72rem .85rem;
      border-radius: 13px;
      border: 1px solid transparent;
      transition: .18s ease;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:hover {
      background: #f1f7fc;
      border-color: #e1edf6;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label p {
      font-weight: 650;
      color: #395467;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:has(input:checked) {
      background: #eaf4ff;
      border-color: #d7eaff;
    }
    [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:has(input:checked) p {
      color: var(--blue-dark);
      font-weight: 800;
    }

    .brand-row {
      display:flex; align-items:center; gap:12px; padding: 4px 2px 18px;
    }
    .brand-mark {
      width:46px; height:46px; border-radius:15px;
      display:flex; align-items:center; justify-content:center;
      color:#fff; font-size:22px; font-weight:800;
      background:linear-gradient(145deg,#2477d4,#18a99b);
      box-shadow:0 8px 18px rgba(36,119,212,.2);
    }
    .brand-name {
      color:var(--ink); font-family:'Manrope',sans-serif;
      font-size:1.13rem; font-weight:800; letter-spacing:-.04em;
    }
    .brand-tag { color:#8294a2; font-size:.68rem; margin-top:1px; }
    .sidebar-sos {
      background:#fff5f4; border:1px solid #ffe0dc;
      border-radius:16px; padding:14px; margin:8px 0 10px;
    }
    .sidebar-sos strong { color:#a8342b; font-size:.9rem; }
    .sidebar-sos p { color:#98635e !important; font-size:.74rem; margin:.3rem 0 0; }

    .topline {
      display:flex; justify-content:space-between; align-items:center;
      gap:1rem; margin: .1rem 0 1.15rem;
    }
    .eyebrow {
      color:#7890a1; font-size:.72rem; font-weight:800;
      letter-spacing:.13em; text-transform:uppercase;
    }
    .page-heading {
      font-family:'Manrope',sans-serif; font-size:1.85rem;
      line-height:1.2; font-weight:800; letter-spacing:-.055em;
      color:var(--ink); margin:.28rem 0 .35rem;
    }
    .page-subtitle { color:var(--muted); font-size:.93rem; margin:0; }
    .welcome-card {
      position:relative; overflow:hidden; color:white;
      background:linear-gradient(115deg,#1769b5 0%,#247fd0 52%,#19a99b 100%);
      border-radius:24px; padding:27px 30px; margin: 0 0 20px;
      box-shadow:0 14px 34px rgba(27,111,184,.16);
    }
    .welcome-card:after {
      content:"+"; position:absolute; right:7%; top:-45px;
      font-size:210px; line-height:1; font-weight:300;
      color:rgba(255,255,255,.09);
    }
    .welcome-card h2 {
      color:white !important; font-family:'Manrope',sans-serif;
      font-size:1.65rem; letter-spacing:-.04em; margin:0 0 8px;
    }
    .welcome-card p {
      color:rgba(255,255,255,.86) !important; max-width:610px;
      font-size:.91rem; margin:0;
    }
    .section-heading {
      font-family:'Manrope',sans-serif; font-size:1.08rem;
      font-weight:800; letter-spacing:-.025em; color:var(--ink);
      margin:1.2rem 0 .75rem;
    }
    .metric-card, .feature-card, .info-card {
      background:var(--surface); border:1px solid var(--line);
      border-radius:19px; padding:18px 19px;
      box-shadow:0 5px 18px rgba(24,55,75,.035);
      height:100%;
    }
    .metric-label { color:#8294a2; font-size:.76rem; font-weight:700; }
    .metric-value {
      color:var(--ink); font-family:'Manrope',sans-serif;
      font-size:1.55rem; font-weight:800; margin-top:5px;
    }
    .metric-note { color:#92a2ad; font-size:.72rem; margin-top:2px; }
    .feature-icon {
      width:42px; height:42px; display:flex; align-items:center;
      justify-content:center; border-radius:13px; font-size:20px;
      background:#eaf4ff; margin-bottom:13px;
    }
    .feature-card h3 {
      font-family:'Manrope',sans-serif; color:var(--ink);
      font-size:1rem; margin:0 0 5px; font-weight:800;
    }
    .feature-card p { color:var(--muted); font-size:.82rem; margin:0; }
    .hero-note {
      border:1px solid #dcece9; background:#f1faf8; color:#46756f;
      border-radius:15px; padding:13px 16px; font-size:.8rem;
      margin-top:15px;
    }
    .emergency-banner {
      background:linear-gradient(120deg,#fff1f0,#fff8f6);
      border:1px solid #ffd8d3; border-left:5px solid #dc5145;
      padding:20px 22px; border-radius:17px; margin:12px 0 20px;
      box-shadow:0 6px 20px rgba(220,81,69,.07);
    }
    .emergency-banner h3 { color:#9e2d26 !important; margin-top:0; }
    .emergency-banner p, .emergency-banner li { color:#78443f !important; }
    .chat-bubble-user {
      background:linear-gradient(135deg,#2477d4,#1768b8); color:white;
      padding:15px 19px; border-radius:19px 19px 5px 19px;
      margin:10px 0 15px 16%; box-shadow:0 5px 16px rgba(36,119,212,.14);
    }
    .chat-bubble-ai {
      background:white; border:1px solid var(--line); color:var(--ink);
      padding:15px 19px; border-radius:19px 19px 19px 5px;
      margin:10px 16% 15px 0; box-shadow:0 5px 16px rgba(24,55,75,.035);
    }
    .stButton > button, .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] button {
      border-radius:13px; font-weight:750; min-height:44px;
      border:1px solid #dce7ef; transition:all .18s ease;
    }
    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {
      background:linear-gradient(110deg,#2477d4,#1768b8);
      border:0; color:white; box-shadow:0 7px 16px rgba(36,119,212,.16);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
      transform:translateY(-1px); border-color:#9fc7e8;
    }
    .stTextArea textarea, .stTextInput input {
      border-radius:13px !important; background:white !important;
      border-color:#dce7ef !important;
    }
    [data-testid="stFileUploaderDropzone"] {
      background:#fbfdff !important; border:2px dashed #b9d6ed !important;
      border-radius:17px !important;
    }
    [data-testid="stMetric"] {
      background:white; border:1px solid var(--line);
      border-radius:17px; padding:14px 16px;
    }
    [data-testid="stExpander"] {
      border:1px solid var(--line); border-radius:15px; background:white;
    }
    .stAlert { border-radius:14px; }
    hr { border-color:var(--line) !important; }
    .app-footer {
      color:#93a2ad; text-align:center; font-size:.73rem;
      padding:1rem 0 .2rem;
    }

    @media(max-width:800px) {
      .block-container { padding:1rem 1rem 2rem; }
      .page-heading { font-size:1.55rem; }
      .welcome-card { padding:22px 20px; border-radius:19px; }
      .welcome-card h2 { font-size:1.35rem; }
      .chat-bubble-user { margin-left:4%; }
      .chat-bubble-ai { margin-right:4%; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------- Emergency detection -------------------
# Deliberately conservative: educational questions, negated symptoms,
# and clearly historical symptoms should not activate SOS.
NEGATION_OR_NONCURRENT = re.compile(
    r"\b(no|not|never|without|denies|denied|don't|do not|doesn't|does not|"
    r"didn't|did not|isn't|is not|wasn't|was not|haven't|hasn't|"
    r"history of|used to|previously|last year|last month|in the past)\b",
    re.I,
)

EDUCATIONAL_CONTEXT = re.compile(
    r"\b(what are|what is|explain|define|meaning of|symptoms of|"
    r"how does|can you tell me about|information about|studying|"
    r"researching|writing about|for my assignment|hypothetical)\b",
    re.I,
)

EMERGENCY_RULES = [
    (
        "Severe or crushing chest pain/pressure",
        re.compile(
            r"\b(severe|crushing|intense|heavy|unbearable)\s+"
            r"(chest\s+)?(pain|pressure|tightness)\b|"
            r"\b(chest pain|chest pressure)\b.{0,70}\b"
            r"(sweating|sweaty|left arm|arm pain|jaw pain|faint|collapse)\b",
            re.I,
        ),
    ),
    (
        "Severe breathing difficulty",
        re.compile(
            r"\b(can't breathe|cannot breathe|unable to breathe|"
            r"gasping for air|struggling to breathe|severe breathing difficulty|"
            r"severe shortness of breath)\b",
            re.I,
        ),
    ),
    (
        "Possible stroke warning signs",
        re.compile(
            r"\b(sudden facial droop|face is drooping|one side of (my )?face "
            r"(is )?(drooping|numb)|slurred speech|sudden weakness on one side|"
            r"cannot move one side)\b",
            re.I,
        ),
    ),
    (
        "Uncontrolled severe bleeding",
        re.compile(
            r"\b(uncontrolled bleeding|bleeding won't stop|bleeding will not stop|"
            r"cannot stop the bleeding|can't stop the bleeding|bleeding heavily)\b",
            re.I,
        ),
    ),
    (
        "Unconsciousness or unresponsiveness",
        re.compile(
            r"\b(unconscious|unresponsive|not waking up|won't wake up|"
            r"cannot be woken|can't be woken)\b",
            re.I,
        ),
    ),
    (
        "Seizure or convulsions happening now",
        re.compile(
            r"\b(having a seizure|seizing now|having convulsions|"
            r"currently convulsing|seizure happening now)\b",
            re.I,
        ),
    ),
    (
        "Possible overdose or poisoning",
        re.compile(
            r"\b(overdosed|possible overdose|took too many (pills|tablets|medications)|"
            r"swallowed too many pills|poisoned myself|child swallowed (pills|medicine))\b",
            re.I,
        ),
    ),
    (
        "Immediate suicidal crisis",
        re.compile(
            r"\b(about to kill myself|going to kill myself|"
            r"i have a plan to kill myself|i am going to end my life|"
            r"i will end my life now|i might hurt myself right now)\b",
            re.I,
        ),
    ),
]


def _sentence_for_match(text: str, start: int, end: int) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("!", 0, start), text.rfind("?", 0, start))
    candidates = [
        text.find(".", end),
        text.find("!", end),
        text.find("?", end),
    ]
    right_candidates = [x for x in candidates if x != -1]
    right = min(right_candidates) + 1 if right_candidates else len(text)
    return text[left + 1:right].strip()


def detect_emergency(text: str, source: str = "chat") -> list[str]:
    """
    Conservative phrase detector, not medical-grade triage.
    For chat, ignore educational prompts and clearly negated/past statements.
    For report text, match explicit high-risk phrases even if the document
    is written in clinical/report style.
    """
    if not text or not text.strip():
        return []

    found: list[str] = []
    for label, pattern in EMERGENCY_RULES:
        for match in pattern.finditer(text):
            sentence = _sentence_for_match(text, match.start(), match.end())
            if source == "chat":
                # Questions about a condition are not the same as reporting it.
                if EDUCATIONAL_CONTEXT.search(sentence):
                    continue
                # Avoid triggering on "I do not have..." or past history.
                sentence_match_start = sentence.lower().find(match.group(0).lower())
                before_match = sentence[:sentence_match_start] if sentence_match_start >= 0 else sentence
                after_match = sentence[sentence_match_start + len(match.group(0)):] if sentence_match_start >= 0 else ""
                temporal_after = re.search(
                    r"\b(last year|last month|last week|yesterday|previously|"
                    r"years? ago|months? ago|in the past|when i was|at that time)\b",
                    after_match,
                    re.I,
                )
                if NEGATION_OR_NONCURRENT.search(before_match) or temporal_after:
                    continue
                # Require a first-person/current-person report for ambiguous
                # symptom phrases. Explicit unconsciousness/overdose wording
                # is still treated as a serious warning.
                direct_report = re.search(
                    r"\b(i| i'm|im|my|he is|she is|they are|patient is|"
                    r"my father|my mother|my child|someone here)\b",
                    sentence,
                    re.I,
                )
                if not direct_report and label not in {
                    "Unconsciousness or unresponsiveness",
                    "Possible overdose or poisoning",
                    "Uncontrolled severe bleeding",
                }:
                    continue
            found.append(label)
            break

    return list(dict.fromkeys(found))


def activate_emergency(reasons: list[str]) -> None:
    st.session_state.emergency_active = True
    st.session_state.emergency_reasons = list(dict.fromkeys(reasons))


def render_emergency_panel() -> None:
    if not st.session_state.emergency_active:
        return

    number = str(st.session_state.emergency_number).strip()
    tel_number = re.sub(r"[^0-9+]", "", number)
    reasons_html = "".join(f"<li>{r}</li>" for r in st.session_state.emergency_reasons)
    st.markdown(
        f"""
        <div class="emergency-banner">
          <h3>🚨 Possible Emergency — Get Help Now</h3>
          <p><b>Warning signs detected:</b></p>
          <ul>{reasons_html}</ul>
          <p>Contact local emergency services immediately or go to the nearest emergency
          department. Do not drive yourself. Follow the emergency dispatcher's instructions.</p>
          <p>Configured emergency number: <b>{number}</b></p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if tel_number:
        st.markdown(f"[📞 Call {number}](tel:{tel_number})")
    st.caption(
        "This app does not call an ambulance, send GPS coordinates, or monitor a patient. "
        "Keyword detection can miss emergencies and can produce false alarms. "
        "Do not rely on this app to decide whether an emergency exists."
    )
    if st.button("Dismiss emergency panel", key="dismiss_sos"):
        st.session_state.emergency_active = False
        st.session_state.emergency_reasons = []
        st.rerun()


# -------------------- PDF utilities -------------------------
def extract_text_from_pdfs(pdf_files: list[Any]) -> tuple[str, list[str]]:
    parts: list[str] = []
    errors: list[str] = []
    for pdf_file in pdf_files:
        try:
            reader = PdfReader(io.BytesIO(pdf_file.getvalue()), strict=False)
            if reader.is_encrypted:
                try:
                    if reader.decrypt("") == 0:
                        errors.append(f"{pdf_file.name}: password-protected PDF could not be opened.")
                        continue
                except Exception:
                    errors.append(f"{pdf_file.name}: encrypted PDF could not be opened.")
                    continue

            pages: list[str] = []
            for page_no, page in enumerate(reader.pages, start=1):
                try:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        pages.append(f"[Page {page_no}]\n{page_text}")
                except Exception:
                    errors.append(f"{pdf_file.name}: page {page_no} could not be read.")

            if pages:
                parts.append(f"===== {pdf_file.name} =====\n" + "\n\n".join(pages))
            else:
                errors.append(
                    f"{pdf_file.name}: no readable text found. It may be a scanned PDF; "
                    "this version does not include OCR."
                )
        except Exception as exc:
            errors.append(f"{pdf_file.name}: could not read file ({type(exc).__name__}).")

    return "\n\n".join(parts), errors


def safe_pdf_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value))
    return normalized.encode("ascii", "replace").decode("ascii")


def generate_pdf_report(report_text: str, source_text: str, title: str = "REASON AI Summary") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_margins(16, 15, 16)

    pdf.set_fill_color(31, 41, 91)
    pdf.rect(0, 0, 210, 32, style="F")
    pdf.set_xy(16, 7)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 19)
    pdf.cell(0, 9, "REASON AI", ln=True)
    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, "Clear Information. More Confident Conversations.", ln=True)

    pdf.ln(8)
    pdf.set_text_color(31, 41, 91)
    pdf.set_font("Helvetica", "B", 15)
    pdf.multi_cell(0, 8, safe_pdf_text(title))
    pdf.set_text_color(100, 116, 139)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, f"Generated: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')}", ln=True)
    pdf.ln(4)

    pdf.set_text_color(25, 35, 50)
    for line in safe_pdf_text(report_text).splitlines():
        stripped = line.strip()
        if not stripped:
            pdf.ln(2)
        elif re.match(r"^(#{1,4}\s|\d+\.\s)", stripped):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(31, 41, 91)
            pdf.multi_cell(0, 6, stripped.replace("#", "").strip())
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(25, 35, 50)
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 5.5, stripped)

    pdf.ln(5)
    pdf.set_draw_color(210, 220, 230)
    pdf.line(16, pdf.get_y(), 194, pdf.get_y())
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        0, 4,
        "Medical disclaimer: REASON AI provides general educational information only. "
        "It does not diagnose, prescribe medicines or dosages, or replace a qualified "
        "healthcare professional or emergency services."
    )
    return bytes(pdf.output())


# -------------------- Groq API --------------------------------
def get_api_key() -> str:
    try:
        secret = str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except Exception:
        secret = ""
    return secret or str(st.session_state.temporary_api_key).strip()


def ask_groq(system_prompt: str, user_prompt: str, max_tokens: int = 1800) -> str:
    key = get_api_key()
    if not key:
        raise RuntimeError("Groq API key is missing. Add GROQ_API_KEY in Streamlit Secrets.")
    client = Groq(api_key=key)
    result = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_completion_tokens=max_tokens,
    )
    return (result.choices[0].message.content or "").strip()


HEALTH_SYSTEM = """
You are REASON AI, a cautious health information companion.
Give general educational information in clear, simple language.
Never claim to diagnose a patient or provide a confirmed diagnosis.
Never prescribe medicines or dosages, or tell someone to start/stop medication.
Do not replace a clinician. Do not invent facts, test values, or reference ranges.
For concerning symptoms, recommend appropriate professional medical assessment.
If emergency warning signs are described, advise immediate emergency help.
"""

REPORT_SYSTEM = """
You are REASON AI, a cautious medical-report explainer, not a doctor.
Use only values, units, and reference ranges explicitly present in the supplied text.
Never invent results or ranges. Explain terms in plain language. Do not diagnose,
prescribe medicines, or provide dosages. Abnormal results need interpretation by
a qualified clinician in context. Use exactly these sections:
1. Key Findings
2. What the Results May Mean
3. Urgency and Follow-up
4. Questions for a Clinician
"""


def save_history(kind: str, title: str, content: str) -> None:
    entry = {
        "kind": kind,
        "title": title,
        "content": content,
        "time": datetime.now().astimezone().strftime("%d %b %Y, %I:%M %p %Z"),
    }
    target = st.session_state.chat_history if kind == "Chat" else st.session_state.report_history
    target.insert(0, entry)


# -------------------- Sidebar -------------------------------
with st.sidebar:
    st.markdown(
        '<div class="brand-row"><div class="brand-mark">R</div>'
        '<div><div class="brand-name">REASON AI</div>'
        '<div class="brand-tag">HEALTH INFORMATION COMPANION</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("##### WORKSPACE")
    page = st.radio(
        "Navigation",
        ["Overview", "Health Chat", "Report Analyzer", "Health History"],
        label_visibility="collapsed",
        key="navigation",
    )
    st.divider()
    st.markdown(
        '<div class="sidebar-sos"><strong>Emergency support</strong>'
        '<p>Manual SOS is always available. If someone may be in immediate danger, contact emergency services.</p></div>',
        unsafe_allow_html=True,
    )
    st.text_input("Local emergency number", key="emergency_number")
    if st.button("🚨  ACTIVATE MANUAL SOS", type="primary", use_container_width=True):
        activate_emergency(["Manual SOS activated by the user"])
        st.rerun()

    st.divider()
    st.markdown("##### AI CONNECTION")
    try:
        configured_key = bool(st.secrets.get("GROQ_API_KEY", ""))
    except Exception:
        configured_key = False

    if configured_key:
        st.success("Groq API connected")
    else:
        st.warning("Groq API key required")
        st.text_input(
            "Temporary Groq API key",
            type="password",
            key="temporary_api_key",
            placeholder="Enter Groq key",
        )
    st.caption(
        "REASON AI provides general information only. It is not a medical device "
        "and does not replace a clinician or emergency services."
    )


# -------------------- Header and SOS panel -------------------
st.markdown(
    '<div class="topline"><div><div class="eyebrow">YOUR PERSONAL HEALTH COMPANION</div>'
    '<div class="page-heading">REASON AI</div>'
    '<p class="page-subtitle">Clear Information. More Confident Conversations.</p></div></div>',
    unsafe_allow_html=True,
)
render_emergency_panel()


# -------------------- Overview --------------------------------
if page == "Overview":
    st.markdown(
        '<div class="welcome-card"><div class="eyebrow" style="color:#d9efff">WELCOME TO REASON AI</div>'
        '<h2>Health information, made easier.</h2>'
        '<p>Ask health questions, understand text-readable medical reports, and prepare for more confident conversations with healthcare professionals.</p></div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-heading">Your workspace</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">CHAT SUMMARIES</div>'
            f'<div class="metric-value">{len(st.session_state.chat_history)}</div>'
            '<div class="metric-note">Saved in this session</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">REPORT SUMMARIES</div>'
            f'<div class="metric-value">{len(st.session_state.report_history)}</div>'
            '<div class="metric-note">Reports explained this session</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        sos_label = "Active" if st.session_state.emergency_active else "Standby"
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">EMERGENCY SOS</div>'
            f'<div class="metric-value">{sos_label}</div>'
            '<div class="metric-note">Manual SOS is available in the sidebar</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-heading">Explore health tools</div>', unsafe_allow_html=True)
    f1, f2 = st.columns(2)
    with f1:
        st.markdown(
            '<div class="feature-card"><div class="feature-icon">💬</div>'
            '<h3>AI Health Assistant</h3><p>Ask general health questions and receive clear, cautious explanations.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open Health Chat  →", key="go_chat", use_container_width=True):
            st.session_state.navigation = "Health Chat"
            st.rerun()
    with f2:
        st.markdown(
            '<div class="feature-card"><div class="feature-icon">📄</div>'
            '<h3>Medical Report Analyzer</h3><p>Upload one or more text-readable PDF reports and understand the information they contain.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open Report Analyzer  →", key="go_reports", use_container_width=True):
            st.session_state.navigation = "Report Analyzer"
            st.rerun()

    f3, f4 = st.columns(2)
    with f3:
        st.markdown(
            '<div class="feature-card"><div class="feature-icon">🗂️</div>'
            '<h3>Health History</h3><p>Review chat and report summaries saved temporarily in this session.</p></div>',
            unsafe_allow_html=True,
        )
        if st.button("View Health History  →", key="go_history", use_container_width=True):
            st.session_state.navigation = "Health History"
            st.rerun()
    with f4:
        st.markdown(
            '<div class="feature-card"><div class="feature-icon">🛡️</div>'
            '<h3>Safety first</h3><p>Emergency phrase detection is only a basic warning aid, not medical-grade triage.</p></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="hero-note"><b>Important:</b> If you believe someone is in immediate danger, '
        'contact local emergency services even if REASON AI does not show an alert. '
        'The app cannot call an ambulance, send GPS, or monitor a patient.</div>',
        unsafe_allow_html=True,
    )


# -------------------- Health Chat -----------------------------
elif page == "Health Chat":
    st.markdown('<div class="eyebrow">ASK AND LEARN</div><div class="page-heading">AI Health Assistant</div><p class="page-subtitle">General health information only — not diagnosis or treatment.</p>', unsafe_allow_html=True)
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    with st.form("chat_form", clear_on_submit=True):
        prompt = st.text_area(
            "Describe your question or symptoms",
            height=105,
            placeholder="Example: What does high blood pressure mean?",
        )
        submitted = st.form_submit_button("Ask REASON AI 🚀", use_container_width=True)

    if submitted and prompt.strip():
        # IMPORTANT: check emergency before checking API key or calling Groq.
        warnings = detect_emergency(prompt, source="chat")
        st.session_state.messages.append({"role": "user", "content": prompt.strip()})

        if warnings:
            activate_emergency(warnings)
            emergency_text = (
                "🚨 Possible emergency warning signs were detected. Please contact local "
                "emergency services now or go to the nearest emergency department. "
                "Do not drive yourself. Follow dispatcher instructions. "
                "REASON AI has not requested an AI diagnosis or treatment recommendation."
            )
            st.session_state.messages.append({"role": "assistant", "content": emergency_text})
            st.rerun()
        else:
            previous = st.session_state.messages[:-1][-8:]
            history_text = "\n".join(
                f"{m['role'].title()}: {m['content']}" for m in previous
            )
            with st.spinner("Preparing your health information response..."):
                try:
                    answer = ask_groq(
                        HEALTH_SYSTEM,
                        f"Conversation context:\n{history_text}\n\nUser question:\n{prompt.strip()}",
                    )
                except Exception as exc:
                    answer = (
                        "I couldn't connect to the AI service. Check your Groq API key "
                        f"and internet connection. Technical detail: {type(exc).__name__}."
                    )
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.session_state.last_report = answer
            st.session_state.last_symptoms = prompt.strip()
            st.rerun()

    if st.session_state.messages:
        a, b = st.columns(2)
        with a:
            if st.button("Save chat to Health History", use_container_width=True):
                transcript = "\n\n".join(
                    f"{m['role'].title()}: {m['content']}" for m in st.session_state.messages
                )
                save_history("Chat", "Health chat conversation", transcript)
                st.success("Saved for this session.")
        with b:
            if st.button("Clear chat", use_container_width=True):
                st.session_state.messages = []
                st.rerun()


# -------------------- Report Analyzer -------------------------
elif page == "Report Analyzer":
    st.markdown('<div class="eyebrow">UNDERSTAND YOUR DOCUMENTS</div><div class="page-heading">Medical Report Analyzer</div>', unsafe_allow_html=True)
    st.caption("Upload one or multiple PDF reports. Scanned image-only PDFs may not contain readable text.")
    uploaded_files = st.file_uploader(
        "Drop PDF reports here or browse files",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        st.info(f"{len(uploaded_files)} PDF file(s) selected.")
        if st.button("Analyze Reports", type="primary", use_container_width=True):
            extracted, extraction_errors = extract_text_from_pdfs(uploaded_files)
            for error in extraction_errors:
                st.warning(error)

            if len(extracted.strip()) < 20:
                st.error("Could not extract enough readable text from the selected PDFs.")
            else:
                # IMPORTANT: emergency scan happens before any Groq call.
                warnings = detect_emergency(extracted, source="report")
                if warnings:
                    activate_emergency(warnings)
                    urgent_text = (
                        "Possible emergency warning signs were found in the extracted report text: "
                        + ", ".join(warnings)
                        + ". Routine AI report analysis was skipped. Seek immediate professional "
                        "assessment or contact local emergency services if someone may be in danger."
                    )
                    st.session_state.last_report = urgent_text
                    st.session_state.last_symptoms = f"Emergency scan of {len(uploaded_files)} PDF file(s)."
                    save_history("Report", "Report flagged for urgent review", urgent_text)
                    st.rerun()
                else:
                    with st.spinner("Reading and explaining the report..."):
                        try:
                            summary = ask_groq(
                                REPORT_SYSTEM,
                                "Analyze only the following extracted medical report text:\n\n"
                                + extracted[:26000],
                                max_tokens=2200,
                            )
                            st.session_state.last_report = summary
                            st.session_state.last_symptoms = f"Analysis of {len(uploaded_files)} uploaded PDF report(s)."
                            save_history("Report", f"{len(uploaded_files)} uploaded report(s)", summary)
                            st.success("Report explanation generated.")
                        except Exception as exc:
                            st.error(
                                "The PDF text was extracted, but AI analysis failed. "
                                f"Check the Groq API key and connection. ({type(exc).__name__})"
                            )

    if st.session_state.last_report:
        st.markdown("### Analysis / Summary")
        st.markdown(st.session_state.last_report)
        pdf_data = generate_pdf_report(
            st.session_state.last_report,
            st.session_state.last_symptoms,
            title="Medical Report / Chat Summary",
        )
        st.download_button(
            "📥 Download Summary PDF",
            data=pdf_data,
            file_name="REASON_AI_Summary.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    st.info("Only information present in extracted PDF text can be explained. AI may make mistakes; review the original report with a clinician.")


# -------------------- Health History --------------------------
elif page == "Health History":
    st.markdown('<div class="eyebrow">YOUR SESSION RECORDS</div><div class="page-heading">Health History</div>', unsafe_allow_html=True)
    st.caption("This history is temporary Streamlit session data, not a permanent medical record.")
    all_entries = st.session_state.chat_history + st.session_state.report_history
    all_entries.sort(key=lambda item: item["time"], reverse=True)

    if not all_entries:
        st.info("No saved summaries in this session yet.")
    else:
        for index, item in enumerate(all_entries):
            with st.expander(f"{item['kind']} · {item['title']} · {item['time']}"):
                st.markdown(item["content"])
                pdf_data = generate_pdf_report(
                    item["content"],
                    item["title"],
                    title=f"{item['kind']} Summary",
                )
                st.download_button(
                    "Download this summary",
                    data=pdf_data,
                    file_name=f"REASON_AI_History_{index + 1}.pdf",
                    mime="application/pdf",
                    key=f"history_pdf_{index}",
                )

    if st.button("Clear all session history", type="secondary"):
        st.session_state.chat_history = []
        st.session_state.report_history = []
        st.session_state.messages = []
        st.session_state.last_report = ""
        st.session_state.last_symptoms = ""
        st.success("Session history cleared.")
        st.rerun()


# -------------------- Footer ----------------------------------
st.divider()
st.markdown('<div class="app-footer">REASON AI · General health information only · Not a medical device · For suspected emergencies, contact local emergency services.</div>', unsafe_allow_html=True)
