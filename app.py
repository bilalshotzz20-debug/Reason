        "Drop PDF reports here or browse files",
        type=["pdf"],
        accept_multiple_files=True,
        help="Text-based PDFs work best. Scanned image-only PDFs may not contain extractable text.",
    )
    if uploaded_files:
        st.info(f"{len(uploaded_files)} PDF file(s) selected.")
        if st.button("Analyze selected reports", type="primary", use_container_width=True):
            if not api_key_input:
                st.error("Groq API key is missing. Add it in the sidebar or configure GROQ_API_KEY in Streamlit Secrets.")
            else:
                with st.spinner("Reading PDF text..."):
                    extracted = extract_text_from_pdfs(uploaded_files)
                if len(extracted.strip()) < 20:
                    st.error("Not enough readable text was found. The PDF may be scanned or image-only.")
                else:
                    matches = detect_emergency(extracted[:24000])
                    if matches:
                        activate_emergency("Possible emergency warning-sign phrase found in uploaded report text: " + ", ".join(matches))
                        st.rerun()
                    with st.spinner("Preparing a cautious report summary..."):
                        try:
                            client = Groq(api_key=api_key_input)
                            report_prompt = """
You are REASON, a cautious health information assistant.
Summarize only the facts and values explicitly present in the supplied report text.
Do not invent values, reference ranges, diagnoses, or patient details.
Explain that abnormal values need interpretation by a qualified clinician.
Do not prescribe medicines or doses.
If the supplied text contains possible emergency warning signs, direct the user to emergency services immediately.
Use:
### Key findings
### What the results may mean
### Urgency and follow-up
### Questions for a clinician
"""
                            response = client.chat.completions.create(
                                messages=[
                                    {"role": "system", "content": report_prompt},
                                    {"role": "user", "content": extracted[:24000]},
                                ],
                                model="openai/gpt-oss-120b",
                                temperature=0.1,
                            ).choices[0].message.content
                            st.markdown('<div class="panel">', unsafe_allow_html=True)
                            st.markdown(response)
                            st.markdown('</div>', unsafe_allow_html=True)
                            st.session_state.last_report = response
                            st.session_state.last_symptoms = f"Informational summary of {len(uploaded_files)} uploaded PDF report(s)."
                        except Exception as exc:
                            st.error(f"Report analysis error: {exc}")

# ------------------------ HISTORY PAGE -----------------------
elif page == "Health History":
    render_hero()
    section_heading("Health History", "Conversation history from this active browser session.")
    if not st.session_state.messages:
        st.markdown('<div class="panel"><b>No conversations yet.</b><br><span class="small-muted">Your chat messages will appear here after you use AI Health Chat.</span></div>', unsafe_allow_html=True)
    else:
        for i, message in enumerate(st.session_state.messages, start=1):
            with st.chat_message(message["role"]):
                st.caption(f"Message {i} • {message['role'].title()}")
                st.markdown(message["content"])
        if st.button("Clear conversation history"):
            st.session_state.messages = []
            st.rerun()

# ----------------------- REPORT DOWNLOAD ---------------------
if st.session_state.last_report:
    st.divider()
    section_heading("Export your latest report", "Download a copy for your personal records.")
    pdf_bytes = generate_pdf_report(
        st.session_state.last_report,
        st.session_state.last_symptoms,
    )
    st.download_button(
        "↓  Download report as PDF",
        data=pdf_bytes,
        file_name="REASON_Clinical_Report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

st.divider()
st.markdown(
    '<div class="small-muted" style="text-align:center;line-height:1.7;">'
    'REASON is an informational support tool, not a medical device. It cannot contact emergency services, '
    'monitor a patient, or guarantee detection of emergencies. Keyword detection may miss emergencies or '
    'flag non-emergencies. In doubt, contact local emergency services or go to the nearest emergency department.'
    '</div>',
    unsafe_allow_html=True,
)
