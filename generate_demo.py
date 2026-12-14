import argparse
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASELINE = b"<cbc:ID>PO-1042</cbc:ID>"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic demo invoice.")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reference = (HERE / "demo-order-reference.txt").read_bytes().strip()
    if reference not in (b"PO-1042", b"PO-1043"):
        parser.error("Use only one of the two synthetic demo references.")
    fixture = (HERE / "synthetic-invoice.xml").read_bytes()
    if fixture.count(BASELINE) != 1:
        parser.error("Expected exactly one synthetic reference in the baseline fixture.")
    args.output.write_bytes(fixture.replace(BASELINE, b"<cbc:ID>" + reference + b"</cbc:ID>"))


if __name__ == "__main__":
    main()
