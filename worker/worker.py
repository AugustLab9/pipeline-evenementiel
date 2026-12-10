"""Worker du pipeline : consomme la queue SQS, analyse le fichier S3, écrit le résultat dans DynamoDB.

Contrat : voir docs/CONTRAT.md (source de vérité partagée avec l'API).
"""

import hashlib
import json
import logging
import os
import signal
import time
from datetime import UTC, datetime

import boto3
from botocore.config import Config
from prometheus_client import Counter, Histogram, start_http_server

BUCKET_NAME = os.environ.get("BUCKET_NAME", "uploads")
QUEUE_NAME = os.environ.get("QUEUE_NAME", "jobs")
TABLE_NAME = os.environ.get("TABLE_NAME", "results")
METRICS_PORT = int(os.environ.get("METRICS_PORT", "9100"))
SECRETS_DIR = os.environ.get("SECRETS_DIR", "/run/secrets")

logging.basicConfig(level=logging.INFO, format="%(asctime)s worker %(levelname)s %(message)s")
log = logging.getLogger("worker")

JOBS_PROCESSED = Counter("jobs_processed_total", "Jobs traités avec succès")
JOBS_FAILED = Counter("jobs_failed_total", "Jobs en échec")
PROCESSING_SECONDS = Histogram("job_processing_seconds", "Durée de traitement d'un job")


class PermanentError(Exception):
    """Erreur définitive (fichier absent...) : inutile de réessayer le message."""


running = True


def stop(signum, _frame):
    """SIGTERM (docker stop, rolling update) : on finit le message en cours puis on sort."""
    global running
    log.info("signal %s reçu, arrêt après le message en cours", signum)
    running = False


def read_secret(name, env_var):
    """Lit un Docker secret (/run/secrets/<name>), sinon la variable d'environnement."""
    try:
        with open(os.path.join(SECRETS_DIR, name), encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return os.environ.get(env_var)


def aws(service, kind="client"):
    """Crée un client (ou une ressource) boto3 pointant vers Floci."""
    factory = boto3.client if kind == "client" else boto3.resource
    return factory(
        service,
        endpoint_url=os.environ.get("AWS_ENDPOINT_URL"),
        region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
        aws_access_key_id=read_secret("aws_access_key_id", "AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=read_secret("aws_secret_access_key", "AWS_SECRET_ACCESS_KEY"),
        config=Config(connect_timeout=2, read_timeout=15, retries={"max_attempts": 2}),
    )


def compute_stats(data):
    """Calcule les statistiques du contrat pour le contenu `data` (bytes)."""
    text = data.decode("utf-8", errors="replace")
    return {
        "lines": len(text.splitlines()),
        "words": len(text.split()),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def save_result(table, job, status, **attributes):
    """Écrit le résultat d'un job dans DynamoDB."""
    item = {
        "job_id": job["job_id"],
        "status": status,
        "filename": job.get("filename") or job["key"].rsplit("/", 1)[-1],
        "processed_at": datetime.now(UTC).isoformat(),
        **attributes,
    }
    if "submitted_at" in job:
        item["submitted_at"] = job["submitted_at"]
    table.put_item(Item=item)


def process(body, s3, table):
    """Traite un message SQS. Lève PermanentError si le job ne pourra jamais réussir."""
    job = json.loads(body)
    try:
        response = s3.get_object(Bucket=job["bucket"], Key=job["key"])
    except s3.exceptions.NoSuchKey as exc:
        raise PermanentError(f"fichier introuvable : {job['key']}") from exc
    stats = compute_stats(response["Body"].read())
    save_result(table, job, "DONE", **stats)


def handle(message, sqs, queue_url, s3, table):
    """Traite un message et décide de son sort : supprimé, FAILED, ou retenté (→ DLQ)."""
    receipt = message["ReceiptHandle"]
    try:
        try:
            with PROCESSING_SECONDS.time():
                process(message["Body"], s3, table)
            counter = JOBS_PROCESSED
        except PermanentError as exc:
            log.warning("échec définitif : %s", exc)
            save_result(table, json.loads(message["Body"]), "FAILED", error=str(exc))
            counter = JOBS_FAILED
        sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=receipt)
        counter.inc()
    except Exception as exc:  # noqa: BLE001
        log.warning("message en erreur, nouvel essai : %s", exc)
        JOBS_FAILED.inc()
        try:
            sqs.change_message_visibility(
                QueueUrl=queue_url, ReceiptHandle=receipt, VisibilityTimeout=0
            )
        except Exception as retry_exc:  # noqa: BLE001
            log.warning("remise en file impossible : %s", retry_exc)


def get_queue_url(sqs):
    """Attend que la queue existe (l'init infra peut être en retard au démarrage)."""
    while running:
        try:
            return sqs.get_queue_url(QueueName=QUEUE_NAME)["QueueUrl"]
        except Exception as exc:  # noqa: BLE001
            log.warning("queue %s indisponible (%s), nouvel essai dans 2 s", QUEUE_NAME, exc)
            time.sleep(2)
    return None


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    start_http_server(METRICS_PORT)
    sqs, s3 = aws("sqs"), aws("s3")
    table = aws("dynamodb", "resource").Table(TABLE_NAME)
    queue_url = get_queue_url(sqs)
    log.info("en écoute sur %s, métriques sur :%d", queue_url, METRICS_PORT)
    while running:
        try:
            response = sqs.receive_message(
                QueueUrl=queue_url, MaxNumberOfMessages=5, WaitTimeSeconds=10
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("lecture de la queue impossible : %s", exc)
            time.sleep(2)
            continue
        for message in response.get("Messages", []):
            if not running:
                break
            handle(message, sqs, queue_url, s3, table)
    log.info("arrêt propre")


if __name__ == "__main__":
    main()
