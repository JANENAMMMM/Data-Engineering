import json
import os
from pathlib import Path

import pymongo
from bson import json_util


def main() -> None:
    mongo_uri = os.environ.get(
        "MONGO_URI",
        "mongodb+srv://capstone_team:password123!@cluster0.uanallt.mongodb.net/?appName=Cluster0",
    )
    db_name = "DEproject"

    out_dir = Path("output") / "mongo_export" / db_name
    out_dir.mkdir(parents=True, exist_ok=True)

    client = pymongo.MongoClient(mongo_uri)
    db = client[db_name]
    collection_names = db.list_collection_names()

    summary = {"database": db_name, "collections": []}

    for name in collection_names:
        col = db[name]
        file_path = out_dir / f"{name}.jsonl"
        count = 0

        with file_path.open("w", encoding="utf-8") as f:
            for doc in col.find({}):
                f.write(json_util.dumps(doc, ensure_ascii=False) + "\n")
                count += 1

        summary["collections"].append(
            {"collection": name, "count": count, "file": str(file_path)}
        )
        print(f"[완료] {name}: {count} docs -> {file_path}")

    summary_path = out_dir / "_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[요약] {summary_path}")

    client.close()


if __name__ == "__main__":
    main()
