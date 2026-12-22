import argparse
import os
import re
from collections import Counter, defaultdict

import pandas as pd
from drain3 import TemplateMiner
from drain3.masking import MaskingInstruction
from drain3.template_miner_config import TemplateMinerConfig

LINE_RE = re.compile(r"^\S+ \S+ \S+ \w+ [^:]+: (.*)$")
BLOCK_RE = re.compile(r"blk_-?\d+")


def build_miner():
    config = TemplateMinerConfig()
    config.drain_sim_th = 0.5
    config.drain_depth = 4
    config.masking_instructions = [
        MaskingInstruction(r"blk_-?\d+", "BLK"),
        MaskingInstruction(r"/?(\d{1,3}\.){3}\d{1,3}(:\d+)?", "IP"),
        MaskingInstruction(r"/[\w.$@\-/]+", "PATH"),
        MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)([\-\+]?\d+)((?=[^A-Za-z0-9])|$)", "NUM"),
    ]
    return TemplateMiner(config=config)


def parse(path):
    miner = build_miner()
    counts = defaultdict(Counter)
    total = 0
    skipped = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            total += 1
            match = LINE_RE.match(line)
            if not match:
                skipped += 1
                continue
            content = match.group(1).strip()
            blocks = set(BLOCK_RE.findall(content))
            if not blocks:
                skipped += 1
                continue
            cluster_id = miner.add_log_message(content)["cluster_id"]
            for block in blocks:
                counts[block][cluster_id] += 1
            if total % 500000 == 0:
                print(f"{total} lignes lues...")
    print(f"Lignes lues : {total} | ignorees : {skipped}")
    return miner, counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    miner, counts = parse(args.input)

    features = pd.DataFrame.from_dict(counts, orient="index").fillna(0).astype(int)
    features = features[sorted(features.columns)]
    features.columns = [f"E{c}" for c in features.columns]
    features.index.name = "BlockId"
    features = features.reset_index()

    out_dir = os.path.dirname(args.output)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    features.to_csv(args.output, index=False)

    templates = pd.DataFrame(
        [{"EventId": f"E{c.cluster_id}", "Occurrences": c.size, "Template": c.get_template()}
         for c in miner.drain.clusters]
    ).sort_values("EventId")
    templates_path = os.path.splitext(args.output)[0] + "_templates.csv"
    templates.to_csv(templates_path, index=False)

    print(f"Blocs : {len(features)} | Templates : {len(templates)}")
    print(f"Ecrit : {args.output} et {templates_path}")


if __name__ == "__main__":
    main()
