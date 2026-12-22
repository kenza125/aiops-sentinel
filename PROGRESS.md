# Suivi du projet AIOps Sentinel

## Phase 0 : base du projet
- Termine : arborescence, venv Python 3.12.10, requirements, DVC initialise (tag phase-0)
- Decisions : drain3 installe a part (pip install --no-deps drain3) car il impose cachetools==4.2.1, incompatible avec mlflow 3.x
- Environnement : Windows, VS Code, Docker Desktop (RAM 12 Go), disque C: environ 65 Go libres
- Erreurs : pip a choisi mlflow 1.26.1 par backtracking, corrige avec l'installation separee de drain3 ; wsl --update annule (code 1602), non bloquant
- Prochaine action : Phase 1, telecharger HDFS_v1 et le suivre avec DVC
