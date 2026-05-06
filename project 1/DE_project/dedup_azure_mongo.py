import os

import pymongo


def dedup_collection(db, col_name, keys):
    col = db[col_name]
    group_id = {k: f"${k}" for k in keys}
    pipeline = [
        {"$group": {"_id": group_id, "ids": {"$push": "$_id"}, "count": {"$sum": 1}}},
        {"$match": {"count": {"$gt": 1}}},
    ]

    duplicate_groups = list(col.aggregate(pipeline, allowDiskUse=True))
    to_delete = []
    for g in duplicate_groups:
        ids = g.get("ids", [])
        if len(ids) > 1:
            to_delete.extend(ids[1:])

    deleted = 0
    if to_delete:
        deleted = col.delete_many({"_id": {"$in": to_delete}}).deleted_count

    remain = col.count_documents({})
    print(
        f"{col_name}: duplicate_groups={len(duplicate_groups)}, "
        f"deleted={deleted}, remain={remain}"
    )


def main():
    uri = os.environ.get("TARGET_MONGO_URI", "").strip()
    if not uri:
        raise RuntimeError("TARGET_MONGO_URI is required")

    db_name = os.environ.get("TARGET_DB_NAME", "DEproject")
    client = pymongo.MongoClient(
        uri,
        serverSelectionTimeoutMS=30000,
        connectTimeoutMS=30000,
        socketTimeoutMS=120000,
    )
    db = client[db_name]

    plans = {
        "X": ["id"],
        "Reddit": ["document_id"],
        "X_Cleaned": ["username", "timestamp", "content", "drug_type"],
        "Reddit_Cleaned": ["author_id", "timestamp", "content", "drug_type"],
    }

    for col_name, keys in plans.items():
        dedup_collection(db, col_name, keys)

    client.close()


if __name__ == "__main__":
    main()
