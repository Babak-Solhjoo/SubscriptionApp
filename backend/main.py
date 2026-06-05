from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn

from app.api import app, backend_root
from app.data_access import read_customers_csv, read_subscriptions_csv, resolve_input_path
from app.report import add_metadata, build_report, save_report


def run_csv_report(customers_file: str, subscriptions_file: str, output_file: str) -> None:
    customers_path = resolve_input_path(customers_file, backend_root)
    subscriptions_path = resolve_input_path(subscriptions_file, backend_root)

    customers = read_customers_csv(customers_path)
    subscriptions = read_subscriptions_csv(subscriptions_path)

    report = build_report(customers, subscriptions)
    report = add_metadata(report, customers_path, subscriptions_path)

    output_path = save_report(report, output_file, backend_root)
    print(f"Report written to: {output_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run report generation from CSV files OR launch FastAPI server. "
            "Example CLI: python main.py customers.csv subscriptions.csv output.json"
        )
    )
    parser.add_argument("customers_file", nargs="?")
    parser.add_argument("subscriptions_file", nargs="?")
    parser.add_argument("output_file", nargs="?")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    positional = [args.customers_file, args.subscriptions_file, args.output_file]
    provided_count = sum(1 for value in positional if value is not None)

    if provided_count == 3:
        run_csv_report(args.customers_file, args.subscriptions_file, args.output_file)
        return

    if provided_count not in (0, 3):
        parser.error("Provide either all 3 positional args or none.")

    uvicorn.run("main:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
