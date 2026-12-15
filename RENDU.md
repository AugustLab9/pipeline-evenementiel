# 📝 Rendu de l'équipe

> Chaque section est rédigée par le(s) titulaire(s) du rôle, **dans une PR relue par un autre
> membre**. Réponses courtes et précises : 3 à 6 lignes, avec une commande ou un extrait de
> code quand c'est utile. Le post-mortem est rédigé ensemble.

**Équipe** : … · **Dépôt** : … · **Release** : `v1.0.0`

---

## 1. Rôle API — @X-Space-X

**Q1.** Pourquoi `POST /upload` renvoie-t-il `202 Accepted` et pas `200 OK` ? Que doit faire le client ensuite ?

> 202 Accepted veut dire « demande reçue, mais pas encore traitée ». L'API a juste enregistré le fichier, et c'est le worker qui le traite après. Le client garde le job_id et appelle GET /status/<job_id> jusqu'à ce que le statut soit DONE.

**Q2.** Dans quel ordre l'API écrit-elle dans S3, DynamoDB et SQS ? Que se passerait-il si on envoyait le message SQS **avant** d'écrire `PENDING` ?

> L'ordre est : S3, puis DynamoDB (PENDING), puis SQS. Si SQS passait avant PENDING, le worker pourrait finir son travail avant que PENDING soit écrit. L'API écraserait alors le résultat, et le job resterait bloqué à PENDING.

**Q3.** Comment l'API obtient-elle ses identifiants AWS en compose, puis en Swarm ? Pourquoi garder un « repli » sur les variables d'environnement ?

> En Swarm, les identifiants viennent des Docker secrets, lus dans /run/secrets/. En compose, il n'y a pas de secrets, donc l'API lit les variables d'environnement. Ce repli permet d'utiliser le même code et la même image partout.

**Q4.** Comparez `docker history` de votre image avant / après le multi-stage. Qu'est-ce qui a disparu de l'image finale, et pourquoi la taille ne baisse-t-elle pas autant qu'espéré ?

> Avant le multi-stage, l'image faisait 302 Mo, et après 264 Mo, soit environ 38 Mo de moins. Ce qui a disparu, c'est tout ce qui sert seulement à construire l'image : le cache de pip et les fichiers temporaires du build. La taille baisse peu parce que l'essentiel est resté : la base Python (environ 130 Mo) et les librairies comme boto3 (61 Mo), dont l'API a besoin pour tourner.

## 2. Rôle Worker — @adszewc7

**Q1.** Que se passe-t-il si le worker plante **entre** `receive_message` et `delete_message` ? Le fichier est-il perdu ? Peut-il être traité deux fois ?

> Le fichier n'est pas perdu, car SQS garde le message et le redonne à un worker un peu plus tard. Il peut être traité deux fois, mais le résultat reste le même.

**Q2.** Quelle différence faites-vous entre une erreur « définitive » (→ `FAILED`) et une erreur « passagère » (→ retry puis DLQ) ? Donnez un exemple de chaque.

> Une erreur est définitive quand réessayer ne sert à rien, par exemple si le fichier n'existe pas. Elle est passagère quand ça peut marcher plus tard, par exemple si DynamoDB ne répond plus. Après trois échecs, le message part dans la DLQ.

**Q3.** Pourquoi un long polling (`WaitTimeSeconds=10`) plutôt qu'une boucle `receive_message` + `sleep(1)` ?

> Avec le long polling, le worker attend un message au lieu de demander à SQS chaque seconde. Il fait donc moins d'appels inutiles et réagit plus vite.

**Q4.** Avec 2 replicas du worker en Swarm, comment SQS évite-t-il qu'un même message soit traité par les deux en même temps ? Montrez-le avec une requête PromQL.

> Quand un worker prend un message, SQS le cache à l'autre pendant le traitement. Cette requête montre combien de fichiers chaque worker a traités : `sum by (instance) (increase(jobs_processed_total{job="worker"}[5m]))

> Les captures Prometheus (tableau et graphique) sont dans le dossier `docs/` : `prometheus-workers-table.png` et `prometheus-workers-graph.png`.

## 3. Rôle Plateforme — @Massala17

**Q1.** Pourquoi le worker n'est-il **pas** sur le réseau `front` ? Quel risque concret cela évite-t-il ?

