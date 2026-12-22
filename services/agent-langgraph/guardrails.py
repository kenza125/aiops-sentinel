import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "rag-assistant" / "docs"
COMMAND_WORDS = {
    "hdfs", "hadoop", "yarn", "netstat", "ifconfig", "ip", "ping", "ssh", "curl",
    "systemctl", "service", "df", "du", "top", "iostat", "traceroute", "nslookup",
    "kill", "rm", "tcpdump", "telnet", "nc",
}
PLACEHOLDER = "(unverified command removed)"


def load_corpus(docs_dir=DOCS):
    texts = [p.read_text(encoding="utf-8-sig") for p in Path(docs_dir).glob("*.md")]
    return "\n".join(texts).lower()


def validate_report(report, corpus=None):
    corpus = load_corpus() if corpus is None else corpus.lower()
    removed = []

    def replace(match):
        span = match.group(1).strip()
        words = span.split()
        first = words[0].lower() if words else ""
        command_like = first in COMMAND_WORDS or span.startswith("-")
        if command_like and span.lower() not in corpus:
            removed.append(span)
            return PLACEHOLDER
        return match.group(0)

    cleaned = re.sub(r"`([^`\n]+)`", replace, report)
    lines = [ln for ln in cleaned.splitlines() if ln.count(PLACEHOLDER) < 2]
    return "\n".join(lines), removed
