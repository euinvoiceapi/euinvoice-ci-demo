# XRechnung CI regression demo

KoSIT checks whether an invoice passes the configured technical rules. This demo
checks a different thing: whether a change accidentally changed its purchase order
reference (BT-13).

On `main`, the expected and generated synthetic invoices both contain `PO-1042`.
For a demo pull request, change only [`demo-order-reference.txt`](demo-order-reference.txt)
to `PO-1043`. Both invoices should still pass KoSIT; the comparison step should fail:

```text
FAIL BT-13 (purchase order reference): changed.
```

See the [GitHub Actions workflow](https://github.com/euinvoiceapi/euinvoice-ci-demo/actions/workflows/demo.yml)
for the validation and comparison steps. Keep the intentional regression PR unmerged.

## Run locally

Requires Python 3.12 or newer; the comparison has no external dependencies.
Run from the root of this repository:

```sh
python3 -B -m unittest -v
workdir=$(mktemp -d)
python3 generate_demo.py "$workdir/candidate.xml"
python3 compare.py synthetic-invoice.xml "$workdir/candidate.xml"
```

Exit codes are `0` for unchanged, `1` for changed, and `2` for an input error.
The comparator does not print file names, reference values, or XML contents and
does not validate the entire invoice. The Actions runner downloads pinned, checksum-verified
KoSIT releases and validates both files locally on the runner before comparing them.

## Synthetic data only

The fixture uses fictitious parties, `.invalid` email addresses, a zero payable amount,
and no real tax IDs or bank account details. It is not a real invoice, payment request,
or tax record. KoSIT acceptance is a technical test result, not legal or tax advice.
Do not introduce real invoice documents or credentials into this public demo.

## License

The demo code is licensed under the [MIT License](LICENSE). KoSIT and its XRechnung
configuration are downloaded separately and remain under their respective licenses.