> Le worker ne fait que consommer la queue SQS : aucun client n’a besoin de le joindre. Sur `front`, un conteneur exposé compromis pourrait atteindre son port de métriques (9100) ou l’attaquer directement. En le laissant sur `back` seul, on réduit la surface d’attaque : seuls l’API et Prometheus font le pont entre les deux réseaux, et Floci (les données) n’est joignable que depuis `back`.

**Q2.** Named volume ou bind mount : lequel avez-vous utilisé pour quoi, et pourquoi ?

> Named volumes (`floci-data`, `prometheus-data`, `grafana-data`) pour les données : gérés par Docker, ils survivent à `docker compose down` et ne dépendent pas de l’arborescence de l’hôte. Bind mounts en lecture seule (`:ro`) pour les fichiers de configuration versionnés (`prometheus.yml`, provisioning Grafana, `init-aws.sh`) : le conteneur voit exactement le fichier du dépôt. En Swarm, ces bind mounts deviennent des `configs`.

**Q3.** Pourquoi `docker stack deploy` a-t-il besoin d'une registry, alors que `docker compose` non ?

> `docker compose` construit et lance l’image sur la même machine : elle est déjà présente localement. `docker stack deploy` ignore `build:` et ce sont les nœuds du Swarm qui démarrent les tâches : chacun doit télécharger l’image, qui doit donc être dans une registry accessible à tous (ici `localhost:5000`, en production GHCR).

**Q4.** Les Docker secrets n'existent qu'en mode Swarm. Où se trouve le secret dans le conteneur, et en quoi est-ce mieux qu'une variable d'environnement ?

> Le secret est monté comme un fichier dans `/run/secrets/<nom>`, sur un système de fichiers en mémoire (tmpfs), et seuls les conteneurs du service qui l’a déclaré le voient. Preuve sur notre stack : `docker exec … ls -l /run/secrets` liste `aws_access_key_id` et `aws_secret_access_key` (`-r--r--r--`, 4 octets). Une variable d’environnement est plus exposée : elle apparaît dans `docker inspect`, dans `/proc/<pid>/environ`, dans les dumps de crash et les logs, et se transmet aux processus enfants. Le secret n’est jamais écrit dans l’image, et le Swarm le stocke chiffré dans son registre interne (Raft). Limite constatée : les fichiers sont en `0444`, donc lisibles par tous les utilisateurs du conteneur ; on pourrait restreindre avec `mode` et `uid` dans `stack.yml`.

## 4. Rôle CI & Ops — @…

**Q1.** Pourquoi scanner l'image **avant** de la pousser sur GHCR, et pas après ?

> Pour qu'une image avec une faille grave n'arrive jamais dans la registry. Une fois poussée, n'importe qui peut la télécharger et Swarm peut la déployer. En scannant avant, la CI bloque le problème à la source. C'est ce qui nous est arrivé : Trivy a bloqué l'image de l'API qui avait 2 failles CRITIQUES dans le paquet linux-libc-dev. On l'a corrigée avec un build multi-stage sur une image slim avant qu'elle soit publiée.

**Q2.** Pourquoi la protection de `main` exige-t-elle le job `ci-ok` plutôt que directement `e2e` ? (Indice : que vaut un job *sauté* pour GitHub ?)

>Pour GitHub, un job sauté compte comme réussi. Si lint ou les tests échouent, e2e est sauté, donc si on exigeait seulement e2e, la PR pourrait être mergée alors que la CI est cassée. ci-ok tourne toujours grâce à if: always(), il regarde le résultat de tous les jobs et échoue si un seul a échoué. Ça fait aussi un seul check à exiger au lieu de toute la liste.

**Q3.** Pourquoi Prometheus utilise-t-il `tasks.api` en Swarm et pas `api` ?

>En Swarm, le nom api renvoie une seule adresse virtuelle qui répartit les requêtes entre les replicas. Prometheus tomberait à chaque fois sur un replica au hasard et les métriques seraient mélangées. tasks.api renvoie l'adresse de chaque replica, donc Prometheus surveille chaque replica séparément.

**Q4.** Collez une capture (ou la requête PromQL) du panel Grafana le plus utile pendant `./scripts/load.sh`, et expliquez ce qu'il montre.

