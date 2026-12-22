import argparse

from ingest import get_vectorstore
from rag_chain import retrieve

CASES = [
    ("What does E44 mean?", "no route to host"),
    ("What does template E19 mean?", "connection reset by peer"),
    ("What does E22 timeout mean?", "sockettimeoutexception"),
    ("What should I do about E41 timeouts?", "pendingreplicationmonitor"),
    ("What should I check when a DataNode is unreachable?", "dfsadmin -report"),
    ("How are replication problems diagnosed?", "sous-r"),
    ("Which events show orphan blocks?", "orphelin"),
    ("What causes broken pipe errors?", "broken pipe"),
    ("What is the F1 score of the model?", "0,664"),
    ("What are the limits of the model?", "limites"),
    ("What is Drain3 used for?", "drain3"),
    ("How is a block deleted in HDFS?", "invalidset"),
]


def hit(docs, keyword):
    return any(keyword in d.page_content.lower() for d in docs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=4)
    args = parser.parse_args()

    store = get_vectorstore()
    vector_hits = 0
    hybrid_hits = 0
    for question, keyword in CASES:
        v = hit(store.similarity_search(question, k=args.k), keyword)
        h = hit(retrieve(question, k=args.k), keyword)
        vector_hits += int(v)
        hybrid_hits += int(h)
        print(f"vector {'OK' if v else '--'} | hybrid {'OK' if h else '--'} | {question}")

    n = len(CASES)
    print(
        f"\nHit rate (k={args.k}): vector only {vector_hits}/{n} = "
        f"{vector_hits / n:.0%} | hybrid {hybrid_hits}/{n} = {hybrid_hits / n:.0%}"
    )


if __name__ == "__main__":
    main()
