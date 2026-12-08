import argparse
import json
from pathlib import Path

from supabase_data import upload_payload


def main():
    parser = argparse.ArgumentParser(
        description="Replace the Supabase dashboard table with an existing JSON export."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Path to an existing dashboard JSON export",
    )
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"Dashboard export not found: {args.input}")
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        row_count = upload_payload(payload)
    except (OSError, json.JSONDecodeError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Migration failed: {error}\n")
    print(f"Replaced Supabase dashboard data with {row_count} table rows.")


if __name__ == "__main__":
    main()
