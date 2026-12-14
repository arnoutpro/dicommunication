<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/banner-dark.svg">
  <img alt="Dicommunication — a low-code DICOM connectivity & PACS admin toolkit for PACS admins, imaging IT and biomedical engineering: seven products in one app, for Windows, macOS and Docker" src="docs/banner.svg">
</picture>

# Arnout.pro Dicommunication Tool

A low-code DICOM communication validator and PACS admin toolkit.

**Free to use, source available.** The source is public so you can read it and download builds. You may use Dicommunication, also inside your organisation and for clients, under the [Dicommunication Licence](LICENSE); you may not sell it, publish modified versions (a GitHub fork to read the code and test it privately is fine) or use it as a library. The licences of the components inside it are in [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt). Issues are welcome (see [CONTRIBUTING.md](CONTRIBUTING.md)); pull requests are not accepted.

Dicommunication is a web application for PACS administrators, imaging IT and biomedical engineering. Configure this computer as a DICOM Application Entity, register remote nodes (PACS, Orthanc, RIS/MWL, modalities), impersonate extra calling AE Titles, and run the checks a connectivity ticket actually needs: network PING, C-ECHO, simulated C-STORE, PDF to Encapsulated PDF Storage, Study Root C-FIND (Study, Series and Image level), Modality Worklist C-FIND, and HL7 v2 send over MLLP. On top of that it works on studies: query, retrieve and **anonymize** them, **redact** burned-in pixel data, **route** new studies on a schedule, **send** individual studies from one archive to another, **watch folders** for PDFs and DICOM files and forward what lands there, and **import** a folder, ZIP or 7z of DICOM files into a PACS. Images are retrieved with C-GET or C-MOVE, chosen per remote node: with C-GET (tried first) nothing has to be registered on the PACS and no connection back to this computer is needed, and **Test connection** on a node shows what that PACS supports.

It is **one application with nine tabs**, picked with the tool switcher at the top of the left sidebar. Each tab has its own pages in the sidebar below it. The **Dashboard** (with the C-ECHO board and Node health) opens from the logo in the top left and selects no tab:

| Product | What it is for |
| --- | --- |
| **DIMSE** | The DICOM network tools: Testbench, Network PING, C-ECHO, DICOMweb checks (QIDO-RS, WADO-RS, optional STOW-RS), C-FIND, MWL C-FIND, Worklist, C-STORE, Send Image to PACS, PDF to DICOM, Tag Editor and DICOM Tag Compare |
| **HL7** | HL7 send and the HL7 Analyzer |
| **FHIR** | The FHIR Analyzer |
| **Dicomtag Analytics** | Study Root C-FIND at Study, Series or Image level with any DICOM tag (including Vue ELSCINT1 keys), saved queries, and listing and retrieving DICOM Structured Reports |
| **Dicom Anonymizer** | Query a PACS, pick studies and series, retrieve them, anonymize them (four modes) and export them to a folder or a ZIP |
| **Dicom Router** | Scheduled C-FIND rules with optional retrieve-and-forward, rules that watch a folder and send new PDFs or DICOM files (loose files, study folders, `.zip` and `.7z`) to a PACS, and a status dashboard with a chart per rule |
| **Dicom Send** | Find studies on one registered archive with the Dicomtag Analytics query form (Study level), pick them and send them to another registered archive (C-FIND, then a C-GET or C-MOVE retrieve here and C-STORE onward), with their original UIDs |
| **Dicom Pixel Redact** | Query, retrieve (C-GET or C-MOVE), black out a rectangle of burned-in pixel data and send the result back over C-STORE |
| **Dicom Import** | Scan a folder, ZIP or 7z file (DICOMDIR and/or loose DICOM files, also inside .zip and .7z files, and `.ami` files that pack a whole series), change patient and exam details, and send the images to a PACS |

**Configuration** (Local AE, virtual AE titles, remote nodes, import / export of settings, users, security, audit log and logs) sits at the bottom of the left sidebar and is shared by every product. It is for administrators. **About** (the running version) and **Help** (the PDF manual, opened in a new tab) are in the top bar, next to the theme switcher (light, dark, follows the device, professional dark).

Three ways to run it:

