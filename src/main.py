import argparse
import json
from pathlib import Path
from .engine import from_record, price


def main() -> None:
    parser = argparse.ArgumentParser(description="Price fixed-rate bonds from a JSON list")
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    records = json.loads(args.input.read_text())
    if not isinstance(records, list):
        raise ValueError("input must be a JSON list")
    output = []
    for index, record in enumerate(records):
        try:
            bond, settlement, yield_rate, extra = from_record(record)
            output.append({"id": record.get("id", index), **price(bond, settlement, yield_rate, **extra)})
        except (ValueError, KeyError, TypeError, ArithmeticError) as error:
            output.append({"id": record.get("id", index) if isinstance(record, dict) else index, "error": str(error)})
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
