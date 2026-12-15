# Fiche individuelle — @adszewc7

> Copiez ce fichier en `equipe/<votre-login>.md` (séquence 0) et complétez-le au fil de l'atelier.
> Cette fiche compte dans votre note individuelle : soyez précis et honnête.

## Rôle(s)

Worker 

## Ce que j'ai livré

| PR | Titre | Issue fermée |
|---|---|---|
| #12 | chore(team): add adszewc7 en tant que worker | #1 |
| #14 | feat(worker): process jobs | #5 |
| #18 | feat(worker): ajout du Dockerfile | #6 |
| #26 | docs(worker): ajout des réponses | #25 |
| #46 | docs(worker): rendu | #47 |
| #48 | docs(worker): contrat | #49 |

## Les reviews que j'ai faites

| PR relue | Ce que j'ai vérifié / proposé |
|---|---|
| #2 | chore(team): ajout d'AugustLab9 — vérifié la fiche équipe |
| #30 | chore(api): format ruff — vérifié que le lint passe |
| #33 | docs(ops): réponses ci-ops — relu les réponses du rendu |
| #51 | Update CONTRAT.md — relu les changements du contrat |

## Une difficulté rencontrée et comment je l'ai résolue

Ma PR était bloquée par le check `hygiene` : nom de commit hors convention et aucune issue liée. J'ai renommé le commit en `docs(worker): rendu` et ajouté `Closes #47`.

## Ce que j'ai appris d'un autre rôle

Plateforme : avec `docker service update`, Swarm remplace les conteneurs un par un (rolling update). Si la nouvelle image plante, il revient tout seul à l'ancienne version (rollback), sans coupure du service.

## Score `./scripts/check.sh <mon rôle>` en fin d'atelier

```text
── Rôle Worker (worker/)
✅ Image localhost:5000/pipeline-worker:1.0.0 construite
✅ L'image tourne avec un utilisateur non-root (USER 10001)
✅ Dockerfile multi-stage (≥ 2 FROM)
✅ Image < 200 Mo (actuellement 186 Mo)
✅ HEALTHCHECK présent dans l'image
✅ Un message valide produit un item DONE avec les bonnes valeurs
✅ Un message invalide finit en FAILED ou en DLQ (sans planter le worker)
✅ Le worker est toujours en vie après le message invalide
✅ :9100/metrics expose jobs_processed_total
✅ Tests unitaires worker/ (pytest)

── Score
worker  10 / 10
```
