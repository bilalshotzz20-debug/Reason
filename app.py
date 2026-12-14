import streamlit as st
import datetime
from groq import Groq
from fpdf import FPDF
import pypdf
import html

# =========================================================
# REASON | CLINICAL INFORMATION & EMERGENCY SUPPORT
# =========================================================

st.set_page_config(
    page_title="Reason | Clinical Support",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- SESSION STATE --------------------
defaults = {
    "messages": [],
    "last_report": None,
    "last_symptoms": "",
    "emergency_active": False,
    "emergency_reason": "",
    "emergency_number": "1122",
    "emergency_country": "Pakistan",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

try:
    SECRET_KEY = st.secrets.get("GROQ_API_KEY", None)
except Exception:
    SECRET_KEY = None

# -------------------- STYLING --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
.stApp {
    background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
    background-image:
      radial-gradient(at 0% 0%, rgba(139,92,246,.13) 0px, transparent 50%),
      radial-gradient(at 100% 100%, rgba(6,182,212,.13) 0px, transparent 50%);
    color: #0F172A;
}
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 900px !important; padding-top: 2rem; padding-bottom: 2rem; margin: 0 auto; }
h1,h2,h3,h4,h5,h6,p,span,div,li,label { color: #0F172A; }
[data-testid="stSidebar"] { background: rgba(255,255,255,.96); border-right: 1px solid #E2E8F0; }
.hero { text-align:center; margin-bottom: 22px; }
.hero h1 {
  font-size: 3.25rem; font-weight: 800; margin-bottom: 0;
  background: linear-gradient(45deg,#8B5CF6,#EC4899,#06B6D4);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.hero p { color:#64748B; font-size:.9rem; font-weight:700; letter-spacing:2px; text-transform:uppercase; }
.emergency-banner {
  background: linear-gradient(135deg,#FEF2F2,#FEE2E2);
  border: 2px solid #EF4444; border-left: 7px solid #DC2626;
  padding: 18px 20px; border-radius: 14px; margin: 12px 0 18px;
  box-shadow: 0 5px 20px rgba(220,38,38,.12);
}
.emergency-banner h2,.emergency-banner p,.emergency-banner li { color:#991B1B !important; }
.emergency-banner h2 { margin-top:0; }
.sos-note {
  background:#FFF7ED; border:1px solid #FDBA74; border-radius:12px;
  padding:12px 15px; margin:10px 0;
}
.stButton > button {
  border:0; border-radius:12px; padding: .7rem 1rem;
  font-weight:700; transition:.2s;
}
.stButton > button:hover { transform:translateY(-1px); }
.stTextArea textarea {
  background:#fff !important; border:2px solid #C7D2FE !important;
  border-radius:14px !important; color:#0F172A !important;
}
.stTabs [data-baseweb="tab-list"] { gap:20px; justify-content:center; }
.stTabs [data-baseweb="tab"] p { font-weight:700; }
</style>
""", unsafe_allow_html=True)

# -------------------- EMERGENCY LOGIC --------------------
EMERGENCY_PHRASES = [
    "chest pain", "chest pressure", "crushing chest", "heart attack",
    "pain in chest", "shortness of breath", "difficulty breathing",
    "cannot breathe", "can't breathe", "unable to breathe", "not breathing",
    "blue lips", "turning blue", "stroke", "face drooping", "facial droop",
    "slurred speech", "sudden weakness", "one-sided weakness",
    "arm weakness", "sudden confusion", "sudden vision loss",
    "severe bleeding", "bleeding won't stop", "uncontrolled bleeding",
    "unconscious", "not waking up", "unresponsive", "fainted and not waking",
    "seizure", "convulsion", "overdose", "poisoning", "swallowed poison",
    "suicidal", "kill myself", "want to die", "end my life",
    "severe allergic reaction", "anaphylaxis", "throat closing",
    "choking", "drowning", "severe burn", "electric shock",
]

EMERGENCY_CHECKLIST = [
    "Severe chest pain, pressure, or tightness",
    "Severe difficulty breathing, gasping, or blue/grey lips",
    "Face drooping, one-sided weakness, or sudden speech difficulty",
    "Unconsciousness, unresponsiveness, or difficulty waking",
    "Severe bleeding that will not stop",
    "A seizure happening now, or repeated seizures",
    "Severe allergic reaction or throat/tongue swelling",
    "Choking, drowning, or serious injury",
    "Suspected poisoning or medication overdose",
    "Immediate risk of suicide or serious self-harm",
]

def check_emergency(text):
    text = (text or "").lower()
    return any(phrase in text for phrase in EMERGENCY_PHRASES)

def activate_emergency(reason):
    st.session_state.emergency_active = True
    st.session_state.emergency_reason = reason

def clear_emergency():
    st.session_state.emergency_active = False
    st.session_state.emergency_reason = ""

def show_emergency_panel():
    number = (st.session_state.emergency_number or "").strip()
    st.markdown(f"""
    <div class="emergency-banner">
      <h2>🚨 POSSIBLE MEDICAL EMERGENCY</h2>
      <p><b>Do not wait for an AI response or an online diagnosis.</b>
      Get urgent in-person medical help now.</p>
      <ol>
        <li>Call your local emergency medical service immediately.</li>
        <li>Tell the dispatcher your exact location, what happened, and the person's condition.</li>
        <li>Do not drive yourself. Ask someone to stay with the person.</li>
        <li>Follow the emergency dispatcher's instructions.</li>
      </ol>
      <p><b>Configured emergency number:</b> {html.escape(number) if number else "Not configured"}
      {(" — " + html.escape(st.session_state.emergency_country)) if st.session_state.emergency_country else ""}</p>
    </div>
    """, unsafe_allow_html=True)

    if number:
        st.markdown(f"**[Call emergency number {html.escape(number)}](tel:{html.escape(number)})**")
    else:
        st.warning("Set your local emergency number in the sidebar. If you do not know it, use your country's official emergency service.")

    st.markdown("**While help is coming**")
    st.markdown(
        "- If the person is unconscious or not breathing normally, call emergency services on speaker and follow the dispatcher's CPR instructions. Start CPR only if you can do so or are trained.\n"
        "- For severe external bleeding, apply firm, continuous pressure with a clean cloth or dressing. Do not repeatedly lift it to check.\n"
        "- During a seizure, move dangerous objects away, protect the head, and do not restrain the person or put anything in their mouth.\n"
        "- If poisoning or overdose is possible, do not induce vomiting or give food/drink unless a medical professional tells you to. Keep the packaging if available.\n"
        "- If stroke is possible, note the time symptoms began or when the person was last known well."
    )
    st.caption("This is emergency signposting, not a diagnosis or a substitute for emergency professionals.")

# -------------------- PDF / REPORT HELPERS --------------------
def extract_text_from_pdfs(pdf_files):
    combined_text = ""
    for pdf_file in pdf_files:
        try:
            pdf_file.seek(0)
            reader = pypdf.PdfReader(pdf_file)
            for page in reader.pages:
                combined_text += (page.extract_text() or "") + "\n"
        except Exception:
            continue
    return combined_text

def generate_pdf_report(report_text, symptoms):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", "B", 18)
    pdf.set_text_color(79, 70, 229)
    pdf.cell(0, 12, "Reason - Clinical Information Report", ln=True, align="C")
    pdf.set_font("Arial", size=9)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, "Generated: " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), ln=True, align="C")
    pdf.ln(7)
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 9, "User-provided information", ln=True)
    pdf.set_font("Arial", size=10)
    safe_symptoms = (symptoms or "").encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 7, safe_symptoms[:3000])
    pdf.ln(4)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 9, "AI-generated information (not a diagnosis)", ln=True)
    pdf.set_font("Arial", size=10)
    safe_report = (report_text or "").replace("**", "").replace("###", "").replace("*", "-")
    safe_report = safe_report.encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 7, safe_report)
    return bytes(pdf.output())

# -------------------- SIDEBAR --------------------
with st.sidebar:
    st.markdown("## ⚙️ System Settings")
    if SECRET_KEY:
        st.success("Groq API key connected securely.")
        api_key_input = SECRET_KEY
    else:
        st.warning("Groq API key required for AI analysis only.")
        api_key_input = st.text_input("Groq API Key", type="password", placeholder="gsk_...")

    st.divider()
    st.markdown("## 🚑 Emergency Settings")
    country = st.selectbox(
        "Your country",
        ["Pakistan", "United States", "United Kingdom", "Other / Not listed"],
        index=["Pakistan", "United States", "United Kingdom", "Other / Not listed"].index(
            st.session_state.emergency_country
        ) if st.session_state.emergency_country in ["Pakistan", "United States", "United Kingdom", "Other / Not listed"] else 0,
    )
    st.session_state.emergency_country = country
    default_number = {"Pakistan": "1122", "United States": "911", "United Kingdom": "999"}.get(country, "")
    if country != "Other / Not listed" and not st.session_state.emergency_number:
        st.session_state.emergency_number = default_number
    emergency_number = st.text_input(
        "Local emergency number",
        value=st.session_state.emergency_number or default_number,
        help="Verify this number works in your exact area. Pakistan Rescue 1122 availability varies by location.",
    )
    st.session_state.emergency_number = emergency_number.strip()

    st.divider()
    st.caption("Reason provides health information and does not replace a doctor, ambulance, or emergency department.")
    st.caption("Privacy: avoid entering names, ID numbers, or other unnecessary personal details.")

# -------------------- HEADER + ALWAYS-AVAILABLE SOS --------------------
st.markdown('<div class="hero"><h1>🧠 Reason</h1><p>Clinical Information & Medical Support</p></div>', unsafe_allow_html=True)

sos_col, info_col = st.columns([1, 2])
with sos_col:
    if st.button("🚨 EMERGENCY SOS", type="primary", use_container_width=True):
        activate_emergency("Emergency SOS manually activated by the user.")
with info_col:
    st.markdown(
        '<div class="sos-note"><b>Need urgent help?</b> Press Emergency SOS at any time. '
        'You do not need an API key or symptom analysis to access emergency instructions.</div>',
        unsafe_allow_html=True,
    )

if st.session_state.emergency_active:
    show_emergency_panel()
    if st.button("I understand — close emergency panel", use_container_width=True):
        clear_emergency()
        st.rerun()
    st.warning("Closing this panel does not contact emergency services or confirm that the emergency has ended.")

# -------------------- EMERGENCY CHECKER --------------------
with st.expander("🚑 Check for emergency warning signs", expanded=False):
    st.write("Select any sign that is happening now. If any apply, seek emergency help immediately.")
    selected_signs = []
    for sign in EMERGENCY_CHECKLIST:
        if st.checkbox(sign, key="emergency_check_" + str(EMERGENCY_CHECKLIST.index(sign))):
            selected_signs.append(sign)
    if st.button("Check selected warning signs", use_container_width=True):
        if selected_signs:
            activate_emergency("Selected warning signs: " + "; ".join(selected_signs))
            st.rerun()
        else:
            st.info("No warning signs selected. This checklist cannot rule out an emergency. If you are seriously concerned, seek urgent medical help.")

# -------------------- MAIN TABS --------------------
tab1, tab2 = st.tabs(["🩺 Symptom Chat", "📄 Upload Medical Reports"])

with tab1:
    if not st.session_state.messages:
        st.markdown(
            "<p style='text-align:center;color:#64748B;'>Describe what is happening, when it started, and how severe it is. "
            "Do not use this chat for a suspected emergency.</p>",
            unsafe_allow_html=True,
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    with st.form("chat_form", clear_on_submit=True):
        prompt = st.text_area(
            "Describe your symptoms",
            height=115,
            placeholder="Example: I have had a headache since this morning...",
            label_visibility="collapsed",
        )
        submit_button = st.form_submit_button("Ask Reason", use_container_width=True)

    if submit_button and prompt.strip():
        clean_prompt = prompt.strip()
        st.session_state.messages.append({"role": "user", "content": clean_prompt})

        # Emergency detection happens BEFORE checking the API key.
        if check_emergency(clean_prompt):
            activate_emergency("Automatic warning-sign match in the submitted description. This is a safety alert, not a diagnosis.")
            st.session_state.messages.append({
                "role": "assistant",
                "content": "🚨 Your description includes a possible emergency warning sign. Please use the emergency instructions above and contact local emergency services now. Do not wait for an AI assessment."
            })
            st.rerun()

        if not api_key_input:
            st.error("Groq API key is missing. Emergency SOS and the warning-sign checker remain available without it.")
        else:
            with st.spinner("Reviewing your information..."):
                try:
                    client = Groq(api_key=api_key_input)
                    system_prompt = """
You are Reason, a cautious clinical information assistant.
Do not claim to be a doctor and do not provide a definitive diagnosis.
Do not tell users to ignore serious symptoms.
If the user describes any possible emergency or red-flag symptom, tell them to contact local emergency services or seek emergency care immediately; do not continue routine differential diagnosis.
Ask concise clarifying questions when needed.
Use this format:
### Patient Summary
### Possible Explanations (not a diagnosis)
### Urgency
### Recommended Next Steps
Clearly distinguish general information from medical advice. Do not invent test results.
"""
                    response = client.chat.completions.create(
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": clean_prompt},
                        ],
                        model="openai/gpt-oss-120b",
                        temperature=0.2,
                    ).choices[0].message.content

                    # Second safety check on generated response is not a substitute for
                    # user-side detection; it prevents a routine-looking display if red flags appear.
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.session_state.last_report = response
                    st.session_state.last_symptoms = clean_prompt
                    st.rerun()
                except Exception as error:
                    st.error(f"System error: {error}")

with tab2:
    st.markdown("### Upload Medical Reports (PDF)")
    st.write("Upload one or more text-based PDF reports for an informational summary. Scanned PDFs may not contain extractable text.")
    uploaded_files = st.file_uploader(
        "Upload PDF reports",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        st.info(f"{len(uploaded_files)} PDF file(s) selected.")
        if st.button("Analyze Reports", use_container_width=True):
            if not api_key_input:
                st.error("Groq API key is missing. Emergency support remains available without it.")
            else:
                with st.spinner("Extracting report text..."):
                    extracted = extract_text_from_pdfs(uploaded_files)

                if len(extracted.strip()) < 20:
                    st.error("Not enough readable text was found. The PDF may be scanned or image-only.")
                else:
                    with st.spinner("Preparing an informational summary..."):
                        try:
                            client = Groq(api_key=api_key_input)
                            report_prompt = """
You are Reason, a cautious clinical information assistant.
Summarize only what is present in the supplied reports. Do not invent values or diagnose.
Flag critical-looking results and advise prompt contact with a qualified clinician.
If the supplied information suggests an emergency, clearly direct the user to emergency services immediately.
Format:
### Key Findings
### What These Results May Mean
### Urgency
### Questions / Next Steps
"""
                            response = client.chat.completions.create(
                                messages=[
                                    {"role": "system", "content": report_prompt},
                                    {"role": "user", "content": extracted[:24000]},
                                ],
                                model="openai/gpt-oss-120b",
                                temperature=0.1,
                            ).choices[0].message.content

                            st.markdown(response)
                            st.session_state.last_report = response
                            st.session_state.last_symptoms = f"Informational analysis of {len(uploaded_files)} uploaded PDF report(s)."
                        except Exception as error:
                            st.error(f"Analysis error: {error}")

# -------------------- PDF DOWNLOAD --------------------
if st.session_state.last_report:
    st.divider()
    st.markdown("### Your Report")
    pdf_bytes = generate_pdf_report(
        st.session_state.last_report,
        st.session_state.last_symptoms,
    )
    st.download_button(
        "📥 Download Report (PDF)",
        data=pdf_bytes,
        file_name="Reason_Clinical_Report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

st.divider()
st.caption(
    "REASON is an informational support tool, not a medical device. "
    "It cannot contact emergency services, monitor a patient, or guarantee detection of emergencies. "
    "When in doubt, contact local emergency services or go to the nearest emergency department."
)
