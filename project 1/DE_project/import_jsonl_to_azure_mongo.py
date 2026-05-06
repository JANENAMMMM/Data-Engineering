import os
import time
from pathlib import Path

import pymongo
from bson import json_util
from pymongo.errors import BulkWriteError
from pymongo.errors import AutoReconnect, NetworkTimeout, ServerSelectionTimeoutError


def import_collection(db, file_path: Path, batch_size: int = 200) -> None:
    collection_name = file_path.stem
    col = db[collection_name]
    print(f"[시작] {collection_name} <- {file_path}")

    total = 0
    inserted = 0
    batch = []

    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            batch.append(json_util.loads(line))
            total += 1

            if len(batch) >= batch_size:
                inserted += flush_batch(col, batch)
                batch = []

        if batch:
            inserted += flush_batch(col, batch)

    print(f"[완료] {collection_name}: read={total}, inserted={inserted}")


def flush_batch(col, docs) -> int:
    attempts = 0
    max_attempts = 10

    while True:
        try:
            result = col.insert_many(docs, ordered=False)
            return len(result.inserted_ids)
        except BulkWriteError as e:
            # 중복 키 등으로 일부 실패해도 가능한 문서는 계속 적재
            inserted_count = e.details.get("nInserted", 0)
            return int(inserted_count)
        except (AutoReconnect, NetworkTimeout, ServerSelectionTimeoutError):
            attempts += 1
            if attempts >= max_attempts:
                raise
            wait = min(2 ** attempts, 30)
            print(f"[재시도] 네트워크 단절, {wait}초 후 재시도 ({attempts}/{max_attempts})")
            time.sleep(wait)


def main() -> None:
    mongo_uri = os.environ.get("TARGET_MONGO_URI", "").strip()
    if not mongo_uri:
        raise RuntimeError("환경변수 TARGET_MONGO_URI가 비어 있습니다.")

    db_name = os.environ.get("TARGET_DB_NAME", "DEproject").strip() or "DEproject"
    src_dir = Path("output") / "mongo_export" / "DEproject"
    target_files = [
        src_dir / "Reddit_Cleaned.jsonl",
        src_dir / "Reddit.jsonl",
        src_dir / "X_Cleaned.jsonl",
        src_dir / "X.jsonl",
    ]

    for p in target_files:
        if not p.exists():
            raise FileNotFoundError(f"파일이 없습니다: {p}")

    client = pymongo.MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=30000,
        connectTimeoutMS=30000,
        socketTimeoutMS=120000,
    )
    db = client[db_name]

    for p in target_files:
        import_collection(db, p)

    client.close()
    print(f"[완료] DB '{db_name}' 업로드 종료")


if __name__ == "__main__":
    main()
