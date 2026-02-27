import argparse

from app.api.dependencies import get_backup_restore_service


def main() -> None:
    parser = argparse.ArgumentParser(description="Backup a Qdrant collection to JSONL")
    parser.add_argument("--collection", required=True, help="Collection name")
    parser.add_argument("--output", required=True, help="Output JSONL file path")
    args = parser.parse_args()

    service = get_backup_restore_service()
    count = service.backup_collection(collection_name=args.collection, output_file=args.output)
    print(f"Backed up {count} points to {args.output}")


if __name__ == "__main__":
    main()
