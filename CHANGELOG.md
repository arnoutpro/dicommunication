# Changelog

## Unreleased

- **Own UID root.** New UIDs (SOP Instance, Series, Study) start with `1.3.6.1.4.1.68233.` (the author's IANA Private Enterprise Number) instead of pydicom's root, in every tool: Dicom Image Edit and its SR record, Pixel Redact, Anonymizer, Dicom Import, PDF to DICOM, C-STORE test images, MWL entries and the node test. The Implementation Class UID of files this program writes is `1.3.6.1.4.1.68233.1` (it was pydicom's). Existing UIDs are not changed.

## 0.26.0

- **Dicom Image Edit: reports in the study, reference warnings and an edit record.** A study-level run no longer fails on the SR, PR, KO or SEG objects that come with the study: they have no pixels, so they are left alone and listed as skipped. When one of them refers to an image that was edited, a *References* note says what that means (still the original with new UIDs; the edited image with Same UID; coordinates out of date after a crop, rotation or flip). New tick box *Store an edit record (SR)*: a Basic Text SR in each edited study with what was done, when, and which original image became which edited one.
- **Dicom Image Edit: JPEG-LS lossless output.** *Store as* can write JPEG-LS Lossless (`1.2.840.10008.1.2.4.80`), with the `imagecodecs` package that HTJ2K output already uses (CharLS inside), so there is no new dependency. It is offered only where that package is installed, and each image is decoded again and compared before it is sent. Signed images work too: their bit pattern is stored and read back as signed, which both GDCM and pyjpegls do.
- **Dicom Image Edit: HTJ2K lossless output.** *Store as* can now write HTJ2K Lossless (`1.2.840.10008.1.2.4.201`), smaller than uncompressed and faster to decode than JPEG 2000. pydicom has no HTJ2K encoder, so it comes from the new `imagecodecs` package (OpenJPH inside; it adds about 80 MB to the program, and its licences to THIRD-PARTY-NOTICES.txt). The choice only appears where that package is installed. The images are decoded again with pydicom's own decoder before they are sent. Fix: when a compressed image had to be decompressed because the destination did not accept its transfer syntax, pydicom gave it a new SOP Instance UID; it keeps its own now (this also affected Dicom Router when HTJ2K was on).
- **Dicom Image Edit: enhanced multi-frame objects, compressed output and an orientation-tags-only mode.** Crop, rotate and flip now work on enhanced multi-frame objects: every frame's position, orientation and pixel spacing is updated, groups shared by all frames once. *Store as* writes the edited images as JPEG 2000 Lossless or RLE Lossless; each is decoded again and compared with the edit before it is sent, and an image that cannot be compressed is stored uncompressed with a note. *Orientation tags only* flips (or turns 180°) just the orientation tags and leaves the pixels, for an image whose tags are wrong but whose pixels are right.
- **Dicom Image Edit: drag to set the crop box, and the page opens again.** *Preview the edit on an image* now shows the image even when no edit is chosen yet, and dragging a box on the *before* image fills in the crop X, Y, width and height (scaled back to the real image size). Fix: the Dicom Image Edit page gave an error when a remote node was configured; it opens normally now.
- **New tab: Dicom Image Edit.** Query a PACS, pick studies, series (tick them under a study) or images, and **rotate, flip, invert, crop, convert to grayscale or bake in a window**; the edited copies are sent back with C-STORE. Rotate, flip and crop also update Rows/Columns, pixel spacing and the image position and orientation tags, and each edited image is marked as derived (Image Type DERIVED\\SECONDARY, Source Image Sequence). They get a new SOP Instance UID by default; the originals stay. Each image is re-read before it is sent, a read-back asks the PACS what it stored, and *Preview the edit on an image* shows before and after. It uses the same query, retrieve, send and read-back code as Dicom Pixel Redact.
- **Router: alert when exams are stuck in a status, and Teams webhooks that work.** A rule with a *Status check key* has two new fields under *Export matches to a file*: *Alert when stuck in status* (for example `PENDING FINAL`) and *Stuck after (minutes)* (60 by default). An exam that is still in that status that long is reported once, in a message to the webhook set under *Configuration > Node health*, and in the audit log; one that leaves the status and comes back starts again, and a message that could not be delivered is tried again at the next check. Messages hold counts and the rule name only; the state (`route_alerts.json`) keeps a short hash per exam, no UID or patient data. Webhook URLs on `logic.azure.com`, `powerplatform.com` or `office.com` (Teams Workflows and connectors) now get an Adaptive Card message, which they require; the plain `{"text": …}` was refused by Teams. Slack and Mattermost are unchanged. Not tested against a live Teams tenant.
- **HTJ2K lossless (High-Throughput JPEG 2000).** A new switch on the Local AE page, *Prefer HTJ2K lossless*, off by default. When it is on, the Storage SCP and C-GET offer HTJ2K lossless (`1.2.840.10008.1.2.4.201` and the progressive RPCL variant `.202`) before the uncompressed syntaxes, and WADO-RS asks for them first, falling back to uncompressed and then "as stored" on a 406. The lossy-capable HTJ2K syntax (`.203`) is never asked for. The Router now forwards compressed images in their own transfer syntax (a separate presentation context per compressed syntax) and decompresses only for a destination that does not accept it, so HTJ2K is no longer lost or refused on the way. Decoding uses the existing pylibjpeg-openjpeg; Dicommunication does not encode HTJ2K itself. Not tested against a PACS that sends HTJ2K.

## 0.25.6

- **Dicomtag Analytics: one list for all tags.** *More filters* and *Add other DICOM tags* are merged into a single table with a checkbox at the start of each row, then the tag, name, VR and the value to match. A search box above it filters the listed tags as you type and also searches the whole DICOM dictionary; ticking a dictionary match adds it to the same list. Groups (Patient, Study, Series, Image, Gleamer, Vue) can be folded; the Vue ones start closed. The private-tag form stays under the list. Dicom Send uses the same list.
- **Gleamer AI result tags in Dicomtag Analytics.** Eight private Gleamer tags from their DICOM Conformance Statement can be added as search or return keys under *More filters*, at Image level: Global Result Code and Observations (`(1337,1001)`, `(1337,1002)`, creator `AI_RESULTS_02`), and Products Description, Proxy Version, Study Result Code, Study Confidence, Address and Instructions For Use (`(3679,xxxx)`). The `(3679,xxxx)` tags are sent by their full number, because the creator of that block is the product description and differs per product. Gleamer writes Implicit VR, so the types are assumed. `(1337,1003)` is not in the statement and is not included. Off by default; not tested against a PACS.

## 0.25.5

- **Fix: message control IDs could repeat.** The random part of a generated MSH-10 was three characters, so two messages made in the same second sometimes got the same ID and could be ignored as a duplicate. It is five now; the ID is still 20 characters, the HL7 limit.
- **Remote nodes: type HL7 interface.** An HL7 receiver (an integration engine, say) has no AE title, so the new node type *HL7 interface* leaves it empty. The AE title stays required for every other type. Such a node is not offered in the DICOM tools and is not C-ECHOed by the health checks; HL7 Send lists it first under *Send to* and fills in both its host and its port. *Node type* moved up in the form, next to the AE title.
- **HL7 Send: ORU (result) messages.** *Start from an example* above the message loads a made-up ADT A01, ORM O01 or ORU R01 (a final report with two OBX lines). The Fields view now knows results: *Add OBX line* adds one more line after the last (same status, next Set ID); changing OBR-25 suggests the same status in OBX-11 on all lines; OBX Set IDs that do not count 1, 2, 3 are offered a renumber; an NM value that is not a number, an OBX-5 without a value type, an ORU without OBR or OBX, and an empty OBR-25 are flagged. OBX-8 (abnormal flags) gets a pick-list. The same checks show as hints after a send.

## 0.25.4

- **HL7 Send: Fields view.** Next to *Segments* and *Raw*, a *Fields* button shows the message as one named box per field (`PID-3 Patient Identifier List`) and one box per component (the id and the text of `OBR-31`). Change a few values and send; the rest of the message is left exactly as it was. The fields are laid out like the Dicomtag Analytics key table: one folded group per segment (`PID · Patient Identification · 8 fields · 4 filled · 1 changed`), thin-ruled rows with the field name on the left and the value on the right, and *Expand all* / *Collapse all*. Changed fields are marked, an arrow puts one back, and empty fields are folded away until you ask for them. Components are named too (`PID-3.4 Assigning Authority`, `OBR-31.2 Text`, `MSH-9.2 Trigger Event`) for the usual data types of HL7 2.4: patient and provider IDs, names, addresses, phone numbers, locations, coded values, order numbers and the message type. With *Show empty fields* a field offers all its components, also the ones it does not have yet. The names come from the HL7 Analyzer's field table. Raw, Segments and Fields edit the same message. The Fields view also suggests, never applies by itself: a value you changed that is also elsewhere in the message (an accession in `ORC-3` and a study UID), the statuses that go with a new order control (`ORC-1 CA` with `ORC-5 CA` and `OBR-25 X`), a new control ID and transaction time for a resend. Coded fields (order control, order status, result status, priority, sex, marital status, patient class, processing ID, acknowledgment codes, value type, message type and event) get a pick-list from the HL7 tables and show what the current value means; typing any other value stays possible. Each suggestion has *Apply* and *Ignore*, and a note on what was or was not seen on IS Link. It warns about an update to a finished or cancelled exam, an ORM without ORC or OBR, an empty patient ID and malformed dates.

## 0.25.3

This release makes HL7 Send more useful for testing a listener such as Philips IS Link, based on a first real acceptance test, and adds a PowerShell version of the IS Link test kit.

- **HL7 Send: saved destinations.** Save host, port, framing and the MSH-3 to MSH-6 names under a name (*Save destination*), and pick it later from *Saved destination*: the fields fill in and the message you are editing is left alone. Saving under an existing name replaces it. Stored in `hl7_destinations.json` in the data folder; API: `GET/POST /api/hl7/destinations`, `DELETE /api/hl7/destinations/{id}`.
- **HL7 Send: application names, placeholders and better hints.** Under *Adjust before sending*, *Application names (MSH-3 to MSH-6)* sets who the message is from and for (empty fields stay as they are), because an IS Link listener ACKed a message with default names but created no order. A message, also a saved one, can now contain `{accession}`, `{patient_id}`, `{timestamp}` and `{control_id}`; they are filled in on every send, an empty accession gets a new number, a missing patient ID is an error, and the result lists the values used. Hints now also cover a CA that does not block later updates, an empty OBR-31 that does not clear the old value, the id^text split between IS Link and DICOM, and default MSH-3 to MSH-6 after an AA. API options: `msh_names`, `msh_sending_app`, `msh_sending_facility`, `msh_receiving_app`, `msh_receiving_facility`, `accession`, `patient_id`.
- **HL7 Send against Philips IS Link, first real test.** The options were run once against an IS Link acceptance system ([report](docs/test-reports/2026-12-15-islink-acceptance.md)). `XO` was applied, not ignored. An entirely empty OBR-31 did not delete the old value. Vue wrote only the first component of OBR-31 to the private tag `(07a3,1018)`, and OBR-25 had no visible effect. A wrong MSH-5/MSH-6 was ACKed and then ignored. The README, the HL7 Send page and its hints now say so.
- **PowerShell versions of the IS Link test kit** (`islink_check.ps1`, `islink_dicom_check.ps1`) for machines where Python cannot be installed; the second one guides the imaging run step by step.

## 0.25.2

This release makes two messages clearer when a PACS drops a retrieve, and adds the first real-server test reports and a test kit for IS Link.

- **Clearer messages when a PACS drops a retrieve.** A PACS such as Orthanc drops a C-GET or C-MOVE from an AE Title it does not know, which looked like a plain timeout or abort. The retrieve error and the *Test connection* result now add that the calling AE Title and address may need registering on the PACS (Orthanc: `DicomModalities`).

- **Quick view: the Retrieve details match the method used.** The panel always said "C-MOVE answer", showed the C-MOVE destination and warned that the PACS made no association, even when the images came by C-GET. It now says "C-GET answer", "C-MOVE answer" or both, and shows the C-MOVE destination and the warning only when C-MOVE was involved.

- **Real-server test reports.** Dicommunication 0.24.0 was run against Orthanc 1.12.11 on a home server: node test, C-ECHO, C-FIND, C-GET, QIDO-RS, WADO-RS and STOW-RS, and then all PACS-facing tools. The reports, with screenshots and the re-runnable check scripts, are in `docs/test-reports/`.

- **A test kit for HL7 Send against Philips IS Link.** `docs/test-reports/islink_check.py` sends one synthetic order to an IS Link test listener and changes it step by step (NW, SC, XO, an empty field, OBR-31 in three forms, OBR-25 SC, P and F, accents, then CA to cancel), asks what you saw in IS Link and Vue, and writes the test report; the guide next to it says how to run it. Nothing has been run against a real IS Link yet.

## 0.25.1

This release adds the Exams per day chart to the dashboard and corrects the TLS line on the About page.

- **Exams per day on the dashboard.** A stacked bar chart of the exams of one department per day and modality, for example radiology (Practice Settings Code `24_01`). A saved Analytics query picks the studies; the code is read from one image of each new study, because the Vue PACS ignores it in a C-FIND. Off by default, set up under *Configuration > Exams per day*. Only counts are kept.

- **About page: the TLS line is right again.** The "It does not" column said the app does not speak DICOM TLS and that DICOM traffic is not encrypted. That has been wrong since 0.19, when optional DICOM TLS was added. It now says HL7 is sent in the clear and that DICOM is encrypted only when DICOM TLS is switched on.

## 0.25.0

This release renames Dicom Cleaner to Dicom Pixel Redact.

- **Dicom Cleaner is now Dicom Pixel Redact.** The tool, its tab, the docs and the banner use the new name. The page moves from `/tools/dicom-cleaner` to `/tools/dicom-pixel-redact` and its tool id from `dicom-cleaner` to `dicom-pixel-redact`. The old URLs redirect (308, so a posted form still arrives), and results already saved are re-labelled when the app starts. Lines already written to `audit.log` keep the old path, because the log is a hash chain and is never edited; filter on both paths when searching it. The `cleaner` source files, templates, classes and CSS ids are renamed to match. Entries below keep the name they were released under.

## 0.24.0

This release gives the installed app an icon on Windows, macOS and ZimaOS, in a new flat design.

- **A flat app icon.** The Windows and macOS icons are now the multicolour A on a flat white tile, without the dark tile, glow and shadow.

- **The installed app has an icon again.** Windows: the Start-menu shortcut now shows the app icon, and the port page of the installer has two checkboxes, *Add to the Start menu* (on) and *Add to the desktop* (off); unattended: `STARTMENUSHORTCUT=0 DESKTOPSHORTCUT=1`. macOS: the shortcut in Applications is now a small *Dicommunication* app with the icon, so it shows in Launchpad and Spotlight; `sudo dicommunication service shortcut off` removes it (and `on` brings it back), the old icon-less `.webloc` is cleaned up on upgrade. ZimaOS and CasaOS: `docker-compose.yml` carries the app metadata (name, icon, web port), so importing it gives a dashboard icon that opens the web interface.

## 0.23.0

This release lets Dicom Import attach a study to a worklist order.

- **Dicom Import can attach a study to a worklist order.** Each study has an *Attach to a worklist order* section: search this workstation's worklist or a remote node that provides a worklist, pick the order, and the images are sent with the order's patient, accession number and Study Instance UID and a Request Attributes sequence for its procedure. An order for another patient than the one in the images is flagged before sending. Series and image UIDs stay as they are unless *New UIDs* is on; the study then keeps the order's UID.

## 0.22.1

A small release: download links for the installers of a newer release.

- **Download links for the new version.** When a newer release has its installers attached on GitHub, the About page, the dashboard and the Updates page show a *Download the Windows installer* and a *Download the macOS installer* link (with the size). They are plain links to this project's release downloads, followed by your browser when you click them; the app itself still downloads and installs nothing. A release without installers attached shows only the link to its page.

## 0.22.0

This release brings a new dashboard and splits the Dicommunication tab by protocol.

- **A new dashboard.** The first page now shows four tiles (remote nodes answering, this workstation with its listeners, Node health, Dicom Router), a chart of how fast every node answered over the last 24 hours (with a mark for every check that got no answer), a ring with the node status, and a table with a strip of the day's checks, the uptime, the last answer time and the last error per node. Without Node health the chart says so and offers to switch it on, and the status falls back to the last C-ECHO. The chart is drawn by the app itself; nothing is loaded from the internet.
- **DIMSE, HL7 and FHIR have their own tabs.** The Dicommunication tab is gone: its tools are split over three tabs by protocol. *DIMSE* holds the Testbench, PING, C-ECHO, DICOMweb checks, C-FIND, MWL C-FIND, the Worklist, C-STORE, Send Image, PDF to DICOM, the Tag Editor and Tag Compare, in two groups (*Test a node* and *Query, store and edit*) with a search box (press `/` to jump to it, Enter opens the first match, Escape clears it). *HL7* holds HL7 send and the HL7 Analyzer, *FHIR* the FHIR Analyzer. The dashboard, the C-ECHO board and Node health sit behind the logo in the top left, under an *Overview* group, and select no tab.

## 0.21.3

A small release: the macOS installer can check HTTPS certificates of public servers.

- **The macOS installer can now check HTTPS certificates of public servers.** The bundled Python has no root certificate store, so the update check failed with "the certificate is not trusted (unable to get local issuer certificate)", and a DICOMweb node or webhook with a public certificate would have failed the same way. The app now carries the public root certificates (the `certifi` package) and uses them next to the system store, for the update check, DICOMweb nodes, webhooks and DICOM TLS nodes without a CA file of their own. DICOMweb and webhook connections also no longer demand the strict certificate details that older hospital authority certificates lack, like the DICOM TLS ones already did. A private hospital authority still needs the system store or the node's CA certificate file.
- When the update check cannot trust GitHub's certificate (for example behind a proxy that inspects traffic) it now says so, instead of suggesting a setting that does not exist for it.

## 0.21.2

A small release: a button to check for a newer release from the About page.

- **A *Check for updates* button on the About page.** It asks GitHub once, now, even while the daily update check is off (the default), and says whether a newer release exists, with a link to its release notes. The About page also shows what the last check found. Administrators only.

## 0.21.1

A small release: a clearer reason when a TLS node refuses this side's certificate.

- **A TLS node that refuses this side's certificate by closing the connection is now explained.** Some systems drop the alert that says why and just close the connection right after the handshake; the check behind *Test connection* then said only "Association aborted". It now says the node closed the connection during the TLS handshake and that it may have refused this side's certificate. This also fixes a test that failed on the Windows build.

## 0.21.0

This release adds an optional update check.

- **An optional update check.** Configuration > Updates (off by default) looks once a day at GitHub's public release list. A newer release is shown on the About page and as a note in the sidebar, with a link to its release notes. It only tells: nothing is downloaded or installed, and the request carries nothing about this installation. *Check now* asks once even while the daily check is off.

## 0.20.1

A small release: a downloadable report of a node test.

- **A downloadable report of a node test.** Under the result of *Test connection* a *Download a report (.txt)* link saves the node's connection settings and every check with its reason as one text file, for a ticket or a vendor. It holds no patient data, no DICOMweb Authorization header and no TLS file paths.

## 0.20.0

This release adds scheduled health checks of the remote nodes with alerts, and brings DICOMweb to the C-FIND tool and Send Image.

### Node health

- **Scheduled health checks of the remote nodes.** Switch it on under Configuration > Node health: a C-ECHO against every node on a schedule, a status page (Node health) with the last check, answer time, the share of the last day's checks that passed, since when and why, and an alert when a node stops answering or answers again: in the app log, in the audit log (as "Node health") and, with a webhook URL, as a JSON message that Slack, Mattermost and Teams show. A node counts as down only after several failed checks in a row. A node can be left out in its settings. Off by default.

### DICOMweb

- **The C-FIND tool and Send Image follow a node's DICOMweb settings.** On a node set to *Find studies with QIDO-RS* the C-FIND tool and Send Image's study and patient search query over QIDO-RS (the patient list is the distinct patients of the matching studies), and on a node set to *Store images with STOW-RS* Send Image stores its image over STOW-RS. The C-STORE tool and PDF to DICOM remain DIMSE.
- **Dicomtag Analytics names what it did.** Its steps and summary say QIDO-RS, not C-FIND, when the node is queried over DICOMweb.
- The audit entry of a Send Image run says `via=stow-rs` when it stored over DICOMweb.

### Builds

- **The macOS installer test now upgrades over leftovers of an older build.** It plants a stale plug-in and a stray file, installs again, and checks that they are cleared, the service answers and the settings are kept. The upgrade over a clean install did not catch the crash fixed in 0.18.0.

## 0.19.0

This release adds optional DICOM TLS, QIDO-RS paging, and a note in each audit entry of whether a run used DICOMweb or DIMSE.

### DICOM TLS (optional)

- **A remote node can be reached over TLS.** Configuration, Remote nodes, *DICOM TLS (optional)*: *Use TLS* (off by default), *Verify certificate*, *Check host name*, a CA certificate file, and a client certificate and key for a node that wants mutual TLS. Every tool that opens an association to the node follows it, C-GET and Dicom Import included. A node without it is contacted as before.
- **This workstation's listener can use TLS.** Configuration, Local DICOM AE, *DICOM TLS (optional)*. The Worklist and C-STORE share one port, so TLS covers both, and a PACS that does a C-MOVE to this workstation then has to use TLS too. Without a certificate file the app serves its own self-signed certificate (the one for the web pages, downloadable on the Security page). A CA file and *Require a client certificate* turn on mutual TLS. A missing or unusable file stops the listener and says why, instead of falling back to plain DICOM.
- **Failures are explained in plain words**, in Test connection and in the tools: a self-signed or untrusted certificate, an expired one, a certificate for another name, a node that does not speak TLS on that port, a client certificate that is refused or required, a missing file.
- **Certificates made years ago still work.** Python 3.13 and newer refuse a certificate without an Authority Key Identifier, which many PACS and hospital authority certificates lack. That one strict check is relaxed; the chain and the dates are still verified.
- **The file paths stay on the computer.** The settings export leaves out the certificate, key and CA file paths, and an import keeps the ones already there. HL7 is still sent in the clear. Tried against test servers only, not yet against a real PACS.

### DICOMweb

- **QIDO-RS queries fetch every page.** A server answers with at most its own page size, whatever `limit` says, so a long result list used to be cut off without a warning. The query now repeats with `offset` until a page is empty or the tool's own cap is reached. A server that ignores `offset` does not make it loop, and a failing later page reports that the list is incomplete.

### Audit log

- **Each run entry says how the data moved:** `via=dimse`, or the DICOMweb methods the nodes are set up for (`qido-rs`, `wado-rs`, `stow-rs`), limited to the methods that tool can use. It covers the tools, the Router and Dicom Import. Only method names are written, never a URL or the Authorization value.

## 0.18.0

This release adds verification to the Cleaner and the Anonymizer, one audit entry for each run, and DICOMweb: a checks tool, and a DICOMweb URL on saved nodes for WADO-RS retrieve, QIDO-RS queries and STOW-RS stores.

### macOS and Windows builds

- **The macOS service started and stopped again forever** when the program was built on a machine that had the optional `pylibjpeg-libjpeg` decoder installed: pylibjpeg loads its decoder plug-ins by entry point, so the build left the plug-in modules out while keeping their metadata, and the program stopped at start with `No module named 'libjpeg'` (port 8080 never opened). Both builds (macOS and Windows) now bundle the `openjpeg` plug-in, and `libjpeg` when the build machine has it.
- **A macOS upgrade now clears the old program files first.** The package copied the new files over the old ones and removed nothing, so a plug-in left over from an older build could still break the new one. The installer removes `/usr/local/lib/dicommunication/_internal` before copying; settings and data are not touched.
- A timing test for older password hashes no longer times the hash it builds, which made the macOS DMG workflow fail on a slow runner.

### DICOMweb on saved nodes

- **A remote node can have a DICOMweb URL** (Configuration, Remote nodes, *DICOMweb (optional)*), an optional Authorization value and a certificate setting. The URL has no user name, password or query string. The Authorization value is kept in the data folder like the rest of the settings, is never shown again (leave the field empty to keep it, or tick *Remove*), is sent only to that node's URL and is never put in an exported settings file; importing settings keeps the value a node already has. **Test connection** now also runs the DICOMweb checks for such a node, and **DICOMweb checks** has a *Saved node* picker.
- **Retrieve over WADO-RS.** *Retrieve images with* has a fourth choice, *WADO-RS only*. Study, series or single-image retrieves ask `/studies/{uid}[/series/{uid}[/instances/{uid}]]` as `multipart/related`, uncompressed first and as stored if the server cannot transcode, and read the parts as they arrive. Used by every tool that retrieves (Anonymizer, Cleaner, Dicom Send, Tag Editor, Router). It is never part of *Auto*, and it does not need Accept C-STORE.
- **Query over QIDO-RS.** *Find studies with* per node. The Anonymizer, Cleaner (also its read back), Dicom Send, Tag Editor's lookup, Dicomtag Analytics and the Router build the same query as before and send it as QIDO-RS (filled keys become match parameters, empty keys `includefield`). Wildcards and date ranges are passed on as written and matching is the server's. The plain **C-FIND** and **Send Image** tools stay DIMSE, and Dicomtag Analytics still labels its steps C-FIND.
- **Store over STOW-RS.** *Store images with* per node. The Cleaner and Dicom Send, the Router, the Tag Editor's push and Dicom Import send in batches of up to 50 instances (32 MB) to `/studies`; a partly refused batch says how many instances were refused and why. Dicom Import sends one file at a time and does not decompress. The C-STORE, PDF to DICOM, Send Image and seed tools stay DIMSE.
- Tested against small in-process DICOMweb servers, not a real DICOMweb PACS.

### DICOMweb checks

- **New tool: DICOMweb checks** (Dicommunication sidebar, under DIMSE). Give it the base URL of a DICOMweb endpoint and it checks, step by step: that the server answers and its certificate (expiry, or why it is not trusted), **QIDO-RS** studies, series and instances (walking down from the first study), **WADO-RS** metadata and the retrieve of one instance (only the start of it is read, and it must be a DICOM file in `multipart/related`), and, only when you tick *Store a test instance*, **STOW-RS** with one throwaway Secondary Capture (patient ARNPRO^TESTBENCH, the same as the C-STORE test) that is then looked up again with QIDO-RS. The result says what is wrong in plain words: it wants authentication (401/403), the URL redirects, the answer is not DICOM JSON, the certificate is expired. A server without studies passes and skips what needs one.
- The Authorization header is optional, used for that run only, and is not saved, shown or put in the result. Redirects are not followed, so it only ever goes to the host you typed; a user name or password in the URL is refused. Nothing the server returns about a patient is shown or kept. DICOMweb has no standard delete, so the test instance stays on the server. Only a run that stores the test instance is an audit-log run (*Run DICOMweb checks*); the read-only checks are not. No new dependency (plain `urllib`).

### Audit log

- **Each run is now one entry of its own.** Until now the audit log only said that someone sent a request to `/tools/anonymize/run`. A run of the Dicom Anonymizer, Dicom Cleaner, Tag Editor (push and seed), Send DICOM, Send Image to PACS or PDF to DICOM also writes an entry (action *Run …*) with the node, the mode, level, destination and output folder where there are any, the number of items and how many failed, the result (with the names of the failing steps), and a short fingerprint of the selected studies so two entries about the same studies can be matched. Queries are not runs. The entry never holds a patient name, ID, accession number, study UID, series description or the result text. If writing the entry fails, that is logged and the run is not affected. **Dicom Router runs** (scheduled, Start and Run now) write an entry too (*Run Dicom Router*): the rule name, trigger (schedule or manual, with the user and address that pressed the button; scheduled runs are by `(scheduler)`), the source node, destinations, how many studies matched and were new, how many ended up found, retrieved, forwarded or failed, and the result (pass, fail, interrupted or crashed). No patient data, UIDs or error text. **Dicom Import** writes one entry (*Run Dicom Import*) for each send, when it ends: the PACS, how many studies were ticked (with the same short fingerprint), how many files were stored, failed or not sent, whether details or UIDs were changed (counts only, not the values), and the result (pass, fail or stopped). Not the folder path, file names or any patient detail.

### Dicom Cleaner

- **The run now checks its own work.** After blacking out the region, a **Verify** step re-reads the pixel data of every cleaned image and confirms the region is really black (or only holds the label's stamp) and that Burned-In Annotation is NO. An image that fails is not sent and shows as failed. After the C-STORE a **Read back** step asks the destination (a C-FIND at Image level) which of the stored instances it lists, once more after a moment if some are missing, and a run where the PACS accepted images it does not list is a **Fail** that says how many. If the PACS cannot answer that query the step says the storage is not confirmed, which is not a failure. When the cleaned copies go back to the same PACS under new UIDs, an **Originals** note says the originals with the burned-in text are still there.

### Dicom Anonymizer

- **The run now checks its own export.** Before the files are archived, a **Verify** step re-reads every written file and looks for the original patient name (and family name), Patient ID, Other Patient IDs, Accession Number, birth date and every original Study, Series, SOP Instance and Frame of Reference UID, wherever they sit: in sequences, private tags and free text too, not only in the tags the mode changes. A file that still holds one makes the run a **Fail** that names the tag and keyword (never the value) and how many files hold it. In Custom mode what you chose to keep is expected, so it is a note, not a failure. If the originals were flagged as having burned-in annotation, the step says the pixels were not changed and points to the Dicom Cleaner.

## 0.17.5

This release has the changes that 0.17.3 was meant to have. The tags `v0.17.3` and `v0.17.4` were set on the wrong commit and do not contain them; use 0.17.5.

### Changes

- **The Dicom Cleaner's label is drawn smoothly.** The optional text stamped in white on the black box used to be drawn with a small hand-made font: capitals only, blocky and jagged. It is now drawn anti-aliased in normal upper and lower case, with accents, sized to fit the box. A box too small for a legible label still gets no label. If the font cannot be used, the old stroke font is the fallback.
- **The README has a *Known gaps* section** that lists plainly what is not built or not proven yet: no DICOM TLS, unsigned installers, C-GET untested against a PACS that offers it, compressed transfer syntaxes not accepted by the local Storage SCP or on a C-GET association, the 127-context limit on C-GET, unsupported services (Patient Root MOVE and GET, Storage Commitment, MPPS, DICOMweb), HL7 send-only, and no monitoring, alerts or test report.

## 0.17.2

### Changes

- **Help is now the PDF manual.** The built-in HTML Help page is gone: the *Help* button in the top bar opens the PDF manual in a new tab (`/manual.pdf`, for any signed-in user), and old `/help` links redirect to it. The manual ships inside the app (`app/static/manual/`); a build without it redirects to the hosted copy, which needs internet access from the browser (the link sends no referrer). The manual (47 pages) describes 0.17.1, including C-GET, the retrieve method and Test connection. Its screenshots of the remote nodes form and the Anonymizer result are still those of 0.16.
- **About and tool text now describe C-GET.** The manual has the section on retrieving with C-GET or C-MOVE (settings, the difference, the Auto fallback, Test connection), its troubleshooting list covers C-GET, and the Router, Dicom Send, Tag Editor, Analytics and About text no longer say every retrieve is a C-MOVE or that Accept C-STORE is always needed. The README has the same section.

## 0.17.1

### New

- **Test connection for Remote DICOM nodes.** A **Test connection** button on the form (works before you save) and a **Test** link per saved node. It associates with the node and reports C-ECHO, whether Study Root C-FIND is accepted, whether C-GET works (negotiated exactly the way a real retrieve does it), whether the node knows this workstation as a C-MOVE destination (a request for a study that cannot exist, so no patient data is involved) and whether Accept C-STORE is ready here. It ends with what *Retrieve images with* will do for that node, for example *Auto will use C-GET*. Nothing is stored or retrieved.

### Changes

- **The result says which method retrieved the images.** The Anonymizer, Cleaner and Dicom Send now end their summary line with *Retrieved with C-GET.* (or C-MOVE), and when Auto had to fall back it says why (*C-GET did not work (...); fell back to C-MOVE*). The list of selections under Show details names the method per selection. Before, this was only in the folded steps.
- **The log records it too (Logs page).** Each retrieve logs the setting and the order it will try (*setting Auto, will try C-GET then C-MOVE*), a warning when a method did not work and the next one is tried, and how many objects arrived with which method.

## 0.17.0

### New

- **C-GET, with Auto-detect and fallback to C-MOVE.** Until now every retrieve was a C-MOVE to this workstation's own Storage SCP, which needs this AE registered on the PACS and a connection from the PACS back to this computer. Each remote node now has **Retrieve images with** (Configuration, Remote DICOM nodes): **Auto** (the default) tries C-GET first, where the PACS sends the images back on the same connection and nothing has to be registered or opened, and falls back to C-MOVE when the PACS does not support C-GET or answers with an error and sends nothing; it remembers for ten minutes which one worked, so it does not probe again for every selection. **C-GET only** and **C-MOVE only** force one. The form explains the difference in a table. The Anonymizer, Cleaner, Dicom Send, Tag Editor, Dicom Router, the quick viewer and Retrieve report text all use it, and the result says which method delivered. **Accept C-STORE** is now needed only for C-MOVE: Auto and C-GET only no longer stop with "Accept C-STORE is off" (Auto then simply does not fall back to C-MOVE), while C-MOVE only still does. The step in a tool's result that was called *C-MOVE* is now called *Retrieve*. Tested against a pynetdicom C-GET and C-MOVE PACS, not yet against a commercial PACS.
## 0.16.0

### Changes

- **The JPEG decoder with a GPL licence is replaced.** `pylibjpeg-libjpeg` (GPL-3.0) is replaced by `python-gdcm` and Pillow, which have permissive licences. Other software with a GPL or LGPL licence is still part of the installers or the image and is credited with its licence text in `THIRD-PARTY-NOTICES.txt`: PyInstaller's bootloader (GPL-2.0-or-later with an exception that allows this use), BusyBox in the Docker image (GPL-2.0, with the source address) and several LGPL packages such as `py7zr` and the compression libraries it brings. JPEG, JPEG Lossless, JPEG-LS, JPEG 2000 and RLE images decode as before: in a test with 39 compressed images from pydicom, every file that decoded before still decodes, the pixels of lossless formats are identical, and baseline JPEG differs by at most 3 grey levels out of 255, as two lossy decoders do. **One format is lost: 12-bit JPEG Extended** (rare, from some older modalities) is no longer decoded, and the tools that need pixels (the quick viewer, the Cleaner and Dicom Import's decompression) say so. The installers and the image grow by about 50 MB. The Docker image now builds on Python 3.12, like the Windows and macOS installers, because `python-gdcm` and Pillow publish no Linux wheels for Python 3.15 yet.
- **Study dates and times in Dicomtag Analytics read as dates and times too.** In the result table, Copy and the CSV and JSON exports a DICOM date (`20260617`) is shown as `2026-06-17` and a time (`145225`) as `14:52:25` (a fraction only when it is not zero), like the date times of 0.15.11, so Excel reads real dates and times. This covers every date and time column of a result (Study Date, Study Time, Series Date and so on). Only the display changes: the search boxes still take and send `YYYYMMDD`, and the other tools (Cleaner, Anonymizer, Send Image, Tag Editor) are unchanged.

### Fixes

- **Dicom Import says what to try when the PACS refuses with 0xA700.** The result page showed only the status code. Some PACS answer "refused: out of resources" when they already hold an image; the page now says so once, above the list of failures, and points at the *New UIDs* option, which stores the images as a second copy.

- **Dicom Import reads `.ami` files.** Files with the ending `.ami` (a series packed in one file) were ignored by the scan (or, with *Also try headerless files*, read as garbage and left out for lacking UIDs). An `.ami` file packs a whole series: a header (the file size, the number of DICOM files and, per file, its unpacked and stored size) followed by the zlib-packed DICOM files. It is recognised by its content, whatever its name; every DICOM file inside is unpacked in memory, scanned and sent, also from a ZIP or 7z. A file whose header does not add up, or a block that is not DICOM, is left out and counted. Nothing is written to disk and the originals are untouched. (The first version of this fix read only the first DICOM file of each `.ami` file.) The `.ami` layout was worked out from sample files, not from a published specification (we found none).

- **Dicom Import's result names every file that was not delivered.** The failed files were listed by file name only (`FILE6.DCM`), and files that were never tried because the sending stopped (the PACS refused the connection, the connection was lost, or you pressed Stop) were only counted. The result now has a **Failed** table and a **Not sent** table; each row gives the file, which image it is (patient, study description and date, image number) and the reason. Each table lists the first 200 rows, with a note when there are more.

- **Dicom Import no longer ignores `.dcm` files that lack the DICOM marker.** A DICOM file on disk has 128 bytes followed by `DICM`; some exports leave that out, and such files were skipped as "not DICOM" unless *Also try headerless files* was ticked. A file whose name ends in `.dcm`, `.dicom` or `.dic` (also inside a ZIP) is now tried anyway, and imported when it carries the UIDs needed to send it (the same rule as before); other names still need the option. The note about ignored files now says so. **Sending such files works too:** they were listed with the option on but every one failed at the send with *File is missing DICOM File Meta Information header or the 'DICM' prefix*. A file without a header is now read as the bare data set it is, and its transfer syntax (implicit or explicit VR, little or big endian) is taken from how it was written instead of always being assumed implicit. Tested with generated files, not with files from a real export.

## 0.15.11

### Changes

- **Date-time values in Dicomtag Analytics read as dates.** A DICOM date time such as `20260617150738.000000` (the Tamar *Report Final Sign Timestamp*, *Study Creation Date* and *Study Insert Time* columns) is now shown, copied and exported as `2026-06-17 15:07:38`, so Excel opens a CSV with a real date instead of `2.02606E+13`. A fraction is kept only when it is not zero, a UTC offset is appended (`+02:00`), and a partial value shows what it holds (`2026-06-17 15`). Dates (`YYYYMMDD`) and times are unchanged.

- **More Vue PACS (ELSCINT1) study tags in Dicomtag Analytics.** 18 more private Tamar tags can be added as search or return keys in the *Vue PACS · Study* group, taken from a Philips study dump: Image Orientation, Report Pending From / To Status, Report To Be Signed, Translate Flags, Bulk Id, Exe Software Version, Has Contrast, Report Pending Sign Period, Study Report Creation System, Report Final Sign Timestamp, Assignment Rule Persistency, Study Creation Type, Report Study Last Composed By (and its timestamp), Perfusion Timestamp Source, Reports Update Date and Image Type. Like the others they are off by default and the PACS may leave one out; the Grid Token sequences are still not sent. Not tested against a PACS.

## 0.15.10

### New

- **A DICOM Tag Compare page** (`/tools/dicom-compare`, in a new **General** group of the sidebar). Paste the tags of one, two or three DICOM objects (pydicom, DCMTK `dcmdump`, dcm4che, DICOM JSON, CSV/TSV or `Keyword: value` lines) and see which tags match, differ or exist in only one, with standard names, modules and vendor private tag names; structured reports are compared by measurement; scrub and mask the patient identification. **It runs in the browser and keeps nothing**, like the analyzers, and reads text, not DICOM files. The script is developed separately (it began as the tool of pacsadministration.com, same author), and taken in as committed, checksummed files with `tagcompare/vendor.py`; a new release there opens a pull request here, tested by a *Tag Compare check* workflow on Linux and Windows. This release carries version 0.1.0. The viewer role does not get the page (it is a tool page).

### Changes

- **The local listener accepts Philips private SOP Classes.** A Philips PACS offers private SOP Classes under Philips' own UID root, `1.3.46.670589` (for example `1.3.46.670589.2.5.1.1` and `1.3.46.670589.45.1`), when it moves objects here; the listener turned them away, and the retrieve details listed them as refused. It now accepts any class under that root, for the one association that offers it and with the transfer syntaxes the PACS proposes, and stores what arrives in memory like any other object. Everywhere they are shown (the viewer's retrieve details, the incoming associations) they are called **"Philips private SOP Class <UID>"**, so it is clear whose they are. No name is given to a UID: Philips' conformance statements do not always agree on what a private class is called. A private class from any other vendor is still refused. What the quick viewer can show of such an object is unchanged: an image, waveform, PDF or text is drawn, anything else is listed by its attributes.

## 0.15.9

### New

- **A FHIR Analyzer, in a new FHIR menu.** A new page (`/tools/fhir-analyzer`) in its own **FHIR** group of the sidebar. Paste a FHIR resource or Bundle (JSON, or XML which is read as JSON), or load a sample or import a CSV or JSON file, and read it as key facts and a searchable list of the important paths or as a tree with references resolved inside a Bundle; see the checks for required fields, common codes, dates and references; scrub the patient data with an undo; build an OperationOutcome; compare two resources as a path diff; get related resource templates. **It runs in the browser and keeps nothing**, like the HL7 Analyzer. The HL7 Analyzer's *As FHIR* tab now has **Open in FHIR Analyzer**, which hands the converted Bundle over in the same tab through `sessionStorage` (removed when read), and the FHIR page links back to the HL7 Analyzer when an HL7 message is pasted. Same repository, build and checks as the HL7 Analyzer: a committed script built in `hl7-fhir-message-analyzers`. It is a reading and checking aid, not a validator against a FHIR profile or a FHIR server. Not tested against FHIR from a real system.
- **An HL7 Analyzer.** A new page in the HL7 group of the sidebar (`/tools/hl7-analyzer`), next to HL7 send. Paste an HL7 v2 message, or load a sample or import a CSV or JSON file, and read it as a searchable field list or a segment tree; see the checks for structure, required fields and HL7 tables; map it to a FHIR Bundle; scrub the patient data with an undo; build an ACK (AA, AE, AR) and compare two messages or a reply with its original; build ORR and ORU stubs. **It runs in the browser and keeps nothing:** the message is not uploaded, not logged and not saved in the browser (the original's "remember last message" and saved snippets are off). **Open in HL7 send** hands the pasted message, the ACK or a reply to the HL7 send page in the same tab, through `sessionStorage` until the send page has read it. The scripts are built in their own repository, `hl7-fhir-message-analyzers` (they began as the HL7 Analyzer of pacsadministration.com, same author), and taken into Dicommunication as committed, checksummed files, so Dicommunication still needs no Node to run or package; `analyzers/README.md` says how to take a new build, and a test fails when one of those files is edited here instead. The viewer role does not get the page (it is a tool page). Not tested against a real interface engine; the analysis follows the HL7 tables the original carries.

### Changes

- **The analyzer scripts are built in their own repository.** The HL7 and FHIR analyzers' code moved to a separate project, which has its own tests (20, with Node's test runner) and a release workflow. Dicommunication takes a release as six committed files (two scripts, two stylesheets, two page fragments) with `analyzers/vendor.py`, which checks them against the release's checksums and records them in `analyzers/UPSTREAM.json`; a test fails if one of them is edited here instead. A new release of the shared repository opens a pull request here with the new files, an `UPSTREAM.json` update and a CHANGELOG line (`vendor.py --changelog`); an *Analyzers check* workflow tests that pull request on Linux and Windows. Nothing is merged automatically. The pages now tell the scripts where their neighbours are in `data-az-*` attributes on a wrapper element, instead of in the markup. This release carries version 0.1.1 of them. Nothing changes for the user; the scripts are 3 to 4 KB larger (they carry the option plumbing) and still keep nothing in the browser and make no requests.

### Fixes

- **The Docker image builds again.** It stopped at `No such file or directory: 'gcc'`: py7zr (7z import, since 0.15.1) needs inflate64, pybcj and pyppmd, which have no prebuilt wheel for the newest Python yet, and the slim image has no compiler. The Dockerfile now builds the wheels in a first stage on the full Python image (which has a compiler) and installs them in the slim image, without apt-get and without leaving a compiler or the wheels in the final image. The last image that built was from before 0.15.1.
- **A test that probes the HTTPS server could fail once on a slow Windows runner** and stop the MSI build before the installer was made. It now tries a few times.

## 0.15.8

### New

- **Dicomtag Analytics: move the result columns, and the View button is first.** Drag a column header (or press Alt+Left / Alt+Right on it) to put a column where you want it. The order is kept in this browser, applies to every later result with those columns, and the exports (copy, CSV, JSON, and the column choice in the export window) follow it. **Reset column order** puts them back. The quick viewer's **View** button is now always the leftmost column, cannot be moved, and is a small ribcage icon (with a tooltip and a screen reader label) instead of the word.
- **A quick viewer in Dicomtag Analytics.** Study and Series results get a **View** column. It opens a window with the study's series on the left and the images of one series on the right; the first image series is loaded, and clicking another series loads that one. Scroll, use the arrow keys (PageUp/PageDown skip ten, Home/End jump) or drag the slider, and tick **Stretch contrast** when the image's own window looks wrong. Patient name, ID and accession are hidden until you press **Show patient details**. It is a quick look and not a diagnostic viewer: no measurements, annotations or zoom, images scaled to at most 768 px, and a series of more than 600 images is not opened. The images are fetched with a C-MOVE to this computer (the same requirements as retrieving SR reports) and held in memory only, for at most 10 minutes, until the window closes or until newer series push them out (four are kept); nothing is written to disk or logged. An SR series is shown as text and an ECG series is drawn as stacked leads on one common scale. An encapsulated PDF series (such as an OT series holding a report) is shown in the browser's own PDF viewer, with an *Open in a new tab* link; that one response alone relaxes the app's "never framed" headers, to this origin (`X-Frame-Options: SAMEORIGIN`, `frame-ancestors 'self'`), and every other page keeps them. An object with no picture, waveform, report or PDF (Raw Data Storage, a private object, a CDA document) shows what it holds: its large values are sniffed, a PDF, PNG or JPEG inside is shown (a PDF is found wherever it sits, also with a missing or wrong MIME type or stored as base64 text), XML or text is read, anything else is counted by size, and a collapsed list gives every attribute with tag, name, VR, size and value, without the values of attributes that identify a person. The text of a private value or a PDF can still name the patient, and the window says so. A vendor's own binary format is only counted, not decoded. **Retrieve details** under each series (open by itself when something fails) show the associations, the C-MOVE answer with its status and sub-operation counts, the associations the PACS made back to this computer (which SOP Classes were accepted or turned away) and what arrived. The classes the PACS offers that this computer does not accept are shown as "Not needed", not as errors, when what you asked for arrived in full (a PACS offers every class it can send); they are red only when the retrieve fell short. Multi-frame images show one page per frame, and a MONOCHROME1 image is shown the right way round. The image preview also applies a CT's rescale before its window now, so a CT in the Dicom Cleaner region picker is no longer windowed wrongly.
- **The status dashboard says which exams were already in an earlier check.** A query rule finds the same exams again at every check, and a tile only gave the total. Each run now records how many of its matches were already in the results of an earlier check. A tile shows "1 new · 3 already in an earlier check", and for a rule with a status key how many of each status are new ("All new", or "1 new, the rest already in an earlier check"); a run's own page says "4 matched · 1 new · 3 already in an earlier check". Older history entries have no such counts, so their tiles say nothing instead of calling everything new. Only counts are kept.
- **A Router rule can export one JSON file per rule.** A new *File layout* setting under "Export matches to a file" chooses between the existing file per day and *One file per rule (cumulative)*: a single `<rule-name>.json` that every run updates. A study is listed once, with `first_seen`, `last_seen` and its latest status; at most 5000 studies are kept, the oldest dropping out. The file is written atomically and still holds no Patient Name or Patient ID. Existing rules keep the file per day.

### Security

- **Passwords are hashed with Argon2id.** The OWASP first choice (and the winner of the Password Hashing Competition, RFC 9106) in place of scrypt: 128 MiB of memory, 2 passes, 1 lane, about 0.3 s per check, a random salt each, stored in the standard `$argon2id$v=19$m=131072,t=2,p=1$…` form. OWASP's minimum is 19 MiB, so guessing a stolen hash is far more expensive than with the earlier scrypt setting (32 MiB, about 90 ms). An account with an scrypt hash is still accepted and is re-hashed with Argon2id the first time its owner signs in; until then it is made to answer as slowly as the others (and an unknown or disabled username too), so the answer time does not show which usernames exist. At most four checks run at once (about 512 MiB at the most), and a check runs in a worker thread, so a sign-in no longer stops the app from answering other requests while it hashes. A sign-in now takes about 0.3 s instead of a tenth of a second. This adds the `argon2-cffi` package (a small compiled library; the installers and the image bundle it).

### Fixes

- **A PACS could not move an ECG (or a PDF, or a visible light image) to this computer.** The local Storage SCP accepted only structured reports and the usual image classes (36 in all), so for anything else the PACS's own C-STORE to this computer was refused and the C-MOVE failed, in one case with the vendor status `0xC100`. It now accepts every storage SOP Class pynetdicom or the DICOM dictionary knows (204, including waveforms, encapsulated PDF, visible light, radiotherapy and the newer Breast Projection X-Ray classes, which a mammography system sends). Not accepted: Storage Commitment and the Media Storage Directory (not C-STOREs), and private classes such as Philips' `1.3.46.670589.*`. This affects every retrieve in the app: the quick viewer, SR report retrieve, Dicom Cleaner, Anonymizer, Tag Editor, Dicom Send and Dicom Router. Not confirmed against the PACS that gave `0xC100`: a test shows the old list refusing an ECG, but the real PACS may have another cause too, and the new retrieve details will show it.
- **A series level Router rule handled the same series again at every check.** The check for an exam that was seen before compared its study UID with a list that holds series UIDs for a series level rule, so nothing was ever recognised: each check took every series as new, and a rule with destinations retrieved and forwarded them again each time. A series is now recognised, an exam counts as seen when all of its series were handled, and a series added later to a seen exam is new.
- **Signing in as an unknown username took 8 times less time than as a known one.** The check that is meant to make both answer equally fast used a cheaper hash than a real password, so the answer time showed whether a username exists. It now has the same cost as a real check (about 0.3 s with Argon2id), and a test pins it.

### Changes

- **Dependencies raised to their current versions:** uvicorn 0.55, argon2-cffi 25.1, py7zr 1.1.4, httpx 0.29 (tests only) and, on macOS, pyobjc 13.1. The weekly dependency check ran the whole test suite and the security audit against them. uvicorn 0.55 no longer supports Python 3.10 (we build on 3.12 and the Docker image uses 3.15) and logs request paths as the client sent them.
- **No more NuGet package.** The Windows MSI workflow no longer wraps the installer as a `dicommunication.msi` NuGet package, pushes it to GitHub Packages or attaches a `.nupkg` to the release, and the `nuget_from_release` option is gone (the workflow has no inputs now, and no longer asks for the `packages: write` permission). Installing from that feed needed a personal access token, so the GitHub Release was always the way to download it. The MSI itself is unchanged. Package versions already on GitHub Packages stay until they are deleted in the repository's Packages settings.
- **Dicom Send says that the receiving archive must know the calling AE.** A note in step 1 (under Send to) and one in step 4 say that the calling AE Title chosen under *Present as* must be registered as a known AE on the *Send to* archive, with this computer's address and port, and be allowed to store; otherwise the send fails. When the archive refuses the association, the result now names the archive and the AE Title to register.

## 0.15.7

### New

- **Dicom Send: Find studies is the Dicomtag Analytics query form, at Study level.** The same Return / Field / Match value table, Study Date period menu, shortcuts, *More filters* (Study Description, Referring Physician and the other study keys, the Vue private ones such as Study Body Part, Patient Class and Study Reason) and *Add other DICOM tags*, without the Series and Image levels. The list shows the columns you tick as *Return*. A text value is now checked before it is sent: a backslash, line breaks, a value longer than the field allows, or a character outside Latin-1 is refused with the field's name, `%` works as `*`, and a value outside plain ASCII declares the Latin-1 character set in the query.
- **Dicom Anonymizer and Dicom Cleaner: more Find studies filters.** Study Description is a normal field, and *More filters* holds Referring Physician, Study Body Part, Patient Class and Study Reason (the last three are Vue private tags, so another PACS ignores them). None of them is a column of the list. They are checked the same way.

## 0.15.6

### New

- **Dicom Send: send individual studies from one archive to another.** A new product (its own tab, between Dicom Router and Dicom Cleaner) that is the one-off form of a Router rule that forwards. Four steps: **1. Choose the archives** (Send from, Present as, Send to: registered nodes only, and the destination must differ from the source), **2. Find studies** (Study-level C-FIND), **3. Choose studies** (at Study, Series or Image level) and **4. Send**. Each checked selection is C-MOVEd to this workstation and C-STOREd to the destination with its original UIDs, so the destination gets an identical copy. A browser prompt names both archives. Nothing is edited on the way, saved or kept. Like the Cleaner, it needs Accept C-STORE on and handles up to 200 selections per run, and it reports every selection that came back empty. Operators can use it, like the other tools.

## 0.15.5

### New

- **Dicom Router: watch a folder for DICOM files.** A new rule **Kind**, *Watch a folder for DICOM files*, next to *Watch a folder for PDFs*. Each item directly in the folder is one unit: a loose DICOM file, a sub-folder (a study, with sub-folders in it), or a `.zip` / `.7z` file. Items still being copied in (changed in the last 30 seconds) wait. The settled items are sent in one association with the Dicom Import engine, and an item whose images were all stored moves, as a whole, into a `Sent` sub-folder. An item the PACS does not fully take stays and is sent again next run; an item with no DICOM in it is left alone. It uses the same schedule, Start / Pause / Stop, Run now and status dashboard as other rules, counted in items. A 7z is unpacked to `router_tmp` in the data folder for the run only. No file or folder names are stored. Nothing is edited on the way; use Dicom Import for that.

## 0.15.3

### Changes

- **The example values in the Tag Editor no longer look like real data.** The grey hint in Accession Number was a 10-digit number and the one in Last Composed By looked like a user id; they now read `ACC1` and `user@site`, and the Tag Editor screenshots are retaken. The Name hint on the Remote nodes page no longer says "PACS production". The rest of the app was checked for placeholders, default values and sample data that look like production values; the other hints are generic (`DOE^JANE`, `ACC1`, `CT`).
- **The macOS DMG is no longer built automatically when a version tag is pushed.** Start **Actions → macOS DMG → Run workflow** yourself, like the Windows MSI: run it on the `v*` tag to attach the DMG to that release, or on a branch for a test build.

## 0.15.2

### New

- **Present as can be a typed AE Title.** Every **Present as** dropdown (Worklist, Testbench, Dicomtag Analytics, Anonymizer, Cleaner, Import, Send Image, Tag Editor, the DIMSE tools and the Dicom Router PDF rule) has a last choice, **Type an AE Title…**, with a box for any calling AE Title (up to 16 printable characters, no backslash). You no longer have to save a virtual AE under Configuration first. Only the calling AE Title changes: a typed title has no station or modality defaults. The PACS must still allow the title. An operator can use it too, so anyone who may run the tools can present as any AE Title (see SECURITY.md). A typed title is kept with a saved query or Router rule, and in the settings export.

## 0.15.1

### New

- **Dicom Import can scan and send `.zip` and `.7z` files.** Type the path of a folder or of a `.zip` or `.7z` file, or use the new **Archive…** button next to **Folder…**. The folder path box is longer. A folder may contain ZIPs, which are scanned together with its loose DICOM files, and the same patient, study and edit steps apply. A ZIP is read in place: nothing is unpacked to disk, so no copy of the images is left behind. A file name that would point outside the ZIP, a password-protected file, a ZIP inside a ZIP and a single file over 1 GB inside a ZIP are left out, and the scan lists how many. A DICOMDIR inside a ZIP is not cross-checked (its files are read directly). A `.7z` cannot be read file by file, so it is unpacked to a temporary folder (`import_tmp` in the data folder) that is deleted when you start over, after 30 minutes idle, and when the app starts; one that would unpack to more than 8 GB, or has no room on the disk, is left out, and links inside a 7z are never followed. RAR and tar are not read. This adds the `py7zr` package.

## 0.15.0

### New

- **Stop listening / Start listening.** A button on the Dashboard (next to the listen address) and on the Local DICOM AE page frees this workstation's DICOM port at once, so another program such as a viewer can use it, and takes it back when you start listening again. It only pauses the listener: the MWL SCP and C-STORE settings stay as they are, a pause survives a restart of the service and saving the form, and the pages say "Paused" instead of "Not listening". The paused state is not part of exported settings and an import does not change it. The button is only shown when something is switched on to listen.

### Fixes

- **macOS: changing the port or upgrading could leave the service stopped.** `launchctl bootout` returns while the old job is still shutting down, so the immediate `bootstrap` failed with "Input/output error". The macOS service now waits (up to 20 seconds) until launchd has forgotten the job, then starts it, retrying up to five times. The macOS smoke test now changes the port right after installing.

## 0.14.1

### New

- **Dicom Router: watch a folder for PDFs.** A route rule now has a **Kind**: *Query a PACS for new studies* (as before) or *Watch a folder for PDFs*. A PDF rule looks in one folder on each run, wraps every new PDF as Encapsulated PDF Storage (the same engine and the same patient, accession, study description, title and modality choices as PDF to DICOM) and sends it to the node you pick. A sent file moves to a `Sent` subfolder; a file that is not a PDF moves to `Failed`; a PDF the PACS refuses or that cannot be reached stays where it is and is tried again next run. Only the top of the folder is read, hidden files are ignored, and a file still being written (changed in the last 10 seconds) waits for the next run. It uses the same Start, Pause, Stop, Run now and schedule as other rules, and shows on the status dashboard as Sent / Failed PDF counts with a chart per status. File names and patient data are never stored: only counts are.
- **Dicom Router PDF rules can read the patient and study from the file name.** A new **File name pattern** such as `{PatientID}_{PatientName}_{Accession}` reads `1001_DOE^JANE_ACC7.pdf` as Patient ID 1001, Patient Name DOE^JANE and Accession ACC7. The tokens are `{PatientID}`, `{PatientName}`, `{Accession}`, `{Description}`, `{Title}` and `{*}` (ignore this part). What the name gives replaces the Patient, Accession, Description and Title settings for that file; anything it does not give falls back to those settings. A file whose name does not fit goes to `Failed` and is not sent, rather than to a made-up patient. Each such file is sent on its own association.

### Changes

- **The word "headless" is gone.** The Windows installer is now `dicommunication-<version>-win64.msi` (it was `dicommunication-headless-<version>-win64.msi`), its name in Windows' list of apps is "Arnout.pro Dicommunication Tool", and the README, Help and SECURITY.md say "Windows service". Nothing else changes: it is the same program and the same installer identity, so installing over an older version still upgrades it and keeps your settings.

### Fixes

- **Fixed: "Run C-ECHO" did nothing with a saved node.** The page keeps the boxes for typing a node's details (AE Title, Host) hidden while "Saved node" is chosen, but the Host box stayed marked as required. A required box that is hidden can never be filled in, so the browser refused to send the form and gave no sign. The switch now turns "required" on and off for both boxes.
- **A required dropdown with nothing chosen now says so.** The page's dropdowns hide the browser's own select, so a missing choice (for example no remote node) could make the button seem dead. The dropdown now gets a red edge and the words "Choose one".
- On the C-ECHO page the first row is now called "Connect to" (Saved node / Enter details manually), so it no longer repeats "Remote node".

## 0.14.0

### Searching with wildcards

- **`%123%` finds every Patient ID that contains 123**, as in Vue's own search boxes. A `%` in a text match value is sent to the PACS as the DICOM wildcard `*` (DICOM does not know `%`, and a `%` sent as it is would only match a literal `%`). `*` and `?` work as before. This applies to every text field (Patient ID, Patient Name, Accession Number, descriptions and so on, not to dates, times and UIDs) and to everything that builds its query the same way: Dicomtag Analytics, saved queries, Router rules, and the "Find studies" step of the Anonymizer and Cleaner. The Patient ID box says so in its tooltip.

### PDF to DICOM and Dicom Import: the folder button

- **Same behaviour as the Dicom Anonymizer's Browse button.** In the service editions (no desktop) the "…" button is greyed and a line says there is no folder dialog and to type the path; before, PDF to DICOM left the button active and it just seemed to do nothing. When the dialog fails, the page now says why (cancelled or no dialog, your account may not use it, or the server's reason) in the same words on all three pages. The PDF page also puts the message in as text, not as HTML.

