# Fiche individuelle — @Massala17

## Rôle(s)

Plateforme (infra/, compose.yml, stack.yml)

## Ce que j'ai livré

| PR | Titre | Issue fermée |
|---|---|---|
| #11 | chore(team): add Massala17 as infra | #1 |
| #15 | feat(infra): idempotent AWS init | #13 |
| #20 | feat(infra): networks, volumes and hardening in compose | #19 |
| #24 | feat(infra): swarm stack with secrets and rolling update | #23 |
| #28 | docs(infra): platform answers and network split | #27 |
| #37 | fix(infra): tmpfs for api and worker in swarm stack | #36 |
| #42 | docs(infra): secrets answer and contract validation | #41 |

## Les reviews que j'ai faites

| PR relue | Ce que j'ai vérifié / proposé |
|---|---|
| #50 | Seule la case CI & Ops passe à ☑ dans docs/CONTRAT.md ; la validation d'Augustin est bien postée dans l'issue #3. J'ai signalé une ligne (secrets) qui apparaît modifiée alors que son texte est identique. |

## Une difficulté rencontrée et comment je l'ai résolue

En Swarm, l'API restait à 0/2 alors que le worker tournait. Les logs ont montré `FileNotFoundError: No usable temporary directory` : `docker stack deploy` ignore la clé courte `tmpfs: [/tmp]` acceptée par `docker compose`, et avec `read_only: true` gunicorn n'avait plus de /tmp. J'ai remplacé la clé par `volumes: - type: tmpfs, target: /tmp` pour l'api et le worker (PR #37). Après redéploiement, api 2/2 et tests/e2e.sh réussi.

## Ce que j'ai appris d'un autre rôle

Côté worker : il réessaie tant que la queue n'existe pas (« queue jobs indisponible ») au lieu de planter, ce qui compense l'absence de depends_on en Swarm, et il s'arrête proprement sur SIGTERM (« arrêt après le message en cours »).

## Score `./scripts/check.sh infra` en fin d'atelier

```text
infra   11 / 11
```