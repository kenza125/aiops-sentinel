import argparse
import json
import time
import urllib.request

import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", default="data/processed/features.csv")
    parser.add_argument("--url", default="http://127.0.0.1:8020/predict")
    parser.add_argument("--n", type=int, default=600)
    parser.add_argument("--delay", type=float, default=0.1)
    args = parser.parse_args()

    df = pd.read_csv(args.features).sample(args.n, random_state=1)
    cols = [c for c in df.columns if c.startswith("E")]
    anomalies = 0
    for _, row in df.iterrows():
        counts = {c: float(row[c]) for c in cols if row[c] > 0}
        req = urllib.request.Request(
            args.url,
            data=json.dumps({"counts": counts}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            anomalies += int(json.load(resp)["anomaly"])
        time.sleep(args.delay)
    print(f"{args.n} requetes envoyees, {anomalies} anomalies detectees")


if __name__ == "__main__":
    main()
