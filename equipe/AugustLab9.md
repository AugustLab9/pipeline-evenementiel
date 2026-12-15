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