> <img width="2077" height="1241" alt="image" src="https://github.com/user-attachments/assets/4d38c74c-229f-488c-aa37-fd36aa14629d" />
> Pendant ./scripts/load.sh, le panel le plus utile est « Jobs traites / echoues par replica », requête :
> `sum by (instance) (rate(jobs_processed_total[1m]))`
> Il affiche une courbe par replica du worker. Pendant le test, les 2 courbes, 10.0.1.3 et 10.0.1.4, montent en même temps à environ 0,45 job par seconde chacune : SQS répartit bien les messages entre les 2 workers. Au total 51 fichiers envoyés, 51 traités, 0 échec, avec une latence p95 d'environ 100 ms.


## 5. Questions d'équipe

**E1.** Décrivez le rolling update de l'API (version affichée par `/healthz` avant/après) et le rollback sur l'image cassée : commandes, durée, y a-t-il eu une coupure ?

> **Rolling update 1.0.0 → 1.1.0.** J'ai construit l'image avec `docker build --build-arg APP_VERSION=1.1.0 -t localhost:5000/pipeline-api:1.1.0 api/`, je l'ai poussée dans la registry (`docker push`), puis j'ai lancé `docker service update --image localhost:5000/pipeline-api:1.1.0 pipeline_api`. `/healthz` affichait `1.0.0` avant et `1.1.0` après. La commande a duré 53 s : Swarm remplace un replica à la fois et surveille chaque nouveau pendant 30 s. Pendant ce temps, une boucle `curl` sur `/healthz` (2 requêtes par seconde) a fait 179 requêtes, toutes en HTTP 200 : il n'y a eu aucune coupure. Pendant environ 17 s, les deux versions ont répondu en alternance, puis seulement `1.1.0`.
>
> **Rollback.** J'ai déployé une image volontairement cassée (`1.2.0-broken`, dont le `CMD` quitte tout de suite en erreur) avec `docker service update --image localhost:5000/pipeline-api:1.2.0-broken pipeline_api`. Swarm a vu le nouveau conteneur échouer, a annulé la mise à jour tout seul (`rollback: update rolled back due to failure or early termination of task`) et est revenu à `1.1.0` (état `rollback_completed`). Durée : 31 s. Pendant ce temps, 125 requêtes sur `/healthz` : toutes en HTTP 200 et toutes en version `1.1.0`, donc aucune coupure. L'ancien conteneur restait en service tant que le nouveau n'était pas prêt (`order: start-first`).

**E2.** Quelle modification du contrat (`docs/CONTRAT.md`) avez-vous dû négocier entre rôles ? Lien vers l'issue ou la PR.

> …

**E3.** Quelle review vous a fait trouver un vrai problème ? Lien vers le commentaire.

> …

**E4.** Si vous deviez passer de 1 à 3 nœuds Swarm, que faudrait-il changer (registry, volumes, Floci…) ?

> Avec 3 nœuds, trois choses changent :
> - **Registry** : `localhost:5000` ne marche plus, car chaque nœud verrait sa propre registry locale (vide). Les images doivent être dans une registry joignable par tous les nœuds (GHCR, ou une registry exposée sur le réseau), sinon les tâches replanifiées sur un autre nœud échouent avec « No such image ».
> - **Volumes** : un named volume est local à un nœud. `floci-data`, `prometheus-data` et `grafana-data` perdraient leurs données si la tâche était replanifiée ailleurs. Il faut soit un placement contraint (`placement.constraints` sur un nœud précis), soit un stockage partagé (NFS ou plugin de volume).
> - **Floci** : il ne tourne qu'en 1 réplica avec ses données sur disque, donc c'est un point unique de défaillance et il doit rester sur le même nœud que son volume. L'`init` reste un job exécuté une seule fois. En vrai AWS, Floci serait remplacé par S3/SQS/DynamoDB managés, ce qui supprime ce problème.
> - Ce qui ne change pas : le réseau overlay relie les nœuds, donc `api` et `worker` joignent toujours `floci` par son nom, et le routing mesh rend l'API joignable sur n'importe quel nœud. Les réplicas d'`api` et de `worker` peuvent se répartir sur les 3 nœuds.

## 6. Post-mortem d'incident (séquence 4)

| | |
|---|---|
| Issue | #… |
| PR de correction | #… |
| Détecté à / résolu à | … / … |

**Résumé** (2 lignes, compréhensible par un non-technicien) :

> …

**Chronologie** :

| Heure | Événement |
|---|---|
| | |

**Cause racine** (les « 5 pourquoi ») :

> …

**Ce qui a bien marché / ce qui a mal marché** :

> …

**Actions pour que ça ne se reproduise pas** (avec un responsable chacune) :

- [ ] …
