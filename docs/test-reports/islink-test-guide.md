# Testing HL7 Send against Philips IS Link

HL7 Send was run once against a real IS Link acceptance system ([report](2026-12-15-islink-acceptance.md)); the README *To verify* list says what is still open. This kit sends one synthetic order, changes it step by step, and writes the test report. The script is [`islink_check.py`](islink_check.py); its tests run against a small simulated listener (`tests/test_islink_check.py`) and prove only the messages and the report, not what IS Link does.

## Before you start

- **A test or acceptance IS Link only.** The script asks you to type `TEST`. The orders are synthetic (patient `ZZ^ISLINKTEST`, a fresh accession `ISLT…`), and the last step cancels the order, but a production worklist is not the place for it.
- **Listener:** *IS Link Configuration → Listeners* gives the **Host IP** and **Port Number** (often `10010`). Not the Control Port (often `2112`), which is not MLLP. The Listener **process** must be started.
- **MSH-3 to MSH-6** must match what the listener accepts. The defaults are `DICOMM` / `ARNPRO` → `ISLINK` / `VUE`; change them with `--sending-app`, `--sending-facility`, `--receiving-app`, `--receiving-facility`. **Do not trust the defaults:** on the one system tested they got an `AA` and then no order at all. Copy MSH-3 to MSH-6 (and the rest of the structure) from a message your own system really sends, with the patient, provider and order values replaced by synthetic ones, and give that as `--base FILE`. Keep that file out of the repository if it identifies your site.
- **Site mapping.** The default message is a plain ORM^O01 (PID, ORC, OBR with accession in ORC-2/3 and OBR-2/3, modality in OBR-24). If *HL7-PACS Field Mapping* in Vue expects something else, give your own message with `--base FILE`, using the placeholders `{sending_app} {sending_facility} {receiving_app} {receiving_facility} {timestamp} {control_id} {accession} {patient_id}`.
- **A second person or a second screen:** after every message you look in IS Link (**Queues & Notifications**) and in Vue, and answer.

## Run it

```bash
.venv/bin/python docs/test-reports/islink_check.py --host <listener-host-ip> --port 10010 \
    --islink-version "<version>" --vue-version "<version>" --site "<site>" --observer "<name>"
```

**No Python on the machine (for example a clinical VLAN)?** Use the PowerShell twin [`islink_check.ps1`](islink_check.ps1). It needs nothing installed, only Windows PowerShell 5.1 or newer, and sends the same steps and writes the same report:

```powershell
powershell -ExecutionPolicy Bypass -File .\islink_check.ps1 -ListenerHost <listener-host-ip> -Port 10010 -DryRun
powershell -ExecutionPolicy Bypass -File .\islink_check.ps1 -ListenerHost <listener-host-ip> -Port 10010 `
    -IsLinkVersion "<version>" -VueVersion "<version>" -Site "<site>" -Observer "<name>"
```

Its options are the Python ones in PascalCase (`-Only`, `-List`, `-DryRun`, `-NoPrompt`, `-BaseFile`, `-ShowHost`, `-SendingApp` and so on; the host is `-ListenerHost`). `tests/test_islink_check_ps1.py` keeps its steps and base message identical to the Python kit; the script itself has not been run by those tests.

**Testing the DICOM tags (needs images in the PACS).** Items 3 and 4 can only be read from DICOM tags once the order has an exam with images. [`islink_dicom_check.ps1`](islink_dicom_check.ps1) runs the eight steps that matter for that (`new-order`, the three reason steps, the three OBR-25 steps, `cancel`) and tells you in yellow **when you have to send the images** (after step 1, with the patient ID, accession and Study Instance UID it prints) and **when to read the tags** (after every step): `(0040,1002)`, `(0032,1030)`, `(0040,2010)`, `(4008,0212)` and Vue's private Study Reason. It needs a base file with a ZDS segment (`-BaseFile`) and a numeric accession, and it asks you to delete the test study from the PACS when it ends. Sending the images is your part: the app's own C-STORE test always sends patient `ARNPRO^TESTBENCH`, and PDF to DICOM only attaches a document to a study that exists.


`--list` shows the steps, `--dry-run` prints the messages and writes the empty report without sending, `--only new-order,sc-update` runs a few steps, `--no-prompt` sends everything and records the ACKs only. The report is written to `docs/test-reports/<date>-islink-draft.md`, with the host masked (`--show-host` to keep it).

## The steps and what they settle

| Step | Sends | Expected | Answers |
|---|---|---|---|
| `new-order` | ORC-1 `NW`, reason "Initial reason" | the order appears | baseline |
| `repeat-new` | `NW` again | ACKed, not applied twice | baseline |
| `sc-update` | `SC`, reason "Updated by SC" | the reason changes | 1. SC updates |
| `xo-change` | `XO`, reason "Changed by XO" | ACKed, ignored | 1. XO is ignored |
| `sc-empty` | `SC`, reason left empty | the reason is removed | 2. empty fields are deleted |
| `reason-coded`, `reason-plain`, `reason-text-only` | `SC` with `ISLCODE^Coded reason`, `Plain reason text`, `^Text only reason` | recorded | 3. where OBR-31 lands |
| `status-sc`, `status-p`, `status-f` | `SC` with OBR-25 `SC`, `P`, `F` | recorded | 4. OBR-25 |
| `encoding` | `SC` with `Café ÉÈ ü ñ` | accents survive | 5. Latin-1 |
| `cancel` | ORC-1 `CA` | the order is cancelled | cleanup |

Every update carries the **complete** ORC and OBR, because IS Link replaces the whole segment.

## How to look

- **IS Link:** *Queues & Notifications*: incoming, error, outgoing. The *Listeners* page is settings, not the queue.
- **Vue:** the order or exam with the accession shown at the start of the run.
- **DICOM tags (items 3 and 4):** query Vue's worklist with the app's **DIMSE → MWL C-FIND** (accession as the filter) or open a study of that exam in **Dicomtag Analytics**, and look for the text in `(0040,1002)` Reason for the Requested Procedure, `(0032,1030)` Reason for Study, `(0040,2010)` Order Callback Phone Number (what the IS Link specification lists), and `(4008,0212)` Interpretation Status ID. Type the tag you found as the answer.

For the steps with an expected result you answer `a` (applied, as expected), `i` (ignored), `e` (error queue) or `n` (cannot tell). For `sc-empty`, `a` means the reason is gone; for `xo-change`, `i` means it stayed "Updated by SC".

## After the run

1. Rename the draft to `YYYY-MM-DD-islink-<islink-version>.md`, fill in **Findings**, and keep the script output as evidence.
2. Go through the checkboxes under **What has to change in the app**: tick or correct each item in the README *To verify* list, correct the HL7 send page and Help wherever IS Link behaved differently, and remove "Not yet verified on a live IS Link" once every item is confirmed or explained.
3. Add the report to the README next to the Orthanc reports.
