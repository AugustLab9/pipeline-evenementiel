# Fiche individuelle — @X-Space-X

## Rôle(s)

API (api/, Dockerfile, endpoints /upload, /status, /healthz, /metrics)

## Ce que j'ai livré

| PR | Titre | Issue fermée |
|---|---|---|
| #16 | chore(team): add X-Space-X as api | #1 |
| #22 | feat(api): implement upload, status, healthz, metrics and Dockerfile | #21 |
| #30 | chore(api): format test file with ruff | #29 |
| #39 | docs(api): add api answers to rendu | #38 |
| #45 | docs(api): add rolling update and rollback answer E1 | #44 |
| #59 | docs(api): validate interface contract as API role | #58 |

## Les reviews que j'ai faites

| PR relue | Ce que j'ai vérifié / proposé |
|---|---|
| #35 | Relu le diff (suppression des per-file-ignores ruff dans chore(ci)). Vérifié que les checks CI sont verts et que ruff passe sans ces ignores. Approuvée. |

## Une difficulté rencontrée et comment je l'ai résolue

Avec `read_only: true` en Swarm, gunicorn ne démarrait pas correctement dans le conteneur de l'API. J'ai ajouté `--no-control-socket` à la commande gunicorn du Dockerfile et vérifié que l'image tourne en non-root avec le système de fichiers en lecture seule. Le rolling update et le rollback se sont ensuite faits sans aucune requête perdue (réponses E1 dans RENDU.md).

## Ce que j'ai appris d'un autre rôle

Côté plateforme : `docker stack deploy` ignore la clé courte `tmpfs: [/tmp]` acceptée par `docker compose`. Il faut la forme longue `volumes: - type: tmpfs, target: /tmp` (PR #37 de Massala17), sinon gunicorn n'a plus de /tmp avec `read_only: true`.

## Score `./scripts/check.sh api` en fin d'atelier

```text

━━ Rôle API (api/)
  ✅ Image localhost:5000/pipeline-api:1.0.0 construite
  ✅ L'image tourne avec un utilisateur non-root (USER 10001)
  ✅ Dockerfile multi-stage (≥ 2 FROM)
  ✅ Image < 200 Mo (actuellement 195 Mo)
  ✅ HEALTHCHECK présent dans l'image
  ✅ GET /healthz → 200 {"status": "ok"}
  ✅ POST /upload → 202 + job_id
  ✅ GET /status/<id> → 200 (et 404 si inconnu)
  ✅ GET /metrics expose uploads_total, http_requests_total, upload_bytes
  ✅ Tests unitaires api/ (pytest)

━━ Score
  api     10 / 10
```
