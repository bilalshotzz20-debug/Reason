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
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
    .stApp {
      background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
      background-image:
        radial-gradient(at 0% 0%, rgba(139,92,246,.13) 0, transparent 50%),
        radial-gradient(at 100% 100%, rgba(6,182,212,.13) 0, transparent 50%);
      color: #0F172A;
    }
    #MainMenu, footer { visibility: hidden; }
    .block-container { max-width: 1050px; padding-top: 2rem; padding-bottom: 2rem; }
    [data-testid="stSidebar"] { background: rgba(255,255,255,.97); border-right: 1px solid #E2E8F0; }
    .hero { text-align:center; margin: 4px 0 24px; }
    .hero h1 {
      font-size: 3.2rem; font-weight: 800; margin: 0;
      background: linear-gradient(45deg,#8B5CF6,#EC4899,#06B6D4);
      -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    }
    .hero p { color:#64748B; font-size:.9rem; font-weight:700; letter-spacing:2px; text-transform:uppercase; }
    .chat-bubble-user {
      background:linear-gradient(135deg,#6366F1,#8B5CF6); color:white;
      padding:15px 20px; border-radius:20px 20px 0 20px; margin:10px 0 15px 18%;
      box-shadow:0 4px 15px rgba(99,102,241,.2);
    }
    .chat-bubble-ai {
      background:white; border:1px solid #E2E8F0; color:#0F172A;
      padding:15px 20px; border-radius:20px 20px 20px 0; margin:10px 18% 15px 0;
      box-shadow:0 4px 15px rgba(0,0,0,.04);
    }
    .emergency-banner {
      background:linear-gradient(135deg,#FEF2F2,#FEE2E2); border-left:6px solid #DC2626;
      padding:20px; border-radius:13px; margin:14px 0;
      box-shadow:0 4px 15px rgba(239,68,68,.12);
    }
    .emergency-banner h3 { color:#991B1B !important; margin-top:0; }
    .emergency-banner p, .emergency-banner li { color:#7F1D1D !important; }
    .soft-card { background:white; border:1px solid #E2E8F0; border-radius:16px; padding:18px; }
    .stButton > button, .stDownloadButton > button {
      border-radius:11px; font-weight:700; min-height:42px;
    }
    .stTextArea textarea { border-radius:14px !important; background:white !important; }
    [data-testid="stFileUploadDropzone"] {
      background:white !important; border:2px dashed #A78BFA !important; border-radius:15px !important;
    }
    @media(max-width:700px) {
      .hero h1 { font-size:2.35rem; }
      .chat-bubble-user { margin-left:5%; }
      .chat-bubble-ai { margin-right:5%; }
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
                prefix = sentence[: max(0, match.start() - (text.rfind(".", 0, match.start()) + 1))]
                if NEGATION_OR_NONCURRENT.search(prefix):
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
    st.markdown("## 🧠 REASON AI")
    st.caption("Clear Information. More Confident Conversations.")
    st.divider()
    page = st.radio(
        "Navigation",
        ["Overview", "Health Chat", "Report Analyzer", "Health History"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("### 🚨 Emergency SOS")
    st.text_input("Local emergency number", key="emergency_number")
    if st.button("ACTIVATE MANUAL SOS", type="primary", use_container_width=True):
        activate_emergency(["Manual SOS activated by the user"])
        st.rerun()
    st.caption("SOS stays inactive unless warning signs are detected or you activate it.")

    st.divider()
    st.markdown("### ⚙️ System Settings")
    try:
        configured_key = bool(st.secrets.get("GROQ_API_KEY", ""))
    except Exception:
        configured_key = False

    if configured_key:
        st.success("Groq API key connected securely.")
    else:
        st.warning("Groq API key required for AI features.")
        st.text_input(
            "Temporary Groq API key",
            type="password",
            key="temporary_api_key",
            placeholder="gsk_...",
        )
    st.divider()
    st.caption(
        "Disclaimer: REASON AI is an informational tool, not a medical device. "
        "It does not replace doctors or emergency services."
    )


# -------------------- Header and SOS panel -------------------
st.markdown(
    '<div class="hero"><h1>🧠 Reason</h1>'
    '<p>Clear Information. More Confident Conversations.</p></div>',
    unsafe_allow_html=True,
)
render_emergency_panel()


# -------------------- Overview --------------------------------
if page == "Overview":
    st.markdown("## Welcome to REASON AI")
    st.write("Understand health information and prepare for more confident conversations with healthcare professionals.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Chat summaries", len(st.session_state.chat_history))
    c2.metric("Report summaries", len(st.session_state.report_history))
    c3.metric("Emergency SOS", "Standby" if not st.session_state.emergency_active else "Active")
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="soft-card"><h3>🩺 Health Chat</h3><p>Ask general health questions and receive simple explanations.</p></div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="soft-card"><h3>📄 Report Analyzer</h3><p>Upload text-readable PDF reports and understand the information they contain.</p></div>', unsafe_allow_html=True)
    st.info("Emergency detection is not a medical-grade detector. If you think someone is in danger, seek emergency help even if no alert appears.")


# -------------------- Health Chat -----------------------------
elif page == "Health Chat":
    st.markdown("## 🩺 Health Chat")
    st.caption("General health information only — not diagnosis or treatment.")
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
    st.markdown("## 📄 Medical Report Analyzer")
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
    st.markdown("## 🗂️ Health History")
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
st.caption(
    "REASON AI • General health information only • Not a medical device • "
    "For suspected emergencies, contact local emergency services."
)
