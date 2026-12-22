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

## Phase 3 : kind, Helm, Prometheus, Grafana (terminee)

Livrable : API d'inference deployee sur Kubernetes (kind) avec tableau de bord Grafana.

Ce qui a ete fait :
- ml/models/train_iforest.py sauvegarde le modele dans models/iforest.joblib (dict : model + feature_cols)
- services/api/app.py : API FastAPI (/health, /predict, /metrics avec prometheus_client)
- Dockerfile.api + requirements-api.txt : image aiops-api:0.1
- Cluster kind "aiops" ; image chargee avec kind load docker-image
- Chart Helm deploy/helm/anomaly-api (Deployment, Service, ServiceMonitor)
- kube-prometheus-stack (release "monitoring", namespace monitoring), valeurs dans monitoring/kube-prometheus-values.yaml
- Tableau de bord monitoring/aiops-dashboard.json (latence p95, req/s, taux d'anomalies, total), charge via ConfigMap (label grafana_dashboard=1)
- scripts/simulate_traffic.py : envoie de vrais blocs HDFS a /predict

Ports locaux (a cause de conteneurs deja presents sur le PC, ne pas les modifier) :
- API via port-forward : 8020 (kubectl port-forward svc/anomaly-api 8020:8000)
- Prometheus : 9090, Grafana : 3100 (le port 3000 est pris par le Grafana du TP SII)
- Grafana : admin / admin (usage local uniquement)
- URL du dashboard : http://localhost:3100/d/aiops-sentinel

Pieges rencontres :
- winget n'a pas cree les raccourcis kind, kubectl, helm : copies dans C:\Users\ASUS\bin (ajoute au PATH utilisateur)
- Les port-forward s'arretent au redemarrage du PC : les relancer
- Premiere installation de la stack Prometheus lente (images lourdes) : utiliser helm upgrade --install si besoin

Resultat modele (inchange) : precision 0.757, rappel 0.591, F1 0.664.

Suite prevue (parcours rapide pour le module IA avancee) : Phase 6 (RAG LangChain + agents LangGraph + interface Streamlit + README), puis Phases 4 et 5 en version reduite si le temps le permet.

## Phase 6 : RAG, agents LangGraph, interface (terminee)

- Base de connaissances : 4 documents (catalogue E1 a E46, cycle de vie d un bloc, incidents et actions, systeme), 26 passages indexes dans Chroma (nomic-embed-text).
- RAG LangChain : recherche hybride (vecteurs + correspondance exacte des identifiants E..), LLM llama3.2 via Ollama, reponses en anglais ou en francais (--lang).
- Evaluation : 12 questions, recherche vectorielle seule 10/12 (83 %), hybride 12/12 (100 %) (services/rag-assistant/eval_rag.py).
- Agents LangGraph : detect, coordinator, diagnose, write_report, normal_report (services/agent-langgraph/agent.py).
- Garde-fou : toute commande absente de la base de connaissances est retiree et signalee (guardrails.py, tests/test_guardrails.py).
- Interface Streamlit (port 8505) : analyse de bloc et assistant RAG. Captures dans docs/img.
- README complet publie. 5 tests, ruff et CI verts.
- Limites : LLM 3B qui peut embellir, gravite heuristique, rappel du modele 0,591, jeu d evaluation RAG petit.
