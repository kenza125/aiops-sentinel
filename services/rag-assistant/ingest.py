import argparse
import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

HERE = Path(__file__).resolve().parent
DOCS = HERE / "docs"
DB = HERE / "chroma_db"
EMBED_MODEL = "nomic-embed-text"
COLLECTION = "hdfs"


def load_chunks():
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "titre"), ("##", "section")]
    )
    char_splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=100)
    chunks = []
    for path in sorted(DOCS.glob("*.md")):
        text = path.read_text(encoding="utf-8-sig")
        for doc in md_splitter.split_text(text):
            doc.metadata["source"] = path.name
            context = doc.metadata.get("section") or doc.metadata.get("titre", "")
            doc.page_content = f"{context}\n{doc.page_content}"
            chunks.extend(char_splitter.split_documents([doc]))
    return chunks


def get_vectorstore():
    embeddings = OllamaEmbeddings(model=EMBED_MODEL)
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=embeddings,
        persist_directory=str(DB),
    )


def build_index():
    chunks = load_chunks()
    if DB.exists():
        shutil.rmtree(DB)
    store = get_vectorstore()
    store.add_documents(chunks)
    return chunks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", help="tester la recherche apres l'indexation")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()

    if not args.no_build:
        chunks = build_index()
        counts = {}
        for c in chunks:
            counts[c.metadata["source"]] = counts.get(c.metadata["source"], 0) + 1
        print(f"{len(chunks)} morceaux indexes : {counts}")

    if args.query:
        results = get_vectorstore().similarity_search(args.query, k=3)
        for i, r in enumerate(results, 1):
            print(f"\n--- Resultat {i} ({r.metadata['source']}) ---")
            print(r.page_content[:400])


if __name__ == "__main__":
    main()
