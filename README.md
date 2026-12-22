# AIOps Sentinel

Détection d'anomalies dans les logs Hadoop HDFS, supervision MLOps, et **assistant agentique** (RAG + agents LangGraph) qui explique les incidents et propose des actions, avec validation humaine.

Projet individuel réalisé dans le cadre du module **IA avancée** (Mme Amira Echtioui, ENSTAB, 3 TA-DAD). Sujet : assistant agentique d'analyse d'incidents sur logs HDFS (RAG avec LangChain, agents avec LangGraph, LLM local avec Ollama).

## 1. Description et objectifs

Dans un cluster Hadoop, des millions de lignes de logs sont produites. Repérer un bloc HDFS défaillant à la main est impraticable. AIOps Sentinel automatise la chaîne complète :

1. **Détecter** : un modèle Isolation Forest signale les blocs HDFS anormaux à partir des logs (jeu de données Loghub HDFS_v1).
2. **Servir et superviser** : le modèle est exposé par une API FastAPI, conteneurisée avec Docker, déployée sur Kubernetes (kind) avec Helm, et supervisée par Prometheus et Grafana.
3. **Expliquer** : un assistant RAG (LangChain, Chroma, Ollama) répond aux questions sur les événements HDFS à partir d'une base de connaissances.
4. **Agir** : un graphe d'agents LangGraph détecte, diagnostique et rédige un rapport d'incident avec des actions recommandées.
5. **Sécuriser** : un garde-fou supprime toute commande inventée par le LLM, et aucune action destructrice n'est proposée sans validation humaine.

Objectifs pédagogiques : mettre en pratique le RAG, les agents LLM orchestrés avec LangGraph, un LLM local (Ollama), et une démarche MLOps/DevOps (CI, conteneurs, déploiement, monitoring).

## 2. Architecture

```mermaid
flowchart LR
    L[Logs HDFS Loghub] --> P[Parsing Drain3 et features]
    P --> M[Isolation Forest]
    M --> A[API FastAPI /predict /metrics]
    A --> K[Docker puis Kubernetes kind et Helm]
    K --> PR[Prometheus]
    PR --> G[Grafana]
    subgraph Agents[Agents LangGraph]
        D[detect] --> C{anomalie ?}
        C -- oui --> DI[diagnose]
        C -- non --> N[normal_report]
        DI --> W[write_report et garde-fou]
    end
    A --> D
    DI --> R[(RAG : Chroma et nomic-embed-text)]
    W --> O[LLM llama3.2 via Ollama]
    R --> O
    W --> UI[Interface Streamlit]
```

Rôle des agents :
- **detect** : interroge l'API de détection et récupère le verdict et le score.
- **coordinator** : route vers le diagnostic si anomalie, sinon vers un rapport « normal ».
- **diagnose** : repère les événements rares du bloc, estime la gravité, interroge le RAG.
- **write_report** : rédige le rapport (résumé, preuves, cause probable, actions) puis applique le garde-fou.

## 3. Technologies

| Domaine | Outils |
|---|---|
| Données et ML | Loghub HDFS_v1, Drain3, pandas, scikit-learn (Isolation Forest), MLflow, DVC |
| Service | FastAPI, prometheus-client, Docker |
| DevOps | GitHub Actions (ruff, pytest, build Docker), kind, kubectl, Helm |
| Supervision | Prometheus, Grafana (kube-prometheus-stack) |
| IA générative | LangChain, Chroma, Ollama (llama3.2, nomic-embed-text) |
| Agents | LangGraph |
| Interface | Streamlit |

## 4. Résultats

**Détection (Isolation Forest, 46 événements, contamination 0,03)**

| Précision | Rappel | F1 | Anomalies détectées |
|---|---|---|---|
| 0,757 | 0,591 | 0,664 | 1992 vrais positifs sur 3368 blocs anormaux |

**RAG : recherche des bons passages (12 questions, k = 4)**

| Méthode | Réussite |
|---|---|
| Recherche vectorielle seule | 10/12 (83 %) |
| Recherche hybride (vecteurs et correspondance exacte des identifiants E1 à E46) | 12/12 (100 %) |

Les deux échecs de la recherche vectorielle portent sur des identifiants d'événements (E19, E41) que les embeddings distinguent mal, d'où la recherche hybride. Le jeu de test est petit et écrit par l'auteure : c'est une vérification de non-régression, pas un benchmark. Script : `services/rag-assistant/eval_rag.py`.

## 5. Captures d'écran

**Supervision de l'API (Grafana)**

![Dashboard Grafana](docs/img/grafana-dashboard.png)

**Analyse d'un bloc HDFS : verdict du modèle, score, gravité et événements inhabituels (le bloc est bien une anomalie réelle)**

