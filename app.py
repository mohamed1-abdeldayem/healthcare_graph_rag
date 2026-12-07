"""Healthcare Graph RAG - simple Streamlit UI.

Run from the project root:
    uv run streamlit run app.py
"""

import streamlit as st

from src.pipeline import answer_question

st.set_page_config(page_title="Healthcare Graph RAG", page_icon="🩺", layout="centered")

EXAMPLES = [
    "What are the symptoms of Asthma?",
    "What are the risk factors for Stroke?",
    "Compare Asthma and COPD",
    "Which diseases share symptoms with Pneumonia?",
    "Why do I feel difficulty breathing?",
    "Explain Asthma and how it affects the respiratory system",
]

STATUS_NOTES = {
    "insufficient": "Not enough information was found in the knowledge base.",
    "out_of_scope": "This question is outside healthcare topics.",
    "error": "Something went wrong while answering. Check the terminal for details.",
}


def render_entry(entry: dict) -> None:
    with st.chat_message("user"):
        st.write(entry["question"])

    with st.chat_message("assistant"):
        result = entry["result"]
        st.write(result["answer"])

        note = STATUS_NOTES.get(result.get("status"))
        if note:
            st.caption(note)

        if result["sources"]:
            st.markdown("**Sources**")
            for src in result["sources"]:
                st.markdown(f"- [{src['name']}]({src['url']})")
        elif result.get("status") == "ok":
            st.caption("No source links are available for this answer.")

        with st.expander("How this answer was found"):
            st.write(f"Detected intent: `{entry['intent']}` "
                     f"(retrieval: `{entry['retrieval_type']}`)")
            if entry["enriched"]:
                st.caption("Document excerpts were added to the graph results "
                           "to provide supporting text and source links.")
            if entry["context"]:
                st.text(entry["context"])
            else:
                st.write("No context was retrieved.")


# ---------- Page ----------
st.title("Healthcare Graph RAG")
st.caption(
    "Answers come only from the retrieved MedlinePlus knowledge base. "
    "This is general information, not medical advice."
)

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Try a question")
    for example in EXAMPLES:
        if st.button(example, use_container_width=True):
            st.session_state.pending = example
    st.divider()
    st.caption("The knowledge graph covers 10 diseases: Asthma, COPD, "
               "Chronic Kidney Disease, Coronary Artery Disease, Diabetes Type 2, "
               "Heart Failure, High Blood Pressure, Hypothyroidism, Pneumonia, Stroke.")
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.history = []
        st.rerun()

typed = st.chat_input("Ask a healthcare question")
question = typed or st.session_state.pop("pending", None)

if question:
    with st.spinner("Searching and writing the answer..."):
        st.session_state.history.append(answer_question(question))

if not st.session_state.history:
    st.info("Ask a question below, or pick an example from the sidebar.")

for entry in st.session_state.history:
    render_entry(entry)
