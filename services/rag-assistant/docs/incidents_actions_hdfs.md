# Incidents HDFS courants et actions correctives recommandées

Ces recommandations sont des pistes de diagnostic. Aucune action destructrice ne doit être exécutée sans validation d'un administrateur humain : l'assistant propose, il n'exécute pas.

## 1. Timeouts réseau ou d'entrées-sorties (E22, E37, E38, E23, E27, E28, E43)
Causes possibles : DataNode surchargé, disque lent, pauses du ramasse-miettes Java, réseau saturé.
Vérifications : charge CPU, disque et réseau du DataNode concerné ; logs du DataNode correspondant à l'adresse IP indiquée ; paramètres de délai (dfs.datanode.socket.write.timeout, dfs.client.socket-timeout).
Action : réduire la charge ou rééquilibrer les données, corriger le goulot d'étranglement, ajuster les délais seulement après avoir identifié la cause.

## 2. Connexions coupées (E19, E20, E31, E29, E46, E16)
Causes possibles : redémarrage ou arrêt d'un DataNode, client interrompu, pare-feu, réseau instable.
Vérifications : état des DataNodes avec "hdfs dfsadmin -report" ; historique de redémarrage du nœud pair ; stabilité du réseau entre les nœuds.
Action : stabiliser le réseau ou le nœud fautif, puis vérifier que les blocs concernés sont revenus à leur facteur de réplication.

## 3. Nœud injoignable (E44)
Cause : "No route to host", nœud arrêté ou problème de routage, DNS ou pare-feu.
Vérifications : ping et résolution de nom, état du service DataNode, "hdfs dfsadmin -report" pour les nœuds marqués morts.
Action : remettre le nœud en service ou le retirer du cluster, laisser HDFS re-répliquer les blocs.

## 4. Sous-réplication (E41, E8, E9, E11, E12)
Cause : perte d'une réplique après une panne, réplication en retard ou échouée.
Vérifications : "hdfs fsck /" pour lister les blocs sous-répliqués ou manquants ; espace disque disponible sur les DataNodes ; nombre de DataNodes actifs.
Action : rétablir les DataNodes, libérer de l'espace, surveiller la file de réplication jusqu'au retour à la normale.

## 5. Blocs orphelins et incohérences (E34, E40, E33, E45, E21)
Causes possibles : fichier supprimé pendant son écriture, rapport de blocs désynchronisé entre NameNode et DataNode.
Vérifications : "hdfs fsck /" pour détecter les blocs corrompus ou manquants ; comparer les rapports de blocs.
Action : en général auto-corrigé par les cycles de rapports de blocs. Ne supprimer manuellement des données qu'après sauvegarde et validation.

## 6. Échec du pipeline d'écriture (E14, E15, E24, E26, E30, E36, E42)
Cause : un DataNode du pipeline a échoué (disque plein, panne, réseau).
Vérifications : identifier l'adresse IP du DataNode fautif dans le log ; état du disque et du service sur ce nœud.
Action : réparer ou exclure le nœud, relancer l'écriture, vérifier la réplication des blocs créés.

## Démarche générale d'investigation
1. Identifier l'identifiant du bloc (blk_...) et les adresses IP citées.
2. Lister les templates anormaux présents dans le bloc et leur fréquence.
3. Corréler dans le temps avec d'autres blocs et les mêmes adresses IP.
4. Vérifier l'état du cluster (dfsadmin -report, fsck).
5. Documenter l'incident et la cause racine, puis confirmer le retour à la normale.