### Dicom Cleaner

- **Fixed: selected series could be silently left uncleaned.** The Cleaner used the same retrieve as the Anonymizer did, one connection for every selection, so a PACS that closed it left the rest of the study untouched, and the run still said "Redacted and sent". That matters more here, because the cleaned images are written back to a PACS and the original may still hold the burned-in text. Now the retrieve is shared with the Anonymizer: it reconnects once when the PACS drops the connection, the C-MOVE step lists every series (or image) with how many images came back, and anything missing or not redacted makes the run a **Fail** that says what was sent and what was not.

### Dicom Anonymizer

- **Fixed: selected series could be silently missing from the export.** Someone selected four series and got two. The retrieve used one connection for every selection, so when the PACS closed it (some allow only a few moves per connection, or drop it on an error) everything after that was lost, and the result still said "Anonymized and exported". Now:
  - a selection that gets nothing because the connection closed is retried once on a new connection, and the next selections carry on on the new one;
  - the result lists every selection with how many images came back, and a selection that returned nothing is named with the reason (for example `601 · TLC Inspiratory 0,5 (C-MOVE status 0xC000)`);
  - if anything is missing, or some images could not be anonymized, the result is a **Fail** that says what was exported and what was not, instead of a plain success.
  The Dicom Cleaner had its own copy of the same retrieve and is fixed the same way (below).