![Analyse d'un bloc](docs/img/streamlit-analysis.png)

**Rapport d'incident avec garde-fou : les commandes inventées par le LLM sont retirées**

![Rapport et garde-fou](docs/img/streamlit-guardrail.png)

**Assistant RAG : réponse sourcée à une question sur l'événement E44**

![Assistant RAG](docs/img/streamlit-rag.png)

## 6. Installation et exécution

Prérequis : Windows ou Linux, Python 3.12, Git, Docker Desktop, [Ollama](https://ollama.com), et pour la partie Kubernetes kind, kubectl et Helm.

### 6.1 Cloner le dépôt

```powershell
git clone https://github.com/kenza125/aiops-sentinel.git
cd aiops-sentinel
```

### 6.2 Modèle et API de détection

Le modèle entraîné est déjà fourni dans le dépôt (`models/iforest.joblib`) : il n'y a rien à réentraîner. Pour le reproduire, voir `ml/models/train_iforest.py` (parsing des logs et données décrits dans `PROGRESS.md`, les données sont suivies avec DVC). Pour lancer l'API :

```powershell
docker build -f Dockerfile.api -t aiops-api:0.1 .
docker run -d -p 8010:8000 aiops-api:0.1
```

Test : `http://127.0.0.1:8010/health` doit répondre `{"status":"ok","n_features":46}`.

Déploiement Kubernetes (optionnel) : chart Helm dans `deploy/helm/anomaly-api`, supervision dans `monitoring/` (Prometheus, Grafana et le tableau de bord `aiops-dashboard.json`).

### 6.3 Assistant RAG et agents

```powershell
ollama pull llama3.2
ollama pull nomic-embed-text

python -m venv .venv-agent
.\.venv-agent\Scripts\Activate.ps1
pip install -r requirements-agent.txt

# adresse de l'API de détection (8020 par défaut, 8010 avec la commande Docker ci-dessus)
$env:API_URL = "http://127.0.0.1:8010"

# construire l'index de la base de connaissances (26 passages)
python services/rag-assistant/ingest.py

# analyser un bloc : anomalie aléatoire, en anglais (--lang fr pour le français)
python services/agent-langgraph/agent.py --random anomaly --seed 3 --lang en

# évaluer le RAG
python services/rag-assistant/eval_rag.py
```

### 6.4 Interface Streamlit

```powershell
python -m streamlit run services/agent-langgraph/streamlit_app.py --server.port 8505
```

Ouvrir `http://localhost:8505` : l'onglet **Block analysis** analyse un bloc (anomalie aléatoire, bloc normal, identifiant, ou comptes saisis en JSON) et l'onglet **RAG assistant** répond aux questions sur les événements HDFS.

### 6.5 Tests et qualité

```powershell
ruff check .
pytest -q
```

La CI GitHub Actions exécute ces vérifications et construit l'image Docker à chaque push.

## 7. Structure du dépôt

```
ml/                       parsing des logs et entraînement du modèle
services/api/             API FastAPI de détection
services/rag-assistant/   base de connaissances, index, chaîne RAG, évaluation
services/agent-langgraph/ agents LangGraph, garde-fou, interface Streamlit
deploy/helm/              chart Helm de l'API
monitoring/               Prometheus, Grafana, tableau de bord
tests/                    tests unitaires
scripts/                  simulateur de trafic
docs/img/                 captures d'écran
PROGRESS.md               journal détaillé du projet, phase par phase
```

## 8. Sécurité et validation humaine

- Le LLM ne propose que des commandes présentes dans la base de connaissances : toute commande inventée est remplacée par « (unverified command removed) » et signalée dans une note « Guardrail ».
- Le système ne propose aucune action destructrice sans validation humaine : il recommande, c'est l'opérateur qui décide.

## 9. Limites connues

- Un LLM local de 3 milliards de paramètres (llama3.2) peut embellir ou formuler des conseils vagues. Le garde-fou détecte les commandes inventées, pas les affirmations inventées.
- La gravité est une heuristique (nombre d'événements rares) : elle peut être « élevée » pour des événements de réplication sans erreur réelle.
- Rappel du modèle de 0,591 : environ 4 blocs anormaux sur 10 ne sont pas détectés.
- Le jeu d'évaluation du RAG est petit (12 questions).

## 10. Perspectives

- Déploiement GitOps (ArgoCD), infrastructure as code (Terraform, Ansible), pipeline Jenkins.
- Pipeline MLOps avancé (Kubeflow, KServe), détection de dérive (Evidently), modèle LSTM ou autoencodeur.
- Pondération de la gravité selon le type d'erreur.

## Auteure

Kenza Khenissi, ENSTAB, 3 TA-DAD. GitHub : [kenza125](https://github.com/kenza125)
