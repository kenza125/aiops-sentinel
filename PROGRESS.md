# Suivi du projet AIOps Sentinel

## Phase 0 : base du projet
- Termine : arborescence, venv Python 3.12.10, requirements, DVC initialise (tag phase-0)
- Decisions : drain3 installe a part (pip install --no-deps drain3) car il impose cachetools==4.2.1, incompatible avec mlflow 3.x
- Environnement : Windows, VS Code, Docker Desktop (RAM 12 Go), disque C: environ 65 Go libres
- Erreurs : pip a choisi mlflow 1.26.1 par backtracking, corrige avec l'installation separee de drain3 ; wsl --update annule (code 1602), non bloquant
- Prochaine action : Phase 1, telecharger HDFS_v1 et le suivre avec DVC

## Phase 1 : premier modele en local
- Termine : donnees HDFS_v1 suivies par DVC, parsing Drain3 (575061 blocs, 46 templates), Isolation Forest suivi dans MLflow (tag phase-1)
- Resultat baseline : precision 0.757, rappel 0.591, F1 0.664 (contamination 0.03, 200 arbres)
- Decisions : MLflow en base locale sqlite:///mlflow.db ; interface sur le port 5001 car 5000 est pris par le MLflow 2.14 de DCForecaster ; skops_trusted_types pour sauvegarder le modele sklearn avec MLflow 3.19
- Commandes : python ml/parsing/parse_logs.py --input data/raw/HDFS.log --output data/processed/features.csv ; python ml/models/train_iforest.py ; mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5001
- Prochaine action : Phase 2, tests pytest, Dockerfile et GitHub Actions

## Phase 2 : conteneurisation et CI
- Termine : tests pytest (3), ruff, Dockerfile (python 3.12-slim), workflow GitHub Actions (test puis build Docker) (tag phase-2)
- Decisions : requirements-docker.txt sans dvc ; drain3 installe a part dans le Dockerfile ; donnees montees en volume, jamais copiees dans l'image
- Erreurs : coupure reseau pendant docker build (pip drain3 en echec), corrige en separant les RUN du Dockerfile et en relancant
- Verification : le parsing de l'echantillon dans le conteneur donne le meme resultat qu'en local (15639 blocs, 25 templates)
- Prochaine action : Phase 3, Kubernetes local avec kind, Helm, Prometheus et Grafana