- **Study folders can be named by the study description** too: a *Study folder name* choice next to the series one (*Study UID*, the default, or *Study description*, for example `CT Thorax 2026`). Same rules as for series: taken from the original study (works in every mode), characters Windows does not allow become `_`, a study without a description keeps its UID, and two studies with the same name get the end of the UID added. Both name choices are hidden when you pick "All files in one folder". With both on, a file lands in `CT Thorax 2026/TLC Inspiratory 0,6/`.
- **Series folders can be named by the series description.** A new choice in the Export step, *Series folder name*, shown when the layout is "Subfolder per series": *Number and modality* (the default, `series-2-CT`) or *Series description* (for example `TLC Inspiratory 0,6`). The description is taken from the original series, so it works in every anonymization mode, including those that remove it from the files. Characters Windows does not allow in a folder name become `_`, a name is cut at 80 characters, a series without a description falls back to number and modality, and two series with the same name get the series number (or the UID tail) added. Note that the description is not anonymized and can contain identifying text, which is why the default stays number and modality.

- **Fixed: the Browse button did nothing in the service editions.** The folder dialog opens on the computer that runs the app. The Windows service (and the macOS launchd service) has no desktop, so the dialog could never appear and the button just seemed dead. The services now report "no folder dialog" (the button is greyed and a line says to type the path), and when a dialog fails or is cancelled the page says so instead of staying silent. This applies to the other folder buttons too (PDF to DICOM, Dicom Import).
- The Output folder has a tooltip: it is a folder on the computer the app runs on, and the app's own account must be allowed to write there.

