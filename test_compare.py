import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.request import ProxyHandler, Request, build_opener
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
FIXTURE = (HERE / "synthetic-invoice.xml").read_bytes()
REFORMATTED = FIXTURE.replace(b"cbc:", b"basic:").replace(
    b"xmlns:cbc=", b"xmlns:basic="
).replace(b"\n  ", b"\n    ")
CHANGED = FIXTURE.replace(b"PO-1042", b"PO-1043")


class CompareTest(unittest.TestCase):
    def run_compare(self, actual: bytes, *options: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "actual.xml"
            path.write_bytes(actual)
            return subprocess.run(
                [
                    sys.executable, str(HERE / "compare.py"), *options,
                    str(HERE / "synthetic-invoice.xml"), str(path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=5,
            )

    def test_namespace_prefix_and_formatting_do_not_change_reference(self):
        result = self.run_compare(REFORMATTED)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "PASS BT-13 (purchase order reference): unchanged.")

    def test_regression_fails_without_exposing_reference_values(self):
        result = self.run_compare(CHANGED)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.strip(), "FAIL BT-13 (purchase order reference): changed.")
        self.assertEqual(result.stderr, "")

    def test_synthetic_diagnostics_show_expected_and_actual_values(self):
        result = self.run_compare(CHANGED, "--show-synthetic-values")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("  expected: 'PO-1042'\n  actual: 'PO-1043'", result.stdout)

    def test_synthetic_diagnostics_escape_multiline_values(self):
        result = self.run_compare(
            FIXTURE.replace(b"PO-1042", b"PO-1043\n::error::not a command"),
            "--show-synthetic-values",
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(r"  actual: 'PO-1043\n::error::not a command'", result.stdout)
        self.assertNotIn("\n::error::", result.stdout)

    def test_bad_inputs_are_not_reported_as_regressions(self):
        cases = {
            "malformed": FIXTURE[:-15],
            "unsupported namespace": FIXTURE.replace(b"Invoice-2", b"Other-2"),
            "doctype": FIXTURE.replace(b"<Invoice ", b"<!DOCTYPE Invoice>\n<Invoice "),
            "duplicate reference": FIXTURE.replace(
                b"</cac:OrderReference>",
                b"<cbc:ID>PO-1042</cbc:ID></cac:OrderReference>",
            ),
            "over size limit": FIXTURE + b" " * (2 * 1024 * 1024),
        }
        for label, xml in cases.items():
            with self.subTest(label=label):
                result = self.run_compare(xml)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("ERROR actual:", result.stderr)
                self.assertNotIn("PO-1042", result.stderr)

    @unittest.skipUnless(os.environ.get("VERIFY_LOCAL_KOSIT") == "1", "requires local KoSIT")
    def test_all_synthetic_variants_pass_kosit(self):
        report_ns = {"rep": "http://www.xoev.de/de/validator/varl/1"}
        opener = build_opener(ProxyHandler({}))
        for label, xml in (("baseline", FIXTURE), ("reformatted", REFORMATTED), ("changed", CHANGED)):
            with self.subTest(label=label):
                request = Request(
                    "http://127.0.0.1:8080/",
                    data=xml,
                    headers={"Content-Type": "application/xml", "Accept": "application/xml"},
                )
                with opener.open(request, timeout=30) as response:
                    report = ET.fromstring(response.read())
                self.assertIsNotNone(report.find("rep:assessment/rep:accept", report_ns))


if __name__ == "__main__":
    unittest.main()
