# Catalogue des templates de logs HDFS (E1 à E46)

Chaque bloc HDFS est décrit par le nombre d'occurrences de chaque template de log (E1 à E46), extraits avec Drain3 sur le jeu Loghub HDFS_v1. Ce catalogue donne le sens de chaque template. Les niveaux de gravité sont une interprétation du libellé des logs, à confirmer par un administrateur.

## Cycle normal d'écriture, de lecture et de suppression (très fréquents, normaux)
- E1 "Receiving block ... src: ... dest: ..." : un DataNode commence à recevoir un bloc dans le pipeline d'écriture. Attendu environ 3 fois par bloc (réplication 3).
- E2 "NameSystem.allocateBlock" : le NameNode alloue un nouveau bloc pour un fichier. Une fois par bloc.
- E3 "PacketResponder ... for block ..." : le PacketResponder gère les accusés de réception des paquets, il se termine normalement en fin d'écriture. Environ 3 fois par bloc.
- E4 "Received block ... of size ... from ..." : un DataNode a reçu le bloc en entier. Environ 3 fois par bloc.
- E5 "addStoredBlock: blockMap updated" : le NameNode enregistre qu'un DataNode stocke une réplique du bloc. Environ 3 fois par bloc.
- E10 "Served block ... to ..." : lecture normale d'un bloc servi à un client.
- E13 "Verification succeeded" : vérification d'intégrité d'un bloc réussie.
- E17 "Deleting block ... file ..." : le DataNode supprime le fichier du bloc (nettoyage normal).
- E32 "NameSystem.delete: ... is added to invalidSet" : le NameNode marque une réplique comme invalide pour suppression (nettoyage normal).
- E6 "Received block ... src ... dest ... of size" : réception d'un bloc lors d'un transfert (réplication).
- E7 "Transmitted block ... to ..." : un DataNode a transmis un bloc à un autre.
- E18 "Receiving empty packet for block" : paquet vide, souvent la fin d'un flux. Rare et généralement bénin.

## Réplication (signal de blocs sous-répliqués, à surveiller)
- E11 "ask ... to replicate ... to datanode(s) ..." : le NameNode demande une réplication vers un DataNode.
- E9 même demande vers deux DataNodes.
- E12 "Starting thread to transfer block ... to ..." : début du transfert de réplication vers un DataNode.
- E8 même transfert vers deux DataNodes.
- E41 "PendingReplicationMonitor timed out block" : une réplication demandée n'a pas abouti à temps, souvent après un problème réseau ou un DataNode défaillant.

## Incohérences et avertissements (peu fréquents)
- E21 "Redundant addStoredBlock request" : enregistrement redondant d'une réplique, signe de doublon.
- E34 "addStoredBlock ... does not belong to any file" : bloc reçu qui n'appartient à aucun fichier (bloc orphelin, par exemple fichier supprimé pendant l'écriture).
- E40 "Removing block ... from neededReplications as it does not belong to any file" : bloc orphelin retiré de la file de réplication.
- E33 "Unexpected error trying to delete block. BlockInfo not found in volumeMap" : suppression d'un bloc inconnu du DataNode, incohérence entre NameNode et DataNode.
- E45 "Adding an already existing block" : ajout d'un bloc déjà présent.
- E25 "Changing block file offset" : ajustement d'offset lors d'une reprise d'écriture.
- E39 "Reopen Block" : bloc rouvert, par exemple pour un append ou une récupération.

## Erreurs d'écriture et de réseau (rares, fortement associées aux anomalies)
- E14 "writeBlock ... received exception" : échec générique d'écriture d'un bloc.
- E15 "PacketResponder ... Exception" : exception générique du PacketResponder.
- E36 "PacketResponder ... Exception java.io.IOException" : erreur d'entrée-sortie du PacketResponder.
- E16 "writeBlock ... Could not read from stream" : impossible de lire le flux entrant.
- E19 "Exception in receiveBlock ... Connection reset by peer" : connexion coupée par l'autre extrémité pendant la réception.
- E20 "writeBlock ... Connection reset by peer" : même cause pendant l'écriture.
- E31 "Failed to transfer ... Connection reset by peer" : échec d'un transfert de bloc, connexion coupée.
- E22 "PacketResponder ... SocketTimeoutException (read)" : délai dépassé en lecture sur le canal réseau.
- E37 "Exception in receiveBlock ... SocketTimeoutException (write)" : délai dépassé en écriture.
- E38 "writeBlock ... SocketTimeoutException" : délai dépassé pendant l'écriture d'un bloc.
- E23, E27, E28, E43 "InterruptedIOException" : opération d'entrée-sortie interrompue en attendant le canal. E43 concerne un canal déjà fermé.
- E29 "PacketResponder ... Broken pipe" et E46 "receiveBlock ... Broken pipe" : le correspondant a fermé la connexion.
- E24 "Exception in receiveBlock" : exception générique à la réception.
- E26 "Exception writing block ... to mirror" : échec d'écriture vers le DataNode suivant du pipeline.
- E30 "Block ... is valid, and cannot be written to" : tentative d'écriture sur un bloc déjà valide.
- E42 "writeBlock ... IOException" : erreur d'entrée-sortie générique à l'écriture.
- E44 "NoRouteToHostException: No route to host" : un DataNode est injoignable (réseau ou nœud arrêté). Template le plus rare du jeu de données.
- E35 "Got exception while serving ... to ..." : erreur de lecture côté DataNode. Fréquent dans les données, souvent bénin (un client ferme la connexion), mais à surveiller s'il est associé à d'autres erreurs.
