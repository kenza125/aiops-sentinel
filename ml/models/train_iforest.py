import argparse
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", default="data/processed/features.csv")
    parser.add_argument("--labels", default="data/raw/preprocessed/anomaly_label.csv")
    parser.add_argument("--contamination", type=float, default=0.03)
    parser.add_argument("--n-estimators", type=int, default=200)
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model-out", default="models/iforest.joblib")
    args = parser.parse_args()

    features = pd.read_csv(args.features)
    labels = pd.read_csv(args.labels)
    data = features.merge(labels, on="BlockId", how="inner")
    data["y"] = (data["Label"] == "Anomaly").astype(int)

    feature_cols = [c for c in data.columns if c.startswith("E")]
    X = data[feature_cols]
    y = data["y"]

    X_train, X_test, _y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=args.seed, stratify=y
    )

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("aiops-sentinel-hdfs")

    with mlflow.start_run(run_name="isolation_forest_baseline"):
        model = IsolationForest(
            n_estimators=args.n_estimators,
            contamination=args.contamination,
            random_state=args.seed,
            n_jobs=-1,
        )
        model.fit(X_train)

        y_pred = (model.predict(X_test) == -1).astype(int)
        precision = precision_score(y_test, y_pred, zero_division=0)
        recall = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

        mlflow.log_params({
            "model": "IsolationForest",
            "n_estimators": args.n_estimators,
            "contamination": args.contamination,
            "test_size": args.test_size,
            "seed": args.seed,
            "n_blocks": len(data),
            "n_features": len(feature_cols),
            "anomaly_rate": round(float(y.mean()), 4),
        })
        mlflow.log_metrics({
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "tp": int(tp),
            "fp": int(fp),
            "fn": int(fn),
            "tn": int(tn),
        })
        mlflow.sklearn.log_model(model, name="model", skops_trusted_types=["sklearn.tree._tree.Tree"])

        out = Path(args.model_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": model, "feature_cols": feature_cols}, out)

    print(f"Blocs : {len(data)} | taux d'anomalies : {y.mean():.4f}")
    print(f"Precision : {precision:.3f} | Rappel : {recall:.3f} | F1 : {f1:.3f}")
    print(f"Matrice : TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"Modele sauvegarde : {out}")


if __name__ == "__main__":
    main()