# Système AIOps Sentinel : architecture et modèle

AIOps Sentinel détecte des anomalies dans les logs Hadoop HDFS (jeu Loghub HDFS_v1, 575 061 blocs, 46 templates) et aide à les diagnostiquer.

## Chaîne de traitement
1. Parsing : Drain3 extrait des templates (E1 à E46) à partir des logs bruts avec masquage des identifiants de blocs, adresses IP, chemins et nombres.
2. Features : pour chaque bloc, un vecteur du nombre d'occurrences de chaque template.
3. Modèle : IsolationForest (scikit-learn, 200 arbres, contamination 0,03), non supervisé. Suivi des expériences avec MLflow.
4. API : service FastAPI avec les routes /health, /predict (verdict et score) et /metrics (mesures Prometheus).
5. Déploiement : image Docker, chart Helm, cluster Kubernetes local (kind).
6. Supervision : Prometheus et Grafana (latence p95, requêtes par seconde, taux d'anomalies, total d'anomalies).
7. Assistant : RAG (LangChain, ChromaDB, Ollama) et agents LangGraph pour détecter, diagnostiquer et rédiger un rapport.

## Résultats du modèle de référence (jeu de test de 20 %)
Précision 0,757, rappel 0,591, F1 0,664. Matrice de confusion : 1 992 vrais positifs, 638 faux positifs, 1 376 faux négatifs, 111 007 vrais négatifs. Taux d'anomalies dans les données : 2,93 %.

## Interprétation du score
La route /predict renvoie "anomaly" (vrai ou faux) et "score". Le score est la sortie de decision_function d'IsolationForest : plus il est négatif, plus le bloc est jugé anormal. Un score négatif correspond à une anomalie.

## Limites
- Le modèle est non supervisé et n'utilise que les comptes de templates, pas l'ordre des événements ni le temps.
- Un rappel de 0,591 signifie qu'environ 4 anomalies sur 10 ne sont pas détectées.
- Une anomalie détectée est un signal à vérifier, pas un diagnostic certain. L'assistant propose des pistes, la décision revient à un administrateur.
- Un modèle plus performant (LSTM ou autoencodeur) est une évolution prévue.
