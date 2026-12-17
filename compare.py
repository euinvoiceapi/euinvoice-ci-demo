import argparse
from pathlib import Path
import sys
from xml.etree import ElementTree as ET


MAX_BYTES = 2 * 1024 * 1024
MAX_DEPTH = 64
INVOICE = "{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice"
CAC = "{urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2}"
CBC = "{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}"
XRECHNUNG = "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0"


class InvoiceInputError(ValueError):
    pass


class InvoiceTree(ET.TreeBuilder):
    depth = 0

    def doctype(self, name, pubid, system):
        raise InvoiceInputError("DOCTYPE declarations are not allowed.")

    def start(self, tag, attrs):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise InvoiceInputError("XML nesting exceeds the demo limit.")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)


def purchase_order_reference(path: Path) -> str | None:
    try:
        with path.open("rb") as source:
            xml = source.read(MAX_BYTES + 1)
    except OSError:
        raise InvoiceInputError("Could not read the XML file.") from None
    if len(xml) > MAX_BYTES:
        raise InvoiceInputError("XML exceeds the 2 MiB demo limit.")

    try:
        invoice = ET.fromstring(xml, parser=ET.XMLParser(target=InvoiceTree()))
    except InvoiceInputError:
        raise
    except (ET.ParseError, LookupError, ValueError):
        raise InvoiceInputError("Malformed XML or unsupported encoding.") from None

    if invoice.tag != INVOICE or invoice.findtext(f"{CBC}CustomizationID") != XRECHNUNG:
        raise InvoiceInputError("Only XRechnung 3.0 UBL invoices are supported.")

    orders = invoice.findall(f"{CAC}OrderReference")
    if not orders:
        return None
    ids = orders[0].findall(f"{CBC}ID")
    if len(orders) != 1 or len(ids) != 1 or len(ids[0]) or not (ids[0].text or "").strip():
        raise InvoiceInputError("Expected one non-empty purchase order ID in OrderReference.")
    return ids[0].text.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare only BT-13 in XRechnung UBL (demo).")
    parser.add_argument(
        "--show-synthetic-values",
        action="store_true",
        help="Print both BT-13 values on a mismatch. Use only with synthetic invoices.",
    )
    parser.add_argument("expected", type=Path)
    parser.add_argument("actual", type=Path)
    args = parser.parse_args()

    references = []
    for label, path in (("expected", args.expected), ("actual", args.actual)):
        try:
            references.append(purchase_order_reference(path))
        except InvoiceInputError as error:
            print(f"ERROR {label}: {error}", file=sys.stderr)
            return 2
    if references[0] != references[1]:
        print("FAIL BT-13 (purchase order reference): changed.")
        if args.show_synthetic_values:
            for label, reference in zip(("expected", "actual"), references, strict=True):
                print(f"  {label}: {ascii(reference) if reference is not None else '<missing>'}")
        return 1
    print("PASS BT-13 (purchase order reference): unchanged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
