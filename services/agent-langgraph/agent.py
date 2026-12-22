import argparse
import os
import sys
from pathlib import Path
from typing import TypedDict

import pandas as pd
import requests
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from langgraph.graph import END, StateGraph

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rag-assistant"))
from guardrails import validate_report
from rag_chain import LANGUAGES, LLM_MODEL, ask

API_URL = os.getenv("API_URL", "http://127.0.0.1:8020")
RARE_THRESHOLD = 10000
TEMPLATES = pd.read_csv(HERE / "event_templates.csv").set_index("EventId")

NORMAL_MESSAGES = {
    "en": "Block {block} looks normal (score {score}). No action needed.",
    "fr": "Le bloc {block} semble normal (score {score}). Aucune action necessaire.",
}

REPORT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            ("You are an AIOps incident writer. Write a short incident report in "
            "{language}, in Markdown, with exactly these sections: Summary, Evidence, "
            "Probable cause, Recommended actions. Use only the facts provided. Every "
            "action is a suggestion that requires human validation. Do not invent "
            "identifiers, IP addresses or numbers. Only recommend commands and checks that appear in the diagnosis notes; never invent commands."),
        ),
        (
            "human",
            ("Block: {block_id}\n"
            "Model score: {score} (negative means anomalous)\n"
            "Severity (rule-based): {severity}\n"
            "Unusual events:\n{events}\n\n"
            "Diagnosis notes from the knowledge base:\n{diagnosis}\n\n"
            "IMPORTANT: write the whole report in {language}."),
        ),
    ]
)


class State(TypedDict, total=False):
    block_id: str
    counts: dict
    lang: str
    anomaly: bool
    score: float
    rare_events: list
    severity: str
    diagnosis: str
    sources: list
    report: str
    removed_commands: list


def detect(state):
    resp = requests.post(
        f"{API_URL}/predict", json={"counts": state["counts"]}, timeout=30
    )
    resp.raise_for_status()
    data = resp.json()
    return {"anomaly": data["anomaly"], "score": data["score"]}


def coordinator(state):
    return "diagnose" if state["anomaly"] else "normal_report"


def diagnose(state):
    rare = []
    for event_id, n in state["counts"].items():
        if (
            event_id in TEMPLATES.index
            and TEMPLATES.loc[event_id, "Occurrences"] < RARE_THRESHOLD
        ):
            template = TEMPLATES.loc[event_id, "Template"]
            rare.append({"event": event_id, "count": n, "template": template})
    severity = "high" if len(rare) >= 3 else "medium" if rare else "low"
    if rare:
        ids = ", ".join(r["event"] for r in rare)
        question = (
            f"An HDFS block shows these unusual events: {ids}. What do they mean, "
            "what are the likely causes and what should an administrator check?"
        )
    else:
        question = (
            "An HDFS block is flagged as anomalous only because its event counts "
            "differ from the normal profile (about 3 replicas, E1 E3 E4 E5 around 3 "
            "each). What can explain this and what should be checked?"
        )
    result = ask(question, lang=state["lang"])
    return {
        "rare_events": rare,
        "severity": severity,
        "diagnosis": result["answer"],
        "sources": result["sources"],
    }


def write_report(state):
    lines = [
        f"- {r['event']} x{int(r['count'])}: {r['template']}"
        for r in state["rare_events"]
    ]
    events = "\n".join(lines) or "- none (unusual only by its event count profile)"
    llm = ChatOllama(model=LLM_MODEL, temperature=0)
    text = (REPORT_PROMPT | llm).invoke(
        {
            "language": LANGUAGES[state["lang"]],
            "block_id": state["block_id"],
            "score": f"{state['score']:.3f}",
            "severity": state["severity"],
            "events": events,
            "diagnosis": state["diagnosis"],
        }
    ).content
    text, removed = validate_report(text)
    if removed:
        names = ", ".join(removed)
        text += f"\n\n> Guardrail: {len(removed)} unverified command(s) removed ({names})."
    return {"report": text, "removed_commands": removed}


def normal_report(state):
    msg = NORMAL_MESSAGES[state["lang"]].format(
        block=state["block_id"], score=f"{state['score']:.3f}"
    )
    return {
        "report": msg,
        "severity": "none",
        "rare_events": [],
        "diagnosis": "",
        "sources": [],
    }


def build_graph():
    graph = StateGraph(State)
    graph.add_node("detect", detect)
    graph.add_node("diagnose", diagnose)
    graph.add_node("write_report", write_report)
    graph.add_node("normal_report", normal_report)
    graph.set_entry_point("detect")
    graph.add_conditional_edges(
        "detect",
        coordinator,
        {"diagnose": "diagnose", "normal_report": "normal_report"},
    )
    graph.add_edge("diagnose", "write_report")
    graph.add_edge("write_report", END)
    graph.add_edge("normal_report", END)
    return graph.compile()


def analyze_block(block_id, counts, lang="en"):
    app = build_graph()
    return app.invoke({"block_id": block_id, "counts": counts, "lang": lang})


def load_block(args):
    df = pd.read_csv(args.features).merge(pd.read_csv(args.labels), on="BlockId")
    if args.block_id:
        row = df[df["BlockId"] == args.block_id].iloc[0]
    else:
        wanted = "Anomaly" if args.random == "anomaly" else "Normal"
        row = df[df["Label"] == wanted].sample(1, random_state=args.seed).iloc[0]
    cols = [c for c in df.columns if c.startswith("E")]
    counts = {c: float(row[c]) for c in cols if row[c] > 0}
    return row["BlockId"], row["Label"], counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--block-id")
    parser.add_argument("--random", choices=["normal", "anomaly"], default="anomaly")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--lang", choices=list(LANGUAGES), default="en")
    parser.add_argument("--features", default="data/processed/features.csv")
    parser.add_argument(
        "--labels", default="data/raw/preprocessed/anomaly_label.csv"
    )
    parser.add_argument("--mermaid", action="store_true")
    args = parser.parse_args()

    if args.mermaid:
        print(build_graph().get_graph().draw_mermaid())
        return

    block_id, label, counts = load_block(args)
    print(f"Block: {block_id} | ground truth label: {label}")
    state = analyze_block(block_id, counts, args.lang)
    print(f"Model verdict: anomaly={state['anomaly']} score={state['score']:.3f}")
    print(f"Severity: {state['severity']}\n")
    print(state["report"])
    if state["sources"]:
        print("\nSources:", ", ".join(state["sources"]))


if __name__ == "__main__":
    main()
