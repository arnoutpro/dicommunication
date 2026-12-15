# Interoperability test report: Dicommunication HL7 Send against Philips IS Link

| | |
|---|---|
| **Date** | 2026-12-15 |
| **Client** | Dicommunication 0.25.2 (this repository), with `docs/test-reports/islink_check.ps1` and `docs/test-reports/islink_dicom_check.ps1` |
| **Server** | One IS Link **acceptance** system with Vue PACS (versions not recorded). One run, one observer. |
| **Listener** | MLLP on port `10010`, encoding Cp1252, reached from a workstation on the same network |
| **Message** | A copy of the structure of an ORM^O01 (HL7 2.4) that the site's own information system sends, with every patient, provider and order value replaced by synthetic ones. MSH-5/6 as the listener expects (see finding 1). |
| **Test data** | Synthetic orders only (patient `ZZ^ISLINKTEST`) and one synthetic CR image sent to the PACS, matching the order by patient ID, accession number and Study Instance UID. The orders were cancelled at the end. |

Names, addresses and identifiers of the site are left out on purpose, and so are the application and facility names the listener was configured for. The site-specific base message used for the run is not part of the repository.

## Summary

Before this test the HL7 send options for IS Link had been checked on paper against the HL7 tables and Philips' *Vue PACS 12.2.8 HL7 Interface Specifications* (HA1669), never against a real listener. The table is the five open items of the README's *To verify* list.

| # | Item | Result | What was seen |
|---|---|---|---|
| 1 | ORC-1 `SC` updates an existing order, and `XO` is ignored | **SC confirmed, XO different** | `SC` changed the reason. **`XO` was applied too**: the reason changed to the `XO` message's value and the order control showed `XO`. |
| 2 | Empty fields are deleted on an update | **Different** | An update with an entirely empty OBR-31 did **not** remove the old value. `^text` (empty first component, non-empty field) did replace the id. |
| 3 | Where OBR-31 lands in DICOM | **Answered** | Only the first component (the id) reached DICOM, in the private tag `(07a3,1018)`. `(0040,1002)`, `(0032,1030)` and `(0040,2010)` were not set. |
| 4 | What Vue does with OBR-25 `SC` compared with `P` and `F` | **No effect seen** | `(4008,0212)` Interpretation Status ID was never present, and the order status did not change (it stayed `IP`). |
| 5 | Site notes: listener port and Latin-1 accents | **Confirmed** | Port `10010` took MLLP. `Café ÉÈ ü ñ` arrived intact. The Control Port was not tried (not MLLP). |

## Findings

1. **MSH-5 / MSH-6 must be what the listener is configured for, and a wrong value is not an error.** With the kit's defaults `ISLINK` / `VUE` the listener answered `AA` (MSH-3 `ISLINK`), yet no patient, order or queue entry appeared in IS Link. With the application and facility names taken from a message the site's own system really sends, the order appeared at once. An `AA` therefore proves a listener answered, not that the message was used. Copy MSH-3 to MSH-6 from a real message.
2. **Order control.** `NW` creates the order. A repeated `NW` (new MSH-10, same accession) is ACKed and ignored: one order, nothing changed. `SC` updates it. **`XO` is applied like `SC`**, although the IS Link table lists only `NW`, `SC` and `CA`. `CA` shows as the order control and also applies the fields it carries (the reason changed to the `CA` message's value). Updates were still applied after the order had been cancelled.
3. **Empty fields.** HA1669 says IS Link replaces the whole segment on an update, so a field left empty would be deleted. Here an entirely empty OBR-31 left the old value in place, in IS Link's **VAL ID** field. A non-empty OBR-31 with an empty component (`^Text only reason`) replaced both components: VAL ID became empty and the text appeared in **VAL TEXT**. To clear a reason, send a non-empty value.
4. **OBR-31 in IS Link.** The id (component 1) is shown in **VAL ID**, the text (component 2) in **VAL TEXT**. A plain value without `^` is component 1, so it lands in VAL ID.
5. **OBR-31 in DICOM.** Vue wrote **only the id**, the first component, to `(07a3,1018)` (ELSCINT1 private, "Tamar Study Reason"). With `ISLCODE^Coded reason` the tag held `ISLCODE`; with `Plain reason text` it held that text; with `^Text only reason` the text did not reach any tag. The standard tags `(0040,1002)` Reason for the Requested Procedure and `(0032,1030)` Reason for Study were not set, nor was `(0040,2010)`, the tag the IS Link specification lists for OBR-31 (in DICOM it is Order Callback Phone Number, so that entry looks like a documentation error). The first `NW` sent after the image was stored did not write the tag; the first `SC` did.
6. **OBR-25.** Values `SC`, `P` and `F` changed neither the order status (Vue kept order status `IP` and showed order control `SC`) nor `(4008,0212)`, which was never present. In this setup OBR-25 is not a way to set an exam status.
7. **Encoding.** Cp1252 / Latin-1 accents in OBR-31 survived end to end.
8. **Cancel and the exam.** After `CA` the order showed as cancelled, but the exam in Vue stayed **Read**. The `CA` message left ORC-5 at `IP`; whether a `CA` with ORC-5 `CA` changes the exam status was not tried yet.

## What was not tested

- Other IS Link or Vue versions, other listeners, and other HL7-PACS field mappings. This is one configuration.
- Empty-field behaviour for any field other than OBR-31.
- ORC-5 `CA` on an exam that already has images (finding 8).
- The kit's accession numbers were numeric because the Study Instance UID in the message's ZDS segment is built from them.

## What changed in the app and its documentation

- The README *HL7 send* section and *To verify* list now say what was seen, and no longer claim the options are unverified.
- The HL7 Send page and its hints no longer say Vue ignores `XO` or that an empty field is deleted, and they name `(07a3,1018)` as the tag that received the reason.
- The test guide warns that MSH-3 to MSH-6 must come from a real message and describes the PowerShell scripts and the imaging run.

## Method

Each message was sent with the PowerShell scripts of the kit (MLLP framing, Latin-1, the same as the app's `send_hl7`; their messages were checked to be identical to the Python kit's). After each ACK the observer looked at the order in the IS Link administration tool, and, with the image in place, at the DICOM tags in Dicomtag Analytics, and typed what was seen. Every update carried the complete ORC and OBR segment.
