# XRechnung CI regression demo

KoSIT checks whether an invoice passes the configured technical rules. This demo
checks a different thing: whether a change accidentally changed its purchase order
reference (BT-13) in XRechnung 3.0 UBL.

## See it in GitHub Actions

| Scenario | KoSIT validation | BT-13 comparison |
| --- | --- | --- |
| [Baseline on `main`](https://github.com/euinvoiceapi/euinvoice-ci-demo/actions/runs/49325699180) | :white_check_mark: Both pass | :white_check_mark: Unchanged (`PO-1042`) |
| [Intentional regression](https://github.com/euinvoiceapi/euinvoice-ci-demo/actions/runs/49326678001) | :white_check_mark: Both pass | :red_circle: Fails as intended (`PO-1042` → `PO-1043`) |

The [demo PR #1](https://github.com/euinvoiceapi/euinvoice-ci-demo/pull/1) changes
only the synthetic purchase order reference. The comparison step reports:

```text
FAIL BT-13 (purchase order reference): changed.
```

The demo PR is intentionally left open and unmerged. See the
[workflow](.github/workflows/demo.yml) for the validation and comparison steps.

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
By default, the comparator does not print file names, reference values, or XML contents and
does not validate the entire invoice. The Actions runner downloads pinned, checksum-verified
KoSIT releases and validates both files locally on the runner before comparing them.

## Add the check to your ERP export CI

1. Export a **synthetic** XRechnung 3.0 UBL invoice from a known-good version of
   your exporter. Give it a purchase order reference, such as `PO-1042`, validate
   it with KoSIT, and commit it as `fixtures/expected.xml`.
2. Copy `compare.py` into your test tooling. In CI, run your exporter with the
   same synthetic inputs and save its output as `build/candidate.xml`. Keep the
   baseline fixed: update it only when the expected business value changes.
3. Keep KoSIT validation as a separate step, then add this comparison step after
   the export and validation jobs' commands. The nonzero exit code fails the check.

   ```yaml
   - name: Check for a purchase order regression
     run: python3 compare.py fixtures/expected.xml build/candidate.xml
   ```

4. To check the check, change only the synthetic purchase order reference and
   run it again. With `--show-synthetic-values`, the demo logs:

   ```text
   FAIL BT-13 (purchase order reference): changed.
     expected: 'PO-1042'
     actual: 'PO-1043'
   ```

   Use `--show-synthetic-values` only when both inputs are synthetic. Leave it
   off otherwise. The comparison covers BT-13 only; passing it does not mean
   the invoices are identical or pass KoSIT.

## Related tools

This demo runs locally without an EU Invoice API account or API key. Its
comparison checks whether BT-13 changed; KoSIT validation is a separate step.
If you want to generate, validate, or parse invoices through a hosted API:

- [EU Invoice API examples](https://github.com/euinvoiceapi/euinvoice-api-examples) —
  REST examples for working with XRechnung and ZUGFeRD.
- [TypeScript/JavaScript client](https://github.com/euinvoiceapi/euinvoice-api-js) —
  use the API from Node.js or TypeScript.
- [EU Invoice API documentation](https://euinvoiceapi.com/docs) —
  endpoints, request examples, and authentication. API calls require an API key
  and use credits.

## Synthetic data only

The fixture uses fictitious parties, `.invalid` email addresses, a zero payable amount,
and no real tax IDs or bank account details. It is not a real invoice, payment request,
or tax record. KoSIT acceptance is a technical test result, not legal or tax advice.
Do not introduce real invoice documents or credentials into this public demo.

## License

The demo code is licensed under the [MIT License](LICENSE). KoSIT and its XRechnung
configuration are downloaded separately and remain under their respective licenses.