- **See and pick the series.** Under each study in step 2 there is now "Show series". It lists that study's series (number, modality, description, images), all ticked; untick what to leave out and only the ticked series are retrieved and anonymized, one C-MOVE per series. A study whose series were never opened is handled as before (Study level moves the whole study; Series and Image take every series or image).
- **Folder layout.** A new choice in the Export step: *Subfolder per series* (the default: a folder per study with a folder per series inside, as before) or *All files in one folder* (every image file directly in the export folder). Series folders are now named `series-3-CT` (series number and modality, neither of which identifies a patient; the Series UID tail is added when a number is missing or two series would share a name) instead of the long UID. File and study folder names still come from the anonymized UIDs only, never the original ones.

### Dicomtag Analytics

- **Remote and Present as** are now two rows in the same label column as Report text and Level, instead of two boxes side by side. The old two-column setup styles are removed. Field names and the query are unchanged.

### Documentation

- **The rest of the Help page is up to date.** Local DICOM AE now says what "Accept C-STORE" is for (it receives the images that the Anonymizer, Cleaner, Router and Tag Editor retrieve, not only Structured Reports) and uses the form's own field names; Present as is listed for every page that has it; the Testbench, C-ECHO, Send Image and HL7 send sections use the current labels and tooltips. The About page no longer says the app opens in a native window, or that imaging series cannot be retrieved. The Local AE checkbox is now called "Accept C-STORE" (it was "Accept SR C-STORE") with a tooltip that says the same.

- **The in-app Help page matches the README and the current look.** The user interface section describes the sidebar tool switcher, Configuration at the bottom of the left menu and the flat forms with tooltips, not tabs and a gear in the top bar. Updated or added: the dashboard, the Configuration pages, Dicomtag Analytics (the table, the period menu, the Modalities dropdown and wildcards including `%`), the Anonymizer (series picker, folder layout and naming, what the result reports), the Router form, the Cleaner result, the folder buttons in the service editions, a new Status dashboard section with the charts, the data files and folders, the API (the dead `/docs` link is gone, the dashboard endpoints are listed) and new Troubleshooting rows.

- **README rewritten for the current version.** The ten "What's new" sections for 0.4 to 0.10 are replaced by one for 0.14 plus a short list of earlier highlights (the full history stays here). New or corrected text: what the six products are, the three ways to run it, Configuration at the bottom of the left menu with its pages (Users, Security, Audit log, Import / export), the Analytics table and wildcard searching, the Anonymizer's series picker, folder layout and what its result reports, the Cleaner's result, Dicom Import, the status dashboard and its charts, the files in the data folder, the API and sign-in, Security and new Troubleshooting rows. It no longer says the Router or Cleaner cannot retrieve imaging series. Screenshots are left out until they are retaken for the new look.

- **README and Help no longer say the app has no login.** They now say what is true since 0.11: on one computer with no account it opens without a login; once an account exists, or the app can be reached from another computer, sign-in (and HTTPS) is on. This covers the Docker instructions and troubleshooting row, the PDF to DICOM folder note, the "does not" list, and the Help text about the JSON API (it follows the same sign-in and roles; there are no API keys). The About page was corrected earlier.

### Dropdown lists

- **Fixed: a dropdown list was cut off at the bottom of the Analytics query box** (seen on the "Type" menu of a private tag). Lists are now compact flat rows (23px instead of 33px), no taller than half the window with a scrollbar when long, and open upwards when there is no room below. The Analytics query box no longer clips what hangs below it.

### The remaining pages

- **Testbench and the generic tool pages** (Network PING, C-ECHO, C-STORE, C-FIND, MWL C-FIND) use the field rows. C-ECHO's "Saved node / Enter details manually" is plain radios, and the show/hide of the C-FIND and MWL fields works as before.
- **Dicom Import:** the folder step is one row with a tooltip; in the review step each patient is a heading with a folded "Change patient details", and each study has "Send this study" with a folded "Change study details" (they open by themselves when a value needs a correction). "New UIDs" and "Decompress" are single rows with tooltips.
- **Logs settings** are three rows. **Results** (Pass/Fail after a tool runs) no longer sit in a green or red tinted box; the badge says it. **Sign-in and Setup** use the same label-beside-box layout and the smaller title.

### Status dashboard (/lite)

- **History charts.** Each tile now has a bar chart of exams per day for the last 7, 14 or 30 days (buttons in the header; the choice is remembered in the browser). A rule without a status key has one chart. A rule with a status key gets one chart per status value (for example PENDING FINAL on its own), each with its own scale and colour. The day is the exam's study date, so it also works for rules that look back several days. A dashed mark means the rule had no check for that day, which is not the same as zero. Hover a bar for the exact numbers.
- **Where the numbers come from.** Every finished check now also records how many studies it saw per study date (and per status). The latest count for each day is kept in a new `route_daily.json` next to the run history. It holds counts only, no patient data, and it is kept past the 500-run limit (at a 15-minute interval that limit is only about five days). It follows the "Delete run history after" setting under Security, and a deleted rule takes its days with it.
- **No coloured borders.** The red or green bar under the header and the coloured edge on each tile are gone, and so are the outlines and divider lines. A small coloured square in front of each rule name (green ok, red failing, grey no recent data) and the coloured summary text in the header say the same thing.
- **History starts now.** There is no way to rebuild days from before this version. A rule that looks back several days fills its chart at the first check; a "today" rule builds one bar per day from now on.

### Look and feel (a flat, dense style)

Users said the interface looked machine-made: rounded corners, pill shapes and large text. This is the first step of a redesign, and it changes the look only, not what anything does. The sidebar stays.

- **Square corners and thin lines everywhere.** Buttons, fields, panels, tables, tabs, badges and the step numbers are square, with 1px borders. Pills, round chips and round dots are gone, and so are the blur, the glow and the pulsing animation.
- **Smaller text.** The working size is 13px (it was 16px), labels are 12px and page titles 18px (they were 28px). Tables, fields and buttons are tighter.
- **The system font** (Segoe UI on Windows, San Francisco on a Mac) instead of a bundled web font. Nothing is downloaded and the font files are removed from the program.
- **A plain blue on neutral greys** instead of indigo and lavender tints on navy. The light theme is white panels on a light grey page; the dark theme is charcoal. The Professional (amber) theme keeps its colours and gets the same shapes.
- **No icon tile next to page titles, no striped table rows**, and the table header is a plain grey bar. Empty states are left-aligned.
- **The sidebar is a tree**, like a file explorer: 22px rows, a hollow triangle in front of a closed folder and a solid one when it is open, no guide lines or pills, deeper levels indented, and a solid blue row across the full width for the selected page. The layout and the entries are unchanged.
- **A new field system, first on Local DICOM AE and Remote nodes.** The label is on the left and the control beside it, aligned in columns (two columns on a wide screen, one on a narrow one). Each box is as wide as what goes in it: a port number gets a short box, an AE Title a medium one, a hostname a long one, where before every box stretched across the page. The grey explanation under each field is now a small `?` that shows the text on hover or keyboard focus, and units (seconds, bytes) sit after the box. "Advanced settings" is a plain line with a triangle instead of a grey box, and an empty state is plain text instead of a box inside a box. Every panel title now has a thin line under it. The other pages keep their old layout until they are converted, one at a time.
- **Fixed:** every page asked the browser for a font file that was removed in this version, which made a failed request on each page load.
- **Dicomtag Analytics, rebuilt as a table with menus.** The page showed 56 controls at once. Now it is one flat table (Return · Field · Match value) with thin row lines, and the clutter is gone:
  - **Study Date** has a *Period* menu (Any date, Today, Yesterday, Last 7 days, Last 30 days, This month, Date range…) instead of six buttons plus two date pickers; the two date boxes appear only for a custom range, and the resolved range stays visible in the value box. A saved query keeps its relative period ("Last 7 days") as before.
  - **Modalities** is a dropdown checklist (13 codes, three columns) showing the current choice, instead of a row of chips and a "+7 more" button; the value box beside it still takes any code.
  - **Shortcuts** is one menu (Usual columns, All columns, SR series, Clear filter values) instead of four buttons.
  - **Level** is plain radio buttons instead of a segmented block; *Report text* and *Also search series* are plain rows, and the long "Why?" paragraph is a `?` tooltip.
  - **More filters** and **Add other DICOM tags** are flat lines with a triangle instead of boxes; the keys inside are the same table rows.
  - Nothing changed in what the query sends: the same fields, the same hooks, the same saved queries.
- **PDF to DICOM on the new field system, with a Generate menu.** The same flat layout, labels on the left, boxes sized to their content, explanations in `?` tooltips, and the page is about half as tall. Every "Generate" checkbox (Patient Name, Patient ID, Accession Number, Study Description, Document Title) is now a small menu beside its field, *Type a value* or *Generate*. The real checkboxes stay in the form, hidden, so the server and the page's own logic read and write the same flags as before: "One patient per PDF" still turns name and ID to Generate and greys their menus, and a generated field is still disabled with a note of what it will get. The four source choices are plain radio buttons with one line of help for the chosen one.
- **HL7 send on the new field system.** Destination is four short rows (Send to, Host, Port, Framing), the Save-as row sits under the message, and the explanations that were grey text under each option are `?` tooltips. The four rewrite options keep their folded "Fields rewritten on send" list but are tighter: the choice menus sit inline under their checkbox, and Details stay collapsed. Segments/Raw is a solid-colour toggle. Field names and the editor are unchanged, so saved messages and sends behave as before.
- **Route rule form on the new field system.** Name, Source PACS, Modality, Query level, Study date and Number of days are short rows with `?` tooltips instead of hint text; Schedule, Forwarding and Export stay as folded sections with the same layout inside. Show/hide of the Station Name, interval and daily fields works as before, and saved queries load the same way.
- **Dicom Anonymizer on the new field system** (and the shared "Find studies" step, so Dicom Cleaner gets the same query form). Remote node, Present as, Study Date, Patient ID and Accession Number are short rows with `?` tooltips; Modalities is one small menu that shows what is ticked ("CT, MR" or "Any") instead of a row of 13 buttons. The mode and level choices are plain radio buttons with the chosen mode explained in one line, and Output folder / Archive are rows in the Export step. Field names are unchanged.
- **Dicom Cleaner on the new field system.** The redact region is four short number rows (X, Y, Width, Height, in px) plus an optional Label; the long explanation became tooltips and one short note. "Send back as" is two plain radio buttons with the chosen option explained, "New Series UID" is a single checkbox row, and "Send to" a row. The region picker and the field ids it drives are unchanged. The old `.region-grid` and `.cleaner-label-field` styles are removed.
- **Send Image to PACS on the new field system.** "Find the study by" (Study / Patient / Details typed by hand) is one row of plain radios with the long explanation in its tooltip, and only the matching fields show. Step 3 (Describe the image) is six short rows; the "falls back to the study" hints are tooltips. Field names and the hide/show behaviour are unchanged.
- **Tag Editor on the new field system.** Connect, Find the study and Push are short rows with tooltips; Find Study Instance UID sits under its two fields and fills the UID row. The three notes about what Push changes stay visible on purpose, since Push writes to a real PACS. The practice section stays folded.
- **Config pages on the new field system:** Virtual AEs, Security (retention in minutes and days with units, the folder list as one row), Users (Add a user), Audit log filter and Your account. Hints are tooltips; the sign-in/HTTPS status text and the audit table are unchanged. Sign-in and Setup pages keep their stacked layout.
- **Configured nodes overview:** the three summary cards are replaced by one line (workstation AE, number of virtual AEs, number of remote nodes). The three tables below already list everything.
- **Dashboard:** the three cards (workstation, remote nodes, next step) are one Status panel of label/value rows, with the same facts and buttons: C-STORE and Worklist state, node counts with C-ECHO all nodes, and the next step. The node table and recent results below are unchanged.
- **Worklist, C-ECHO board and About:** the summary cards are one line each, the two Worklist forms use the field rows, and the About page no longer says the web UI has no login (it signs in once an account exists or other computers can reach it) or that DICOM TLS is simply "not spoken" without saying the PACS traffic is unencrypted.
- **Flat content area and Configuration in the sidebar.** The area where data is shown is one flat surface in every theme (white in Light mode), with no grey behind the panels. The Configuration button moved from the top bar to the bottom of the left menu, above the version line, still for administrators only; it is highlighted while you are on a Configuration page.

