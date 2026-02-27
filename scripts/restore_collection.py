import argparse

from app.api.dependencies import get_backup_restore_service


def main() -> None:
    parser = argparse.ArgumentParser(description="Restore a Qdrant collection from JSONL")
    parser.add_argument("--collection", required=True, help="Collection name")
    parser.add_argument("--input", required=True, help="Input JSONL file path")
    parser.add_argument("--batch-size", type=int, default=256, help="Batch size for restore")
    args = parser.parse_args()

    service = get_backup_restore_service()
    count = service.restore_collection(
        collection_name=args.collection,
        input_file=args.input,
        batch_size=args.batch_size,
    )
    print(f"Restored {count} points into {args.collection}")


if __name__ == "__main__":
    main()
