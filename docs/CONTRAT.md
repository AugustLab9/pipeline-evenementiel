# 📜 Contrat d'interface — v1

> Source de vérité partagée par l'API, le worker, la plateforme et la CI.
> Toute modification ultérieure passe par une PR relue par les rôles concernés.
>
> Validé par : API ☐ · Worker ☐ · Plateforme ☑ · CI & Ops  ☑

## Ressources AWS (Floci)

| Élément | Valeur |
|---|---|
| Endpoint (dans le réseau Docker) | `http://floci:4566` |
| Région | `us-east-1` |
| Bucket S3 | `uploads` |
| Queue SQS | `jobs` |
| Dead-letter queue | `jobs-dlq`, `maxReceiveCount=3` |
| Table DynamoDB | `results`, clé de partition `job_id` (type S), `PAY_PER_REQUEST` |
| Clé S3 d'un fichier | `<job_id>/<filename>` (nom nettoyé par `secure_filename`) |

## Message SQS (JSON, publié par l'API)

```json
{
  "job_id": "3f2b8c1e-…",
  "bucket": "uploads",
  "key": "3f2b8c1e-…/rapport.txt",
  "filename": "rapport.txt",
  "submitted_at": "2026-12-10T09:30:00+00:00"
}
```

## Item DynamoDB (`results`)

| Attribut | Type | Écrit par | Remarque |
|---|---|---|---|
| `job_id` | S | API | clé de partition (UUID v4) |
| `status` | S | API puis worker | valeurs possibles : `PENDING`, `DONE`, `FAILED` |
| `filename` | S | API | nom du fichier déposé |
| `submitted_at` | S | API | date ISO 8601 UTC |
| `lines` | N | worker | nombre de lignes (`DONE`) |
| `words` | N | worker | nombre de mots (`DONE`) |
| `bytes` | N | worker | taille en octets (`DONE`) |
| `sha256` | S | worker | empreinte hexadécimale (`DONE`) |
| `processed_at` | S | worker | date ISO 8601 UTC (`DONE` ou `FAILED`) |
| `error` | S | worker | cause de l'échec (`FAILED` uniquement) |

## API HTTP (port 8000)

| Route | Requête | Réponses |
|---|---|---|
| `POST /upload` | multipart, champ `file` (10 Mo max) | `202 {"job_id": "…"}` · `400` champ manquant · `413` trop gros |
| `GET /status/<job_id>` | — | `200` item DynamoDB en JSON · `404 {"error": "…"}` si inconnu |
| `GET /healthz` | — | `200 {"status": "ok", "version": "…"}` · `503 {"status": "error"}` si Floci injoignable |
| `GET /metrics` | — | `200` format texte Prometheus |

Ordre dans `POST /upload` : ① S3 `put_object` → ② DynamoDB `PENDING` → ③ SQS `send_message` → ④ `202`.

## Gestion des erreurs du worker

| Cas | Décision |
|---|---|
| Succès | item `DONE` avec les statistiques, `delete_message`, `jobs_processed_total` +1 |
| Fichier S3 absent (`NoSuchKey`) | item `FAILED` avec `error`, `delete_message`, `jobs_failed_total` +1 (pas de retry) |
| Message illisible (JSON invalide…) | `change_message_visibility(0)` pour un retry, `jobs_failed_total` +1 ; après 3 réceptions → `jobs-dlq` |

Le worker ne plante jamais à cause d'un message, et s'arrête proprement sur `SIGTERM` (< 15 s).

## Métriques Prometheus

| Service | Port | Métriques |
|---|---|---|
| API | 8000 (`/metrics`) | `uploads_total` (Counter), `http_requests_total{route,code}` (Counter), `upload_bytes` (Histogram) |
| Worker | 9100 (`/metrics`) | `jobs_processed_total` (Counter), `jobs_failed_total` (Counter), `job_processing_seconds` (Histogram) |

## Configuration commune

| Variable | Défaut |
|---|---|
| `AWS_ENDPOINT_URL` | `http://floci:4566` |
| `AWS_DEFAULT_REGION` | `us-east-1` |
| `BUCKET_NAME` | `uploads` |
| `QUEUE_NAME` | `jobs` |
| `TABLE_NAME` | `results` |
| `METRICS_PORT` (worker) | `9100` |
| `APP_VERSION` (API) | `dev` |
| `SECRETS_DIR` | `/run/secrets` |

**Secrets** : Docker secrets `aws_access_key_id` et `aws_secret_access_key`, lus dans `/run/secrets/<nom>` (mode Swarm). S'ils sont absents, repli sur les variables d'environnement `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (mode compose, valeurs factices `test`).
