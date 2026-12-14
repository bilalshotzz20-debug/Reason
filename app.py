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