- **Windows**: an MSI that installs a background service you open in the browser ([Windows MSI](#windows-msi)).
- **macOS** (Apple Silicon): a DMG with a package that installs a background service the same way ([macOS DMG](#macos-dmg)).
- **Docker Compose**: everywhere else, and for development ([Run it](#run-it)).

Sign-in with roles, HTTPS and an audit log are built in and turn on when the app can be reached from another computer, or always in the two installers ([Security](#security)).

The web UI is FastAPI + HTMX. DICOM uses pynetdicom/pydicom. New test tools are Python plugins: drop a file in `app/tools/` and it appears in the DIMSE sidebar. The look is deliberately flat and dense (square corners, thin lines, small type, tooltips instead of long help text); see [DESIGN.md](DESIGN.md).

Open [http://127.0.0.1:8080](http://127.0.0.1:8080).

## Screenshots

The screenshots follow your GitHub theme (light or dark). They come from a demo setup with made-up nodes and patient names, not clinical data. All pages from 0.14, in both themes, are in [docs/screenshots/0.14](docs/screenshots/0.14); the pages added since are in [docs/screenshots/0.15](docs/screenshots/0.15) and [docs/screenshots/0.18](docs/screenshots/0.18).

**Dashboard: remote nodes, answer time over the last day, this workstation and the router**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.22/dark/dashboard.png">
  <img alt="Dashboard: remote nodes, answer time over the last day, this workstation and the router" src="docs/screenshots/0.22/light/dashboard.png">
</picture>

**Dicomtag Analytics: query a PACS on any DICOM tag**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.14/dark/c-find-advanced.png">
  <img alt="Dicomtag Analytics: query a PACS on any DICOM tag" src="docs/screenshots/0.14/light/c-find-advanced.png">
</picture>

**Dicom Anonymizer**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.14/dark/anonymize.png">
  <img alt="Dicom Anonymizer" src="docs/screenshots/0.14/light/anonymize.png">
</picture>

**Dicom Router: route rules**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.14/dark/router.png">
  <img alt="Dicom Router: route rules" src="docs/screenshots/0.14/light/router.png">
</picture>

**Dicom Send: find studies on one archive, pick them and send them to another**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.15/dark/dicom-send.png">
  <img alt="Dicom Send: find studies on one archive, pick them and send them to another" src="docs/screenshots/0.15/light/dicom-send.png">
</picture>

**Dicom Pixel Redact: the Verify, Read back and Originals steps of a run**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.18/dark/cleaner-verify.png">
  <img alt="Dicom Pixel Redact: the Verify, Read back and Originals steps of a run" src="docs/screenshots/0.18/light/cleaner-verify.png">
</picture>

**Dicom Anonymizer: the Verify step after the export is written**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.18/dark/anonymize-verify.png">
  <img alt="Dicom Anonymizer: the Verify step after the export is written" src="docs/screenshots/0.18/light/anonymize-verify.png">
</picture>

**DICOMweb checks: a saved node with a DICOMweb URL, checked with QIDO-RS and WADO-RS**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.18/dark/dicomweb.png">
  <img alt="DICOMweb checks: a saved node with a DICOMweb URL, checked with QIDO-RS and WADO-RS" src="docs/screenshots/0.18/light/dicomweb.png">
</picture>

**Remote nodes: the DICOMweb URL and the WADO-RS, QIDO-RS and STOW-RS choices on a node**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.18/dark/config-remotes-dicomweb.png">
  <img alt="Remote nodes: the DICOMweb URL and the WADO-RS, QIDO-RS and STOW-RS choices on a node" src="docs/screenshots/0.18/light/config-remotes-dicomweb.png">
</picture>

**Remote nodes: DICOM TLS on a node, and Test connection explaining why a certificate is not trusted**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.19/dark/config-remotes-tls.png">
  <img alt="Remote nodes: DICOM TLS on a node, and Test connection explaining why a certificate is not trusted" src="docs/screenshots/0.19/light/config-remotes-tls.png">
</picture>

**Local DICOM AE: securing this workstation's listener with TLS**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.19/dark/config-local-tls.png">
  <img alt="Local DICOM AE: securing this workstation's listener with TLS" src="docs/screenshots/0.19/light/config-local-tls.png">
</picture>

**Node health: every node checked with a C-ECHO on a schedule, with the reason a node is down**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.20/dark/node-health.png">
  <img alt="Node health: every node checked with a C-ECHO on a schedule, with the reason a node is down" src="docs/screenshots/0.20/light/node-health.png">
</picture>

**Test connection: each check with its reason, and a text report to download for a ticket or a vendor**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.20/dark/config-remotes-test-report.png">
  <img alt="Test connection: each check with its reason, and a text report to download for a ticket or a vendor" src="docs/screenshots/0.20/light/config-remotes-test-report.png">
</picture>

**Node health settings: schedule and webhook alerts**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.20/dark/config-node-health.png">
  <img alt="Node health settings: schedule and webhook alerts" src="docs/screenshots/0.20/light/config-node-health.png">
</picture>

**Update check: a newer release shown on the About page and in the sidebar, nothing downloaded**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.21/dark/about-update.png">
  <img alt="Update check: a newer release shown on the About page and in the sidebar, nothing downloaded" src="docs/screenshots/0.21/light/about-update.png">
</picture>

**Update check settings: the switch, Check now and the status**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.21/dark/config-updates.png">
  <img alt="Update check settings: the switch, Check now and the status" src="docs/screenshots/0.21/light/config-updates.png">
</picture>

**Dicom Router: a rule that watches a folder for DICOM files**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.15/dark/router-dicom-watch.png">
  <img alt="Dicom Router: a rule that watches a folder for DICOM files" src="docs/screenshots/0.15/light/router-dicom-watch.png">
</picture>

**Send Image to PACS**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.14/dark/send-image.png">
  <img alt="Send Image to PACS" src="docs/screenshots/0.14/light/send-image.png">
</picture>

**Worklist: query a DMWL or serve a local worklist**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/0.14/dark/worklist.png">
  <img alt="Worklist: query a DMWL or serve a local worklist" src="docs/screenshots/0.14/light/worklist.png">
</picture>

## What's new in 0.25.1

- **Exams per day on the dashboard.** A stacked bar chart of the exams of one department per day and modality, for example radiology (Practice Settings Code `24_01`). A saved Analytics query picks the studies; the code is read from one image of each new study, because the Vue PACS ignores it in a C-FIND. Off by default, set up under *Configuration > Exams per day*. Only counts are kept.

- **About page: the TLS line is right again.** The "It does not" column said the app does not speak DICOM TLS and that DICOM traffic is not encrypted. That has been wrong since 0.19, when optional DICOM TLS was added. It now says HL7 is sent in the clear and that DICOM is encrypted only when DICOM TLS is switched on.

## What's new in 0.25.0

- **Dicom Cleaner is now Dicom Pixel Redact.** The page moves from `/tools/dicom-cleaner` to `/tools/dicom-pixel-redact`, and its tool id to `dicom-pixel-redact`. The old URLs redirect, and results already saved are re-labelled when the app starts. Lines already in `audit.log` keep the old path, because the log is never edited; filter on both paths when searching it.

## What's new in 0.24.0

- **The installed app has an icon again.** Windows: the Start-menu shortcut shows the app icon, and the installer has two checkboxes, *Add to the Start menu* (on) and *Add to the desktop* (off). macOS: the shortcut in Applications is a small *Dicommunication* app with the icon, so it shows in Launchpad and Spotlight (`sudo dicommunication service shortcut off` removes it). ZimaOS and CasaOS: importing `docker-compose.yml` gives a dashboard icon that opens the web interface.
- **A flat app icon.** The Windows and macOS icons are the multicolour A on a flat white tile, without the dark tile, glow and shadow.

## What's new in 0.23.0

- **Dicom Import can attach a study to a worklist order.** Each study has an *Attach to a worklist order* section: search this workstation's worklist or a remote node that provides a worklist, pick the order, and the images are sent with the order's patient, accession number and Study Instance UID and a Request Attributes sequence for its procedure. An order for another patient than the one in the images is flagged before sending. See [Dicom Import](#dicom-import-toolsdicom-import).

## What's new in 0.22.1

- **Download links for the new version.** When a newer release has its installers attached on GitHub, the About page, the dashboard and the Updates page show a *Download the Windows installer* and a *Download the macOS installer* link. They are plain links that your browser follows; the app itself still downloads and installs nothing.

## What's new in 0.22.0

- **A new dashboard.** Four tiles (remote nodes answering, this workstation with its listeners, Node health, Dicom Router), a chart of how fast every node answered over the last 24 hours, a status ring, and a node table with a strip of the day's checks, the uptime and the last answer time. Without Node health it falls back to the last C-ECHO.
- **DIMSE, HL7 and FHIR have their own tabs.** The Dicommunication tab is replaced by three tabs by protocol. DIMSE has a search box (press `/`). The dashboard, C-ECHO board and Node health open from the logo.

## What's new in 0.21.3

- **The macOS installer can check HTTPS certificates of public servers.** The update check failed there with "unable to get local issuer certificate", because the bundled Python has no root certificates. The app now carries the public ones and uses them for the update check, DICOMweb nodes, webhooks and DICOM TLS nodes without a CA file of their own.

## What's new in 0.21.2

- **A *Check for updates* button on the About page.** It asks GitHub once, now, even while the daily [update check](#update-check) is off (the default), and says whether a newer release exists, with a link to its release notes. Administrators only.

## What's new in 0.21.1

- **A clearer reason when a TLS node closes the connection.** Some systems drop the alert that says why a certificate was refused and just close the connection after the handshake. *Test connection* now says the node closed the connection during the TLS handshake and may have refused this side's certificate, instead of only "Association aborted".

## What's new in 0.21

The full list is in [CHANGELOG.md](CHANGELOG.md).

- **[Update check](#update-check).** Off by default. Once a day the app looks at GitHub's public release list and, when a newer release exists, says so on the About page and in the sidebar, with a link to the release notes. It only tells: nothing is downloaded or installed, and the request carries nothing about the installation.

## What's new in 0.20.1

- **A downloadable report of a node test.** Under the result of *Test connection*, *Download a report (.txt)* saves the node's connection settings and every check with its reason as one text file, for a ticket or a vendor.

## What's new in 0.20

The full list is in [CHANGELOG.md](CHANGELOG.md).

- **[Node health](#node-health).** A C-ECHO against every remote node on a schedule (off by default), a status page, and an alert when a node stops answering or answers again: in the app log, the audit log and, with a webhook URL, a message in Slack, Mattermost or Teams.
- **DICOMweb in the C-FIND tool and Send Image.** On a node set to QIDO-RS or STOW-RS they query and store over DICOMweb, and Dicomtag Analytics names its steps QIDO-RS instead of C-FIND.

## What's new in 0.19

The full list is in [CHANGELOG.md](CHANGELOG.md).

- **Optional DICOM TLS.** A remote node can be set to use [TLS](#dicom-tls-optional) (off by default), with certificate checks and an optional client certificate, and this workstation's listener can be secured the same way. When a TLS connection fails, Test connection says why in plain words.
- **QIDO-RS queries fetch every page** with `offset`, so a long result list is no longer cut off at the server's page size.
- **The audit entry of a run says `via=dimse` or the DICOMweb methods used.**

## What's new in 0.18

The full list is in [CHANGELOG.md](CHANGELOG.md).

**The Pixel Redact and the Anonymizer check their own output**

- **Dicom Pixel Redact: Verify.** After the rectangle is blacked out, each cleaned image is read again and the region must really be black (or hold only the label), with Burned-In Annotation set to NO. An image that fails is not sent and the run fails.
- **Dicom Pixel Redact: Read back.** After the C-STORE the destination is asked, with an Image-level C-FIND, which of the stored images it lists. A PACS that accepted images it does not list makes the run a **Fail**. A PACS that cannot answer that query gets a note that the storage is not confirmed, which is not a failure.
- **Dicom Pixel Redact: Originals.** When the cleaned copies go back to the same PACS under new UIDs, the result says the originals with the burned-in text are still there.
- **Dicom Anonymizer: Verify.** Before the export is archived, every written file is read again and searched for the original patient name, IDs, accession number, birth date and UIDs, wherever they sit (sequences, private tags and free text too). A file that still holds one makes the run a **Fail** that names the tag, never the value. In Custom mode what you chose to keep is a note, not a failure.

**One audit entry for each run**

- A run of the Anonymizer, Pixel Redact, Tag Editor (push and seed), Dicom Send, Send Image to PACS, PDF to DICOM, **Dicom Router** (scheduled, Start and Run now) or **Dicom Import** now writes its own entry in the [audit log](#security): the node, mode and counts, whether it passed (with the failing steps), who started it, and a short fingerprint of the studies. Never a patient name, ID, study UID or error text.

**DICOMweb checks**

- A new tool, [DICOMweb checks](#dicomweb-checks-toolsdicomweb): reachability and certificate, QIDO-RS, WADO-RS and, only when you tick it, a STOW-RS test instance.
- A remote node can have a [DICOMweb URL](#dicomweb-on-a-saved-node). Per node you can then retrieve with **WADO-RS**, find studies with **QIDO-RS** and store with **STOW-RS** instead of C-GET/C-MOVE, C-FIND and C-STORE, in the Anonymizer, Pixel Redact, Dicom Send, Tag Editor, Dicomtag Analytics, Router and Dicom Import. The node's Authorization value is never shown again or exported, and Test connection runs the DICOMweb checks too.

## What's new in 0.17

The full list is in [CHANGELOG.md](CHANGELOG.md).

**C-GET (0.17.0)**

- **Images can now be retrieved with C-GET**, where the PACS sends them back on the same connection: nothing to register on the PACS and no connection back to this computer, so it also works through NAT and firewalls.
- **Per remote node**, under Configuration, *Retrieve images with*: **Auto** (default) tries C-GET and falls back to C-MOVE, **C-GET only**, or **C-MOVE only**. The form explains the difference.
- **Accept C-STORE is only needed for C-MOVE** now. The Anonymizer, Pixel Redact, Dicom Send, Tag Editor, Dicom Router, the quick viewer and Retrieve report text all use the new setting, and the result says which method delivered. Tested against a pynetdicom PACS, not yet against a commercial one.

**A smoother Pixel Redact label and Known gaps (0.17.5)**

- **The Dicom Pixel Redact's label is drawn smoothly.** The optional text stamped on the black box is now anti-aliased, in normal upper and lower case, and sized to fit the box.
- **A *Known gaps* section** in this README says plainly what is not built or not proven yet.

**Help is the PDF manual (0.17.2)**

- **The built-in Help page is gone.** The *Help* button in the top bar opens the PDF manual in a new tab, and old `/help` links redirect to it. The manual ships inside the app and describes 0.17.1 (C-GET, the retrieve method, Test connection). A build without it redirects to the hosted copy.

**Test connection and clearer results (0.17.1)**

- **Test connection** on Configuration, Remote DICOM nodes (on the form before you save, and per saved node): checks the association, C-ECHO, C-FIND, C-GET and the C-MOVE destination, and says what *Retrieve images with* will do for that node. Nothing is stored or retrieved.
- **The result and the log say which method retrieved the images**, and why Auto fell back to C-MOVE when it did (Anonymizer, Pixel Redact and Dicom Send).

## What's new in 0.16

The full list is in [CHANGELOG.md](CHANGELOG.md).

**Dicom Import and the licence (0.16.0)**

- **Dicom Import reads `.ami` files**: one file that packs a whole series of DICOM files. It is recognised by its content, whatever its name, and every DICOM file inside is scanned, previewed and sent; nothing is unpacked to disk.
- **A refusal with 0xA700 comes with advice**: some PACS answer "refused: out of resources" for images they already hold; the result page says so and points at the New UIDs option.
- **The GPL-3.0 JPEG decoder is replaced** by `python-gdcm` and Pillow (permissive licences). **12-bit JPEG Extended can no longer be decoded**, which affects the quick viewer, the Pixel Redact and Dicom Import's decompression. The installers and the image grow by about 50 MB; the Docker image now builds on Python 3.12.
- **A licence and a list of third-party software**: the [Dicommunication Licence](LICENSE) (free to use, source available) and [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt), which the installers and the image carry.
- **Dicomtag Analytics** shows DICOM dates and times as dates and times in the table and the exports.

## What's new in 0.15

The full list is in [CHANGELOG.md](CHANGELOG.md). 0.15.6 and 0.15.7 are **beta** releases; 0.15.8, 0.15.9, 0.15.10 and 0.15.11 are regular releases; 0.15.4 was never released.

**Dicomtag Analytics: date times and Vue tags (0.15.11)**

- **Date-time values read as dates:** `20260617150738.000000` is shown, copied and exported as `2026-06-17 15:07:38`, so Excel reads a real date.
- **18 more Vue PACS (ELSCINT1) study tags** can be added as search or return keys (report, assignment and translate tags, Has Contrast, Image Type and others). Off by default.

**DICOM Tag Compare and Philips private SOP classes (0.15.10)**

- **A DICOM Tag Compare page** in a new General group: paste the tags of one to three DICOM objects to see which match, differ or exist in only one, with standard and private tag names; structured reports are compared by measurement; scrub and mask the patient identification. It runs in the browser and keeps nothing. Built in its own repository, `dicomtagcompare`, and taken in as checksummed files, like the analyzers.
- **The local listener accepts Philips private SOP Classes** (UID root `1.3.46.670589`) and labels them "Philips private SOP Class <UID>".

**HL7 and FHIR analyzers (0.15.9)**

- **An HL7 Analyzer** in the HL7 group of the sidebar: paste an HL7 v2 message to read it as a field list or a segment tree, check it, map it to a FHIR Bundle, scrub the patient data, compare it with its ACK, and build the ACK or an ORR/ORU stub. **Open in HL7 send** hands the message to the HL7 send page.
- **A FHIR Analyzer** in a new FHIR group: paste a FHIR resource or Bundle (JSON or XML) to read it, check it, scrub it, compare two resources and build an OperationOutcome. The HL7 Analyzer's *As FHIR* tab opens its Bundle there.
- Both run in the browser and keep nothing: no upload, no server log, no local storage. Their scripts are built in a separate repository and taken in as checksummed files; a new release there opens a pull request here.
- **The Docker image builds again** (it had stopped at a missing compiler since the 7z import arrived in 0.15.1).

**Dicomtag Analytics, Dicom Router and security (0.15.8)**

- **A quick viewer in Dicomtag Analytics.** A ribcage **View** button at the start of every Study and Series row opens the study's series and their images, SR reports as text, ECGs drawn as leads, PDFs in your browser's PDF viewer, and for any other object what it holds. Patient details are hidden until asked for; images are held in memory only. **Retrieve details** shows the associations, the C-MOVE answer and which SOP Classes were accepted or turned away.
- **Result columns can be moved** by dragging their headers; the order is kept in your browser and the exports follow it.
- **The status dashboard says which exams are new** and which were already in an earlier check. A series level Router rule no longer handles the same series again at every check.
- **A Router rule can write one JSON file per rule** (cumulative, each study once) instead of one file per day.
- **Passwords are hashed with Argon2id** (RFC 9106). Existing accounts are upgraded the next time their owner signs in.
- **The local Storage SCP accepts every storage SOP Class** (204), so a PACS can move ECGs, PDFs, mammography and other objects to this computer.
- The Windows MSI workflow no longer makes a NuGet package; the GitHub Release is the one download.

**Dicom Send (0.15.6, 0.15.7: beta)**

- **A new product: send studies from one archive to another.** Four steps: **1. Choose the archives** (Send from, Present as, Send to: registered nodes only, and the destination must differ from the source), **2. Find studies**, **3. Choose studies** (at Study, Series or Image level) and **4. Send**. Each checked selection is C-MOVEd to this workstation and C-STOREd to the destination with its original UIDs, so the destination gets an identical copy and the source is untouched. A prompt names both archives first. The images only pass through memory.
- **Find studies is the Dicomtag Analytics query form, at Study level (0.15.7).** The same Return / Field / Match value table, Study Date period menu, shortcuts, *More filters* (Study Description, Referring Physician and the other study keys, the Vue private ones such as Study Body Part, Patient Class and Study Reason) and *Add other DICOM tags*, without the Series and Image levels. The list shows the columns you tick as *Return*.
- **Text values are checked before they are sent (0.15.7).** A backslash, line breaks, a value longer than its field allows, or a character outside Latin-1 is refused with the field's name; `%` works as `*`; a value with an accent declares the Latin-1 character set in the query.
- **Dicom Anonymizer and Dicom Pixel Redact have more Find studies filters (0.15.7):** Study Description, and under *More filters* Referring Physician, Study Body Part, Patient Class and Study Reason.

**Dicom Router**

- **Watch a folder for DICOM files (0.15.5).** A new rule *Kind* sends the DICOM files, study folders and `.zip` / `.7z` files that land in a folder to a PACS, and moves each item to `Sent` when every image was stored. Items still being copied in wait. Nothing is edited on the way, and no file or folder names are stored.
- **Watch a folder for PDFs (0.14.1)** has an optional file name pattern such as `{PatientID}_{PatientName}_{Accession}`; the two folder kinds share the schedule, Start / Pause / Stop, Run now and the status dashboard.

**Dicom Import and the services**

- **Dicom Import reads `.zip` and `.7z` files (0.15.1).** Type the path of a folder or an archive, or use **Archive…**. A ZIP is read in place; a 7z is unpacked to a temporary folder that is deleted afterwards.
- **Present as can be a typed AE Title (0.15.2).** Every **Present as** dropdown has **Type an AE Title…**, so a calling AE Title no longer has to be saved as a virtual AE first.
- **Stop listening / Start listening (0.15.0).** A button on the Dashboard and on the Local DICOM AE page frees this workstation's DICOM port at once, so another program (a viewer such as MicroDicom) can use it, and takes it back when you start listening again. It only pauses the listener: your MWL SCP and C-STORE settings stay, and a pause survives a restart.
- **macOS (0.15.0): the service no longer ends up stopped after a port change or an upgrade** (it waits for launchd to let go of the old job before starting the new one).

**Installers and examples**

- The Windows installer is `dicommunication-<version>-win64.msi` (the word "headless" is gone from its name and from the docs). **The Windows MSI and the macOS DMG are no longer built when a tag is pushed**: start them yourself under Actions, on the version tag (0.15.1 and 0.15.3).
- The grey example values in the Tag Editor no longer look like real data (0.15.3).

## What's new in 0.14

The full list is in [CHANGELOG.md](CHANGELOG.md).

- **Dicom Router: watch a folder for PDFs (0.14.1).** A route rule has a *Kind*: query a PACS, or watch a folder and send each new PDF as a DICOM document, moving it to `Sent` or `Failed`. An optional file name pattern such as `{PatientID}_{PatientName}_{Accession}` reads the patient and study from the file name.
- **A new, flatter look.** Square corners and thin lines everywhere, 13 px type in the system font, plain blue on neutral greys, no icon tiles or striped rows. The sidebar is a tree with a solid colour on the selected row. Configuration moved from the top bar to the bottom of the left menu. The area where data is shown is one flat surface in every theme (white in the light theme).
- **Forms with the label on the left and the box beside it**, as wide as its content, with the explanation in a `?` tooltip instead of grey paragraphs, and advanced options folded away. Every tool and configuration page uses it. Dicomtag Analytics is now one flat table (Return, Field, Match value) with a Study Date period menu, a Modalities dropdown and a shortcuts menu instead of rows of buttons.
- **Dicom Anonymizer: see and pick the series.** Under each study, "Show series" lists its series (number, modality, description, images); only the ticked ones are anonymized. New export options: *All files in one folder* or *a subfolder per series*, and study and series folders named by their **description** (off by default, because a description can contain identifying text).
- **Nothing is lost silently when a PACS drops the connection.** Some PACS close the association after a few retrieves (seen with C-MOVE). The Anonymizer and the Pixel Redact now reconnect, list every series with how many images came back, and report a run with anything missing as a **Fail** that names what is missing.
- **Status dashboard (`/lite`) with history charts.** One bar chart per rule (and per status value) of exams per day for the last 7, 14 or 30 days, from counts the Router now keeps per study date. A dashed mark means no check that day. No patient data is stored.
- **Searching with wildcards in the Vue style.** `%123%` finds every Patient ID that contains 123; it is sent to the PACS as the DICOM wildcard `*123*`. `*` and `?` work as before.
- **Folder buttons say why they do nothing.** In the service editions there is no desktop, so the folder dialog cannot open there: the button is greyed and a line says to type the path.
- Dropdown lists are compact, scroll when long and open upwards when there is no room below. The README and Help no longer say the app has no login.

Earlier highlights, each with its details in the changelog:

- **0.13**: the macOS download became a background service like the Windows one; PDF to DICOM can set the Modality of the document.
- **0.12 and 0.11**: one Windows installer (the Windows service); sign-in with viewer / operator / administrator roles, HTTPS with a certificate the app makes itself, a tamper-evident audit log, and much less patient data kept (the Router history holds counts only).
- **0.10**: Dicom Import; import / export of settings; the status dashboard; any DICOM tag in Dicomtag Analytics; the Windows service edition.
- **Before 0.10**: Dicom Router, Dicom Pixel Redact, Dicom Anonymizer, Send Image to PACS, Tag Editor, saved Analytics queries, and the 0.5.1 security review ([SECURITY.md](SECURITY.md#security-review-051-september-2026)).

## Contents

- [Screenshots](#screenshots)
- [What's new in 0.25.1](#whats-new-in-0251)
- [What's new in 0.25.0](#whats-new-in-0250)
- [What's new in 0.24.0](#whats-new-in-0240)
- [What's new in 0.23.0](#whats-new-in-0230)
- [What's new in 0.22.1](#whats-new-in-0221)
- [What's new in 0.22.0](#whats-new-in-0220)
- [What's new in 0.21.3](#whats-new-in-0213)
- [What's new in 0.21.2](#whats-new-in-0212)
- [What's new in 0.21.1](#whats-new-in-0211)
- [What's new in 0.21](#whats-new-in-021)
- [What's new in 0.20.1](#whats-new-in-0201)
- [What's new in 0.20](#whats-new-in-020)
- [What's new in 0.19](#whats-new-in-019)
- [What's new in 0.18](#whats-new-in-018)
- [What's new in 0.17](#whats-new-in-017)
- [What's new in 0.16](#whats-new-in-016)
- [What's new in 0.15](#whats-new-in-015)
- [What's new in 0.14](#whats-new-in-014)
- [What this is (and is not)](#what-this-is-and-is-not)
- [Known gaps](#known-gaps)
- [How it's made](#how-its-made)
- [DICOM services this tool distinguishes](#dicom-services-this-tool-distinguishes)
- [Run it](#run-it)
- [Windows MSI](#windows-msi)
- [macOS DMG](#macos-dmg)
- [Where data is stored](#where-data-is-stored)
- [Configuration](#configuration)
- [DICOM TLS (optional)](#dicom-tls-optional)
- [Retrieve with C-GET or C-MOVE](#retrieve-with-c-get-or-c-move)
- [Logs](#logs)
- [Virtual local AE titles](#virtual-local-ae-titles)
- [Test tools](#test-tools)
- [Node health](#node-health)
- [Exams per day](#exams-per-day)
- [Update check](#update-check)
- [Worklist](#worklist)
- [HL7 send](#hl7-send)
- [DICOM Tag Compare](#dicom-tag-compare)
- [HL7 Analyzer](#hl7-analyzer)
- [FHIR Analyzer](#fhir-analyzer)
- [Talking to Orthanc on a LAN](#talking-to-orthanc-on-a-lan)
- [JSON API](#json-api)
- [Add a tool plugin](#add-a-tool-plugin)
- [Tests](#tests)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)

## What this is (and is not)

This is a **trusted-network admin workstation**. Use it on the PACS VLAN, a lab, or a jumphost that can reach DICOM ports. It is not a PACS, not a diagnostic viewer (the quick look in Dicomtag Analytics is only for checking what a study holds), and not a replacement for vendor modality simulators.

It **does**:

- Present a calling AE Title (the workstation, or a virtual identity such as `CT1`)
- Associate with a remote AE and show which SOP Classes were accepted or rejected
- Send Verification (C-ECHO), a tiny Secondary Capture (C-STORE), Encapsulated PDF Storage (PDF to DICOM), Study Root Query/Retrieve C-FIND at Study, Series, or Image level, and Modality Worklist C-FIND
- Check a DICOMweb endpoint: QIDO-RS, WADO-RS and, on request, STOW-RS (DICOMweb checks)
- Optionally serve a local web worklist as an MWL SCP on the listen port
- Optionally accept C-STORE on that same port, so it can receive what a PACS moves to it (only needed for C-MOVE; with C-GET the images come back on the same connection): Structured Reports for Dicomtag Analytics (the Content Sequence is parsed, no language model), and the images that the Anonymizer, Pixel Redact and Router retrieve
- Retrieve studies, series and images with C-GET or C-MOVE (per remote node: Auto tries C-GET and falls back to C-MOVE, or force one; C-GET needs no set-up on the PACS and no inbound connection, C-MOVE goes to this workstation's own Storage SCP, which must be enabled and registered on the PACS as a destination; **Test connection** shows what a node supports), then anonymize them and write files to a folder or ZIP (Dicom Anonymizer), black out a rectangle and send them back (Dicom Pixel Redact), forward them to other nodes on a schedule (Dicom Router), or copy chosen studies from one registered archive to another once (Dicom Send)
- Watch a folder for PDFs or DICOM files and send what lands there to a PACS, on a schedule (Dicom Router)
- Scan a folder, ZIP or 7z file of DICOM files and send them to a PACS, with optional edits applied on the way (Dicom Import)
- Send an HL7 v2 message over TCP (MLLP by default) to a host:port
- Analyze an HL7 v2 message in the browser: segments and fields, checks, scrub, compare with its ACK, build the reply (HL7 Analyzer)
- Analyze a FHIR resource or Bundle (JSON or XML) in the browser: elements, references, checks, scrub, compare, build an OperationOutcome (FHIR Analyzer)
- Check its own work: the Pixel Redact reads its redaction back and asks the PACS to list what it stored, the Anonymizer searches its export for what it was meant to remove
- Ask for a sign-in, with roles, over HTTPS, and keep an audit log with one entry for each run, when it can be reached from other computers ([Security](#security))

It **does not**:

- Keep an archive of clinical images. Retrieved images are held in memory while a run is going; what the Anonymizer exports is written where you tell it, and Dicom Import only reads
- Encrypt HL7 (DICOM can optionally use [TLS](#dicom-tls-optional); HL7 over MLLP is sent in the clear)
- Encrypt its own data folder (use an encrypted volume; see [Security](#security))
- Run HL7 messages through an interface engine: the HL7 Analyzer is a reading and checking aid in the browser, not a conformance validator or a router

A successful C-ECHO only proves Verification. Orthanc (or any PACS) can accept C-ECHO and still reject Storage, Query/Retrieve, or Modality Worklist. That difference is the point of the Testbench.

## Known gaps

What is not built yet, or not proven yet, in rough order of how much it matters for use in a hospital. This list is deliberately plain; it is also the to-do list.

**Blockers for some hospitals**

- **DICOM TLS is new and untested against real systems.** It is optional ([see below](#dicom-tls-optional)) and has only been tried against test servers. HL7 over MLLP is still sent in the clear.
- **Unsigned installers.** The Windows MSI and the macOS DMG are not code-signed, so SmartScreen and Gatekeeper warn the first time.
- **Not proven against many real systems.** C-GET is tested against a pynetdicom test server, against one PACS that has no C-GET (the fallback to C-MOVE worked) and against Orthanc 1.12.11, which does offer it ([test report](docs/test-reports/2026-12-14-orthanc-1.12.11.md)); other vendors that offer C-GET are still untried. The HL7 options for Philips IS Link are on the [To verify](#to-verify) list. A table of what has been tried on which vendor is still to be written.

**DICOM**

- **Compressed images are not accepted by the local Storage SCP or on a C-GET association.** Only uncompressed transfer syntaxes (Implicit and Explicit VR Little Endian, Deflated, Explicit VR Big Endian) are proposed, so a PACS that holds JPEG, JPEG-LS, JPEG 2000 or RLE images has to send them uncompressed, or the retrieve fails for those objects. The program can decompress, but does not negotiate compressed syntaxes yet.
- **C-GET proposes 127 of the 204 storage SOP Classes** (the DICOM limit is 128 presentation contexts per association, one is the GET itself). An object of a class that is not proposed fails on a C-GET; C-MOVE and the Auto fallback still work. Choosing the contexts from the study's modalities would remove this.
- **Not supported:** Patient Root MOVE and GET, Storage Commitment, Modality Performed Procedure Step, Unified Procedure Step, Print, and DICOMweb beyond what a [node's DICOMweb URL](#dicomweb-on-a-saved-node) gives (QIDO-RS queries, WADO-RS retrieve and STOW-RS store in the tools listed there; no DICOMweb in the C-STORE tool or PDF to DICOM, no WADO-URI or rendered images). There is no Q/R SCP: the tool queries and retrieves, it does not answer queries.

- **The checks have limits.** The Anonymizer's check does not look at pixels (burned-in text is the Pixel Redact's job) and does not delete a file that fails it. The Pixel Redact's read back proves the PACS lists the image, not that the pixels it holds are clean, and it cannot tell whether the originals were removed. The DICOMweb checks and the QIDO-RS, WADO-RS and STOW-RS methods have been run against small test servers and, for one real server, against Orthanc 1.12.11 ([test report](docs/test-reports/2026-12-14-orthanc-1.12.11.md)); other DICOMweb PACS are untried.

**HL7 and FHIR**

- **HL7 is send-only.** There is an HL7 sender (MLLP) and an analyzer in the browser, but no HL7 listener or interface engine. FHIR is an analyzer only; the tool does not talk to a FHIR server.

**Day-to-day use**

- **Monitoring is basic.** [Node health](#node-health) runs a C-ECHO against every node on a schedule and sends a webhook message (and an audit entry) when one stops answering, but there is no email, no dashboard of past outages beyond the last day of checks, and it only checks that the node answers, not that C-FIND or C-STORE still work.
- **Only the node test has a report.** *Test connection* can be downloaded as a text file, but the results of the other tools (Dicomtag Analytics, Dicom Send, the Router runs) can only be read on screen, or copied from their own export where one exists.
- **The manual is a PDF**, so there is no in-app search and no link from a screen to its chapter. Some manual screenshots (Remote nodes form, Anonymizer result) still show 0.16.

If one of these blocks you, [open an issue](https://github.com/arnoutpro/dicommunication/issues) and say which; that decides the order.

## How it's made

Dicommunication is made by one person: me, Arnout van der Elst. I'm not a software team; I bring the clinical, workflow and IT knowledge of working with PACS, RIS, modalities and HL7 interfaces in a hospital. The code is written with the help of AI, mainly **Claude** (Anthropic) and **Cursor**.

In practice the split looks like this:

- **I decide what gets built and why.** The problems come from real connectivity tickets and reading-room workflows: a node that answers C-ECHO but rejects Storage, a report stuck in Vue, a study that needs anonymizing before it leaves the hospital. I set the requirements, the order of the steps on each page, and what counts as safe.
- **The AI writes most of the code, tests and documentation** under that direction: the FastAPI and HTMX pages, the pynetdicom and pydicom work, the design, this README and the manual.
- **I review and test it**, and so does the test suite: about 1,080 automated tests, including ones that talk to small DICOM and HL7 servers running on the same machine. Where it matters, behaviour is checked against the standards themselves, such as the HL7 v2 code tables and the DICOM data dictionary, and against vendor documentation.
- **Anything not yet proven on a real system says so.** For example, the HL7 send options for Philips IS Link are still on a [To verify](#to-verify) list until they have been tested on a live server.

AI makes it possible for one person with domain knowledge to build a tool like this. It doesn't replace that knowledge, or the testing against real equipment before anything touches clinical data.

## DICOM services this tool distinguishes

| UI name | DIMSE | SOP Class | What it actually tests |
| --- | --- | --- | --- |
| C-ECHO | C-ECHO | Verification `1.2.840.10008.1.1` | Association plus a DICOM ping. Connectivity only. |
| C-STORE | C-STORE | Secondary Capture Image Storage | Can the peer *receive* an instance? |
| PDF to DICOM | C-STORE | Encapsulated PDF Storage `1.2.840.10008.5.1.4.1.1.104.1` | Wrap a PDF as a DICOM document and store it. A peer that takes Secondary Capture may still reject Encapsulated PDF. |
| C-FIND | C-FIND | Study Root Query/Retrieve FIND | Search *stored studies* in a PACS archive at STUDY level. Zero matches can still be a successful Q/R C-FIND. |
| Dicomtag Analytics | C-FIND, optional C-GET or C-MOVE | Study Root Query/Retrieve FIND (and GET or MOVE for SR and the quick viewer) | Reached at `/tools/c-find-advanced` in the sidebar. Same SOP Class at Study, Series, or Image plus optional Vue ELSCINT1 keys. Hierarchical: Series needs Study Instance UID; Image needs Study and Series Instance UID. **List SR reports** is Series C-FIND with modality `SR` for every study in the table. **Retrieve report text** retrieves each listed SR (C-GET or C-MOVE, per the node's *Retrieve images with* setting) on its own association and parses the Content Sequence. Results copy / CSV / JSON. |
| MWL C-FIND / Worklist | C-FIND | Modality Worklist `1.2.840.10008.5.1.4.31` | Search *scheduled procedures*, not the archive. |
| Send Image to PACS | C-FIND (Study or Patient Root, or none for manual entry), C-STORE | Study Root Query/Retrieve FIND, Patient Root Query/Retrieve FIND, then Secondary Capture Image Storage | Reached at `/tools/send-image` in the sidebar. Find a study — by Study Root C-FIND (open or already closed), by Patient Root C-FIND (for an order with no image yet stored at all, but a registered patient), or typed in by hand — pick it, choose a modality and a few descriptive tags, and C-STORE a small solid-black placeholder image carrying that study's Patient/Study/Accession identifiers. |
| Dicom Router | C-FIND, optional C-GET or C-MOVE, then C-STORE; C-STORE for folder rules | Study Root Query/Retrieve FIND (GET or MOVE, then Storage, for retrieve-and-forward); Encapsulated PDF Storage or each file's own SOP Class for the folder rules | Reached at `/router` in the sidebar. Same FIND as Dicomtag Analytics, but scheduled/automatic instead of manual, with an optional automatic retrieve-and-forward to one or more destination nodes. A rule can instead watch a folder and C-STORE the PDFs or DICOM files that land in it. |
| Dicom Send | C-FIND, C-GET or C-MOVE, C-STORE | Study Root Query/Retrieve FIND/GET/MOVE, then Storage to another node | Reached at `/tools/dicom-send`. The one-off form of a Router rule that forwards: find studies on one archive with the Analytics query form, check some, send them to another registered archive with their own UIDs. |
| Dicom Pixel Redact | C-FIND, C-GET or C-MOVE, C-STORE | Study Root Query/Retrieve FIND/GET/MOVE, then Storage back out | Reached at `/tools/dicom-pixel-redact` in the sidebar. Study-level C-FIND, C-GET or C-MOVE retrieve, blacks out one operator-configured rectangle of pixel data on every retrieved instance (PyDicom + numpy), then C-STOREs the cleaned instances back to a PACS. |
| Dicom Anonymizer | C-FIND, C-GET or C-MOVE | Study Root Query/Retrieve FIND and GET or MOVE | Reached at `/tools/anonymize` in the sidebar. A Study-level C-FIND, an optional Series-level C-FIND to list a study's series, then a C-GET (images come back on the same connection) or a C-MOVE (to this workstation's local Storage SCP) of the chosen studies or series, as the node's *Retrieve images with* setting says. The instances are anonymized in memory and written to a folder or ZIP; nothing is sent back. |
| DICOMweb checks | none (HTTP) | QIDO-RS, WADO-RS, STOW-RS | Reached at `/tools/dicomweb` in the sidebar. Not DIMSE: it talks HTTP(S) to a DICOMweb base URL. Walks down from the first study with QIDO-RS, reads one instance's metadata and the start of the instance with WADO-RS, and only when ticked stores one test instance with STOW-RS and finds it again. |
| Dicom Import | C-STORE | Storage (each file's own SOP Class) | Reached at `/tools/dicom-import` in the sidebar. Scans a folder, ZIP or 7z file and C-STOREs its files to a PACS, with optional edits; there is no query. |
| Tag Editor | C-FIND, C-GET or C-MOVE, C-STORE | Study Root Query/Retrieve FIND and GET or MOVE, then storage back | Reached at `/tools/tag-editor` in the sidebar. Corrects two private Vue report tags on a study and stores it back. |

**MWL C-FIND and the Worklist page are the same SOP Class.** Study Root C-FIND is not. Orthanc without the worklist plugin typically accepts Verification, Storage, and Q/R, then rejects MWL. The Testbench and Worklist results show accepted vs rejected presentation contexts so that is visible.

Two AE Titles matter on a worklist query:

- **Calling AE Title** — who you are on the association. The remote must allow this AE (Orthanc `DicomModalities`, vendor “known AEs”, etc.).
- **Scheduled Station AE Title** — a query key in the MWL identifier. Modalities normally ask for procedures scheduled to their own station (`CT1`, `MR1`, …).

## Run it

### Docker Compose (recommended)

The image already contains Python, FastAPI, pynetdicom, pydicom, and `ping`. You do not need a local virtualenv.

```bash
git clone https://github.com/arnoutpro/dicommunication.git
cd dicommunication
docker compose up --build
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Stop with Ctrl+C, or run detached:

```bash
docker compose up --build -d
```

Compose publishes:

| Port | What | Published on | Override |
| --- | --- | --- | --- |
| `8080` | Web UI and JSON API | `127.0.0.1` — this machine only | `DICOMM_HTTP_BIND` |
| `11112` | Optional local MWL SCP and Storage SCP (only listens if you enable one in Configuration). A modality that must C-FIND this workstation, or a PACS that C-MOVEs to it, needs this port; retrieving with C-GET does not | every interface, so those peers can reach it | `DICOMM_DICOM_BIND` | `DICOMM_DICOM_BIND` |

With no account yet the UI has no login, so it is kept on loopback. To reach it from another machine, publish it deliberately. That turns on sign-in (the first administrator is created from the container, see [SECURITY.md](SECURITY.md)) and HTTPS:

```bash
DICOMM_HTTP_BIND=0.0.0.0 docker compose up -d
```

If the proxy serves the UI under a host name (`https://dicomm.example.org`), add that name to `DICOMM_ALLOWED_HOSTS` (comma-separated). The app only answers to `localhost` and IP addresses by default, so a web page on another site cannot reach it through a DNS trick; see [SECURITY.md](SECURITY.md#protection-against-other-websites):

```bash
DICOMM_HTTP_BIND=0.0.0.0 DICOMM_ALLOWED_HOSTS=dicomm.example.org docker compose up -d
```

`DICOMM_DICOM_BIND` pins the MWL SCP to one address (for example `DICOMM_DICOM_BIND=10.0.0.5`) when the host has several NICs and only one faces the modality VLAN.

Startup names the address the UI was published on, so `docker compose logs` answers "why can I not reach this from my laptop":

```
Dicommunication 0.24.0 started (data dir /app/data, log level INFO)
Web UI published on 127.0.0.1:8080 — reachable from the Docker host only. This is the
default. To reach it from another machine, restart with DICOMM_HTTP_BIND=0.0.0.0
(that turns on sign-in and HTTPS).
```

It also sets `host.docker.internal` so a PACS on the Docker host (typical on a Mac) is reachable from inside the container.

### ZimaOS and CasaOS

`docker-compose.yml` ends with an `x-casaos` block. Import the file as a custom app in ZimaOS (or CasaOS) and Dicommunication gets an icon on the dashboard that opens the web interface, so there is no port number to look up. Plain Docker Compose ignores the block. The UI is still published on `127.0.0.1` by default; set `DICOMM_HTTP_BIND=0.0.0.0` (see below) to reach it from another computer, and put your sign-in in place first.

### Published image (GHCR)

Pushes to `main` build `ghcr.io/arnoutpro/dicommunication:latest`. After that image exists:

```bash
docker compose pull
docker compose up -d
```

or without Compose:

```bash
mkdir -p ~/.dicommunication
docker run --rm \
  -p 127.0.0.1:8080:8080 -p 11112:11112 \
  -v "$HOME/.dicommunication:/app/data" \
  -e DICOMM_DATA_DIR=/app/data \
  ghcr.io/arnoutpro/dicommunication:latest
```

`-p 127.0.0.1:8080:8080` keeps the UI on this machine, where it opens without a login until you create the first user. Drop the `127.0.0.1:` only when you want it reachable from the network; set `DICOMM_HTTP_BIND=0.0.0.0` as well so sign-in and HTTPS are on, and put it behind your own proxy or firewall if it is exposed beyond a trusted network.

### Update

```bash
git pull origin main
docker compose up --build -d
```

Rebuilding the image does not wipe AE titles if config lives in `~/.dicommunication` (see below).

### Local Python (optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
make run
```

That serves the UI on port 8080 with reload. Use this when developing plugins; Docker is the supported way to run it on a PACS admin laptop.

## Windows MSI

The browser does **not** need Python. Opening [http://127.0.0.1:8080](http://127.0.0.1:8080) is a normal web page.

Python **is** required to *serve* that page and to speak DICOM (FastAPI, pynetdicom, ping, disk config). You should not install Python yourself on a locked-down PACS PC. The MSI freezes a private runtime into `Program Files\Dicommunication`. Docker does the same thing inside the image. A local venv is only for developers.

**Those components cannot be installed from this app's webpage.** The UI is served *by* the Python process, so the page only exists after the backend is already running. A "download Python from this screen" button would be a chicken-and-egg, and a web bootstrapper that fetches python.org at install time is a poor fit for hospital VLANs (often offline, SmartScreen/AV, no admin). The MSI is the offline installer IT can push with Intune or GPO.

There is **one Windows installer**, which installs the Windows service: CI builds `dicommunication-<version>-win64.msi` on `windows-latest` (workflow **Windows MSI**). It installs the program as a Windows service named Dicommunication that starts with Windows, has no window, and is opened in the browser at `http://localhost:<port>/` (`https://` when you tick the network option). Sign-in is always on. The desktop-window installer was dropped after 0.11.2; installing the current MSI over it replaces it, but its settings are not carried over, so export them first (Configuration > Import / export). See [`packaging/windows/README.md`](packaging/windows/README.md) for the wizard, the first administrator, the data folder (`C:\ProgramData\Dicommunication`) and unattended installs.

The installer's settings page has two checkboxes: **Add to the Start menu** (on) and **Add to the desktop** (off). Both shortcuts carry the Dicommunication icon and open the browser at the chosen port. Unattended: `msiexec /i ... STARTMENUSHORTCUT=0 DESKTOPSHORTCUT=1 /qn`.

The MSI is not built when a tag is pushed: start **Actions → Windows MSI → Run workflow** yourself and choose the `v*` tag under "Use workflow from". The run attaches the MSI to the [GitHub Release](https://github.com/arnoutpro/dicommunication/releases). (Versions up to 0.15.7 also published a NuGet package on GitHub Packages; that was dropped, so the Release is the one place to download the installer.)

Uninstalling asks, once, whether to also delete the data folder, because it can hold patient data (see [`SECURITY.md`](SECURITY.md#patient-data-on-disk)); answering No (the default) leaves it in place.

Unsigned builds trigger SmartScreen until a code-signing certificate is used. If a modality must C-FIND this workstation, allow inbound TCP for `dicommunication.exe` (listen port 11112). A local build script is in [`packaging/windows/build.ps1`](packaging/windows/build.ps1).

## macOS DMG

Same idea as the MSI: the browser does **not** need Python. The installer freezes a private runtime, so you should not install Python yourself on a locked-down PACS Mac. Docker does the same thing inside the image.

**Those components cannot be installed from this app's webpage.** The UI is served *by* the Python process, so the page only exists after the backend is already running. Ship the DMG through IT (or a USB stick), not through a button on localhost.

Like the Windows installer, the macOS one installs a **background service**: `dicommunication-<version>-macos-arm64.dmg` holds `Dicommunication.pkg`, which installs the program in `/usr/local/lib/dicommunication` and a launchd service (`pro.arnout.dicommunication`) that starts with the Mac, needs nobody logged in, has no window, and runs as its own hidden account `_dicommunication`. Sign-in is always on. Its data (settings, history, logs, which can hold patient data) lives in `/Library/Application Support/Dicommunication`, readable only by that account.

1. Open the DMG and run `Dicommunication.pkg` (it asks for an administrator password). The build is unsigned, so macOS may refuse it the first time: right-click the package and choose **Open**, or allow it under System Settings > Privacy & Security.
2. Open `http://localhost:8080/` on that Mac, or the **Dicommunication** icon in Applications (it also shows in Launchpad and Spotlight and opens the browser at the right address). The first visit goes to **Setup** to create the first administrator. Or, in Terminal: `sudo dicommunication service create-admin NAME`.
3. Manage it in Terminal with `sudo dicommunication service status`, `... network on` (let other computers connect, over HTTPS) or `off`, `... port 8090`, `... shortcut off` (removes the icon from Applications; `on` brings it back), and `... uninstall` (keeps the data unless you answer yes or pass `--delete-data`). For an unattended install that should listen on the network or another port, put `{"port": 8090, "listen": "network"}` in `/Library/Application Support/Dicommunication/service.json` before running `sudo installer -pkg Dicommunication.pkg -target /`. An upgrade keeps the port and network option.

The old drag-to-Applications app (up to 0.12) is replaced by this service, and its settings in `~/.dicommunication` are not carried over: export them first (Configuration > Import / export). Unlike the Windows installer, macOS cannot limit the firewall exception to the local subnet; sign-in and HTTPS are what protect the network option, so use the Mac's firewall or network segmentation if you need more.

CI builds the DMG on `macos-latest` (workflow **macOS DMG**), then installs it on the runner as a test: the service starts, the first visit goes to Setup, an administrator can sign in, an upgrade keeps the settings, and the uninstall removes everything. The DMG is not built when a tag is pushed. Start **Actions → macOS DMG → Run workflow** yourself: choose the `v*` tag under "Use workflow from" and the DMG is attached to that GitHub Release next to the Windows MSI; choose a branch for a test build that is kept as a download on the run. An already-cut release can also get a DMG by setting `release_tag` (for example `v0.2.0`) on a run.

Apple Silicon only for now. Intel Macs keep using Docker Compose. If a modality must C-FIND this Mac, allow incoming connections for the listen port (11112) in the macOS firewall. Details: [`packaging/macos/README.md`](packaging/macos/README.md).

## Where data is stored

| File | Contents |
| --- | --- |
| `config.json` | Local AE, virtual identities, remote nodes, logging settings |
| `users.json` | Accounts (Argon2id-hashed passwords, roles). No patient data |
| `security.json` | Retention times and the folders operators may read (Configuration > Security) |
| `audit.log` | The audit log, a hash chain; who did what, and one entry for each run, never patient data (rolls over at 5 MB, ten files kept) |
| `tls/` | The self-made HTTPS certificate and its private key (only created when HTTPS is used) |
| `results.json` | Recent tool runs (capped at 200). The rows they fetched are emptied after 30 minutes by default |
| `worklist.json` | Local web worklist entries |
| `hl7_messages.json` | Saved HL7 v2 drafts for the sender |
| `saved_queries.json` | Dicomtag Analytics saved queries (node, level, columns, filters, date preset) |
| `route_rules.json` | Dicom Router rule definitions (source PACS, filters, schedule, destinations, status) |
| `route_runs.json` | Dicom Router run history (capped at 500, deleted after 30 days by default): counts only, no patient data |
| `route_daily.json` | Exams per study date and status for each rule, for the status dashboard charts (deleted after 30 days by default, like the run history): counts only |
| `import_tmp/`, `router_tmp/` | Temporary folders where a `.7z` is unpacked (Dicom Import; a Router DICOM folder rule). They hold real images while a scan is open or a run is going and are deleted afterwards, and at start-up. Not part of a normal data folder |
| `dicommunication.log` | Rotating application log (level and size set on **Logs**) |

Default directory:

1. `$DICOMM_DATA_DIR` if set (Docker Compose sets this to `/app/data`)
2. the Windows service: `C:\ProgramData\Dicommunication`; the macOS service: `/Library/Application Support/Dicommunication` (readable only by its own account)
3. else `%LOCALAPPDATA%\dicommunication` on Windows
4. else `~/.dicommunication` on the host (`/app/data` in the container, bind-mounted to `~/.dicommunication`)
5. else legacy `./data` if that folder already has `config.json` and `~/.dicommunication/config.json` does not exist (non-Windows only)

Writes are atomic (temp file + replace). Replacing the Docker image does not reset this folder. Nothing in it is encrypted: see [Security](#security) for what can contain patient data.

## Configuration

**Configuration** is at the bottom of the left sidebar and is for administrators. Its own pages replace the product menu while you are in it, and it is shared by every product, so it is configured once:

- **Configured nodes** (`/config`) — an overview of the local AE, virtual AEs and remote nodes
- **Local DICOM AE** (`/config/local`) — the workstation's own AE
- **Virtual AEs** (`/config/identities`) — extra calling AE titles. Every **Present as** dropdown also has **Type an AE Title…** to use any calling AE title without saving it here first
- **Remote nodes** (`/config/remotes`) — the PACS, modalities and other peers
- **Import / export** (`/config/transfer`) — move settings to another computer or into a service edition in one file. A preview shows what would change before anything is written; nothing is deleted; nothing that can hold patient data is exported
- **Users** (`/config/users`) — accounts and roles (viewer, operator, administrator)
- **Security** (`/config/security`) — sign-in and HTTPS status, how long fetched rows and run history are kept, and the folders operators may read
- **Audit log** (`/config/audit`) — the log of who did what, with a check that nobody edited it
- **Logs** (`/logs`) — the application log

On Local AE, **Advanced settings** hides PDU, timeouts, and MWL SCP options.

### Local DICOM AE (the workstation)

This is the real Application Entity of this software: listen address, listen port, timeouts, and the default calling AE Title when you are not impersonating a modality.

| Field | Default | Meaning |
| --- | --- | --- |
| AE Title | `DICOMM` | Calling AE Title on associations unless a virtual identity is selected. 1–16 printable ASCII characters, no backslash. Remote nodes must accept this AE. |
| IP address | `0.0.0.0` | Bind / listen address. `0.0.0.0` listens on all interfaces. DICOM connections *to* remotes use the remote’s host, not this field. |
| Hostname | empty | Documentation only. Listen still uses the IP address. |
| Port | `11112` | Listen port for the optional local MWL SCP. Common DICOM ports elsewhere: `104`, Orthanc `4242`. |
| Timeout | `10` s | ACSE, DIMSE, and network timeout (1–120). |
| Max PDU | `16382` | Association max PDU (4096–131072). |
| Implementation version | `DICOMM_1` | DICOM implementation version name (≤16 characters). |
| Station AE Title | empty | Default Scheduled Station AE Title for worklist queries when no virtual identity is selected. |
| Serve the web worklist over DICOM | off | Start an MWL SCP on the listen port, backed by the local web worklist. |
| DICOM TLS | off | Serve the listen port over TLS (see [DICOM TLS](#dicom-tls-optional)). |
| Stop listening / Start listening | listening | A button (Dashboard and this page, shown only when MWL SCP or C-STORE is on) that pauses the listener so the port is free for another program, and starts it again. The settings above stay; a pause survives a restart. |

The listen port is **one** workstation AE. Virtual titles do not add extra SCP ports.

### Remote DICOM nodes

A remote is any peer you want to test: PACS, Orthanc, RIS/MWL, modality, VNA, or a vendor test SCP.

| Field | Meaning |
| --- | --- |
| Display name | Label in the UI |
| AE Title | Called AE Title (what you send as the called AE on associate) |
| Hostname / IP | Connection uses **IP when set**, otherwise hostname. Fill one or both. |
| Port | DICOM port (`104`, `11112`, `4242`, …) |
| Node type | PACS, DMWL, modality, VNA, other |
| Provides Modality Worklist | Marks the node as an MWL SCP. Choosing type **DMWL** also sets this. |
| Retrieve images with | **Auto** (default), **C-GET only** or **C-MOVE only**: how this node sends images to this workstation when a tool retrieves them. See [Retrieve with C-GET or C-MOVE](#retrieve-with-c-get-or-c-move). |
| DICOM TLS | Off by default. Connect to this node over TLS (see [DICOM TLS](#dicom-tls-optional)). |
| Notes | VLAN, TLS front-end, vendor, contact — not sent on the wire |

From Docker, a PACS on the same Mac or Linux host is usually `host.docker.internal`. On Linux Compose this mapping is already added.

**Test connection** (on the form, also before you save, and a *Test* link per saved node) checks the association, C-ECHO, C-FIND and C-GET (negotiated like a real retrieve), whether the node knows this workstation as a C-MOVE destination (it asks for a study that cannot exist, so no patient data is involved), and whether Accept C-STORE is ready here. It ends with what the *Retrieve images with* setting will do for that node. Nothing is stored or retrieved. **Download a report (.txt)** under the result saves what it found as one text file to attach to a ticket or send to a vendor: the node's connection settings (AE title, address, TLS and DICOMweb use), each check with its plain-language reason, the time and the app version. It holds no patient data, no DICOMweb Authorization header and no TLS file paths.

### DICOM TLS (optional)

Off by default; nothing changes for a node or a listener that does not use it.

**To a node.** On Configuration, Remote nodes, *DICOM TLS (optional)* takes:

| Field | Meaning |
| --- | --- |
| Use TLS | Connect to the node's DICOM port over TLS. |
| Verify certificate | Check the node's certificate. Untick only for a lab node with a self-signed one. |
| Check host name | Also check that the certificate is made out for the address used. Untick when the PACS certificate carries another name. |
| CA certificate file | A PEM file with the authority that issued the node's certificate (or the certificate itself, if it is self-signed). Empty uses the authorities this computer trusts. |
| Client certificate / key file | For a node that wants this side to identify itself (mutual TLS). The key must be unencrypted and can be in the certificate file. |

All tools follow it, C-GET included. **Test connection** explains a failure in plain words: self-signed or untrusted certificate, expired, a certificate for another name, a node that does not speak TLS on that port, a client certificate that is refused or required, a missing file.

**To this workstation.** On Local DICOM AE, *DICOM TLS (optional)* serves the listen port over TLS, for the Worklist and C-STORE together. Every node that connects (a PACS doing a C-MOVE, a modality) must then use TLS and trust this workstation's certificate. With no certificate file, the app's own self-signed certificate is served: download it on Configuration > Security and give it to the PACS administrator. A CA file plus *Require a client certificate* turns on mutual TLS. If a file is missing or unusable the listener does not start and says why.

The file paths are only stored on this computer: they are not part of an exported settings file, and an import keeps the ones already there. TLS 1.2 or newer is used. Only DICOM is covered; HL7 is still sent in the clear. It has been tried against test servers, not yet against a real PACS.

### Retrieve with C-GET or C-MOVE

The Anonymizer, Pixel Redact, Dicom Send, Tag Editor, Dicom Router, the quick viewer in Dicomtag Analytics and Retrieve report text all ask a PACS for images. DICOM has two ways to do that, and each remote node has a setting for it, **Retrieve images with** (Configuration > Remote DICOM nodes):

| | C-GET | C-MOVE |
| --- | --- | --- |
| How the images travel | Back on the same connection that made the request | The PACS opens a new connection to a destination AE and sends them there; here that is this workstation's own Storage SCP |
| Set-up on the PACS | None | This workstation's AE Title, host and listen port registered as a move destination |
| Set-up here | None; **Accept C-STORE** is not needed | **Accept C-STORE** on Local DICOM AE, and the listen port reachable from the PACS |
| Firewall, NAT, VPN | Works wherever this workstation can reach the PACS | The PACS must be able to connect back to this workstation |
| Support | Not every PACS offers it (many only do C-MOVE); Orthanc, dcm4chee and Conquest support C-GET | Offered by practically every PACS |

- **Auto** (default) tries C-GET first. If the PACS does not support it, or answers with an error and sends nothing, it falls back to C-MOVE, but only when Accept C-STORE is on and the Storage SCP listens, and it remembers for 10 minutes which method worked for that node.
- **C-GET only** and **C-MOVE only** force one method, with no fallback. Choose C-MOVE only when you know the PACS has no C-GET and want to skip the attempt, or C-GET only when you want a failed C-GET reported instead of retried.
- **Limits.** A C-GET association offers the first 127 of the 204 storage SOP classes (DICOM allows 128 presentation contexts per association) and only uncompressed or deflated transfer syntaxes, the same as the Storage SCP offers for C-MOVE.
- **Where you see the method.** The Anonymizer, Pixel Redact and Dicom Send summary line ends with *Retrieved with C-GET.* (or C-MOVE) and says why Auto fell back when it did. The step in a tool result is called **Retrieve**. The Logs page records the method and any fallback.
- **Test connection** shows what a node supports before you rely on it (see above).
- **How well it is tested.** C-GET and the Auto fallback were tested against a pynetdicom test PACS, and the fallback to C-MOVE against one real PACS that does not support C-GET. The C-GET success path has not been verified against a commercial PACS, so run Test connection on yours.

## Logs

Open **Logs** under Configuration (`/logs`).

The page has two parts:

- **Amount and file size** — log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`), maximum size of the current file (1–50 MB), and how many rotated files to keep. Changes apply immediately and are stored in `config.json`.
- **Log view** — the tail of `dicommunication.log`, refreshed every two seconds. Download the current file, or clear it (rotated files stay).

`INFO` records startup, configuration changes, tool runs, and MWL SCP start/stop. `DEBUG` also records HTTP requests (except health, static files, and the live tail poll). The console window on Windows shows the same stream.

## Virtual local AE titles

A modality does not query worklist as a generic workstation. It associates as `CT1` (calling AE) and asks for scheduled procedures for station `CT1`.

**Virtual local AE titles** are saved impersonation identities for outbound associations. Add as many as you need (`CT1`, `MR1`, `US1`, …). They do **not** listen.

| Field | Meaning |
| --- | --- |
| Display name | e.g. `CT scanner 1` |
| Calling AE Title | Who you are on C-ECHO, C-STORE, C-FIND, and MWL |
| Station AE Title | Worklist query filter. Empty means “same as calling AE”. |
| Default modality | Optional MWL/Q/R filter (`CT`, `MR`, …) filled when you pick this identity |
| Notes | Room, vendor, Orthanc modality key |

On **Worklist**, **Testbench**, and each tool page, use **Present as**:

- `(workstation)` — the Local DICOM AE Title
- a virtual identity — calling AE + station/modality defaults from that identity
- **Type an AE Title…** — any calling AE Title typed in a box beside the dropdown, without saving it here first (up to 16 printable characters, no backslash). Only the calling AE Title changes: no station or modality defaults. Anyone who may run the tools can do this (see [SECURITY.md](SECURITY.md))

The result header shows `as CT1` (or whatever calling AE was used).

Every virtual calling AE must be allowed on the remote, the same way the workstation AE is. For Orthanc, add each one to `DicomModalities`.

## Test tools

The **Dicommunication** product's left sidebar lists these directly: Dashboard, Testbench, C-ECHO board, Worklist, then **Connectivity** (PING), **DIMSE** (C-ECHO, C-STORE, PDF to DICOM, C-FIND, MWL C-FIND, Send Image to PACS, Tag Editor), **DICOMweb** (DICOMweb checks), and **HL7** (HL7 send), each category foldable. Dicomtag Analytics, Dicom Anonymizer, Dicom Router, Dicom Send, Dicom Pixel Redact and Dicom Import are products of their own, picked with the tool switcher at the top of the sidebar. The category that contains the current page stays open. New plugin tools appear under their `category`, unless promoted to their own product.

### Testbench (`/testbench`)

One form to send C-ECHO, C-STORE, Study Root C-FIND, or MWL C-FIND to a selected remote, optionally as a virtual AE.

- **C-STORE** sends a 16×16 Secondary Capture: patient `ARNPRO^TESTBENCH` / `ARNPRO-TEST`, modality `OT`. Look that instance up on the PACS if Storage was accepted.
- **C-FIND** is Study Root, STUDY level. Leave filters empty for a broad query. Optional: patient name/ID, accession, study date, modality (`ModalitiesInStudy`).
- **MWL C-FIND** uses the worklist SOP Class and the identity’s station AE unless you override it.
- The result lists **SOP Classes negotiated** (accepted vs rejected) plus returned/stored records and the association log.

### C-ECHO board (`/echo-board`)

Runs Verification against **every** configured remote in one click (up to 8 in parallel). Uses the workstation calling AE, not a virtual identity. Also `POST /api/echo-board/run`.

### Network PING (`/tools/ping`)

DNS resolve, ICMP echo, then TCP connect to the DICOM port (the same kind of check as PowerShell `Test-NetConnection -Port`). ICMP is often blocked on clinical networks; the TCP check is the useful layer-4 result.

### Individual DIMSE tools

Same engines as the Testbench, one page each: `/tools/c-echo`, `/tools/c-store`, `/tools/c-find`, `/tools/mwl-find`. Each has **Present as**.

### Dicomtag Analytics (`/tools/c-find-advanced`)

Study Root Query/Retrieve FIND at **Study**, **Series**, or **Image** level. The query is one flat table: a **Return** checkbox, the **Field**, and a **Match value**. A ticked row comes back as a result column; a typed value is also a matching key.

- **Study Date** has a period menu (Any date, Today, Yesterday, Last 7 days, Last 30 days, This month, or a date range). A preset stays relative when you save the query. At Study level a Study Date is required.
- **Modalities** is a dropdown checklist of the usual codes. The value box beside it takes any code or a backslash-separated list.
- **Shortcuts** is one menu: usual columns, all columns, SR series, or clear the filter values.
- **More filters** holds every other key for the level; the Vue PACS (ELSCINT1) private study and series tags are in their own collapsed groups. **Add other DICOM tags** searches the standard dictionary (tick one or more and add them as return columns, filters, or both) and can add a private vendor tag with its creator and type. Added tags are saved with the query.
- **Wildcards.** Text values take `*` (any characters) and `?` (one character), for example `*123*` finds every Patient ID that contains 123. A `%` works as `*`, as in Vue's own search boxes (`%123%`); it is sent to the PACS as `*123*`. Dates, times and UIDs are not wildcarded.

Hierarchical FIND (no relational queries): Series keys unlock after **Study Instance UID** is present; Image keys unlock after **Study Instance UID** and **Series Instance UID**. MR-only keys such as Repetition Time stay locked unless Modality is `MR` or empty. Vue's DCS does not list the Tamar private tags. **Tamar Assign To Doctor** is a confirmed matching key on Vue 12.2.8 (used with Modalities in Study); other Vue tags may still come back empty. Grid Token sequences are not sent. Results are a column-aligned table. **Copy table** is tab-separated for Excel; **Download CSV** and **Download JSON** export the same rows, and an export dialog lets you tick which columns go in. Click a result row to copy parent UIDs into the next level.

**Result columns.** Drag a column header (or press Alt+Left / Alt+Right on it) to move that column; the order is kept in this browser and applies to later results with those columns, and exports follow it. **Reset column order** puts them back. The **View** column always stays first.

**Quick view.** Study and Series results have a **View** column with a small ribcage button. It opens a window with the study's series on the left and the images of one series on the right (the first image series is loaded). Scroll, use the arrow keys or drag the slider to go through the images; **Stretch contrast** spreads the whole value range when the image's own window is too dark or too bright. Patient name, ID and accession are hidden until you press **Show patient details**; burned-in text in an image cannot be hidden. It is a quick look, not a diagnostic viewer: no measurements, annotations or zoom, images are scaled to at most 768 px, and a series of more than 600 images is not opened. The images come from a C-MOVE to this computer (the same requirements as retrieving SR reports: *Accept C-STORE* on, and the PACS must know this AE as a move destination). They are held in memory only, for at most 10 minutes or until the window closes, and are never written to disk or logged. Not for the *viewer* account role (it only sees the status dashboard). Image level results have no View column.

**What other series show in the viewer.** An **SR** series is shown as text (title, Findings, Impression and the full content). An **encapsulated PDF** series (for example an OT series holding a report) is shown with the browser's own PDF viewer in a frame, from memory, with an *Open in a new tab* link; an object with no picture, waveform, report or PDF (Raw Data Storage, a private object, a CDA document, ...) shows **what it holds**: its large values are sniffed and a PDF, PNG or JPEG inside is shown, XML or text is read, anything else is counted; a collapsed attribute list gives tag, name, VR, size and value, without the values of attributes that identify a person. An **ECG** (waveform) series is drawn as stacked leads on a 0.2 s / 1 s grid, one page per channel group, on one common vertical scale: a quick look at the trace, not a measurement. **Retrieve details** under every series (open by itself when something fails) shows the calling AE, the PACS, the C-MOVE destination, the C-MOVE answer (status, sub-operations done, failed, warning and left, how many objects arrived), the associations the PACS made back to this computer (which SOP Classes were accepted and which turned away), the SOP Classes and transfer syntaxes that arrived, and the negotiated contexts of the series list and of the move. Only SOP Class names and numbers, never patient data. The local Storage SCP (Accept C-STORE) now accepts every storage SOP Class pynetdicom or the DICOM dictionary knows (204), including waveforms such as ECG, encapsulated PDF, visible light, radiotherapy and the newer Breast Projection X-Ray classes; before, it took only SR and the common image classes, so a PACS could not move anything else to this computer. Also accepted: the **Philips private SOP Classes**, any class under Philips' own UID root `1.3.46.670589` (for example `1.3.46.670589.2.5.1.1`), which a Philips PACS defines for its own objects; they are shown as "Philips private SOP Class <UID>" in the retrieve details, because Philips' own documents do not always agree on their names. Not accepted: Storage Commitment, the Media Storage Directory and private classes of any other vendor. A PACS also offers classes this computer does not accept (Presentation LUT, Storage Commitment, private ones); the details show them as **Not needed** when what you asked for arrived in full, and as **Refused** only when the retrieve fell short.

**Saved queries.** After a Study, Series or Image query returns, **Save this query** under the results keeps it by name: remote node, Present as identity, level, checked columns, filter values and report-text options. The product's sidebar lists saved queries under **New query**; opening one fills the form in, and it runs only when you press **Run query**. Saving under an existing name replaces that query. They are kept in `saved_queries.json`. A Dicom Router rule can start from a Study-level saved query.

Radiology reports stored as DICOM SR are a series in the same study (same Study Instance UID, different Series Instance UID, modality `SR`). After a Study query (for example today’s CTs), **List SR reports** runs Series C-FIND with `Modality=SR` for every study in the table (cap 200). **Retrieve report text** retrieves each listed SR (C-GET or C-MOVE, per the node's *Retrieve images with* setting) on its own association so Vue cannot stop after the first exam. Enable **Accept C-STORE** on Local DICOM AE, and register that AE Title (not a virtual Present as title) in Vue as a C-MOVE destination at this host:listen-port. The Content Sequence is flattened into concept / type / value rows — no language model. **Download JSON** (and CSV) include **Findings** and **Impression** as their own fields, plus `sr_text` for the full report. Imaging series are not stored by this tool. C-GET is not used.

### Dicom Anonymizer (`/tools/anonymize`)

Four numbered steps: **find studies**, **choose studies** (and series), **choose how**, **export**.

1. **Find studies.** Study-level C-FIND on Patient ID / Accession Number / Study Date (required) / Modality, with the same wildcards as Dicomtag Analytics (`*123*`, or `%123%`).
2. **Choose studies.** Check the studies in the result table and pick a level: **Study** anonymizes exactly what you checked; **Series** or **Image** retrieves every series or image inside those studies. To choose series yourself, open **Show series** under a study: it lists the series (number, modality, description, number of images), all ticked; untick what to leave out and only the ticked series are retrieved and anonymized, one retrieve per series. A study whose series you never opened is handled by the level as above.
3. **Choose how.** Four modes: **Nuke** (keep only what a viewer needs to open the image, drop everything else, fresh UIDs), **Fuzz** (keep every tag, scramble its value, pixel data untouched), **Remove patient information** (erase or scramble only a curated ~50-tag patient-identifying list), and **Custom** (per-tag keep / erase / replace, same list). Study, Series and SOP Instance UIDs are remapped consistently across one run so a multi-instance study stays one coherent study afterward.
4. **Export.** Type the **output folder** (a folder on the computer the app runs on; the app's own account must be allowed to write there) and choose the **folder layout**: a *subfolder per series* (a folder per study with a folder per series inside, the default) or *all files in one folder*. With subfolders, you can name the **study folder** by its Study UID (default) or its description, and the **series folder** by number and modality (default, e.g. `series-3-CT`) or by its description (e.g. `TLC Inspiratory 0,6`). Characters Windows does not allow become `_`, names are cut at 80 characters, and two series with the same name get the series number added. The description is taken from the original and is **not** anonymized, so it can contain identifying text; that is why the default is off. The output is loose `.dcm` files or a ZIP (7z not implemented yet). File names are always built from the anonymized UIDs, never the originals.

In the Windows and macOS services there is no desktop, so the **Browse…** button is greyed out and you type the path. Operators can only use output folders an administrator lists under Configuration > Security.

**What the result tells you.** The result lists every selection with how many images came back. Some PACS close the association after a few retrieves; a selection that gets nothing for that reason is retried once on a new association. If a selection still returns nothing (it is named with the reason, for example `601 · TLC Inspiratory 0,5 (C-MOVE status 0xC000)`), or some images could not be anonymized, the run is shown as a **Fail** that says what was exported and what was not. A table summarizes one row per anonymized study (series count, instance count), not one row per instance. The summary line ends with the method that delivered the images, for example *Retrieved with C-GET.*, and says why Auto fell back to C-MOVE when it did.

**The Verify step.** Before the files are archived the result re-reads every written file and looks for the *values* of the original patient name (and family name), Patient ID, Other Patient IDs, Accession Number, birth date and every original Study, Series, SOP Instance and Frame of Reference UID, wherever they sit: in sequences, private tags and free text too, not only in the tags the mode changes. A file that still holds one makes the run a **Fail** that names the tag and keyword and how many files hold it, never the value. Values under 4 characters and the birth date only match as a whole value. In **Custom** mode the tags you kept are expected, so there it is a note. If the originals are flagged as having burned-in annotation, the step says the pixels were not changed; use the Dicom Pixel Redact for those. The files are already written when this runs, and a failing file is not deleted.

The simple C-FIND tool and Testbench stay STUDY-level with a short filter list.

### Dicom Router (`/router`)

A background service you manage alongside everything else, not a one-off query form. A rule has a **Kind**: *Query a PACS for new studies*, *Watch a folder for PDFs* or *Watch a folder for DICOM files*. A DICOM rule treats each item directly in the folder as one unit: a loose DICOM file, a sub-folder (a study, with sub-folders in it) or a `.zip` / `.7z` file. Items still being copied in (changed in the last 30 seconds) wait; the settled ones are sent in one association with the Dicom Import engine, and an item whose images were all stored moves, as a whole, into `Sent`. An item the PACS did not fully take stays and is tried again; an item with no DICOM in it is left alone. A 7z is unpacked to `router_tmp` in the data folder for the run only. Counts only are kept, never names. The PDF rule is described next. A PDF rule reads the top of one folder on each run (an optional **File name pattern** such as `{PatientID}_{PatientName}_{Accession}` takes the patient and study values from each file's name; a name that does not fit goes to `Failed`), wraps each new PDF as Encapsulated PDF Storage (same engine and patient/accession/title/modality choices as PDF to DICOM) and sends it to the chosen node; sent files move to a `Sent` subfolder, files that are not PDFs to `Failed`, and a PDF that could not be sent stays and is retried. Hidden files and subfolders are ignored and a file changed in the last 10 seconds waits. The folder is read and written as the app's own account (the service account in the Windows and macOS services). Only counts are kept, never file names or patient data. `/router` opens on a table of every rule: name, source and destinations, state in words (Active, Paused, Stopped, Running), schedule, last run (**OK** / **Failed** and when) and next run, with Start / Resume, Run now, Pause, Stop and Edit on each row. **Add route rule** opens the form above the list; the form shows straight away when there are no rules yet. The main fields are Name, Source PACS, Modality, Query level, Study date and Number of days, and **Station Name filter** shows only at Series level. **Schedule**, **Forwarding** and **Export matches to a file** are folded sections, and a rule can start from a saved Dicomtag Analytics query. A save that fails keeps what you typed and shows the message under the field it concerns (a daily schedule needs at least one time of day, which the browser also checks). The **Status dashboard** button opens [the status dashboard](#status-dashboard-lite).

**New or seen before.** Every check of a query rule finds the same exams again until they leave the search (a "today" rule finds today's exams at every check), so each run records how many of its matches were already in the results of an earlier check. The status dashboard says so on each tile ("1 new · 3 already in an earlier check") and, for a rule with a status key, how many of each status are new; a run's own page says "4 matched · 1 new · 3 already in an earlier check". A study counts as already seen once it was handled (a find-only rule: found; a forwarding rule: retrieved and forwarded, so a failed forward counts as new and is retried at the next check). A series level rule remembers series, so an exam counts as seen when all of its series were handled and as new again when a series is added. The rule remembers the last 5000 handled studies or series; an older one that is still found counts as new again. Only counts are kept.

The product's left sidebar lists the same rules on every page under it, each with its state in words next to a dot — green (active), amber (paused), gray (stopped), pulsing accent while a run is executing.

A **route rule** is a scheduled Study Root C-FIND (interval in minutes, or specific times of day with optional days-of-week) against a configured PACS, filtered by modality / study date scope / query level. The scheduler runs due rules automatically and records what's new since the rule last ran.

A rule with no destination nodes just tracks new studies (find-only). Add one or more destination nodes and the scheduler additionally retrieves each new match (C-GET or C-MOVE, per the source node's *Retrieve images with* setting; only C-MOVE needs this workstation's local Storage SCP and so **Accept C-STORE**) and C-STOREs it on to every destination, using the retrieved object's own SOP Class — no need to pre-register storage SOP classes per rule. A study is only marked "seen" once it's fully handled, so a failed retrieve or forward is retried automatically on the next run rather than silently dropped.

A rule can also **export its matches to a file** — an "Export folder" setting, independent of retrieve/forward. Each run writes (or overwrites) `<rule-name>-YYYY-MM-DD.json` there: that run's matched studies as Study Instance UID, Study Date, Accession Number, Modality, Study Description and status — deliberately no Patient Name or Patient ID. *File layout* chooses between that one file per day and **one file per rule**: a single `<rule-name>.json` that keeps every study the rule has matched, each listed once, with `first_seen` and `last_seen` and the latest status (new studies are added, known ones updated, at most 5000 kept). It's a plain data drop for a separate reporting/graphing tool to read, not a report built or viewed in this app; a find-only rule with Study Date set to "Today" and a daily schedule is the simplest way to get one file a day covering that day's studies.

Each rule can be **Started**, **Paused**, or **Stopped** independently of its own schedule (from the rules list, or on the rule's own page):

- **Start** runs the rule immediately and computes a fresh next scheduled time — whether it was paused or stopped before.
- **Pause** and **Stop** both stop the schedule from firing again, and both interrupt a run that's already in progress — but cooperatively, between studies rather than mid-association, so nothing already retrieved/forwarded is ever redone or lost. They differ only in what's left behind: Pause keeps the rule's previously computed next-run time around as a record, Stop clears it.
- **Run now** executes a rule immediately without touching its status or schedule at all — useful for testing a paused or stopped rule.

Manual runs (**Run now**, and the run **Start** triggers) execute in a background thread rather than blocking the browser request, which is what makes Pause/Stop clickable while a batch is still going and lets the sidebar show a live "Running" dot. Each rule's own page shows a run history with every match and its status (found / retrieved / forwarded / failed, with the error if any) and whether the run itself completed or was interrupted.

### Dicom Send (`/tools/dicom-send`)

The one-off form of a Dicom Router rule that forwards: pick studies on one archive and send them to another, both from the registered nodes (Configuration > Remote nodes). Four steps. **1. Choose the archives**: **Send from** (the source), **Present as** (the calling AE Title, or a typed one) and **Send to** (the destination, which must differ from the source). **2. Find studies**: the Dicomtag Analytics query form at Study level (no Series or Image level): Study Date with its period menu, Accession Number, Modalities, and under *More filters* Patient Name and ID, Study Description, Referring Physician and the other study keys, the Vue private ones (Study Body Part, Patient Class, Study Reason and more) and *Add other DICOM tags*. Tick *Return* for the columns you want in the list; a typed value is matched whether or not it is returned. A text value is checked first (no backslash or line breaks, no longer than the field allows, Latin-1 characters only) and `%` works as `*`. **3. Choose studies**: tick studies, and choose to send at **Study**, **Series** or **Image** level (a study's *Show series* picks single series). **The receiving archive must know this AE.** The studies are sent from this workstation as the calling AE Title chosen under *Present as*; that AE Title must be registered as a known AE on the *Send to* archive (with this computer's address and port) and be allowed to store, or the archive rejects the association and the send fails. The page says so in step 1 and step 4, and a rejected association is reported with the AE Title to register. **4. Send**: each checked study is retrieved to this workstation (C-GET or C-MOVE per the source node's *Retrieve images with* setting; Accept C-STORE and a C-MOVE destination at the source are needed only when C-MOVE is used) and C-STOREd to the destination **with its original UIDs**, so the destination holds an identical copy and the source keeps its own. A browser prompt names both archives first. The images only pass through memory; nothing is saved. The result lists every selection with how many images came back, and a run with anything missing or refused is a Fail that says what. Nothing is edited on the way: use Dicom Import to change details, or the Anonymizer to anonymize. Up to 200 selections per run; use the Router for recurring or very large forwards.

### Dicom Pixel Redact (`/tools/dicom-pixel-redact`)

Study-level C-FIND on Patient ID / Accession Number / Study Description / Study Date (required) / Modality, and under *More filters* Referring Physician, Study Body Part, Patient Class and Study Reason (the last three are Vue private tags), same fields and rules as Dicom Anonymizer. Pick studies from the result table and a level — **Study**, **Series**, or **Image** C-MOVEs the matching instances to this workstation's local Storage SCP.

Each retrieved instance's pixel data (PyDicom + numpy) has one operator-configured rectangle — **X**, **Y**, **Width**, **Height** in pixels, top-left origin, width/height `0` meaning "to the edge" — blacked out to zero, for redacting burned-in patient info or device overlays that live in the image itself rather than in DICOM tags. The same rectangle is applied to every retrieved instance, so setting it once covers every image in the checked study/series. An optional **Label** burns a short text stamp (e.g. "Redacted") into the same black box, drawn smooth and sized to fit, in normal upper and lower case, in white at the pixel data's own brightest value. It works from the pixel geometry the dataset's own tags describe (`NumberOfFrames`, `SamplesPerPixel`), not the array shape alone, so a multi-frame grayscale cine and a single-frame color image are never confused with each other. Compressed Transfer Syntaxes (JPEG Baseline/Lossless, JPEG-LS, JPEG 2000, RLE) are decompressed first with the decoders that come with the program (`python-gdcm`, `pylibjpeg-openjpeg`, Pillow). **12-bit JPEG Extended cannot be decoded**: such an instance is reported as failed with that reason and is not sent back. Burned-In Annotation (0028,0301) is set to `NO` on every cleaned instance. Sending back can optionally **assign a new Series Instance UID** — every image from the same source series shares one new series UID, and this always forces a fresh SOP Instance UID too (avoids a SOP Instance UID claimed by two series). Dicom Pixel Redact only touches pixel data and that one tag — it does not scrub PatientName/PatientID/other tags the way Dicom Anonymizer's modes do; combine the two tools if a study needs both.

**What the result tells you.** The cleaned images are written back to a PACS, so a gap matters. If the PACS closes the association part-way, a selection that got nothing is retried once on a new association, and the result lists every series (or image) with how many images came back. If anything is missing, or an image could not be redacted, the run is shown as a **Fail** that says how many instances were sent and what was not, instead of a plain success.

**Verify, Read back and Originals.** After the redaction the result lists a **Verify** step: each cleaned image is read again, the region must be black (or hold only the label as the Pixel Redact draws it) and Burned-In Annotation must be NO. An image that fails is not sent. After the C-STORE a **Read back** step asks the destination, with an Image-level C-FIND (once more after two seconds if some are missing), which of the stored images it lists; a PACS that accepted images it does not list makes the run a **Fail**, and one that cannot answer the query gives a note that the storage is not confirmed. When the cleaned copies go back to the same PACS under new UIDs an **Originals** note says the originals with the burned-in text are still there; the tool does not remove them.

Typing coordinates blind is optional — **Pick the region on an image** (then **Browse images in first checked study**) retrieves one image from the first checked study and renders it (a plain min-max stretch, not a diagnostic display) so you can drag a rectangle on the actual image instead; the drag is translated back to full-resolution pixel coordinates and fills in the X/Y/Width/Height fields above.

The cleaned instances are then C-STOREd back out, by default to the same PACS the study was retrieved from — override this with the **Send to** destination picker if it should go somewhere else instead. **Send back as** chooses between a fresh SOP Instance UID (default; the cleaned image lands as a new object next to the original, which stays untouched on the PACS) or the original SOP Instance UID (the PACS is expected to overwrite the existing instance — only do this against a PACS that actually replaces on a duplicate SOP Instance UID C-STORE, rather than rejecting or duplicating it).

### PDF to DICOM (`/tools/pdf-store`)

Four steps: choose the PDFs, the patient, the study and document, and where to send them. PDFs come from one source at a time: files, a ZIP, a browser folder, or a directory path on this workstation (**…** opens a native folder dialog on this machine, which the Windows and macOS services cannot do, so type the path there; **Scan** lists PDF files only). Each PDF is wrapped as Encapsulated PDF Storage. **Stored as (Modality)** sets its Modality tag: `DOC` (the DICOM code for documents, the default), `SR` or `OT`, or any other code of up to 16 capital letters, digits, spaces or underscores, for a PACS that files or lists documents by modality. Only the tag changes; it is still an Encapsulated PDF. **Generate** next to Patient Name or Patient ID fills that field; next to Accession Number, Study Description or Document Title it has one made per study (or per PDF, for the title). A typed value goes on every PDF as it is. **One patient per PDF** derives identities from file names so a directory of reports does not stack as one person. **Keep all PDFs in one study** (on by default) gives the batch one Study and Series Instance UID. **Store on a PACS** C-STOREs those instances to the selected remote. Uncheck it to encapsulate only. The peer must accept Encapsulated PDF Storage — C-ECHO or the Secondary Capture test image is a different SOP Class.

Caps: 25 MB per PDF, 40 files, 40 MB ZIP. Only `.pdf` files are imported. ZIP entries with `..`, `__MACOSX`, or a non-PDF extension are skipped. The directory path is read by this process. An operator can only pick a folder an administrator lists under Configuration > Security.

### Tag Editor (`/tools/tag-editor`)

Corrects the two private ELSCINT1 tags Vue's CS PACS REPORT writes onto every instance in a study — **Tamar Report Final Sign Timestamp** `(07a3,10fb)` and **Tamar Report Study Last Composed By** `(07a5,1040)` — when a report workflow gets stuck, then C-STOREs the correction back to the PACS. Four steps:

1. **Connect** — remote node and Present as.
2. **Find the study** — **Find Study Instance UID** resolves it from Accession Number and Study Date (a plain Study-level C-FIND; Accept C-STORE not needed), or paste the UID. Series Instance UID is optional (empty = whole study).
3. **Check current values** — **Fetch** retrieves the study here (C-GET or C-MOVE, per the node's setting) and shows both tags per instance. **Accept C-STORE** on Local DICOM AE is needed only when C-MOVE is used; an amber caution says so when it is off.
4. **Push new values** — retrieves fresh, overwrites only the field(s) you filled in, and C-STOREs every retrieved instance back. It only overwrites a tag that is already present; it never adds one. Whether Vue treats a C-STORE of a known SOP Instance UID as a replacement or a duplicate is PACS-specific, so Fetch first.

**Practise on test studies** (folded, at the bottom) seeds two throwaway studies for patient `ARNPRO^TESTBENCH`, one with both tags present but blank and one without them, so Push can be tried without touching a real patient. A first test on a real Vue archive, on an already-complete study, showed C-MOVE and C-STORE succeeding but the stored values unchanged; see the manual for details.

### DICOMweb checks (`/tools/dicomweb`)

Checks a DICOMweb endpoint from the base URL (for example `https://pacs.example.org/dicom-web`), step by step, in the **DICOMweb** group of the sidebar:

1. **Connect and certificate.** The server answers (any HTTP answer counts), and for https the certificate's expiry, or why it is not trusted. Untick **Verify certificate** to test a server with a self-signed or private certificate.
2. **QIDO-RS.** Studies, then the series of the first study, then the instances of the first series. A server without studies passes and skips what needs one.
3. **WADO-RS.** The metadata of one instance as DICOM JSON, and the retrieve of that instance as `multipart/related` (only its start is read; it must be a DICOM file).
4. **STOW-RS**, only when you tick **Store a test instance**: one throwaway Secondary Capture (patient `ARNPRO^TESTBENCH`, as in the C-STORE test) is stored and found again with QIDO-RS. DICOMweb has no standard delete, so it stays on the server, and only this run is an [audit](#security) run.

The result says what is wrong in plain words: authentication needed (401/403), a redirect (not followed), an answer that is not DICOM JSON, an expired certificate. The optional **Authorization** value (for example `Bearer …`) is used for that run only: it is not saved, shown or put in the result, and because redirects are not followed it only goes to the host you typed. Nothing the server returns about a patient is shown or kept. If the node has a DICOMweb URL, pick it under **Saved node** and its URL, Authorization and certificate setting are used instead.

### DICOMweb on a saved node

On Configuration, Remote nodes, *DICOMweb (optional)* takes the node's base URL, an optional Authorization value (kept in the data folder, never shown again or exported; empty keeps it) and *Verify certificate*. Three per-node choices then switch a method from DIMSE to DICOMweb:

- **Retrieve images with: WADO-RS only.** Study, series and image retrieves for Anonymizer, Pixel Redact, Dicom Send, Tag Editor and Router. Never part of Auto, and Accept C-STORE is not needed.
- **Find studies with: QIDO-RS.** The study queries of Anonymizer, Pixel Redact (and its read back), Dicom Send, Tag Editor, Dicomtag Analytics, the C-FIND tool, Send Image (its patient search lists the distinct patients of the matching studies, as QIDO-RS has no patient level) and Router. Matching is the server's own. A result list is fetched page by page.
- **Store images with: STOW-RS.** Pixel Redact and Dicom Send, Router, Tag Editor push, Dicom Import and Send Image, in batches of up to 50 instances.

**Test connection** runs the DICOMweb checks as well. The C-STORE tool and PDF to DICOM remain DIMSE.

### Dicom Import (`/tools/dicom-import`)

Brings DICOM files from a folder into a PACS, in four steps:

1. **Choose the folder or archive.** A folder, or a `.zip` or `.7z` file, on the computer the app runs on: a `DICOMDIR` (a CD or DVD export), loose DICOM files, `.zip` and `.7z` files, or any mix, at any depth. **Folder…** and **Archive…** browse for one; in the services type the path. A ZIP is read in place. A 7z cannot be read file by file, so it is unpacked to a temporary folder (`import_tmp` in the data folder) that is deleted when you start over, after 30 minutes idle, and when the app starts; one that would unpack to more than 8 GB, or does not fit on the disk, is left out. A password-protected archive, an archive inside an archive and a single file over 1 GB inside a ZIP are left out (the scan says so). RAR and tar are not read. The scan runs in the background with live progress and can be stopped. Files without the standard DICOM marker are skipped unless you tick the option to try them. In the Windows and macOS services the **…** button is greyed out (no desktop); type the path. **`.ami` files** are read too, whatever program wrote them: one `.ami` file packs a whole series of zlib-compressed DICOM files behind a header. It is recognised by its content, not its name; every DICOM file inside is scanned and sent, listed as `file.ami ▸# 17`, also when the `.ami` is inside a ZIP or 7z, and nothing is unpacked to disk. A file whose header does not add up, or a block that is not DICOM, is left out and counted. The `.ami` layout was worked out from sample files, not from a published specification (we found none).
2. **What was found.** A summary from the DICOM tags: patients, studies, series, images, size, and a table per study, with warnings for non-DICOM files, files without UIDs, repeated SOP Instance UIDs, one patient ID with different names or birth dates, and a DICOMDIR that lists missing files.
3. **Review and change details** (optional). Each patient and each study has a folded **Change … details** section: patient name, ID, birth date and sex; study description, accession number, date, time, referring physician and study ID. Values are checked and normalised, and **Check changes** reports how many fields would change without sending anything. Untick a study to leave it out.
   - **Attach to a worklist order.** Every study also has a folded **Attach to a worklist order** section. Search this workstation's worklist or a remote node that provides a worklist (by patient ID, accession number or patient name; the patient ID is filled in from the images), pick the order, and the study is sent as that order: the images get the order's patient name, ID, birth date and sex, its accession number, its Study Instance UID (series and image UIDs stay unless you ask for new ones) and a Request Attributes sequence with the requested and scheduled procedure. An order for a different patient than the images is flagged before you send. The order wins over values typed under **Change … details** for the fields it names.
4. **Send to the PACS** over C-STORE as a calling AE you choose, with progress, **Stop** and a per-file list of any failure. Optionally give the studies, series and images new UIDs (references between images follow them), and decompress an image the PACS does not take in its own format. If the PACS refuses images with C-STORE status `0xA700` ("refused: out of resources"), which some PACS also answer for images they already hold, the result page says so once and points at the new-UIDs option.

Nothing is stored. The source files are only read; edits are applied to each file as it is sent, so no edited copy is made. The scan lives in memory and is dropped when you start over or after a while idle. Operators can only scan folders an administrator lists under Configuration > Security.

### Status dashboard (`/lite`)

A simple page for a screen on the wall, opened with the **Status dashboard** button on the Dicom Router page (it is also where a viewer account lands). One tile per Dicom Router rule, refreshed every few seconds, built from the rule's newest run, so it needs no export folder:

- A small coloured square in front of the rule name says the state: green (ok), red (the last check failed), grey (no recent check, or waiting for the first one).
- The tile shows how many exams the last check found, per status when the rule has a **Status check key** (for example `TamarStudyStatus`), with the modalities for each status; without a key it shows one matched count.
- Under the counts is a **history chart**: exams per day for the last **7, 14 or 30 days** (buttons in the header, remembered in the browser). A rule with a status key gets one chart per status value, so a rule that counts `PENDING FINAL` shows that status on its own. The day is the exam's study date; a dashed mark means the rule had no successful check that day, which is not the same as zero. Hover a bar for the exact number.

The charts come from counts the Router keeps per study date (`route_daily.json`): counts only, no patient data, deleted after 30 days by default like the run history. There is no way to rebuild days from before this was added, so a rule that looks back several days fills its chart at its first check, and a "today" rule builds one bar per day from then on.

## Update check

Off by default. *Configuration > Updates* switches on a once-a-day look at GitHub's public release list. When a newer release exists, the **About** page and a note at the bottom of the sidebar say so, with a link to the release notes and, when the installers are attached to the release, a download link for each (Windows .msi, macOS .dmg). *Check now* asks once, even while the daily check is off. The **About** page has a **Check for updates** button too (administrators), which also works while the daily check is off and says on the spot whether a newer release exists, so you do not have to switch anything on to find out.

- **It only tells.** The download links are plain links that your browser follows when you click them; the app itself downloads and installs nothing. You install the new version the same way as the first time, and your settings are kept. A release without installers attached shows only the link to its page.
- **What leaves the computer.** One HTTPS request a day to `api.github.com` (through the system proxy, if there is one). It carries nothing about this installation: no version, no host name, no settings. Leave it off on a network that must not reach the internet.
- **What it trusts.** GitHub's certificate is checked against the public root certificates that come with the app (and the system store); behind a proxy that inspects traffic its authority has to be installed on the computer. Only the release tag, the date and a link to github.com; the release text is never shown. A failed check keeps the last answer and is retried an hour later.
- The last answer is kept in `update_state.json` and the switch in `update_settings.json` in the data folder.

## Node health

Off by default. *Configuration > Node health* switches on a C-ECHO against every remote node on a schedule (every 5 minutes by default), and **Node health** in the sidebar shows each node as Up, Down or Failing, when it was last checked, its answer time, the share of the last day's checks that passed, since when it has been in this state and why a check failed. *Check now* runs one round on request.

- **A node counts as down only after several failed checks in a row** (2 by default), so one lost packet does not raise an alarm.
- **Alerts.** Every change (down, and answering again) is written to the app log and to the [audit log](#security) as "Node health". With a **webhook URL** the app also POSTs a JSON message with a `text` field, which Slack, Mattermost and a Teams incoming webhook show as a message. The URL is kept in the data folder, never shown again and never exported. There is no email.
- **Leave a node out** with *Leave out of health checks* in its settings (Advanced), for a modality that is often switched off.
- The check is the same C-ECHO as the C-ECHO board, over TLS when the node uses it, so a certificate problem shows up as the plain-language reason. It proves the node answers, not that C-FIND or C-STORE work; for that use Test connection.
- Nothing runs while the app is not running. The state and the last 288 checks per node are kept in `health.json` and the settings in `health_settings.json` in the data folder.

## Exams per day

Off by default. *Configuration > Exams per day* draws a stacked bar chart on the dashboard: how many exams of one department were done per day, one colour per modality (CT, MR, DX, US, ...). The department is the **Practice Settings Code** of the study, for example `24_01` for radiology.

- **The studies come from a saved Dicomtag Analytics query.** Save a Study level query that returns Study Instance UID, Study Date and Modalities in Study, with a Study Date preset such as *Today* (it is recomputed on every pass), and pick it in the settings.
- **The code is read from one image of each new study.** The Vue PACS ignores the Practice Settings Code (private tag 07a3,105c, ELSCINT1) in a C-FIND, so the app finds the first image of the first series that is not a report, retrieves only that image (C-GET or C-MOVE, as the node is set up) and reads the tag. Nothing is written to disk. Spaces around the value are ignored.
- **A study counts once for each of its modalities,** and reports and presentation states (SR, PR, KO by default; changeable) are not exams. A study is looked up once; one that could not be read is tried again on the next pass, five times at most.
- **Load on the PACS:** per new study one series query, one image query and one retrieve. *At most N studies per pass* (200 by default) keeps a busy day from flooding it; the rest wait for the next pass.
- **Only counts are kept** (per day and modality, for 400 days, in `modality_history.json`), plus the Study Instance UID of each study already looked at, so none is fetched twice. No patient data. The settings are in `modality_history_settings.json`. The chart starts on the day it is switched on; it does not fill in the past.
- The dashboard tile and *Look now* in the settings show the result of the last pass, including why it failed (for example a node that needs C-MOVE while the local Storage SCP is off).

## Worklist

`/worklist` is the table view for **Modality Worklist C-FIND** (`1.2.840.10008.5.1.4.31`). It is not Study Root C-FIND.

**Query worklist**

- Source: local web worklist, or a remote node
- Present as: workstation or a virtual AE
- Filters: patient name (`DOE*` style), patient ID, accession, modality, station AE, scheduled date

Empty filters on a remote mean “return what the SCP is willing to send”. Presenting as `CT1` fills station (and modality, if the identity has one) unless you override the fields.

**Local web worklist**

Add scheduled procedures here. If **Serve the web worklist over DICOM** is on, a modality can C-FIND this workstation on the listen port (`11112` by default). The local MWL SCP also answers C-ECHO. It uses the workstation AE Title, not virtual identities.

## HL7 send

`/tools/hl7-send` sends an HL7 v2 message to a TCP endpoint. It is a sender, not an analyzer: paste (or save) the pipe-delimited text and ship it. The page runs in four steps: **Destination** (a remote node's host or a typed one, port and framing, with a folded "Sending to Philips IS Link?" note), **Message** (the segment editor, Save as / **Save message**, which keeps the host, port and framing), **Adjust before sending** and **Send**.

> **Not yet verified on a live IS Link.** The options below were checked against the HL7 v2 code tables and Philips' Vue PACS 12.2.8 HL7 Interface Specifications (HA1669), not against a real IS Link server. See [To verify](#to-verify) before relying on them.

- **Host / port** — the HL7 **listener**, not the DICOM port. On Philips Vue, **IS Link Configuration → Listeners** shows **Port Number** (often `10010`) and **Host IP**. That Listeners page is settings, not the inbound queue. Send to that Host IP:Port. **Control Port** (often `2112`) is not MLLP. Encoding **Cp1252** matches Latin-1 for ASCII HL7.
- **Framing** — MLLP (`0x0B` … `0x1C 0x0D`) is the default. Raw TCP is there for engines that do not wrap.
- **Message** — HL7 v2 starting with `MSH`. The editor shows one segment per row (toggle **Raw** for the full paste). Long pipe-delimited lines wrap. Newlines become CR on the wire.
- **ACK** — if the peer replies, the result shows the raw ACK, MSA-1 (`AA` / `AE` / `AR`), and ACK **MSH-3** (who answered). An ACK is not a promise that PACS applied an order update.
- **Adjust before sending** — step 3, folded by default; its heading lists which rewrites are on (for example "ORC-1 → SC · OBR-25 → SC"). All four are off by default, and each shows its fields only while ticked, with the full background under **Details**. Optional stamps applied to the paste before send (they do not invent missing ORC/OBR segments):
  - **New MSH-10** — the same Message Control ID is often ACKed and ignored.
  - **Change existing order** — stamps **ORC-1** (with the chosen order control) and **ORC-9**. Philips Vue / IS Link uses **SC** to update an order (`NW` new, `CA` cancel). **XO** is generic HL7 change; Vue often ignores it while Mirth still ACKs.
  - **ORC-1 order control** — `SC`, `NW`, `CA` (the three the IS Link spec defines), `XO`, `XX`. UI default is **SC** (Vue). IS Link replaces the whole segment on an update, so a field left empty is deleted: send the complete ORC and OBR. JSON API still stamps `XO` unless you pass `"orc_control": "SC"`.
  - **Reason for Study (OBR-31)** — sets OBR-31 to `code^text` from the Code and Text fields (JSON: `obr_reason_code`, `obr_reason_text`; a missing code is the text's first word). With both empty it only reformats the existing value: a spaced identifier becomes `firstword^full text`. `^text` (empty id) is filled from the text. The IS Link spec lists `(0040,2010)` for OBR-31, but that DICOM tag is Order Callback Phone Number (likely a documentation error); the reason usually lands in `(0040,1002)` or `(0032,1030)`, not confirmed for Vue. It may not be the study description you see in the Vue UI (that is often OBR-4.2 / C-STORE).
  - **Set exam status (OBR-25 and ORC-5)** — test only. OBR-25 result status from HL7 table 0123 (`O I S A P R F C M N X`), plus `SC` as the earlier Vue test (JSON `obr_status`, default `SC`; `SC` is not a table-0123 code). ORC-5 order status from table 0038 (`SC`, `CA` as documented by IS Link, and `IP`, `CM`, `HD`, `DC`; JSON `orc_status`, default empty = leave ORC-5 as it is). OBR-25 is **result status**, not Vue’s ORC-1 SC.
- The Send result repeats MSH-10, MSH-5/MSH-6, ORC-1, OBR-25, and OBR-31 as they went on the wire, plus a Hint when the ACK is likely not a PACS update.
- Saved drafts live in `hl7_messages.json` next to config.

### Philips Vue PACS + Mirth Connect

The ACK you see is from **whoever answers on Host/Port**. **IS Link Configuration → Listeners** is the bind settings (Port Number, Host IP, Encoding, Control Port). It is not the message queue.

**If you cannot open Mirth, use IS Link.** Stop editing OBR-31 until a message shows under **Queues & Notifications**.

1. On **Listeners**, note **Port Number** (often 10010) and click **Edit Listener** for **Host IP**. Send Dicommunication to that Host IP:Port. Do not send to **Control Port** (often 2112).
2. After Add/Edit Listener, IS Link reminds you to **start the Listener process**. Config on 10010 does nothing if the process is stopped.
3. Look at **Queues & Notifications**, not the Listeners form:
   - **Message appears** — routing worked. Then ORC-1 **SC**, accession, OBR-31 can matter.
   - **Still empty, connection refused / timeout** — wrong Host IP, Listener down, or this workstation cannot reach that VLAN.
   - **Still empty, but you got an ACK** — ACK **MSH-3** is who answered. If it is Mirth/IBE, Host is not this IS Link. **MSH-5 / MSH-6** must match what IS Link accepts; Mirth often rewrites those. Encoding **Cp1252** is fine for ASCII ORM.
4. You do not need Mirth for that test. If you later get Mirth access: Message Browser received → transformed → **sent** to this IS Link Host IP:Port.
5. Vue IS Link order control is **NW** (new), **SC** (update), **CA** (cancel). **XO is not in that table.**
6. Match the accession Vue already has: **ORC-3 / OBR-3** (filler / order number) and often **OBR-18**.
7. **OBR-31** is the reason for the study: DICOM `(0040,1002)` Reason for the Requested Procedure or `(0032,1030)` Reason for Study (the IS Link spec's `(0040,2010)` is Order Callback Phone Number in DICOM, likely a documentation error). The text you stare at in Vue is often **Study Description** from the images (C-STORE) or **OBR-4.2**, not OBR-31.
8. Updating an existing study may also need Vue’s **ZDS** Study Instance UID. **HL7-PACS Field Mapping** in this same tree decides which ORM fields actually overwrite.

### To verify

The HL7 send options were checked against the HL7 v2 code tables (0119, 0038, 0123) and Philips' *Vue PACS 12.2.8 HL7 Interface Specifications* (HA1669), but not yet against a live IS Link server. Test these on a real IS Link, and update the page, Help and this README with what you find. The kit for that run is in `docs/test-reports/`: [`islink_check.py`](docs/test-reports/islink_check.py) sends a series of synthetic orders and writes the report, and [the guide](docs/test-reports/islink-test-guide.md) says how to run it and what to look at:

- [ ] **ORC-1 `SC` updates an existing order**, and an ORM with **`XO`** is ignored (ACKed but not applied). Check in Queues & Notifications and in Vue.
- [ ] **Empty fields are deleted on an update.** HA1669 says IS Link replaces the whole segment, so a field that had a value and is empty in a later message is removed. Send an `SC` update with one OBR field left empty and see whether Vue loses it.
- [ ] **Where OBR-31 lands in DICOM:** `(0040,1002)` Reason for the Requested Procedure, `(0032,1030)` Reason for Study, or `(0040,2010)` as HA1669 lists (which is Order Callback Phone Number in DICOM).
- [ ] **What Vue does with OBR-25 `SC`** (not an HL7 result status) compared with a table-0123 code such as `P` or `F`, and whether it shows up in Interpretation Status ID `(4008,0212)`.
- [ ] **The site-specific IS Link notes:** listener Port Number `10010`, Control Port `2112` not being MLLP, and Encoding `Cp1252`. These come from one site's configuration, not from the specification.

```bash
curl -s -X POST http://127.0.0.1:8080/api/tools/hl7-send/run \
  -H 'Content-Type: application/json' \
  -d '{"options":{"host":"10.0.0.20","port":2575,"message":"MSH|^~\\&|DICOMM|ARNPRO|RECVAPP|RECVFAC|20260101000000||ADT^A01|MSG00001|P|2.5\rPID|||ARNPRO-TEST||TEST^DICOMMUNICATE"}}'
```

## DICOM Tag Compare

`/tools/dicom-compare`, in the **General** group of the sidebar. Paste (or load as text) the tags of one, two or three DICOM objects, as written by pydicom, DCMTK `dcmdump`, dcm4che, a PACS viewer's export, DICOM JSON, CSV/TSV or plain `Keyword: value` lines, and see which tags match, differ or exist in only one of them, with the standard attribute names, the module of each tag and, when the creator is known, the names of vendor private tags. Structured reports are compared by measurement, matched by meaning and not by position. **Scrub** replaces the patient identification and **Mask patient info** hides those values on screen.

**It runs in the browser and keeps nothing:** no upload, no server log, nothing saved in the browser. It does not read DICOM files, only text. The script is developed separately (it began as the tool of [pacsadministration.com](https://pacsadministration.com), same author) and taken in as committed, checksummed files; see [`tagcompare/README.md`](tagcompare/README.md).

## HL7 Analyzer

`/tools/hl7-analyzer`, in the **HL7** group of the sidebar next to HL7 send. Paste an HL7 v2 message (or load a sample, or import a CSV or JSON file) and work with it in three panels:

- **Message**: **Parse**, **Scrub PHI** (replaces name, MRN, accession and address fields with synthetic values, with an undo), **Clear**, **Load** a sample, **Import**, and **Open in HL7 send**, which hands the message to the HL7 send page in the same tab. A log with several messages is split into a list.
- **Inspect**: *Overview* (a searchable list of every field with its HL7 tag and description), *Structure* (segments as a tree) and *As FHIR* (the message mapped to a FHIR Bundle, with the fields that could not be mapped, and **Open in FHIR Analyzer**); the checks for structure, required fields and HL7 tables; the message type, control ID and version; export as CSV or JSON.
- **Respond**: an **ACK builder** (AA, AE or AR with an error text, checked against the original), **Copy ACK**, **Inspect ACK**, and **Compare…**, which diffs two messages and checks a reply against its original (MSA-2 against MSH-10, MSH-11, the version and swapped applications). *Next messages and templates* builds ORR accept and reject stubs and an ORU result shell, and lists related templates.

**It runs in the browser and keeps nothing.** The page loads one script (`/static/js/analyzers/hl7-analyzer.js`) and makes no request with what you paste: no upload, no server log, nothing in local storage (the original's "remember last message" and saved snippets are off here). Closing or reloading the tab forgets the message. Copying, downloading, screenshots and **Open in HL7 send** are what take it elsewhere. It is a reading and checking aid, not a certified conformance validator. The scripts are developed separately (they began as the HL7 Analyzer of [pacsadministration.com](https://pacsadministration.com), same author) and taken into Dicommunication as committed, checksummed files; how that works and how to update them is in [`analyzers/README.md`](analyzers/README.md).

## FHIR Analyzer

`/tools/fhir-analyzer`, in its own **FHIR** group of the sidebar. Paste a FHIR resource or Bundle (JSON, or XML which is read as JSON), or load a sample, or import a CSV or JSON file, and work with it in three panels, laid out like the HL7 Analyzer:

- **Message**: **Parse**, **Format** (pretty-print JSON or convert FHIR XML), **Scrub PHI** (synthetic names, identifiers, phones and addresses, with an undo), **Clear**, samples, **Import**. A Bundle is split into a list of its entries.
- **Inspect**: *Overview* (key facts such as name, MRN, gender and date of birth for a Patient, then a searchable list of the important paths with their descriptions) and *Structure* (the resource as a tree, with references resolved inside a Bundle); the checks for required fields, common codes, dates and references; export as CSV or JSON.
- **Respond**: an **OperationOutcome builder** (severity, code, diagnostics and an optional expression), **Copy outcome**, **Inspect outcome**, **Compare…** (a path diff of changed, removed and added values, useful for reference and identifier mismatches), and related resource templates such as the next order in a workflow.

It runs in the browser and keeps nothing, like the HL7 Analyzer. The **As FHIR** tab of the HL7 Analyzer has an **Open in FHIR Analyzer** button that hands the converted Bundle over in the same tab; the HL7 Analyzer is linked back from the FHIR page when you paste an HL7 message there. It is a reading and checking aid, not a conformance validator against a FHIR profile or a FHIR server. The scripts are developed together with the HL7 Analyzer's; see [`analyzers/README.md`](analyzers/README.md).

## Talking to Orthanc on a LAN

Typical Orthanc DICOM port is `4242`. From Docker on a Mac, host is `host.docker.internal`.

1. Add a remote: AE Title `ORTHANC` (or whatever Orthanc uses), host `host.docker.internal` or the LAN IP, port `4242`.
2. In Orthanc `DicomModalities`, allow this tool’s calling AEs — the workstation (`DICOMM`) **and** every virtual title you will impersonate (`CT1`, …).
3. Testbench: C-ECHO should pass if the association is accepted.
4. C-STORE / Study Root C-FIND usually pass on a stock Orthanc Storage/Q/R setup.
5. MWL C-FIND passes only if the Orthanc **worklist plugin** (or equivalent) is enabled and that SOP Class is offered. Otherwise the Testbench shows MWL rejected and a “not an MWL SCP” message. That is expected, not a bug in this tool.

If the association is rejected entirely, the calling AE is not in Orthanc’s allow-list, or host/port/called AE are wrong.

A recorded run against Orthanc 1.12.11 (C-ECHO, C-FIND, C-GET, QIDO-RS, WADO-RS and STOW-RS, with the raw output) is in the [Orthanc test report](docs/test-reports/2026-12-14-orthanc-1.12.11.md); [`orthanc_check.py`](docs/test-reports/orthanc_check.py) repeats it against your own Orthanc. [Part 2](docs/test-reports/2026-12-14-orthanc-1.12.11-tools.md) runs the tools (Anonymizer, Pixel Redact, Dicom Send, Import, Router and the rest) against the same server, with [`orthanc_tools_check.py`](docs/test-reports/orthanc_tools_check.py). It also shows what an unknown calling AE looks like: the association is accepted, but C-GET and C-MOVE get no answer until the AE is in `DicomModalities`.

## JSON API

Same operations as the UI. `GET /health` returns `{"status":"ok","version":"..."}`. There are no interactive API docs in a shipped build: `/docs` and `/openapi.json` are switched off, and the table below lists every endpoint. Scripts and `curl` on the same machine can call the API; a web page on another site cannot (see [SECURITY.md](SECURITY.md#protection-against-other-websites)). The API follows the same sign-in and roles as the UI: on one computer with no account it opens without a login, and once sign-in is on a request needs the session cookie from signing in (there are no API keys), and an account may only call what its role allows.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/config` | Full config |
| PUT | `/api/config/local` | Replace local AE |
| GET/PUT | `/api/logging` | Log level and rotation |
| GET | `/api/logs` | Tail of the application log |
| GET/POST/PUT/DELETE | `/api/remotes`, `/api/remotes/{id}` | Remote nodes |
| GET/POST/PUT/DELETE | `/api/identities`, `/api/identities/{id}` | Virtual local AEs |
| GET | `/api/tools` | Registered tools |
| POST | `/api/tools/{tool_id}/run` | Run a tool |
| GET | `/api/echo-board` | Last C-ECHO board snapshot |
| POST | `/api/echo-board/run` | C-ECHO every remote |
| GET/POST/DELETE | `/api/worklist`, `/api/worklist/{id}` | Local worklist items |
| POST | `/api/worklist/query` | MWL query (local or remote) |
| GET | `/lite/api/status` | The status dashboard's tiles, one per Router rule (also open to viewers) |
| GET | `/lite/api/history?days=7` | Exams per day per rule for the charts; `days` is 7, 14 or 30 |
| GET/POST/DELETE | `/api/hl7/messages`, `/api/hl7/messages/{id}` | Saved HL7 v2 drafts |

Tool ids: `ping`, `c-echo`, `c-store`, `pdf-store`, `c-find`, `c-find-advanced`, `mwl-find`, `hl7-send`, `tag-editor`. The Anonymizer, Pixel Redact, Dicom Send, Import and Send Image (`anonymize`, `dicom-pixel-redact`, `dicom-send`, `dicom-import`, `send-image`) are registered tools too, but they are built around their pages; use the UI for those. `hl7-send` does not need `remote_id`; pass `options.host`, `options.port`, and `options.message`. `pdf-store` takes `options.patient_name`, `options.patient_id`, plus `options.pdfs` (`filename` + `content_b64`), `options.zip_b64`, or `options.directory`, and `options.send` (default true). `c-find-advanced` takes `options.level` (`STUDY`, `SERIES`, `IMAGE`), `options.values` (DICOM keywords to match), and optional `options.return_keys`. At `STUDY`, `StudyDate` is required.

Run a tool as a virtual AE:

```bash
curl -s -X POST http://127.0.0.1:8080/api/tools/c-echo/run \
  -H 'Content-Type: application/json' \
  -d '{"remote_id":"REPLACE","identity_id":"REPLACE"}'
```

Study Root C-FIND with filters:

```bash
curl -s -X POST http://127.0.0.1:8080/api/tools/c-find/run \
  -H 'Content-Type: application/json' \
  -d '{"remote_id":"REPLACE","options":{"patient_id":"1001","modality":"CT"}}'
```

Dicomtag Analytics at Series (hierarchical — Study Instance UID required):

```bash
curl -s -X POST http://127.0.0.1:8080/api/tools/c-find-advanced/run \
  -H 'Content-Type: application/json' \
  -d '{"remote_id":"REPLACE","options":{"level":"SERIES","values":{"StudyInstanceUID":"1.2.840…","BodyPartExamined":"CHEST"}}}'
```

Encapsulate a PDF from a directory without sending:

```bash
curl -s -X POST http://127.0.0.1:8080/api/tools/pdf-store/run \
  -H 'Content-Type: application/json' \
  -d '{"options":{"patient_name":"DOE^JANE","patient_id":"1001","directory":"/data/reports","send":false}}'
```

Worklist query as `CT1`:

```bash
curl -s -X POST http://127.0.0.1:8080/api/worklist/query \
  -H 'Content-Type: application/json' \
  -d '{"source":"REMOTE_ID","identity_id":"IDENTITY_ID"}'
```

`source` is `"local"` or a remote id. If `identity_id` is set, calling AE and default station/modality come from that identity.

## Add a tool plugin

Create `app/tools/your_tool.py`:

```python
from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.tools.base import BaseTool
from app.tools.registry import register

class CMoveTool(BaseTool):
    id = "c-move"
    name = "C-MOVE"
    description = "Request a Query/Retrieve move from the remote AE."
    category = "dimse"

    def run(self, local: LocalAE, remote: RemoteNode | None, options=None) -> ToolResult:
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=False,
            summary="Not implemented yet",
        )

register(CMoveTool())
```

Rebuild or restart. The tool appears in the sidebar, at `/tools/c-move`, and at `POST /api/tools/c-move/run`. `local` is already the selected identity (workstation or virtual AE). `options` is the optional JSON object from the API (or Testbench form fields for built-in FIND tools).

## Tests

```bash
pip install -r requirements-dev.txt
make test
```

C-ECHO, C-STORE, PDF to DICOM, Study Root C-FIND (including Dicomtag Analytics at Series/Image), C-GET and C-MOVE retrieve (Anonymizer, Pixel Redact, Dicom Send, Router, including the Auto fallback and a PACS that drops the association; against test PACS built on pynetdicom), the Router's folder rules (PDF and DICOM, including archives) against a simulated PACS and MWL tests start in-process SCPs. PING uses loopback ICMP and a local TCP listener. The DICOMweb checks run against a small HTTP server on the same machine, and the Pixel Redact's and Anonymizer's checks against test PACS and written files. HL7 send uses a loopback MLLP listener. Identity tests check that a virtual AE is the calling AE Title and the worklist station filter.

## Security

Full threat model, what has no protection by design, and how patient data is stored on disk: [`SECURITY.md`](SECURITY.md).

This is a trusted-network admin tool, not something to publish on the internet. In short:

- **Sign-in.** On one computer with no account the app opens without a login. It asks for a sign-in as soon as an account exists or the app can be reached from another computer (`--host 0.0.0.0`, `DICOMM_HTTP_BIND`, the installers' network option), and **always** in the Windows and macOS service editions. Accounts have a role: **viewer** (the status dashboard and the C-ECHO board), **operator** (runs the tools, limited to saved nodes and the folders an administrator lists) and **administrator** (everything, including configuration, users and the audit log). Passwords are at least 12 characters, stored only as Argon2id hashes; five wrong attempts lock a name or address for five minutes; a session ends after 30 minutes idle. The first administrator is created at `/setup` on the computer itself, or with `--create-admin` (see [SECURITY.md](SECURITY.md)).
- **HTTPS** is served automatically when the app listens beyond its own computer, with a certificate the app makes for itself; Configuration > Security shows its fingerprint and offers it for download. DICOM can optionally use [TLS](#dicom-tls-optional); HL7 to the PACS is still sent in the clear.
- **Audit log.** Who signed in, changed or ran what, never patient data, in a chain that shows when a line was edited or removed. Besides the request that started a run, each run of the Anonymizer, Pixel Redact, Tag Editor, Dicom Send, Send Image, PDF to DICOM, DICOMweb (the test instance only), Dicom Router and Dicom Import writes its own entry: node, mode and counts, the result with the failing steps, who started it (`(scheduler)` for a scheduled Router run) and a short hash of the studies so entries about the same studies can be matched. No patient name, ID, study UID, file name or error text.
- **Patient data kept on disk is limited.** The Router history holds counts only; rows a tool fetched are emptied after 30 minutes and old history is deleted after 30 days (both adjustable under Configuration > Security). Nothing is encrypted at rest: put the data folder on an encrypted volume. The data directory can still hold patient identifiers (for example in `results.json` and in what the Anonymizer exports), see [SECURITY.md](SECURITY.md#patient-data-on-disk).
- **Other websites cannot use it.** A page open in another tab of your browser can neither drive the app (cross-site request forgery) nor read it (DNS rebinding), every page carries a strict Content-Security-Policy, and the app only answers to `localhost` and IP addresses unless you add a host name to `DICOMM_ALLOWED_HOSTS`. What the 0.5.1 security review found and fixed: [`SECURITY.md`](SECURITY.md#security-review-051-september-2026).
- **Be careful what you point it at.** Do not point it at production archives unless you intend to send the test C-STORE instance (`ARNPRO^TESTBENCH`) or the documents you import. The Router (including its folder rules, which move files inside the watch folder), Dicom Send, the Pixel Redact and the Tag Editor move, copy or change real studies on a real PACS. HL7 send transmits whatever you paste. PDF to DICOM reads uploaded files, ZIP contents and, for an administrator, any path on the computer.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Association rejected / aborted | Called AE, host, or port wrong; calling AE not in the peer’s allow-list |
| C-ECHO works, C-STORE fails | Peer is not a Storage SCP for Secondary Capture (or that SOP Class is disabled) |
| C-ECHO / C-STORE work, PDF to DICOM fails | Peer does not accept Encapsulated PDF Storage. Enable that SOP Class; Secondary Capture is a different test. |
| C-ECHO works, Study Root C-FIND fails | Peer is not a Q/R SCP. This is not MWL. |
| Dicomtag Analytics Series/Image stays locked or fails | Hierarchical FIND. Fill Study Instance UID for Series; Study and Series Instance UID for Image. Empty Study UID cannot search body part archive-wide. |
| List SR reports returns zero series | Those studies have no series with modality SR, or Vue omitted Modality on Series C-FIND. |
| Retrieve report text returns one report from a long list | Vue accepted one retrieve (C-MOVE) per association. Retrieve now opens a new association per report. The buttons show the row count; the summary is Retrieved N of M. Clicking a result row does not limit retrieve to that exam. |
| Retrieve report text: Move Destination unknown | The node was retrieved with C-MOVE, and Vue does not list this Local AE Title as a C-MOVE destination. Enable Accept C-STORE on Local DICOM AE and register that AE at this host:port, or leave *Retrieve images with* on Auto so C-GET is tried first. |
| Anonymizer or Pixel Redact: some series are missing, and the run says Fail | The PACS closed the association or refused those series. The C-MOVE step lists every series with how many images came back and the reason (for example `C-MOVE status 0xC000`, or no response). A dropped association is retried once on its own; if a series still comes back empty, check the PACS log, and that this Local AE is registered as a C-MOVE destination if the result says the images came by C-MOVE. |
| Anonymizer, Import or PDF to DICOM: the **…** / Browse button is greyed out | The app runs as a background service (Windows or macOS) with no desktop, so it cannot open a folder dialog. Type the path of a folder on the computer the app runs on. The service account must be allowed to read it (and, for the Anonymizer, write to the output folder). |
| Dicom Send: "Two remote nodes are needed", or "Choose the archive to send to" | It copies between two registered nodes (Configuration > Remote nodes), and the destination must differ from the source. |
| Dicom Send: the send fails, saying the archive must know the calling AE Title | The destination rejected the association. Register this workstation's calling AE Title (the one under *Present as*, by default the Local DICOM AE Title) as a known AE on the *Send to* archive, with this computer's address and port, and allow it to store. Or present as an AE Title the archive already knows (*Present as* > *Type an AE Title…*). |
| Dicom Send, or any retrieve: the run fails before anything moves, saying Accept C-STORE is off | The source node is set to **C-MOVE only**, which sends the images to this workstation's Storage SCP. Enable Accept C-STORE on Local DICOM AE and make sure the source lists this AE Title as a C-MOVE destination at this host and port, or set the node's *Retrieve images with* to Auto or C-GET only. |
| The PACS does not support C-GET | With **Auto** (the default) a refusal or an error with nothing sent makes the retrieve fall back to C-MOVE (needs Accept C-STORE and this AE registered as a destination on the PACS) and the result says so. The fallback is remembered for 10 minutes. Set the node to **C-MOVE only** to skip the C-GET attempt. Many PACS only implement C-MOVE. |
| "C-GET only" is set and the retrieve fails | That node does not offer C-GET to this workstation, or refused it. Run **Test connection** on the node. If C-GET fails there, set *Retrieve images with* to Auto or C-MOVE only. |
| C-GET succeeded but some images are missing | A C-GET association offers the first 127 of the 204 storage SOP classes (DICOM allows 128 presentation contexts per association), and only uncompressed or deflated transfer syntaxes, like the Storage SCP offers for C-MOVE. Objects of a later SOP class, or stored only in a compressed syntax, are not sent. The result lists what is missing. Check the PACS log, and try C-MOVE only for that node. |
| Not sure what a PACS supports or why a retrieve fails | Use **Test connection** (Configuration > Remote DICOM nodes, on the form before saving or the *Test* link of a saved node). It checks the association, C-ECHO, C-FIND, C-GET, whether the node knows this workstation as a C-MOVE destination, and whether Accept C-STORE is ready here, then says what the retrieve setting will do. Nothing is stored or retrieved. |
| Dicom Send or the Anonymizer: Study Body Part, Patient Class or Study Reason returns every study | Those are Vue private tags. A PACS that does not know a key ignores it. Use Study Description or Referring Physician on another PACS. |
| A search value is refused, naming its field | A text value must be one value of plain Latin-1 text: no backslash (it separates values in DICOM), no line breaks, and no longer than the field allows (Study Reason up to 1024 characters, Patient Class up to 16). |
| Router DICOM folder rule: items stay in the folder, or the run says it could not move them into Sent | The app's account (the service account in the Windows and macOS services) must be allowed to write to the watch folder. An item the PACS only partly took stays and is sent again next run; an item still being copied in (changed in the last 30 seconds) waits. |
| A `.7z` is skipped, or Import or the Router says it could not unpack it | A password-protected 7z, a 7z that would unpack to more than 8 GB or does not fit on the disk, or a 7z inside an archive is left out. The scan or the run says how many. |
| Association rejected after using Type an AE Title | The PACS does not know that calling AE Title. A typed title is only a label; the PACS still has to allow it, like any other AE. |
| Searching Patient ID with `%123%` or `*123*` finds nothing | The query is sent to the PACS as `*123*`. Whether the PACS treats that as "contains" is up to the PACS; try `123*` and `*123`, and check the PACS's own query rules. |
| C-ECHO / C-STORE / Q/R work, MWL fails | Peer does not offer Modality Worklist FIND. Enable the worklist plugin (Orthanc) or query a RIS. |
| Worklist and MWL C-FIND look the same | They are the same SOP Class. Use Testbench Study Root C-FIND to search stored studies. |
| Empty MWL / C-FIND table but Pass | The SOP Class was accepted and the query succeeded with zero matches. Check station AE, date, and **Present as**. |
| HL7 send times out / no ACK | Peer is not listening, or that port is DICOM not MLLP. HL7 engines are often `2575` or `6661`, not `104`/`4242`. |
| HL7 ACK AA to 10010 but Vue IS Link “empty” | **Listeners** is settings, not the queue. Look at **Queues & Notifications**. Send to Listener **Host IP**:10010, not Control Port **2112**. Confirm the Listener process is started. ACK **MSH-3** is who answered. |
| HL7 ACK AA, IS Link queued, Vue UI unchanged | Vue updates with **ORC-1 SC**, not XO. Accession must match ORC-3/OBR-3 (and often OBR-18). OBR-31 is the reason for the study, not what the Vue UI shows as the description; that is often Study Description from C-STORE. |
| PING ICMP fails, TCP succeeds | Normal on locked-down clinical networks. Trust TCP to the DICOM port. |
| `docker compose --build` fails at `apt-get` with exit 100 | Debian mirrors were unreachable from the Docker builder. Current images copy a static `ping` and do not run apt. Pull/rebuild from this change. |
| Cannot reach Orthanc from Docker | Use `host.docker.internal` (same Mac/host) or the LAN IP; publish/check `4242`. |
| Config vanished after image rebuild | Config should be in `~/.dicommunication` (Windows MSI: `C:\ProgramData\Dicommunication`). Legacy `./data` is only used until the home folder exists. |
| Windows SmartScreen blocks the MSI | Unsigned first builds are expected. Use an Authenticode certificate for hospital rollout, or IT can allow the publisher. |
| Nothing opens after installing the MSI | It runs as a service with no window. Open `http://localhost:<port>/` (the Start-menu shortcut does), and check the service in `services.msc` and the logs in `C:\ProgramData\Dicommunication\logs`. |
| macOS refuses the installer package | The package is not signed, so this is expected. Right-click `Dicommunication.pkg` > **Open**, or allow it under System Settings > Privacy & Security. |
| Nothing opens after installing on a Mac | It runs as a service with no window. Open `http://localhost:8080/`, run `sudo dicommunication service status`, and read `/var/log/dicommunication/service.log` and `/var/log/dicommunication-install.log`. |
| Modality cannot C-FIND this tool | Enable the MWL SCP, publish/allow `11112` (Windows: inbound TCP for `dicommunication.exe`; macOS: allow incoming connections in the firewall), and put this workstation AE on the modality’s worklist node list. |
| UI loads on the Docker host but not from another machine | Expected. Compose publishes `8080` on `127.0.0.1` so that, with no accounts yet, only this machine can open it. `docker compose logs` names the address it published on and how to change it. Start with `DICOMM_HTTP_BIND=0.0.0.0` to reach it from the network; sign-in and HTTPS are then on and you create the first administrator as described in [SECURITY.md](SECURITY.md). |

## Credits

Dicommunication stands on the work of many other people. Thank you.

### The standards

- **DICOM®** is the standard this whole tool is about: the network services (Verification, Storage, Query/Retrieve, Modality Worklist), the file format, the SOP Classes and the data dictionary. It is developed and published by **NEMA**, the National Electrical Manufacturers Association, and its Medical Imaging & Technology Alliance (MITA): [dicomstandard.org](https://www.dicomstandard.org/). DICOM® is the registered trademark of the National Electrical Manufacturers Association for its Standards publications relating to digital communications of medical information, all rights reserved. Dicommunication is not affiliated with, or endorsed by, NEMA.
- **HL7®** v2 and the MLLP framing are the work of **Health Level Seven International** ([hl7.org](https://www.hl7.org/)). HL7® is the registered trademark of Health Level Seven International.
- Other product and company names in this documentation (for example Philips Vue PACS and IS Link, Orthanc, Mirth Connect, MicroDicom) belong to their owners and are used only to say what the tool has been tried with or written for.

### Software inside the program

Each component stays under its own licence; the links lead to it. The licence is the one the package itself declares. The full licence texts are in [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt), which `python packaging/generate_notices.py` regenerates from the installed packages and which the installers and the image carry.

| Component | What it does here | Made by | Licence |
| --- | --- | --- | --- |
| [pydicom](https://github.com/pydicom/pydicom) | Reads and writes DICOM data, the data dictionary, pixel data | Darcy Mason and the pydicom contributors | MIT |
| [pynetdicom](https://github.com/pydicom/pynetdicom) | DICOM networking: associations, C-ECHO, C-FIND, C-GET, C-MOVE, C-STORE and the local SCPs | The pynetdicom contributors (pydicom project) | MIT |
| [pylibjpeg](https://github.com/pydicom/pylibjpeg) and [pylibjpeg-openjpeg](https://github.com/pydicom/pylibjpeg-openjpeg) | Decoding of compressed images (JPEG 2000) | The pydicom project | MIT |
| [python-gdcm](https://github.com/tfmoraes/python-gdcm) | Decoding of JPEG, JPEG Lossless and JPEG-LS images (GDCM, Grassroots DICOM). 12-bit JPEG Extended is not decoded | The GDCM project; the wheels by Thiago Franco de Moraes | Apache-2.0 (as the package declares; GDCM itself is under a BSD-style licence) |
| [Pillow](https://python-pillow.org/) | Decoding of baseline JPEG images | The Pillow contributors | MIT-CMU (HPND) |
| [NumPy](https://numpy.org/) | Pixel arrays for the Pixel Redact and the image previews | The NumPy developers | BSD-3-Clause (and others for bundled parts) |
| [FastAPI](https://fastapi.tiangolo.com/) | The web application and the JSON API | Sebastián Ramírez and contributors | MIT |
| [Starlette](https://www.starlette.io/) and [Uvicorn](https://www.uvicorn.org/) | The web toolkit and the server under FastAPI | Encode and contributors | BSD-3-Clause |
| [Pydantic](https://docs.pydantic.dev/) | The settings and data models | Samuel Colvin and contributors | MIT |
| [Jinja](https://jinja.palletsprojects.com/) | The page templates | The Pallets Projects | BSD-3-Clause |
| [python-multipart](https://github.com/Kludex/python-multipart) | Reading uploaded forms | The python-multipart contributors | Apache-2.0 |
| [cryptography](https://cryptography.io/) | The self-made HTTPS certificate | The Python Cryptographic Authority | Apache-2.0 or BSD-3-Clause |
| [py7zr](https://github.com/miurahr/py7zr) | Reading `.7z` files in Dicom Import and the Router, with the compression libraries it brings (pyppmd, pybcj, inflate64, multivolumefile, brotli and others) | Hiroshi Miura and contributors | LGPL-2.1 or later (the compression libraries are LGPL-2.1 or later, MIT and similar) |
| The DICOM Tag Compare script (from [pacsadministration.com](https://pacsadministration.com)) and its private attribute dictionary (generated from [pydicom](https://github.com/pydicom/pydicom)'s, itself from the GDCM project) | The DICOM Tag Compare page (`tagcompare/`): parsing, diff, scrub, in the browser | Arnout van der Elst (the same author); pydicom and GDCM authors | MIT; as Dicommunication |
| The HL7 and FHIR analyzer scripts (from [pacsadministration.com](https://pacsadministration.com)) | The HL7 Analyzer and FHIR Analyzer pages (`analyzers/`): parsing, checks, scrub, compare and the replies, in the browser | Arnout van der Elst (the same author) | As Dicommunication |
| [htmx](https://htmx.org/) | Updating parts of a page without a reload (shipped as `app/static/vendor/htmx-2.0.4.min.js`) | Carson Gross and contributors | 0BSD |
| [WinSW](https://github.com/winsw/winsw) | Runs the program as a Windows service (its licence text is in `packaging/windows/WinSW-LICENSE.txt`) | Kohsuke Kawaguchi and contributors | MIT |
| [pywebview](https://pywebview.flowrl.com/) and [pythonnet](https://github.com/pythonnet/pythonnet) | The optional desktop window of the Windows build | Their contributors | BSD-3-Clause and MIT |
| [Python](https://www.python.org/) | The language the program runs on | The Python Software Foundation and contributors | PSF License |
| [BusyBox](https://busybox.net/) | The `ping` program inside the Docker image | The BusyBox developers | GPL-2.0 |

The look uses the operating system's own UI font (Segoe UI on Windows, San Francisco on a Mac); no font is bundled. The icons are drawn in the interface itself.

### Used to build, package and test

[PyInstaller](https://pyinstaller.org/) (freezes the program), [WiX Toolset](https://wixtoolset.org/) (the Windows installer), [.NET](https://dotnet.microsoft.com/) (builds the WiX installer, and the WinSW service host comes from NuGet), [Docker](https://www.docker.com/), [GitHub Actions](https://github.com/features/actions) (the builds), [pytest](https://pytest.org/) and [HTTPX](https://www.python-httpx.org/) (the tests).

### The people and the input

- The app is made by Arnout van der Elst. What it does, and in which order, comes from real connectivity tickets and reading-room workflows in a hospital.
- Everyone who reported a problem, asked for a feature, tried a build and gave feedback shaped it: the PACS administrators, imaging IT and biomedical engineering colleagues it is for. Their input is behind most of the changes in the [changelog](CHANGELOG.md), and the beta releases exist so that it can keep doing so.
- The code is written with the help of AI, mainly **Claude** by [Anthropic](https://www.anthropic.com/) and **Cursor**, under the direction described in [How it's made](#how-its-made).
- Thanks to the **pydicom** community, whose libraries make a tool like this possible for one person, and to the **Orthanc** project, whose free server makes testing against a real DICOM archive easy.
