# Cycle de vie d'un bloc HDFS et profil normal

## Écriture (pipeline de réplication)
1. Le NameNode alloue le bloc (E2, une fois).
2. Le client écrit le bloc dans un pipeline de DataNodes (facteur de réplication 3 par défaut). Chaque DataNode reçoit le bloc (E1), un PacketResponder renvoie les accusés (E3), le bloc est reçu en entier (E4).
3. Chaque DataNode signale la réplique au NameNode, qui met à jour sa table des blocs (E5).

## Lecture
Un client lit le bloc depuis un DataNode (E10). Des vérifications d'intégrité peuvent apparaître (E13).

## Suppression
Le NameNode marque les répliques invalides (E32), puis les DataNodes suppriment les fichiers de blocs (E17).

## Profil d'un bloc normal dans Loghub HDFS_v1
Le jeu de données compte 575 061 blocs. En moyenne par bloc : environ 1 E2, 3 E1, 3 E3, 3 E4, 3 E5, et 2 à 3 E17 et E32. Un bloc normal contient donc une quinzaine d'événements, tous issus du cycle normal.

## Signature d'un bloc anormal
Un bloc est suspect quand son vecteur d'occurrences s'écarte de ce profil :
- présence de templates rares (exceptions, timeouts, connection reset, broken pipe, no route to host),
- nombre de répliques inhabituel (plus ou moins de 3 réceptions, E1 à E5 déséquilibrés),
- événements de réplication supplémentaires (E8, E9, E11, E12, E41),
- incohérences (blocs orphelins E34 et E40, suppression d'un bloc inconnu E33).
Dans le jeu de données, environ 2,93 % des blocs sont étiquetés anormaux (16 838 blocs).