## 0.13.2

### Fixes

- **HTTPS could not start on a computer with a long name.** The certificate's Common Name was the computer's host name, and X.509 allows at most 64 characters, so a name of 65 or more characters (the macOS build runner's is 67) made the certificate, and so the network option, fail with an error. The Common Name is now the first name that fits (it is only a label; browsers check the full list of names in the certificate), and a name that is not a valid DNS name is left out.
- **Looking up this computer's own names can no longer hang start-up.** The full computer name and its addresses come from DNS, which on a machine whose name does not resolve can block for many seconds with no timeout. Each lookup now gives up after 3 seconds and the app carries on with `localhost` and the plain host name. Used for the certificate and for the allowed host names.
- Tests: a session test used real sleeps and could fail on a slow machine (it now uses a fake clock), and two service-setup tests assumed the Windows path and failed on a Mac.
- The macOS DMG for v0.13.1 was not built because its test step failed on these points; use 0.13.2.

## 0.13.1

### PDF to DICOM

- **Choose the Modality the PDF is stored with.** A new field in step 3, *Stored as (Modality)*, sets the Modality tag of the Encapsulated PDF: `DOC` (the default, as before), `SR` or `OT` from the list, or any other valid code (capital letters, digits, spaces or underscores, up to 16). It helps with a PACS that files or lists documents by modality, for example one that only shows `SR` in a report list. An invalid code is refused with a message before anything is built or sent, and what you chose stays in the form. The result shows the modality used.
- The object is still an Encapsulated PDF. Storing the PDF's text as a real Structured Report, or its pages as images, was considered and not built.

## 0.13.0

### macOS

- **The macOS download now behaves like the Windows headless installer.** `dicommunication-<version>-macos-arm64.dmg` holds `Dicommunication.pkg`, which installs the program and a launchd service that starts with the Mac, needs nobody logged in, has no window and is opened in the browser. Sign-in is always on. It runs as its own hidden account `_dicommunication` and keeps its data in `/Library/Application Support/Dicommunication` (owner only). The first visit to `http://localhost:8080/` goes to Setup.
- **`sudo dicommunication service ...`**: `status`, `network on|off` (HTTPS and listening on the network, with the macOS firewall exception), `port N`, `create-admin NAME` (asks for the password, or `--password-file`) and `uninstall` (keeps the data unless you say otherwise or pass `--delete-data`). Settings are kept across upgrades. For an unattended install, pre-create `service.json` (see the README).
- The old drag-to-Applications app (up to 0.12) is removed by the installer and its settings in `~/.dicommunication` are not carried over: export them first (Configuration > Import / export).
- The macOS build no longer bundles the desktop-window libraries. The macOS CI job now installs the package on the runner and checks the service end to end (setup page, sign-in, upgrade, uninstall); the DMG is uploaded before that test, so a failing test does not lose it.
- Not the same as Windows: the macOS firewall exception cannot be limited to the local subnet. The Windows installer's licence text no longer says the UI has no login.
- This could not be run on a real Mac while it was written: the Python side and the package layout are covered by tests on Linux, and the macOS CI job is the first real install.

## 0.12.0

### Windows

- **The desktop MSI is no longer built.** There is one Windows installer, `dicommunication-headless-<version>-win64.msi`, which installs the program as a Windows service (opened in the browser, sign-in always on). It keeps the upgrade code of the old desktop installer, so installing it over a desktop install replaces that install. The desktop data in `%LOCALAPPDATA%\dicommunication` is not carried over: export the settings first (Configuration > Import / export) and import them after installing. The macOS DMG and Docker are unaffected.
- The CI artifact `dicommunication-msi` is gone (use `dicommunication-headless-msi`). The NuGet package `dicommunication.msi` and the GitHub Release now carry the headless MSI.
- Removed with it: the optional Desktop shortcut and the clean-up of shortcuts from very old multi-shortcut installs. Tests that guarded those were removed; the ones guarding the upgrade code, icon, same-version upgrades and the data-folder prompt on uninstall now check the headless installer.

## 0.11.2

### Windows (headless edition)

- **The service always asks for sign-in**, also when only this computer can reach it. Before, with "other computers" unticked, anyone who could open a browser on the server (Remote Desktop, for example) got in without a login and could see patient data. The first visit to `http://localhost:<port>/` on the server now goes straight to **Setup** to create the first administrator; from another computer the pages say *Setup needed* until that is done. Upgrading an existing install with accounts changes nothing for those users. The desktop edition is unchanged: it opens without a login until the first user is created.

### Maintenance

- **Weekly dependency check** (`.github/workflows/dependency-check.yml`): every Monday, on demand, and on pull requests that change a requirements file, it audits what a build would install for known security advisories (Linux and Windows) and runs the test suite against the newest versions the requirements allow. No change to the app or the installers.

## 0.11.1

### Less patient data kept

- **The Dicom Router history keeps counts only.** A run records how many studies matched, were new, were forwarded or failed, and how often each failure message occurred. The list of matched studies with patient name, ID and accession number is no longer written to disk, and the run-history page no longer shows it (the export file, which never held names, is unchanged). A history file from 0.11.0 that still has those rows is cleaned at the next sweep, which runs at start-up.
- **Automatic deletion after N days.** Configuration > Security has a new *Delete run history and results after (days)* setting, 30 by default, 0 to 3650; 0 keeps entries until the fixed limits (500 runs, 200 results) push them out. The *minutes* setting now applies to the rows a tool fetched.

## 0.11.0

### Security (for use on a network with patient data)

- **Sign-in with roles.** Required whenever the app can be reached from another computer, and once any account exists; one computer without accounts opens as before. Roles: *viewer* (dashboard, echo board, simplified page), *operator* (run tools and Router rules) and *administrator* (configuration, users, security, audit). Passwords are 12+ characters, stored as scrypt hashes; sessions are idle-limited (30 min) and time-limited (12 h); five wrong attempts lock a name or address for five minutes. The first administrator is made on the computer itself or with `--create-admin NAME --password-file FILE` (add `--service-data` for the headless edition). Every route has an entry in a permission table, and a test fails if one does not.
- **HTTPS built in.** On a network address the app serves HTTPS with a certificate it makes itself (name- and address-aware, renewed automatically, private key owner-only). Configuration > Security shows the fingerprint and offers the certificate for download. New `--https` / `--no-https` flags.
- **Audit log** (Configuration > Audit log): who signed in, was denied, changed or ran something, without patient data or passwords; each line is chained to the one before so edits and deletions are detected. Filterable and downloadable.
- **Patient details are kept 30 minutes.** The Router's run history and tool results lose names, IDs and accession numbers after the retention time (Configuration > Security; 0 keeps nothing); counts and summaries stay. Idle Dicom Import sessions now end after 30 minutes.
- **Operator limits.** Operators may only use saved nodes and folders an administrator lists under Configuration > Security; the folder Browse dialog is for administrators.
- **Users page** (Configuration > Users): add, change role, disable, reset password, delete, with protection for the last administrator.

### Windows

- The headless installer's firewall rule now allows the **local subnet only** (it was any address), says so in the wizard, and the Start-menu shortcut opens `https://` when the network option is ticked.

## 0.10.14

### Desktop window

- **Exports and downloads now work in the desktop window.** The window (pywebview) cancelled every file download by default, so the settings export, the log download and the Analytics CSV / JSON export did nothing there, though they worked in a browser. Downloads are now allowed and open the system's Save dialog.
- **The settings export button no longer stays on "Working…".** A form that answers with a file never leaves the page, so the busy label it got on submit was never cleared. Download forms now keep their button as it is.

## 0.10.13

### Configuration

- **Import / export of settings** (Configuration > Import / export): move your settings to another computer, or into the headless edition, in one JSON file.
  - **Export** the parts you tick: remote nodes, virtual AEs, local AE settings, saved Analytics queries and Dicom Router rules (without their run history). Results, the worklist, router run history, HL7 drafts and logs are never included. Local AE settings and saved queries start unticked, since the first is specific to one computer and the second may hold a patient ID typed as a filter.
  - **Import** in two steps: choose the file and read a preview of what would be added, updated or left alone, then confirm. It only adds and updates, never deletes, and puts everything back if a write fails halfway. A record matches by id, then by name, so importing twice changes nothing; links between records are rewritten to the ids used here.
  - New router rules come in stopped; a rule you already have keeps its running state. A link to a node that is not on this computer, and a rule's export folder, are shown as warnings.
  - The file is checked for format, version and size (2 MB); a bad record is reported and left out while the rest is read. The uploaded file is held in memory between the preview and the import, never written to disk.

## 0.10.12

### Dicom Import

- **New product, in the left menu below Dicom Cleaner**: bring DICOM files from a folder into a PACS in four steps.
  1. **Choose the folder.** A `DICOMDIR` and/or loose DICOM files, in any depth of sub-folders. The scan runs in the background with live progress and can be stopped.
  2. **What was found.** A summary from the DICOM tags: patients, studies, series, images, size, and a table per study. Warnings for non-DICOM files, files without UIDs, repeated SOP Instance UIDs, one patient ID with different names or birth dates, a DICOMDIR that lists missing files or does not list present ones, and compressed images.
  3. **Review and change details** (optional). Edit patient name, ID, birth date and sex, and study description, accession number, date, time, referring physician and study ID. Values are checked and normalised (dates, times, lengths); **Check changes** reports how many fields will change without sending. Untick a study to leave it out.
  4. **Send to the PACS** over C-STORE as a calling AE you choose, with progress, **Stop**, and a per-file list of any failure. Optional new Study, Series and SOP Instance UIDs (references between images follow them), and decompressing an image the PACS will not take in its own format.
- Nothing is stored. The source files are only read; edits are applied to each file as it is sent, so no edited copy is made. The scan lives in memory and is dropped when you start over or after about two hours idle.
- The Browse button of the folder dialog now says what it is for ("Select a folder with DICOM files") from a fixed list of titles.

## 0.10.11

### Windows

- **The service edition is now called the headless edition.** The installer file is `dicommunication-headless-<version>-win64.msi`, the CI artifact is `dicommunication-headless-msi`, the product shows as "Arnout.pro Dicommunication Tool (headless)" in Programs and Features, and the wizard page is "Port and network settings". It behaves exactly as before and still runs as a Windows service named Dicommunication; it still replaces the desktop edition (same upgrade code), so installing it over the 0.10.10 build upgrades cleanly.

## 0.10.10

### Windows

- **Service edition**: a second installer, `dicommunication-service-<version>-win64.msi`, that installs Dicommunication as a Windows service instead of a desktop app. It starts with Windows, needs nobody logged in, has no window, and you open it in the browser. The Dicom Router rules and the status dashboard keep running without a window left open.
- The wizard asks for the **port** (default 8080, checked to be 1024 to 65535) and whether **other computers may connect**. Local only is the default; ticking the box listens on the network and opens Windows Firewall for that port. Unattended: `PORT=8090 ALLOWNETWORK=1`.
- Runs as `NT AUTHORITY\LocalService` with its own data folder, `C:\ProgramData\Dicommunication`, limited to administrators, SYSTEM and the service account. It restarts itself after a crash. Installing it replaces the desktop edition on that PC (same upgrade code).
- Uses WinSW as the service host (MIT), fetched from NuGet and checked against a pinned SHA-256. The CI workflow builds it as the `dicommunication-service-msi` artifact next to the desktop MSI.

## 0.10.9

### Dicomtag Analytics

- **Add other DICOM tags**: a new section under More filters searches the whole standard DICOM dictionary by name, keyword or tag number. Tick one or more matches (ticks are kept across searches) and add them; each added tag can be returned as a column, matched on a value, or both. **Select all shown** adds every match at once, **Remove** takes a tag off again.
- **Private (vendor) tags**: add a tag with an odd group number, its private creator and its value type, such as `(07a1,102a)`, `ELSCINT1`, `CS`.
- Added tags are saved with a saved query, reopen with it, and carry into a Dicom Router rule loaded from it. They also appear as columns in the results and in the CSV / JSON export.
- Sequences and binary data are not offered as keys. A value that does not fit its type, for example text in a number field, gives a readable error instead of a failed query.

## 0.10.8

### Send image

- **Modality and Accession number line up**: in step 3 the required marker `*` wrapped onto its own line under Modality, pushing that field down so Accession number sat higher. The marker now stays on the label line.

### Dicomtag Analytics

- **Tamar Patient Class** `(07a3,1013)` is a new Vue / ELSCINT1 key, so a query can return it or match on it (for example `I`). Like the other Vue keys it is off by default.

### Dicom Router

- **The status dashboard lists every rule**: in 0.10.7 a rule only appeared with both an export folder and a status check key, so other rules were silently missing. Tiles now come from each rule's latest run: the count per status for a rule with a status check key, the matched count for one without. No export folder needed.
- **Run notes no longer blame the PACS for a missing status key**: a rule without a status check key no longer reports "came back without the status value", and no longer shows a "(none)" count.
- **The status dashboard shows the modality**: under each count, a chip per modality in those studies (`CT 1`, `MR 1`, `DX+SR 3`). A study with several modalities counts once, as its combination, so the chips add up to the number above.
- **Several modalities read as `DX, SR`** in the matches table, not `['DX', 'SR']`.

## 0.10.7

### Dicom Router

- **Status dashboard at `/lite`**: one tile per rule that has a status check key and an export folder, with a count per status, the time of the last check, and green / red / grey for working / failing / no recent check. Open it from the **Status dashboard** button on the Dicom Router page (it opens in its own tab). It reads the rules' `.status.json` files and stores nothing; the separate `app_lite` program is gone.

## 0.10.6

### Dicom Router

- **Status check key no longer wipes a filter on the same key**: a rule with `TamarStudyStatus` as both its filter (for example Pending Final) and its status check key sent the status empty, so the PACS returned every study. The filter value is now sent.

## 0.10.5

### Dicom Router

- **Proof of what a rule asks and gets**: a rule's page now lists the exact keys it sends to the PACS (Study date worked out for today) and warns about any key the app can't apply, which was silently dropped before. Each run shows a count per status value, a note when studies come back without it, and why the list is empty when every match was already seen. The rules list shows each rule's filters. Counts only, no extra patient data is stored.
- **Number of days always visible**: the field no longer waits for a script to reveal it when Study date is "Last N days", so it can't go missing; it only applies to that choice.

## 0.10.4

### Interface

- **Dicomtag Analytics**: the query builder is now one full-width screen instead of sharing space with a cramped results column. Pressing "Run query" hides it entirely and the results take over the whole screen as a full-width table, with an "Edit query" button to switch straight back — the filter catalog itself also now wraps into multiple columns to use that width, instead of staying in one narrow stretched column.
- **Dicomtag Analytics**: "List SR reports" / "Retrieve report text" in the results toolbar now match every other action there (Copy table, Download CSV/JSON, …) instead of standing out in a different color; the Series Description field next to "List series" no longer stretches to fill the whole row at full page width.
- **Dicomtag Analytics**: the results view is redesigned. A coloured status banner (green for Pass, red for Fail) carries the summary and a Diagnostics button, which opens Association, SOP Classes negotiated, Timing and the log in a popup instead of three disclosures in the page. One action bar holds the follow-ups (the main one filled, then Series search and Count patients by name) on the left and two menus on the right: Save this query and Export (Copy table, Download CSV, Download JSON). The records table has a tinted header, striped rows, a row hover and a record count.
- The same look now applies across the app: every page has the icon tile and large title; every table has the bordered grid with a tinted header, striped rows and a row hover; every tool's Pass/Fail result header is a green or red banner; and the numbered steps in Dicom Anonymizer, Dicom Cleaner and the other step-by-step tools use filled round step numbers.
- On a wide window the page no longer shows a scrollbar strip partway across with blank space to its right: the content area now runs to the window edge, and the scrollbar track is transparent.
- Forms no longer offer the browser's remembered values (earlier Patient IDs, accession numbers and so on) under their fields.
- **Dicomtag Analytics**: Export is now a button that opens an Export dialog listing every result column with a checkbox. Quick buttons untick the patient columns (name, ID, birth date, sex, accession number), the site columns (referring physician and the Tamar site, AE, location and physician fields), or both, and you can then adjust by hand. Copy table, Download CSV and Download JSON all export only the ticked columns; the JSON drops unticked keys entirely. For Structured Report results, Findings, Impression and the report text are tagged `report` and kept by those buttons; a "Report only" button keeps just Findings and Impression. The selection is not remembered between exports.

## 0.10.0

A layout and visual pass across the app: the product switcher moved into the sidebar, Dicomtag Analytics' filter form got progressively-disclosed and flattened, several small styling inconsistencies against the app's own design rules were fixed, and a bolder visual direction (icon tiles, pill-shaped badges/chips/buttons, a big stat numeral on the Dashboard) was applied, starting with the Dashboard and Dicomtag Analytics.

### Interface

- **Top bar / sidebar**: the product switcher (Dicommunication, Dicomtag Analytics, Dicom Anonymizer, Dicom Router, Dicom Cleaner) moved from its own row in the top bar into a "Tools" section at the top of the sidebar, above each tool's own contextual navigation. The top bar is back to one row (brand + About/Help/Configuration/theme); phase 1 of a layout pass aimed at the app feeling less cluttered as more tools and options have been added to it.
- **Dicomtag Analytics**: phase 2 of that layout pass. Study Date, Accession Number, Modality and Series Description now stay visible above the fold; every other key (the rest of Patient/Study/Series/Image, and the Vue/ELSCINT1 tags) sits behind a closed "More filters" disclosure, which opens itself automatically when a saved query uses one of those fields.
- Phase 3 of that layout pass: an audit of the stylesheet against the app's own `DESIGN.md` rules, fixing several small inconsistencies — every checkbox and radio button now always picks up the theme's accent color (a few were missing it), a find-level tab's corner radius now uses the same design token as every other control instead of its own hardcoded value, the top-bar buttons' font size now uses the same token as other small text, and the "More filters" / key-group disclosure chevrons now animate their open/close rotation like every other disclosure instead of snapping instantly.
- **Dicomtag Analytics**: "More filters" now shows how many extra fields are available (`More filters · 15 available`) and lists them as one flat list instead of nested Patient/Study/Series/Image accordions you had to open one by one; the private Vue/ELSCINT1 tags collapse behind a single "+ show N more (Vue · ELSCINT1)" link instead of their own always-expanded sections.
- **Sidebar**: each tool in the "Tools" switcher now has its own icon, so the list reads at a glance instead of as five lines of plain text.
- **Dicomtag Analytics**: the Modality chip row now shows the first 6 codes (CR, CT, DX, MG, MR, NM) with a "+7 more" toggle for the rest, instead of all 13 at once; it opens itself if a saved query or typed value uses one of the hidden codes.
- **Dicomtag Analytics**: "Also search series" is now one line (checkbox, Series Description field, and a "Why?" link) instead of a permanently-visible paragraph that pushed Study Date and the rest of the primary filters below the fold.
- **Dicom Anonymizer / Dicom Cleaner**: the shared Modalities field now collapses to the same 6 common codes + "+7 more" toggle as Dicomtag Analytics, instead of always showing all 13. (Dicom Router's own Modality field is a plain text field, not chips, so there was nothing to collapse there.)
- **Dicomtag Analytics**: the page now has a one-line description under its title, and "Retrieve report text" is one compact line (Findings/Impression checkboxes plus a short "needs Accept C-STORE" link) instead of a separate 3-line warning paragraph above it.
- Modality/Days-of-week/Destination-node toggle chips (and their own "+N more" toggle) are now fully pill-shaped, matching mockup A, instead of the same corner radius as badges.
- **Dicomtag Analytics**: a result's query duration now shows right next to its summary ("...returned 1 study from QR_SCP · 119 ms") instead of only inside a collapsed "Timing" disclosure you had to open to see it.
- Bolder visual pass, phase 1: Dashboard and Dicomtag Analytics get an icon tile beside a bigger, bolder page title; every status badge (Pass/Fail, Echo OK, Not checked, saved query count) and the one primary button per screen are now pill-shaped; the Dashboard's "Remote nodes" count is a large display numeral with a segmented answering/not answering/not checked bar instead of one line of text; "Next step" gets a small icon. Every other tool automatically picks up the pill-shaped badges and primary button, since those are shared components.

## 0.9.3

Series Description now accepts several comma-separated values (OR'd together), and a series-level result no longer hides the List SR reports / List series buttons.

### Interface

- **Dicomtag Analytics**: Series Description now accepts a comma-separated list (e.g. `POSITIVE, NEGATIVE, DOUBT`) in "Also search series" and "List series" — DICOM has no OR for a single matching key, so each value gets its own Series-level C-FIND per study and the results are merged.

### Fixes

- **Dicomtag Analytics**: a combined Study+Series result (from "Also search series", or from the "List series"/"List SR reports" follow-up buttons) no longer hides the "List SR reports" / "List series" buttons — they were gated on being at Study level, which a series-level result never is, even though each row still carries its Study Instance UID and chaining further works fine.

## 0.9.1

Dicomtag Analytics can now run a Study and Series find together in one click.

### Interface

- **Dicomtag Analytics**: a Study query can now also search series in the same run — check "Also search series" under Level, optionally type a Series Description, and running the query does the Study C-FIND followed automatically by one Series-level C-FIND per matched study, returning the combined series table directly. The separate "List series" button (run after the fact, on an already-fetched Study result) still works too; this just adds the one-click path.

## 0.9.0

Dicomtag Analytics can now search Series Description across many studies at once, without typing in a Study Instance UID.

### Interface

- **Dicomtag Analytics**: a Study-level result now offers **List series**, next to the existing List SR reports — type a Series Description (or leave it blank for every series) and it drills each matched study down to its series with one C-FIND per study. Series Description, like every Series key, is locked behind a Study Instance UID in the hierarchical model, so this is how it gets searched across many studies without typing a UID in by hand — useful for a tag an AI tool writes its result into (e.g. Series Description "POSITIVE"/"NEGATIVE"). One C-FIND per matched study: narrow the Study-level filters (date, modality) first to keep that count reasonable.

## 0.8.0

Dicom Router can now load a new rule's filters straight from a saved Dicomtag Analytics query.

### Interface

- **Dicom Router**: a new rule can now load its filters from a saved Dicomtag Analytics query (Study level only) — a one-time copy of the remote node, Modality, and every other filter the query had (accession number, a private Vue/ELSCINT1 tag, ...), via a new "Or load filters from a saved Dicomtag Analytics query" picker on the Add route rule form. Study Date is left alone — the rule's own "Study date" control re-derives it on every scheduled run, rather than replaying the literal date from when the query was saved. Loading is a one-time copy, not a live link: editing the saved query afterwards has no effect on rules already loaded from it.

## 0.7.0

C-ECHO can now be run against a node entered on the spot, and Dicom Router rules can export their matches to a JSON file for an external reporting tool to read.

### Interface

- **C-ECHO**: can now be run against a node entered on the spot — AE Title, host, port — instead of requiring it to be added under Configuration → Remote nodes first. A "Saved node" / "Enter connection details manually" toggle appears on the C-ECHO page when at least one node is configured; with none configured, the manual fields are the only option. The entered node is used for that one run only and is never saved to Configuration.
- **Dicom Router**: a route rule can now export its matches to a dated JSON file — a plain data drop (Study Instance UID, Study Date, Accession Number, Modality, Study Description, status; no Patient Name or Patient ID) meant for a separate reporting/graphing tool to read, not a report viewed in this app. Set an "Export folder" on the rule; each run writes/overwrites `<rule-name>-YYYY-MM-DD.json` there. Works alongside (or instead of) the existing retrieve/forward — a find-only rule with Study Date set to "Today" and a daily schedule is the simplest way to get one file a day.

### Fixes

- **Top bar**: the product tabs (moved into the top bar in 0.6.0) could visually overlap the brand title, and the last tab could get clipped, at window widths just a little too narrow to fit everything — `justify-content: center` on an overflowing flex row spills content out symmetrically past both edges instead of clipping/scrolling within it. Changed to `flex-start`, which only overflows (scrollably) past the end, never the start.

## 0.6.0

The product tabs now live in the top bar itself, alongside the brand mark and the About/Help/Configuration/theme buttons.

### Interface

- **Top bar**: the product tabs (Dicommunication, Dicomtag Analytics, Dicom Anonymizer, Dicom Router, Dicom Cleaner) now sit in the same row as the brand mark and the About/Help/Configuration/theme buttons, instead of their own row underneath. On narrow windows the tabs and buttons wrap onto their own lines below the brand, same as before.

## 0.5.7

A fix: the Send Image to PACS placeholder came out solid white instead of solid black in some viewers.

### Fixes

- **Send Image to PACS**: the placeholder image rendered as solid white instead of solid black in some viewers (confirmed with MicroDicom). Every pixel is 0 and the image carried no Window Center/Width, so a viewer auto-windowing from the image's own min/max hit a degenerate (min == max, width 0) case and some fell back to rendering it fully white. An explicit full-range 8-bit window (Window Center 128, Window Width 256 — 0 falls at the bottom of it) fixes this.

## 0.5.6

Send Image to PACS can now look up a patient directly, Dicom Anonymizer results summarize per study, and Dicom Cleaner can assign a new Series Instance UID on send-back (plus a fix: Dicom Cleaner's redact-rectangle Label never actually reached the sent-back images).

### Interface

- **Send Image to PACS**: Step 1 now offers a choice of how to find the study — for an order whose study has no image yet stored at all, which is invisible to both Worklist and Study Root C-FIND (the latter only matches studies that already have a stored instance). **Look up a study** is the existing Study Root C-FIND. **Look up a patient** is new: Patient Root C-FIND at Patient level, which many PACS can answer from a patient's registration/demographics record alone, with zero studies required. **Enter details manually** is also new, for when even the patient isn't registered: type in Patient Name and Patient ID directly, skipping any lookup. Either new mode leaves Accession Number and Study Instance UID blank on the found record; step 3 ("Describe the image") now has fields for both, which also override a Study Root C-FIND result's own values when filled in.
- **Dicom Anonymizer**: the result table now summarizes one row per anonymized study (series count, instance count), instead of one row per instance — a study with hundreds of images no longer turns the result into a long scroll.
- **Dicom Cleaner**: a new "Assign a new Series Instance UID" checkbox on the send-back step groups the cleaned images into a brand-new series instead of merging back into the original one — every image from the same source series shares one new Series UID. Always also assigns a fresh SOP Instance UID, regardless of the existing "Send back as" choice, since keeping the original SOP Instance UID under a different series would be ambiguous.

### Fixes

- **Dicom Cleaner**: the redact rectangle's "Label" field (added in 0.5.3) was silently dropped before reaching the tool — typing a label had no effect on the instances actually sent back to PACS, only on the live preview canvas. The route now forwards it.

## 0.5.5

Send Image to PACS can now find a study whether its order is open or already closed.

### Interface

- **Send Image to PACS** now finds the target study with Study Root C-FIND against the PACS archive instead of Modality Worklist — so it can attach an image to a study whose order has already been completed/closed, not just an open scheduled order (MWL stops listing an order the moment it's performed, so it could never find a closed one). Step 1's fields change to match: Study Date replaces Scheduled Date, Station AE Title is dropped (not a Study Root key), and the picked-study table shows Study Date / Modalities / Study Description instead of the scheduled-order fields.

## 0.5.4

A small fix: re-querying Send Image to PACS after results were shown was blocked by the browser's own form validation.

### Fixes

- **Send Image to PACS**: the "Find orders" button didn't skip the browser's required-field validation, so once an order table, modality picker, etc. rendered after a query, clicking "Find orders" again to search again was blocked until an order and modality were picked — even though a fresh query needs neither.

## 0.5.3

A new DIMSE tool that simulates a modality completing a scheduled worklist order, and a label option for Dicom Cleaner's redact rectangle.

### Interface

- **Send Image to PACS**: new DIMSE test tool, alongside MWL C-FIND / PDF to DICOM. Query a Modality Worklist SCP for a scheduled order, pick exactly one, choose a modality and a few descriptive tags (Study Description, Body Part Examined, Series Description), and C-STORE a small solid-black placeholder image (Secondary Capture, `app/dicom_image.py`) carrying that order's Patient Name/ID, Accession Number, and Study Instance UID when it has one (a fresh one is generated otherwise) — simulating a modality completing the exam. The chosen modality is independent of whatever the order itself was scheduled as. Destination defaults to the order's own remote node but can be overridden, same as Dicom Cleaner's send-back step.
- **Dicom Cleaner**: the redact rectangle can now carry a label — an optional text field next to the region picker burns a short stamp (e.g. "REDACTED") across the same black box on every retrieved image, in white at the pixel data's own brightest value (so it reads clearly whether the image is 8-bit or 16-bit). Rendered with a small hand-drawn stroke font (`app/tools/stroke_font.py`) rather than Pillow, matching this project's existing no-Pillow preview rendering; dropped automatically, not an error, if the box is too small to fit even one character. The region-picker canvas shows the label live as you drag or type, using the browser's own font so it's an approximation, not a pixel-exact preview of the final stamp.

## 0.5.2

A new app icon: the brand "A" as a sharp vector, on a deep navy tile where its colours glow, so Dicommunication stands out in the Dock, Finder and the Windows Start menu.

### Interface

- **A sharper, more finished app icon.** The icon was the brand "A" as a 512 px bitmap, so the 1024 px macOS size was an enlargement and the edges were soft; at 16–32 px its palest bands faded out, and on macOS the bare letter didn't sit on a tile like other Mac apps. The mark is now a vector trace of the same artwork (`packaging/icons/arnoutpro-a.svg`, same 20 colours and bands, exact straight edges), and the icons put it on a deep navy rounded tile, where the A's colours glow onto the tile (each pale band glows as the strong colour it is a tint of), so the icon stands out among other apps instead of fading into a white Finder window: Apple's tile grid on macOS, a fuller tile with a light edge on Windows, and at 16–32 px the tile edge to edge without the glow. The favicon and the top-bar mark use the vector too. `compose.py` and `render.py` in `packaging/icons/` regenerate everything from the vector.

## 0.5.1

Security fixes from a full review: other websites can no longer drive or read the app, every page carries a strict Content-Security-Policy, and two ways for PACS data to run script are closed (details in [`SECURITY.md`](SECURITY.md#security-review-051-september-2026)). Also: the indigo accent, HL7 send, Tag Editor and PDF to DICOM in four steps, saved queries in Dicomtag Analytics, and a clearer Dicom Router.

### Security

- **Other websites can no longer drive or read the app.** The UI has no login by design, but any page open in the operator's browser could submit forms to `http://127.0.0.1:8080` (add a remote node, push tags, clean pixel data, send HL7, clear the log) and, by pointing a host name it controls at `127.0.0.1` (DNS rebinding), read the JSON API. Requests that change something now have to come from the app's own pages (a cross-site one gets `403`; curl and scripts keep working), and the app only answers to `localhost` and IP addresses. Behind a reverse proxy that uses a host name, list it in the new `DICOMM_ALLOWED_HOSTS` (also passed through by `docker-compose.yml`). New middleware in `app/security.py`; SECURITY.md explains it.
- **Strict Content-Security-Policy** (`script-src 'self'`) and security headers on every response: pages cannot be framed, and only the app's own scripts run. To make that possible, the inline scripts (theme startup, Dicom Router schedule fields, Testbench service fields) moved into `static/js`, the `confirm()` prompts moved from inline `onclick` to `data-confirm` / `hx-confirm`, and Dicom Cleaner's image picker no longer uses htmx `js:` expressions.
- Dicom Cleaner's image picker built one of those `js:` expressions from the StudyInstanceUID it received from the PACS, so a crafted UID could run script in the app. It is now passed as JSON data. A Dicomtag Analytics re-query error could likewise put server-supplied text into the page as HTML; it is now plain text.
- FastAPI's `/docs`, `/redoc` and `/openapi.json` are no longer served.
- A remote node's host can no longer start with `-`: Network PING passed it straight to `ping`, which would have read it as an option.
- **Windows**: Network PING, the **Browse…** folder picker (Dicom Anonymizer, PDF to DICOM) and the uninstall confirmation each started a console program (`ping.exe`, `powershell`) without suppressing its console window. The desktop app has no console of its own, so Windows opened a new, empty one that flashed on screen next to the app (the output goes into a pipe the app reads, not to that window). All three now pass `no_console_kwargs()` (`app/paths.py`, `CREATE_NO_WINDOW` on Windows, a no-op elsewhere), so no extra window appears; the ping output still shows inside the app under the result's **Show details**.
- `tests/test_security.py` replays each of these attacks.

### Interface

- **The accent is indigo instead of cyan**: links, the selected tab and sidebar item, focus rings and the filled buttons use Signal Indigo. Dark theme: `#a5b4fc` text and a `#818cf8` fill with a dark label; light theme: `#4338ca`, with a white label on buttons. Every pairing keeps at least 4.5:1 contrast. Professional keeps its amber accent. This departs from the shared arnout.pro design system (Signal Cyan) on purpose and is recorded under "In Dicommunication" in DESIGN.md.

- **The field you're typing in is lit**: a focused field already had a cyan border and ring; now its label turns the accent colour too, the field gets a faint accent tint, and the placeholder steps back. The ring and colours settle in over 0.2s with the design's ease-out curve, and not at all when the system asks for reduced motion. Works for labelled fields, the custom dropdowns, the PDF to DICOM Generate fields and the Analytics key rows.

- **The active tab stands out**: the selected product tab differed from the others only by cyan text and a thin underline, with every tab equally bold. It now gets the same soft accent fill as the selected sidebar item, bolder text and a 3px underline, while the other tabs drop to a lighter weight and hover shows a neutral tint. In Professional the accent is amber, as elsewhere.

- **Configuration moves from the tab row to the top bar**: Configuration was the last tab, next to the products, although every product shares it. It is now a **Configuration** button with a gear in the top bar, next to About and Help, as in the tool shell's "Help and Config on the right" (DESIGN.md). It is highlighted on every configuration page, where the top bar reads "Dicommunication / Configuration" since no product tab is selected, and the pages keep their own sidebar. On phones the button shows just the gear.

- **Pages always load the current script and styles**: `app.js` and `app.css` were linked at fixed URLs, and the static file server sends no caching instructions, so after an edit or an upgrade a browser could keep running the previous script against new pages. On HL7 send that hid the new status and reason fields. Both are now linked with the file's modification time as a version (`app.js?v=…`), so a changed file always gets a new URL.

### HL7 send

- **Four steps, with the advanced options kept but readable**: HL7 send now follows the same pattern as the other tools: **Destination**, **Message**, **Adjust before sending**, **Send**. The four IS Link hints (one of them repeated) are one folded "Sending to Philips IS Link?" note under Destination, and Save as / **Save message** moved from beside Send into the Message step. The Advanced troubleshooting options are all still there as step 3. Its heading now lists what is on ("Rewritten on send: New MSH-10 · ORC-1 → SC · OBR-31 as CE · OBR-25 → SC"). Each option is one line with its full explanation under **Details**, and the ORC-1 code only shows while "Change existing order" is ticked. The "an ACK is not the PACS applying the order" caveat is said once, at Send, instead of in every option. Choosing a remote node shows its host in the Host field.
- **Rewrites off by default**: all four "Adjust before sending" options started ticked, so every send rewrote MSH-10, ORC-1, OBR-31 and OBR-25 / ORC-5 when the message had them. They now start off; the JSON API already defaulted to off.
- **Choose the exam status, from the HL7 tables**: "Set OBR-25 to SC (in progress)" always wrote OBR-25 `SC` and, without saying so on the page, ORC-5 `IP`. It is now **Set exam status (OBR-25 and ORC-5)**. OBR-25 offers the HL7 table 0123 result statuses (`O I S A P R F C M N X`) and keeps `SC` as the default, labelled as the earlier Vue test: `SC` is an order status (table 0038), not a result status. ORC-5 offers `SC` and `CA` (the two IS Link documents) and `IP`, `CM`, `HD`, `DC`, and is left as it is unless you choose one; the JSON API's `orc_status` now also defaults to leaving it (it wrote `IP`). ORC-1 gains `NW` and `XX`. The dropdowns group the codes by where they come from, and the app's dropdowns now show `<optgroup>` labels as headings.
- **Set the Reason for Study**: "OBR-31 as CE text" could only reformat the reason already in the message. It is now **Reason for Study (OBR-31)** with Code and Text fields that set OBR-31 to `code^text` (a missing code is the text's first word; HL7 delimiters typed there become spaces). With both left empty it reformats the existing value as before.
- **Checked against HL7 and the IS Link specification**: the options were compared with the HL7 v2 code tables (0119 order control, 0038 order status, 0123 result status) and Philips' *Vue PACS 12.2.8 HL7 Interface Specifications* (HA1669): IS Link is HL7 v2.3.1 over MLLP; ORC-1 is `NW` add, `SC` update, `CA` cancel; OBR-25 maps to Interpretation Status ID (4008,0212). The help now warns that IS Link replaces a whole segment on an update, deleting fields left empty. The help and README said Vue maps OBR-31 to (0040,2010), which is Order Callback Phone Number in DICOM; that figure comes from the Philips document and looks like an error there, and they now say so. None of this has been tested against a live IS Link server yet; the README has a **To verify** checklist for that.
- **Save message keeps the destination**: saving a message came back with the host, port and framing reset; they now stay.

### Tag Editor

- **Four steps instead of one form**: Tag Editor now follows the same pattern as PDF to DICOM, Dicom Anonymizer and Dicom Cleaner: **Connect**, **Find the study** (Accession Number and Study Date, Find Study Instance UID, then the Study and optional Series UID), **Check current values** (Fetch) and **Push new values**. Each action sits in the step it belongs to, instead of three rows of buttons mixed in with the fields. The "Before you push" notes moved from the top of the page into the Push step, next to the button. When Accept C-STORE is off, the amber caution shows at Fetch, which needs it. **Seed test studies** moved out of the middle of the form into a folded **Practise on test studies** section at the bottom.

### PDF to DICOM

- **Generate Accession Number, Study Description and Document Title**: like Patient Name and Patient ID, each now has a **Generate** checkbox on its label line. Generated values are made on the server: a new Accession Number per study (`ACC` + ten characters), a Study Description per study (the file name when each PDF is its own study, "PDF import" and the date when the batch is one study), and a Document Title per PDF (its file name, and ticked by default, as before). A typed value now goes on every PDF unchanged; a typed Document Title used to get " — file name" added when there was more than one PDF.
- **Four steps instead of one crowded form**: the page was a single grid of about seventeen fields in no particular order: the destination came first, all four ways to add PDFs were on screen at once, and hints repeated each other. It now reads as numbered steps in the order the work happens, like Dicom Anonymizer and Dicom Cleaner: **Choose PDFs**, **Patient**, **Study and document**, **Send**. Step 1 takes PDFs from one source at a time (Files, ZIP, Folder, or Directory on this workstation) and shows only that source's input. The other sources' inputs are disabled, so a file picked under one tab isn't sent along with another. **Generate** sits on the Patient Name and Patient ID label lines instead of in separate rows. Remote node and Present as sit under **Store on a PACS** and show only while it's checked, and the button says **Encapsulate** when nothing will be sent.

### Dicomtag Analytics

- **Saved queries**: after a study, series or image query returns, **Save this query** under the results keeps it under a name: remote node, Present as identity, level, checked columns, filter values and report-text options. The Analytics sidebar now lists them under **Saved queries**, below **New query** (the blank form). Opening one fills the form in; it doesn't run until you press **Run query**. A Study Date that came from a preset stays relative: "Last 7 days" is recomputed each time it's opened, while typed or picked dates stay as saved. Saving under an existing name (any case) replaces that query; an opened query has **Delete**. Follow-up runs (List SR reports, Retrieve report text) don't offer saving. Stored in `saved_queries.json` in the data folder.
- **Key names readable on one line**: in the Query column's key list, long names such as the Vue PACS (ELSCINT1) tags and "Number of Patient Related Studies" were cut off with "…" after about 22 characters, because the name got only about half of each row. The name now takes the row and the value box is a fixed 7.5rem; the Query column grows from 24rem to 26rem at most; and inside the two Vue PACS groups the repeated "Tamar " prefix is dropped (the group hint already says they are Tamar / ELSCINT1 tags; the hover tooltip and result columns keep the full name). Every key name fits on one line; if a window is ever too narrow, a name wraps instead of being cut off.
- **Date presets gave yesterday's date east of UTC**: Today, Yesterday, Last 7/30 days and This month formatted local midnight with `toISOString()`, which is UTC, so in the Netherlands "Today" filled in the previous day. The presets now use the local calendar date.

### Dicom Router

- **Route rules page leads with the rules**: `/router` now opens on a table of every rule: name, source and destinations, state in words (Active, Paused, Stopped, Running), schedule, last run (**OK** / **Failed** and when) and next run, with Start / Resume, Run now, Pause, Stop and Edit on each row. Before, the page was the add form, and the rules were reachable only from the sidebar. **Add route rule** in the page header opens the form above the list (`/router?new=1`); the form still shows straight away when there are no rules yet, when a save fails, and when editing.
- **Rule states in words in the sidebar**: each rule in the Dicom Router sidebar now shows its state as text next to the coloured dot, instead of the colour alone, per DESIGN.md's Words Before Colour rule.
- **Rule form errors show up where you are**: saving a daily schedule with no times of day failed with a 400, but the page came back as an empty form with Schedule folded and the message ("config: Value error, …") at the top, so it looked as if nothing happened. **Times of day** is now required in the browser while "Time(s) of day" is selected (a folded Schedule opens so the browser can point at it). If the server still rejects a save, the form keeps everything typed, opens the section with the problem, and shows the message under that field.
- **Rule form shows only fields that apply**: **Number of days** appears only when Study date is "Last N days", and **Station Name filter** only at the Series query level.

## 0.5.0

A redesign in the arnout.pro "Reading Room" style shared with the browser tools, the five separate apps merged into one application with a tab per product, and everything built since 0.3.0: Dicom Router, Dicom Anonymizer, Dicom Cleaner, Dicomtag Analytics, Tag Editor and PDF to DICOM. This is the first published release after 0.3.0; 0.4.0 was only used for unpublished manual builds.

### Redesign

The design system is in [`DESIGN.md`](DESIGN.md). It replaces the earlier chrome described under Interface below (squared corners, the Sansation wordmark, amber light mode).

- **Redesign, phase 1 (colour and surface tokens)**: the app now follows the same design system as the arnout.pro tools ("The Reading Room", copied into [`DESIGN.md`](DESIGN.md) with a Dicommunication section). Dark mode uses the reading-room navy canvas and neutral hairlines; light mode's action colour moves from amber to deep cyan (`#0e7490`), so amber only ever means a warning or a paused state; Professional dark keeps its amber family. Dashboard cards lose their per-card colour tints and coloured left rails, panel titles lose the gradient underline, form fields become flat hairline wells, and informational badges go neutral. Controls get a 0.55rem corner, panels 0.75rem, menus 1rem. The 11px text size is lifted to the 12px floor. Every colour now comes from one token set per theme, which removes most of the light- and professional-mode per-component overrides.
- **Redesign, phase 2 (chrome)**: the top bar, product tabs and sidebar now match the arnout.pro tool shell. The top bar is a thin glass bar with the brand mark, the product name as a muted label (plus the tool's group, such as "DIMSE" or "HL7", as a breadcrumb on Dicommunication tool pages) and ghost About / Help / theme buttons; the ARNOUT.PRO wordmark is gone from the bar, as in the site's tools. Product tabs are plain text on a hairline, the selected one in cyan with an underline, which also retires the fragile tab-into-page seam. Sidebar items are rounded pills with a soft cyan fill when selected, nested group labels are mixed case, and the local AE chip is neutral rather than cyan. The small all-caps label above every page title ("ARNOUT.PRO", "DIMSE", "Configuration"...) is removed. Route-rule status dots in the Dicom Router sidebar now also say their state (Active, Paused, Stopped, Running) to screen readers and on hover, and the running dot only pulses when the system allows motion. Keyboard focus shows a cyan ring everywhere.
- **Redesign, phase 3 (components)**: buttons are ghost by default (neutral tint and hairline, turning cyan on hover) with one filled button per column for that column's job; in Dicom Anonymizer and Dicom Cleaner, **Run query** steps back to a ghost button once studies are listed, so the run button is the only filled one. Selected options (Study / Series / Image, anonymization mode, modality chips, the HL7 view toggle) show as cyan text on a soft fill instead of a second solid button. Card labels, table headers, badges and section labels are mixed case at 12px, so result columns read as DICOM keywords (`StudyInstanceUID`) instead of run-together capitals. Disclosures use a turning chevron. Status always comes with a word: the dashboard's echo badge says **Echo OK** / **Echo failed**, router run history says **Completed**, **Interrupted** or **Failed** instead of a coloured timestamp, match statuses are capitalized, and the MWL capability badge is neutral rather than a green "success". The coloured left rails on accepted/rejected presentation-context rows are removed; the row's badge already says it.
- **Redesign, phase 4 (Dicom Anonymizer and Dicom Cleaner)**: both pages are now numbered steps in the order the work happens — Find studies, Choose studies, Choose how / Redact region, Export / Send back — with the later steps shown dimmed until a query returns studies. The query fields are shared (`partials/study_query_fields.html`) and the study table too (`partials/study_pick.html`), which now has a select-all box and a live "3 studies found · 2 selected" line; the run button says what it will do (**Anonymize 2 studies**, **Clean 3 studies**) and stays disabled until a study is checked. Each option group shows one short explanation for the selected option instead of a paragraph covering all of them. When Accept C-STORE is off or the local Storage SCP isn't listening, the run step shows an amber caution with a link to Local DICOM AE, since the retrieve would fail. On Dicom Cleaner the image region picker folds into a disclosure under the region fields. Only Study Date is marked required; the "(optional)" labels are gone.
- **Redesign, phase 4 (dashboard)**: the dashboard now answers "is everything reachable, and what do I do next?". The **Registered tools** card is replaced by a **Remote nodes** card with a health line ("1 answering · 1 not answering · 0 not checked") and a **C-ECHO all nodes** button that runs the check and comes back to the dashboard, and a **Next step** card that adapts: add a first node, check the nodes that haven't been checked, PING a node that doesn't answer C-ECHO (preselected), or move on to the Testbench once everything answers. **This workstation** also shows whether Accept C-STORE and the Worklist SCP are listening, off, or switched on but not listening. The node table gets a **Last C-ECHO** column (Echo OK / Echo failed / Not checked, with the time), and its PING, C-ECHO and Testbench links open that tool with the node already selected (`?remote_id=` on `/tools/<id>` and `/testbench`). Recent results say Pass / Fail instead of showing a coloured dot.
- Plus Jakarta Sans is bundled in `app/static/fonts/` (variable weight, Latin and Latin Extended, OFL-1.1 licence alongside) instead of loaded from Google Fonts. The UI no longer makes any request outside the app, so the desktop builds look the same on an offline or locked-down network.
- Dicom Anonymizer and Dicom Cleaner cleared every query field (Study Date, Patient ID, Accession Number, Modalities) after each query or run. They now keep what was submitted.
- On pages with segmented choices or modality chips (Dicom Anonymizer, Dicom Cleaner, Dicomtag Analytics), focusing one of those controls could scroll the whole app, top bar included, out of view. Their hidden inputs were positioned against the app frame instead of the scrolling page; the page area now contains them.
- Tables with an actions column (dashboard, Configuration, Worklist, HL7 messages) drew that cell's row line at a different height from the rest of the row: the cell was a flex box instead of a table cell. Closed **Schedule** / **Forwarding** disclosures on Dicom Router no longer leave an empty strip below their title.
- README screenshots retaken for the redesign, from a synthetic demo PACS (five studies with SR reports).
- The theme menu opened partly underneath the product tab row, hiding its "Color" heading. The top bar now sits above the tab row.


### Security and robustness

- Running any tool (C-ECHO, C-STORE, C-FIND, MWL C-FIND, HL7 send, PDF to DICOM, testbench) from the browser crashed with `display_tool_name is undefined` instead of showing the result. The HTMX partial that renders results needed it and three routes were passing it a minimal template context that didn't include it.
- **Dicom Anonymizer**: the sidebar was showing the full Dicommunication navigation — Testbench, C-ECHO board, Worklist, every test tool — instead of the slim single-tool sidebar Dicomtag Analytics gets (its own page, Configured nodes, Logs). `base.html` only special-cased `shell == "vue"` for the slim sidebar; every other shell, Dicom Anonymizer included, fell through to the full one. Generalized to `shell != "dicommunication"`, so any future single-tool shell gets the slim sidebar automatically too.
- **Windows uninstall**: MSI uninstall only removes what it installed under Program Files, never `%LOCALAPPDATA%\dicommunication` — the running app writes there itself, so it survived uninstall silently. Uninstall now asks once whether to also delete it, since it can hold patient data (see `SECURITY.md#patient-data-on-disk`); the default answer keeps it, same as before this prompt existed. Never fires during an upgrade (only a genuine uninstall) or a silent/unattended one.
- **Windows install**: a manual MSI rebuild without bumping the app version installed side by side with whatever was already there (WiX's `AllowSameVersionUpgrades` defaults to off) instead of replacing it, which is how a stale **Vue PACS Database Analytics** Start-menu shortcut kept surviving reinstalls. Turned that on, bumped the app to 0.4.0, and added an explicit cleanup of that old shortcut name on every install so a machine that already has the stray entry gets it removed too, not just future ones.
- **Windows install**: the setup wizard now shows a feature tree instead of just an install-folder picker (`WixUI_FeatureTree`). Dicommunication and Dicomtag Analytics are separately checkable Features — both on by default, matching today's behavior — and each has an off-by-default **Desktop shortcut** sub-feature, since the Start Menu shortcut already covers the common case. Unchecking one app only drops its own Start Menu shortcut; the underlying program files are shared (both are the same `dicommunication.exe`, just a different `--profile`) and stay installed as long as either app Feature is selected.
- **macOS DMG**: now ships two fully independent, self-contained app bundles — `Dicommunication.app` and `Dicomtag Analytics.app` — instead of one app plus a documented `--args --profile` workaround for the second tool. Either can be dragged onto Applications (or the Desktop, for a shortcut) without the other; a plain double-click opens the right profile (`Info.plist`'s `LSEnvironment` sets `DICOMM_PROFILE`, which `launcher.py`'s `--profile` flag already fell back to). Both are built from the same PyInstaller `COLLECT` output, so the DMG is roughly twice the size but the build itself doesn't take twice as long. They still share one background server: opening the second app while the first is already running just adds a window rather than starting a second server.
- **Dicom Anonymizer** now has the same Windows MSI and macOS DMG treatment as Dicomtag Analytics: a third checkable Feature (`DicomAnonymizer`) in the MSI's feature tree with its own Start Menu shortcut, off-by-default Desktop shortcut sub-feature, and `--profile dicom-anonymizer` argument, sharing the same `AppFiles` component as the other two; and a third self-contained `Dicom Anonymizer.app` bundle in the DMG, built from the same `coll`, with its own `LSEnvironment: DICOMM_PROFILE=dicom-anonymizer` for a plain double-click.

- Added [`SECURITY.md`](SECURITY.md): threat model, the list of things that have no protection by design (so they stop being re-reported), which patient data ends up on disk and where, and how to reproduce the dependency and static-analysis checks. Added a Dependabot config for pip, GitHub Actions, and the Docker base images.

- A `config.json` that cannot be read (truncated write, bad hand-edit, schema change) no longer stops the app from starting. The unreadable file is kept as `config.corrupt-<timestamp>.json` so remotes can be recovered by hand, and the app carries on with defaults. Individual unreadable worklist / result / HL7 records are skipped instead of hiding the whole list.
- **PDF to DICOM**: a ZIP the tool cannot decode now reports a readable error instead of failing the request outright, scanning a folder no longer walks the whole subtree before applying the depth limit, and a batch over the 40-file cap is rejected without first reading every upload into memory.
- **Docker**: Compose published the login-less web UI on every interface, which contradicted the README's own advice not to expose port 8080 without an authenticating reverse proxy. It now publishes `8080` on `127.0.0.1`; set `DICOMM_HTTP_BIND=0.0.0.0` to open it up deliberately. The MWL SCP port `11112` stays on every interface so a modality can still C-FIND this workstation, and `DICOMM_DICOM_BIND` pins it to one address on a multi-NIC host. Startup logs which address the UI was published on and how to change it, so `docker compose logs` explains a UI that will not load from another machine.
- htmx is served from the app (`/static/vendor/`) instead of `unpkg.com`. The desktop builds no longer need internet for buttons to work, and a CDN cannot change what runs in the UI.
- Dependency floors moved off releases with published advisories: `jinja2` 3.1.6, `python-multipart` 0.0.31, `pydicom` 3.0.2, `fastapi` 0.135 (the previous `<0.129` cap held `starlette` on a 0.x line whose `StaticFiles` UNC-path and form-limit fixes only exist in 1.x), `pytest` 9.0.3.
- `POST /api/remotes`, `/api/identities`, `/api/worklist` and `/api/hl7/messages` assign their own record ids. Supplying an `id` used to be possible and two records could share one, after which a delete removed both.
- **Worklist**: patient-name search now follows the DICOM wildcard rules. `?` matches exactly one character (it was ignored unless the query also had a `*`), and `[`, `]`, `.` are literal characters rather than pattern syntax.
- **Windows installer**: the Dicomtag Analytics Start-menu shortcut kept its old MSI component GUID when it was renamed from Vue PACS Database Analytics, so upgrading left the stale `Vue PACS Database Analytics.lnk` behind alongside the new one instead of replacing it. The component now has a fresh GUID so the next upgrade retires the orphaned shortcut.
- **Windows MSI** and **Docker image** CI workflows no longer build on every push to `main` or on pull requests — like macOS DMG, they now only run from **Actions → Run workflow**.

### Interface

- Merged five separate windows — Dicommunication, Dicomtag Analytics, Dicom Anonymizer, Dicom Router, Dicom Cleaner — into **one application**, one process, one installer shortcut. A top tab row (one tab per product, plus a shared **Configuration** tab) replaces the old separate Start Menu / DMG entries; each tab's content area keeps its own left sidebar. Local DICOM AE, virtual identities, remote nodes, and logs are now configured once under Configuration instead of duplicated per app.
- **About** and **Help** moved from the sidebar footer to the top bar, next to the theme selector.
- **Dicom Cleaner** / **Dicom Anonymizer**: the **Find studies** and run buttons (**Anonymize N studies**, **Clean N studies**) show a busy label (Querying…, Retrieving & anonymizing…, Retrieving & sending…) while a C-FIND/C-MOVE/C-STORE is in flight, instead of giving no feedback until the page navigates.
- The detailed per-step DIMSE log (Associate/C-FIND/C-STORE/Release, SOP Classes negotiated, the raw association log) is now collapsed behind a closed-by-default **Show details** toggle everywhere the shared result view is used, leaving just the pass/fail badge and a one-line summary visible by default.
- Every bare `<fieldset>`/`<legend>` and `<details>`/`<summary>` in the app (previously falling back to raw, inconsistent browser chrome in a few spots — most visibly Dicom Cleaner's Redact region and Send back as sections) now shares the same styling as the rest of the form; number inputs (ports, timeouts, Dicom Cleaner's redact-region X/Y/Width/Height) no longer stretch to fill their grid column.
- **Dicom Router**: new fourth product (`app/router_scheduler.py`, `app/routes/route_rules.py`) — manages scheduled C-FIND rules. A background scheduler runs each active rule's C-FIND on a timer or daily schedule and records new studies (`RouteRule`/`RouteRun` in `app/store.py`). A rule with destination nodes configured additionally C-MOVEs each new match to this workstation's local Storage SCP and C-STOREs it on to those destinations, retrying automatically next run if the retrieve or forward failed. Studies are only marked "seen" once fully handled, and that marking is now per-study rather than batched at the end of a run, so an interrupted run never redoes or loses completed work. The page (rules list, edit, delete, manual **Run now**, and a per-rule run history showing every match's status: found/retrieved/forwarded/failed, plus whether the run itself completed or was interrupted) is available both inside the main Dicommunication window at `/router` and as its own Start-menu tool at `/dicom-router/` (`--profile dicom-router`), same as Dicomtag Analytics and Dicom Anonymizer: own Windows MSI Feature + Desktop-shortcut sub-feature, own self-contained `Dicom Router.app` bundle in the macOS DMG.
- **Dicom Router**: each rule now has its own **Start** / **Pause** / **Stop** controls, independent of its schedule (`RouteRule.status`: active/paused/stopped, replacing the earlier plain enabled flag). Pause and Stop interrupt a run that's already in progress — cooperatively, between studies rather than mid-association, so nothing already retrieved/forwarded is redone — not just future scheduled runs. Start always runs the rule immediately and computes a fresh next scheduled time. Manual runs (**Run now**, and the run Start triggers) execute in a background thread instead of blocking the request, so the rule list can show a live **Running** badge and Pause/Stop stay clickable while a batch is still going.
- **Dicom Router**: configured route rules moved out of a table on the route rules page and into the sidebar, under **Dicom Router**, each with a small status dot (green active, amber paused, gray stopped, pulsing accent while a run is actually in progress) for an at-a-glance overview without opening the page — visible from anywhere in the app, not just `/router`. Clicking a rule opens its detail page (formerly just run history), which now also carries its **Edit** / **Start** / **Resume** / **Pause** / **Stop** / **Run now** / **Delete** actions, since the table that used to hold them is gone. The route rules page itself is now just the add/edit form.
- **Dicomtag Analytics**: **Retrieve report text** now has **Findings** / **Impression** checkboxes (both on by default, next to the retrieve note) so a field that isn't used in a given environment can be dropped entirely — from the summary card section, the overview table column, the raw Content Sequence tree (nested children under that concept are pruned too, not just the top-level entry), and the CSV/JSON export. Unrelated to the DICOM query itself: the C-MOVE/C-STORE still retrieves the whole report, this only controls what's parsed out and shown.
- **Dicomtag Analytics**: six fixes/polish items from live use of the new Study Date picker and query results.
  - The **Today** / **Yesterday** / **Last 7 days** / **Last 30 days** / **This month** / **Clear** preset buttons did nothing when clicked. The date-tools box stops clicks from bubbling to the parent `<label>` (so blank space doesn't toggle its "include as return column" checkbox), but that `stopPropagation()` also silently swallowed the click before it ever reached the delegated handler that applies the preset — now the box applies the preset itself before stopping propagation.
  - The focus border on inputs/selects (the gradient ring shown while editing a field) is thicker (1.5px → 3px) so it reads clearly instead of being a thin line.
  - The **Stop** button (shown while a query is running) is now red instead of the default neutral button color, so it's unambiguous which button cancels the query.
  - **List SR reports** and **Retrieve report text** replaced the results panel with no way back to the original query results table. Added a **← Back to results** button on both follow-up views that restores the previous view (client-side, no re-query) — a stack, so retrieving report text from the SR list and going back returns to the SR list, and going back again returns to the original table.
  - Structured Report contents (the retrieved report cards) had no way to jump to a specific patient in a long list. Added a search box that filters both the overview table and the report cards together by patient name, ID, accession number, document title, findings, or impression text.
  - A query that hits the 2000-row display cap now shows a proactive confirmation banner ("Continuing could have a significant impact on the performance of the PACS") with a **Continue anyway** button instead of silently staying capped or (for Count patients by name) silently auto-re-querying without the cap — both now require this same explicit opt-in before re-querying up to 50000 rows.
- Rebranded the sidebar/topbar mark and every installed app icon (Windows `.ico`, macOS `.icns`, browser favicon — Docker has no separate OS-level icon, so the favicon covers it too) from the Sansation Bold "A" glyph to the arnout.pro brand mark (multicolor geometric "A"), sourced from [`arnoutpro/pacsadministration`](https://github.com/arnoutpro/pacsadministration)'s `public/icon-512-transparent.png`. The topbar mark was previously a live CSS aurora-gradient animation clipped to the glyph; since the new mark is already a static multicolor image, that animation (and the JS that kept its clip-path in sync with font loading) is gone, replaced by a plain image using the same `favicon.svg` that also feeds the installer icons.
- The main content column was capped at `max-width: 1100px` on every page except Logs and Dicomtag Analytics, which had already opted out (`max-width: none`) — so every other page (Dicom Anonymizer, Tag Editor, Configuration, Testbench, Worklist, the Dashboard) stayed a fixed, comparatively narrow width no matter how wide the browser window actually was. Raised the default to `1600px`, which noticeably reduces the wasted space on a normal 1440–1920px desktop window without making two-column forms uncomfortably wide.
- **Dicom Anonymizer**: new third product — `--profile dicom-anonymizer` (or `python -m app --profile dicom-anonymizer`) mounts it at `/anonymize/`, same pattern as Dicomtag Analytics, with its own Windows MSI Start Menu / Desktop shortcut and macOS `Dicom Anonymizer.app` bundle (see the Windows install / macOS DMG entries above). Study-level C-FIND on Patient ID / Accession Number / Study Date (required) / Modality, then pick which studies to anonymize and at what level: **Study** anonymizes exactly the checked studies; **Series** or **Image** C-MOVEs every series or image inside them (v1 has no per-series/per-image picker yet — check only the studies you actually want). Four modes: **Nuke** rebuilds each instance from only the tags a DICOM viewer needs to open it (Rows, Columns, pixel data, fresh Study/Series/SOP Instance UIDs) and drops everything else; **Fuzz** keeps every tag but scrambles its value, leaving pixel data and image-structure tags alone so it still decodes; **Remove patient information** only touches a curated list of ~50 patient-identifying tags (roughly DICOM PS3.15 Annex E), erased or scrambled; **Custom** exposes that same tag list, grouped by category, for a per-tag keep / erase / replace-with decision. Every mode routes Study/Series/SOP Instance UIDs through one shared map per run, so instances that shared a UID before anonymizing still do afterward instead of each landing in its own orphan study. Output is loose `.dcm` files in a new subfolder, or a ZIP (7z is not implemented yet); every file and folder name is built from the anonymized UIDs, never the originals, so a filename can't leak PHI regardless of mode.
- **Tag Editor**: new tool. Corrects `Tamar Report Final Sign Timestamp` (07a3,10fb) and `Tamar Report Study Last Composed By` (07a5,1040) — private ELSCINT1 tags CS PACS REPORT writes onto every instance in a study — for reports stuck because one of them didn't get set, then C-STOREs the fix back. **Seed test studies** C-STOREs two throwaway studies (patient `ARNPRO^TESTBENCH`) — one with both tags present but blank, one with them entirely absent — so Push can be tested against the actual missing-data case without touching a real patient; needs no Accept C-STORE, same as the C-STORE test tool. **Find Study Instance UID** resolves it from Accession Number and Study Date (both required) via a plain C-FIND, no Accept C-STORE needed for that step. **Fetch** C-MOVEs the study (or one series) and shows current values per instance; **Push** overwrites only the field(s) given and re-stores every retrieved instance, since Vue mirrors both tags across the whole study. Only ever overwrites a tag that is already present — never invents one on an instance that never had it; if the real stuck case has the tag entirely absent rather than present-and-blank, Push can't fix it as built. The local Storage SCP now also accepts common image SOP Classes (CT, MR, DX, CR, US, Secondary Capture, NM, PET, XA, RF, mammography) alongside Structured Reports, so this and future retrieve-based tools aren't limited to SR. **Fetch now shows `(present, empty)` vs `(not present)` for these two tags** instead of the same blank cell for both — that distinction is exactly what decides whether Push can do anything, so it needs to be visible. Tested once against a real Vue archive, but only on an already-complete study: C-MOVE and C-STORE both reported success without the stored object actually changing — that shows Vue ignores a C-STORE that changes an already-filled field, not what happens with a genuinely missing value (Seed test studies exists to check that). A separate distribution log shows these two fields are required input to Vue's own report-distribution step, not something an inbound HL7 message could supply — so an HL7-based fix isn't a workable direction; a re-open/re-sign action in Vue's report UI, or a Philips/Vue support escalation, look more promising.
- **Dicomtag Analytics**: Modalities in Study is now a row of toggle chips for the common codes (CR, CT, DX, MG, MR, NM, OT, PT, RF, SC, SR, US, XA) instead of a single free-text box — pick several (for example CR and DX) to match any of them, since `ModalitiesInStudy` is a multi-valued DICOM key on the wire regardless of UI. The text field underneath is still there for uncommon codes and stays in sync both ways (typing into it checks the matching chips; checking chips writes the backslash-joined value into it). Study Date gets preset buttons (Today, Yesterday, Last 7/30 days, This month) and a From/To date picker on top of the same text field, which still takes manual DICOM date syntax (single day, or an open-ended range) for anything the pickers can't express.
- **Dicomtag Analytics** is the new name of the second Start-menu tool (was Vue PACS Database Analytics). Window title, Help, About, README, and the MSI shortcut match. `--profile dicomtag-analytics` opens it; `vue-analytics` still works.
- README screenshots of the Dicommunication dashboard and Dicomtag Analytics (query + Structured Report retrieve). Synthetic lab studies, not clinical data.
- **Dicomtag Analytics**: retrieve C-MOVEs each listed SR on its own association (Vue often accepts only one C-MOVE per association, which previously returned a single patient’s report). The buttons show the study / series count. The summary is Retrieved N of M. List / retrieve use the full result table, not a Study Instance UID left in the query form. Cap is 200 studies and 200 series. Copy / CSV / JSON read a hidden textarea so the buttons work after HTMX swaps.
- **Dicomtag Analytics**: retrieve error names the listen AE Title and port Vue must use as C-MOVE destination, and says Present as (virtual calling AE) is not that destination. Query shows when SR C-STORE is off, with a link to Local DICOM AE.
- **Dicomtag Analytics**: **List SR reports** after a Study query (Series C-FIND, modality SR, same Study Instance UID). **Retrieve report text** C-MOVEs those series to this AE when Accept C-STORE is on, then flattens the DICOM Content Sequence. JSON/CSV export includes Findings and Impression as columns plus the full report text. No language model.
- **Dicomtag Analytics**: **Count patients by name** button on a Study-level query result. Patient Name, Modality, Study Date and Tamar Practice Settings Code (the radiology department, `07a3,105c`) are already Study-level search keys, so no new query level was needed — filter on those, run the query, then click Count patients by name to see a table of "starts with A: 500, starts with B: 1300, ..." counts, one row per first letter of the patient's family name (`#` for anything non-alphabetic). Counts distinct patients (deduplicated by Patient ID, falling back to Patient Name when Patient ID is blank), not study rows, so a patient with three studies in range counts once. Starts from the already-exported result (no extra C-FIND) and shows an approximate count immediately; if that first pass hit the 2000-record display cap, it automatically re-runs the same query in the background asking only for Patient Name/ID (so it stays light) with the cap lifted to 50000, and replaces the approximate numbers with an exact count once that returns — no need to narrow the date range and click again by hand. Only if even that uncapped pass is exceeded (50000+ matching studies) does it fall back to telling you to narrow the filters yourself.
- **Dicomtag Analytics** Query: DICOM keys are a compact tree (checkboxes kept); results sit on the right of the filters so tables can use the remaining width. Query duration is folded under Timing. Stop cancels an in-flight query in the browser. Study Date is required at Study level.
- Dicommunication and Dicomtag Analytics share a white admin-app shell: A mark in the top-left (full-palette aurora clipped to Sansation A), left menu, white panels. Dark and Professional remain in the theme menu.
- **Dicomtag Analytics**: own Start-menu tool from the Dicommunication installer (formerly C-FIND Advanced). Query Vue PACS with Study Root C-FIND at Study / Series / Image, including optional ELSCINT1 keys. **Tamar Assign To Doctor** is a confirmed matching key on Vue 12.2.8 (used with Modalities in Study); other Vue tags stay experimental. Shared config with Dicommunication; no other Test tools in that window.
- Sidebar is a two-level tree (Test tools → Connectivity / DIMSE / HL7). Click **Test tools** (or a category) to fold it out; groups start folded. **About** and **Help** sit on one compact row.
- PDF to DICOM: checking **Generate Patient Name / ID** fills those fields immediately. Scan and every upload path accept **PDF only**.
- Sidebar **About** and **Help** buttons: About shows the running version and this installation; Help is the in-app administrator guide (each screen and tool, including HL7 Advanced troubleshooting).
- **PDF to DICOM** (`pdf-store`): import PDF files, a ZIP of PDFs, or a local directory; wrap each as Encapsulated PDF Storage; optionally C-STORE to a PACS.
- App chrome matches the quiet marketing site: squared corners (no pills), opaque panels instead of glass, slate-grey light mode, near-black dark mode, and bright cyan / amber / teal / rose accents on metrics, nav, and primary actions.
- HL7 send: MSH-10, ORC-1, OBR-31, and OBR-25 stamps sit behind **Advanced troubleshooting**, with a short note on what each field actually changes (and that an ACK is still not a PACS update).
- HL7 send: the UI can set ORC-1 to XO (change order) and put OBR-31 into a CE `id^text`. A new MSH-10 alone is not an order update. The Send result also repeats OBR-25 and adds a Hint when an ACK is likely not a PACS update.
- HL7 send: XO also stamps ORC-9. OBR-31 CE now fills an empty identifier (`arnout.pro^arnout.pro SEH` instead of `^arnout.pro SEH`). A **Set OBR-25 to SC** checkbox tests the usual completed-exam skip; an ACK still does not rewrite images already in PACS.
- HL7 send: **ORC-1 on change** can stamp Vue / IS Link **SC** (update order). XO is not in the Vue order-control table; a Mirth ACK is not Vue applying the order.
- HL7 send: if Vue **IS Link is empty** after an ACK, Host/Port is not the IS Link listener. The ACK step shows **MSH-3** (who answered). Hints say to send to IS Link’s listen host:port from IS Link Configuration — no Mirth access required.
- HL7 send: Philips Vue **10010** can be the HL7 VIP **and** IS Link’s Listener Port Number. The Listeners page is settings, not the queue — look at **Queues & Notifications**. Control Port (often 2112) is not MLLP. The transcript also repeats **MSH-5 / MSH-6**.

## 0.3.0

HL7 send, native desktop window, Mac DMG, app icon, denser chrome, and MSI GitHub Packages.

- HL7 send: paste or save an HL7 v2 message and send it over TCP (MLLP by default) to a host:port. This is a sender, not a message analyzer; the result shows the raw ACK / MSA-1.
- HL7 send: the message box wraps long pipe-delimited lines. A Segments view shows one row per segment (MSH, PID, OBR, …); Raw is the full paste.
- HL7 send: the Send result shows MSH-10, ORC-1, and OBR-31 as they went on the wire. The UI can stamp a new Message Control ID so a resend is not treated as a duplicate. An ACK still only means the engine accepted the bytes.
- Frozen Mac and Windows builds open the UI in a native app window (WKWebView / Edge WebView2), not a Safari or Chrome tab. `--browser` still uses the system browser; `--no-browser` is server-only.
- Mac DMG: Finder launches show the native window. PyInstaller argv emulation was fighting Cocoa/pywebview (Dock icon and a live process, no window). Frozen launches also append `~/.dicommunication/launch.log`.
- Dock, Finder, the Windows Start menu, and the native window use the **Sansation Bold** capital A (same letter as the watermark), not a geometric stand-in and not PyInstaller’s floppy-disk icon.
- macOS Apple Silicon DMG: CI freezes `Dicommunication.app` and attaches `dicommunication-<version>-macos-arm64.dmg` to `v*` GitHub Releases. The already-cut `v0.2.0` tag can get a DMG without a new version: **Actions → macOS DMG → Run workflow** with `release_tag=v0.2.0`.
- Version tags also publish `dicommunication.msi` to GitHub Packages (NuGet). The already-cut `v0.2.0` MSI can be wrapped without rebuilding: **Actions → Windows MSI → Run workflow** with `nuget_from_release=v0.2.0`.
- Page chrome is denser across Dashboard, Configured nodes, Testbench, Worklist, and tool pages: tighter headers, panels, forms, tables, and buttons. Logs still uses leftover height for the live viewer.
- Log level and other `<select>` menus use the themed glass panel in Dark mode, so the OS does not paint a white popup.

## 0.2.0

Application logging and an in-app log viewer.

- Rotating `dicommunication.log` next to config (level, max file size, kept rotations)
- **Logs** page: settings, live tail, download, clear
- `INFO` for startup, configuration, tool runs, and MWL SCP; `DEBUG` for HTTP
- Windows MSI version follows `app.__version__`; a `v*` tag publishes the MSI on the GitHub Release

## 0.1.0

First packaged workstation: FastAPI + HTMX UI, DICOM tools, Docker image, and Windows MSI.
