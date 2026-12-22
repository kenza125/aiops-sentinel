import json
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "rag-assistant"))
import agent
from rag_chain import ask

FEATURES = "data/processed/features.csv"
LABELS = "data/raw/preprocessed/anomaly_label.csv"

st.set_page_config(page_title="AIOps Sentinel", layout="wide")


@st.cache_data
def load_data():
    return pd.read_csv(FEATURES).merge(pd.read_csv(LABELS), on="BlockId")


def counts_from_row(df, row):
    cols = [c for c in df.columns if c.startswith("E")]
    return {c: float(row[c]) for c in cols if row[c] > 0}


st.title("AIOps Sentinel")
st.caption("Anomaly detection and incident analysis on Hadoop HDFS logs")

lang = st.sidebar.selectbox("Answer language", ["en", "fr"])
try:
    health = requests.get(f"{agent.API_URL}/health", timeout=3).json()
    st.sidebar.success(f"Detection API online ({health['n_features']} features)")
except requests.exceptions.RequestException:
    st.sidebar.error("Detection API unreachable. Start the kubectl port-forward.")

tab_analysis, tab_chat = st.tabs(["Block analysis", "RAG assistant"])

with tab_analysis:
    mode = st.radio(
        "Block source",
        [
            "Random anomalous block",
            "Random normal block",
            "Block ID",
            "Custom counts (JSON)",
        ],
        horizontal=True,
    )
    df = load_data()
    block_id, label, counts = None, "unknown", None
    if mode.startswith("Random"):
        wanted = "Anomaly" if "anomalous" in mode else "Normal"
        seed = st.number_input("Random seed (change it to draw another block)", 0, 9999, 1)
        row = df[df["Label"] == wanted].sample(1, random_state=int(seed)).iloc[0]
        block_id, label, counts = row["BlockId"], row["Label"], counts_from_row(df, row)
    elif mode == "Block ID":
        block_id = st.text_input("Block ID", "blk_5014724075716025370")
        match = df[df["BlockId"] == block_id]
        if not match.empty:
            row = match.iloc[0]
            label, counts = row["Label"], counts_from_row(df, row)
        else:
            st.warning("Unknown block ID")
    else:
        block_id = "custom-block"
        raw = st.text_area("Event counts", '{"E1": 3, "E2": 1, "E16": 2}')
        try:
            counts = json.loads(raw)
        except json.JSONDecodeError:
            st.warning("Invalid JSON")

    if counts:
        with st.expander("Event counts of this block"):
            st.json(counts)

    if counts and st.button("Analyze", type="primary"):
        try:
            with st.spinner("Agents at work (detection, diagnosis, report)..."):
                state = agent.analyze_block(block_id, counts, lang)
            st.session_state["result"] = (block_id, label, state)
        except requests.exceptions.RequestException as exc:
            st.error(f"Detection API error: {exc}")

    if "result" in st.session_state:
        block_id, label, state = st.session_state["result"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Verdict", "ANOMALY" if state["anomaly"] else "NORMAL")
        c2.metric("Model score", f"{state['score']:.3f}")
        c3.metric("Severity", state["severity"])
        c4.metric("Ground truth", label)
        if state["rare_events"]:
            st.subheader("Unusual events")
            st.dataframe(pd.DataFrame(state["rare_events"]), use_container_width=True)
        st.subheader("Incident report")
        st.markdown(state["report"])
        if state["sources"]:
            st.caption("Sources: " + ", ".join(state["sources"]))

with tab_chat:
    st.write("Ask a question about HDFS logs, templates or incidents.")
    if "messages" not in st.session_state:
        st.session_state["messages"] = []
    for message in st.session_state["messages"]:
        st.chat_message(message["role"]).markdown(message["content"])
    question = st.chat_input("e.g. What does E44 mean and what should I check?")
    if question:
        st.session_state["messages"].append({"role": "user", "content": question})
        st.chat_message("user").markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching the knowledge base..."):
                result = ask(question, lang=lang)
            st.markdown(result["answer"])
            st.caption("Sources: " + ", ".join(result["sources"]))
        st.session_state["messages"].append(
            {"role": "assistant", "content": result["answer"]}
        )
