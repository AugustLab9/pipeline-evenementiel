# Fiche individuelle — @AugustLab9

> Copiez ce fichier en `equipe/<votre-login>.md` (séquence 0) et complétez-le au fil de l'atelier.
> Cette fiche compte dans votre note individuelle : soyez précis et honnête.

## Rôle(s)

CI & Ops

## Ce que j'ai livré

| PR | Titre | Issue fermée |
|---|---|---|
| #2 | chore(team): ajout de mon login | #1 |
| #4 | contrat d'interface | #3 |
| #9 | chore(team): set AugustLab9 as ci-ops only | #1 |
| #10 | feat(ops): scrape api and worker, provision grafana dashboard | #7 |
| #17 | ci(ci): add build, trivy scan, e2e and ghcr push jobs | #8 |
| #33 | docs(ops): add ci-ops answers to rendu | #32 |
| #35 | chore(ci): remove ruff per-file-ignores | #34 |
| #? | fix(ops): remove accents from grafana titles | #40 |
| #54 | docs(docs): validate contract for ci-ops | #3 |

## Les reviews que j'ai faites

| PR relue | Ce que j'ai vérifié / proposé |
|---|---|
| #11 | Raf en Infra dans EQUIPE.md et propriétaire de /infra/ dans CODEOWNERS, Closes #1 présent |
| #? | API d'Esteban : check.sh api 10/10, Dockerfile multi-stage non-root |
| #? | Stack Swarm de Raf : secrets, user 10001, cap_drop ALL, 2 replicas, rollback automatique |
| #11 | Raf en Plateforme dans EQUIPE.md et propriétaire de /infra/ dans CODEOWNERS, Closes #1 présent |
| #12 | Adrien en Worker dans EQUIPE.md et CODEOWNERS, plus aucun placeholder sur sa ligne |
| #14 | Worker : calcul des stats, statut DONE et FAILED, erreurs définitives vs passagères, tests verts |
| #15 | Init AWS idempotente : bucket uploads, queue jobs, DLQ avec maxReceiveCount 3, table results |
| #16 | Esteban en API dans EQUIPE.md et CODEOWNERS, plus aucun @LOGIN_ sur main |
| #18 | Dockerfile worker : multi-stage, image slim, user non-root, healthcheck sur :9100 |
| #20 | Compose : réseaux front et back, worker uniquement sur back, volumes nommés, durcissement |
| #22 | API : routes upload, status, healthz, metrics, check.sh api 10/10, image multi-stage non-root |
| #24 | Stack Swarm : secrets, user 10001, cap_drop ALL, 2 replicas, update start-first et rollback |
| #26 | Réponses Worker du RENDU : visibilité SQS, DLQ, long polling |
| #28 | Réponses Plateforme du RENDU : séparation des réseaux front et back |
| #37 | tmpfs pour api et worker en Swarm, nécessaire avec read_only |
| #39 | Réponses API du RENDU : 202 Accepted, ordre S3 puis DynamoDB puis SQS |
| #42 | Réponse Plateforme sur les secrets et validation du contrat |
| #45 | E1 : commandes et sorties du rolling update et du rollback |
| #46 | Réponses Worker du RENDU, format des réponses |
| #48 | Validation du contrat pour le rôle Worker, seule sa case cochée |
| #53 | Fiche de Raf complète : PR, reviews, difficulté |
| #56 | E4 : passage à 3 nœuds, registry et volumes |
| #59 | Validation du contrat pour le rôle API, seule sa case cochée |
| #61 | Restauration de la réponse E4 qui avait été écrasée |

## Une difficulté rencontrée et comment je l'ai résolue

En Swarm, tous les panels Grafana affichaient « Query error 400 » alors que Prometheus voyait bien ses 5 cibles UP. Avec Raf, on a testé la même requête en local dans le Codespace et elle marchait. Le problème venait du lien public Codespaces, qui refusait les requêtes de Grafana à cause des accents dans les titres du dashboard. J'ai retiré les accents dans pipeline.json et après redéploiement les courbes se sont affichées.

Autre difficulté : le scan Trivy de la CI plantait en 2 secondes. L'ancienne version de trivy-action avait été supprimée après une attaque sur ce projet en 2026. J'ai passé l'action en v0.36.0. Ensuite le scan bloquant a trouvé 2 failles CRITIQUES dans l'image API, corrigées par Esteban avec un build multi-stage sur une image slim.

## Ce que j'ai appris d'un autre rôle

Du rôle Plateforme : en Swarm, une mise à jour se fait replica par replica avec start-first, donc l'ancienne version reste en ligne pendant que la nouvelle démarre. Si la nouvelle image plante, Swarm revient tout seul à l'ancienne version grâce au rollback automatique. Les secrets Docker sont montés comme des fichiers dans /run/secrets, ce qui est plus sûr qu'une variable d'environnement.

## Score `./scripts/check.sh <mon rôle>` en fin d'atelier

```text
━━ Rôle CI & Ops (.github/workflows/, observability/)
  ✅ Workflows ci.yml et pr-hygiene.yml présents
  ✅ Workflows valides (actionlint)
  ✅ ci.yml contient les jobs lint, unit-tests, build, scan, e2e, push
  ✅ Scan Trivy bloquant (CRITICAL, exit-code 1)
  ✅ Job e2e : docker compose + tests/e2e.sh
  ✅ Push GHCR uniquement depuis main
  ✅ Prometheus : cibles api et worker UP
  ✅ Grafana : datasource Prometheus provisionnée (uid prometheus)
  ✅ Grafana : un dashboard provisionné avec ≥ 4 panels

━━ Score
  ops      9 / 9
```
