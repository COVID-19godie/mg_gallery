from rq import Connection, Worker

from app.db import init_db
from app.queue import get_redis_connection
from app.services.storage import storage_service


def main() -> None:
    init_db()
    # Ensure directories and MinIO bucket readiness on worker boot.
    _ = storage_service

    connection = get_redis_connection()
    with Connection(connection):
        worker = Worker(["gallery"])
        worker.work(with_scheduler=True)


if __name__ == "__main__":
    main()
