import argparse
import re

from ingest import get_vectorstore, load_chunks
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

LLM_MODEL = "llama3.2"
LANGUAGES = {"en": "English", "fr": "French"}
MAX_EXACT = 4

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            ("You are an AIOps assistant, expert in Hadoop HDFS. Answer in {language}, "
            "concisely, based ONLY on the provided context (written in French). "
            "If the context does not contain the answer, say so clearly. "
            "Never suggest a destructive action without human validation.\n\n"
            "Context:\n{context}"),
        ),
        ("human", "{question}\n\nIMPORTANT: write your whole answer in {language}."),
    ]
)


def retrieve(question, k=4):
    vector_docs = get_vectorstore().similarity_search(question, k=k)
    event_ids = set(re.findall(r"\bE\d{1,2}\b", question.upper()))
    exact_docs = []
    if event_ids:
        for chunk in load_chunks():
            if any(re.search(rf"\b{i}\b", chunk.page_content) for i in event_ids):
                exact_docs.append(chunk)
    exact_docs = exact_docs[:MAX_EXACT]
    seen = {d.page_content for d in exact_docs}
    return exact_docs + [d for d in vector_docs if d.page_content not in seen]


def ask(question, k=4, lang="en"):
    docs = retrieve(question, k=k)
    context = "\n\n".join(f"[{d.metadata['source']}]\n{d.page_content}" for d in docs)
    llm = ChatOllama(model=LLM_MODEL, temperature=0)
    answer = (PROMPT | llm).invoke(
        {"context": context, "question": question, "language": LANGUAGES[lang]}
    ).content
    sources = sorted({d.metadata["source"] for d in docs})
    return {"answer": answer, "sources": sources}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--lang", choices=list(LANGUAGES), default="en")
    args = parser.parse_args()
    result = ask(args.question, lang=args.lang)
    print(result["answer"])
    print("\nSources:", ", ".join(result["sources"]))


if __name__ == "__main__":
    main()
