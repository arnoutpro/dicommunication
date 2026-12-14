#!/usr/bin/env python3
"""Run Dicommunication's PACS-facing tools against Orthanc and print a pass/fail report.

Companion to orthanc_check.py (which checks the node: C-ECHO, C-FIND, C-GET, DICOMweb). This one runs the *tools*,
through the app's own web routes with a test client, so the real forms and handlers are used:

    .venv/bin/python docs/test-reports/orthanc_tools_check.py --host orthanc.example --mask-host

It stores its own synthetic study (patient ``ZZ^TOOLTEST``, three 64 x 64 images), runs every tool against it and
checks the result on the server (with Orthanc's REST API) or in the files the tool wrote. Everything it created on
the server is deleted at the end, and the counts before and after are compared. The server must allow the calling AE
Title for C-GET (Orthanc: DicomModalities). No patient data from the server is read or printed.

Tools covered: Network PING, C-ECHO, C-STORE, C-FIND, Dicomtag Analytics (Study, Series, Image), MWL C-FIND,
Send Image (C-STORE and STOW-RS), PDF to DICOM, Dicom Anonymizer, Dicom Pixel Redact, Dicom Send, Dicom Import,
Dicom Router, node health and the Tag Editor.
Also: the Dicom Router (one rule run), the scheduled node-health check and the Tag Editor. Not covered: HL7 send (it
talks to an HL7 receiver, not a PACS) and the HL7 analyzer, FHIR analyzer and Tag Compare (offline tools).

Exit code 0 when every check passed, 1 otherwise.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import secrets
import shutil
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import pydicom  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pydicom.dataset import Dataset, FileMetaDataset  # noqa: E402
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid  # noqa: E402
from pynetdicom import AE, evt  # noqa: E402
from pynetdicom.presentation import StoragePresentationContexts  # noqa: E402

from app import __version__  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import LocalAE, RemoteNode  # noqa: E402
from app.store import ConfigStore  # noqa: E402
from app.health_monitor import check_node  # noqa: E402
from app.models import RouteRule  # noqa: E402
from app.mwl_scp import WorklistSCP  # noqa: E402
from app.router_scheduler import RouterScheduler  # noqa: E402
from app.tools.registry import get_tool, list_tools  # noqa: E402

HX = {"HX-Request": "true"}
MINIMAL_PDF = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
               b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")
TAG = secrets.token_hex(3).upper()
PATIENT_ID = f"TOOLTEST-{TAG}"
PATIENT_NAME = "ZZ^TOOLTEST"
ACCESSION = f"TT{TAG}"
ROWS = COLS = 64

rows: list[tuple[str, str, str]] = []
mask = {"host": ""}


def show(text: str) -> str:
    return text.replace(mask["host"], "<host>") if mask["host"] else text


def record(status: str, name: str, detail: str = "") -> None:
    rows.append((status, name, show(detail)))
    print(f"[{status:4}] {name}" + (f": {show(detail)}" if detail else ""), flush=True)


def check(name: str, condition: bool, ok: str = "", bad: str = "") -> bool:
    record("PASS" if condition else "FAIL", name, ok if condition else bad)
    return condition


class Rest:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")

    def call(self, path: str, data: bytes | None = None, method: str | None = None, accept: str = "application/json"):
        req = urllib.request.Request(self.base + path, data=data, method=method, headers={"Accept": accept})
        with urllib.request.urlopen(req, timeout=30) as reply:
            body = reply.read()
        return json.loads(body) if body and accept == "application/json" else body

    def stats(self) -> dict:
        return self.call("/statistics")

    def find_studies(self, **query) -> list[dict]:
        body = json.dumps({"Level": "Study", "Query": query, "Expand": True}).encode()
        return self.call("/tools/find", data=body, method="POST")

    def instances_of(self, study_orthanc_id: str) -> list[dict]:
        return self.call(f"/studies/{study_orthanc_id}/instances?expand")

    def delete_study(self, study_orthanc_id: str) -> None:
        self.call(f"/studies/{study_orthanc_id}", method="DELETE")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def make_instance(study: str, series: str, number: int, patient_id: str = PATIENT_ID) -> Dataset:
    sop = generate_uid()
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPClassUID, ds.SOPInstanceUID = SecondaryCaptureImageStorage, sop
    ds.StudyInstanceUID, ds.SeriesInstanceUID = study, series
    ds.PatientName, ds.PatientID, ds.PatientBirthDate, ds.PatientSex = PATIENT_NAME, patient_id, "19700101", "O"
    ds.StudyDescription, ds.SeriesDescription, ds.Modality = "Tool test (temporary)", "Tool test series", "OT"
    ds.StudyDate, ds.AccessionNumber, ds.InstanceNumber = time.strftime("%Y%m%d"), ACCESSION, number
    ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
    ds.Rows, ds.Columns, ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = ROWS, COLS, 8, 8, 7, 0
    ds.PixelData = bytes([200]) * (ROWS * COLS)  # flat grey, so a redacted region is easy to see
    ds.is_little_endian, ds.is_implicit_VR = True, False
    return ds


def c_store(host: str, port: int, ae: str, calling: str, datasets: list[Dataset]) -> int:
    client = AE(ae_title=calling)
    client.add_requested_context(SecondaryCaptureImageStorage)
    assoc = client.associate(host, port, ae_title=ae)
    if not assoc.is_established:
        return 0
    stored = 0
    for ds in datasets:
        status = assoc.send_c_store(ds)
        stored += bool(status) and int(status.Status) == 0x0000
    assoc.release()
    return stored


def start_sink(port: int, received: list[Dataset]):
    def handle(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        received.append(ds)
        return 0x0000

    sink = AE(ae_title="SINK")
    for context in StoragePresentationContexts:
        sink.add_supported_context(context.abstract_syntax)
    return sink.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle)])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", required=True)
    parser.add_argument("--dicom-port", type=int, default=4242)
    parser.add_argument("--http-port", type=int, default=8042)
    parser.add_argument("--ae", default="ORTHANC")
    parser.add_argument("--calling-ae", default="DICOMM")
    parser.add_argument("--dicomweb-root", default="/dicom-web")
    parser.add_argument("--mask-host", action="store_true")
    args = parser.parse_args()
    if args.mask_host:
        mask["host"] = args.host

    work = Path(tempfile.mkdtemp(prefix="orthanc-tools-"))
    rest = Rest(f"http://{args.host}:{args.http_port}")
    web = f"http://{args.host}:{args.http_port}{args.dicomweb_root}"
    created_studies: set[str] = set()  # Study Instance UIDs to delete at the end
    sink_received: list[Dataset] = []
    sink = None
    started = time.time()

    print(f"Dicommunication {__version__} | calling AE {args.calling_ae} -> {args.ae} at {show(args.host)}:{args.dicom_port}")
    print(time.strftime("Run on %Y-%m-%d (time omitted)") + f" | marker {PATIENT_ID}\n")

    try:
        before = rest.stats()
    except Exception as exc:  # noqa: BLE001
        record("FAIL", "Orthanc REST", f"not reachable: {exc}")
        return 1
    record("INFO", "Server before", f"{before['CountStudies']} studies, {before['CountInstances']} instances, "
           f"{before['CountPatients']} patients")

    try:
        listen_port, sink_port = free_port(), free_port()
        store = ConfigStore(work / "config")
        store.save_local(LocalAE(ae_title=args.calling_ae, host="127.0.0.1", port=listen_port, timeout_seconds=15))
        orthanc = RemoteNode(name="Orthanc", ae_title=args.ae, host=args.host, port=args.dicom_port, kind="pacs",
                             retrieve_method="c-get", dicomweb_url=web)
        orthanc_stow = RemoteNode(name="Orthanc (STOW-RS)", ae_title=args.ae, host=args.host, port=args.dicom_port,
                                  kind="pacs", retrieve_method="c-get", dicomweb_url=web, store_method="stow-rs")
        sink_node = RemoteNode(name="Local sink", ae_title="SINK", host="127.0.0.1", port=sink_port)
        for node in (orthanc, orthanc_stow, sink_node):
            store.add_remote(node)
        local = store.load().local
        sink = start_sink(sink_port, sink_received)
        list_tools()

        # --- Fixture: our own synthetic study ---------------------------------------------------------------
        study, series = generate_uid(), generate_uid()
        fixture = [make_instance(study, series, n) for n in (1, 2, 3)]
        created_studies.add(study)
        stored = c_store(args.host, args.dicom_port, args.ae, args.calling_ae, fixture)
        if not check("Fixture: C-STORE of 3 synthetic images", stored == 3, f"{stored} of 3 stored", f"only {stored} of 3 stored"):
            return 1
        fixture_sops = {str(ds.SOPInstanceUID) for ds in fixture}

        def orthanc_study(uid: str) -> dict | None:
            found = rest.find_studies(StudyInstanceUID=uid)
            return found[0] if found else None

        def instance_count(uid: str) -> int:
            study_rec = orthanc_study(uid)
            return len(rest.instances_of(study_rec["ID"])) if study_rec else 0

        with TestClient(create_app(store), base_url="http://127.0.0.1") as client:  # the app only answers its own host names
            # --- Network tools -------------------------------------------------------------------------------
            result = get_tool("ping").run(local, orthanc, {})
            check("Network PING", result.ok, result.summary, result.summary)
            result = get_tool("c-echo").run(local, orthanc, {})
            check("C-ECHO", result.ok, result.summary, result.summary)

            # --- C-STORE tool ----------------------------------------------------------------------------------
            result = get_tool("c-store").run(local, orthanc, {})
            record_study = (result.records[0].get("study_instance_uid") if result.records else "") or ""
            if record_study:
                created_studies.add(record_study)
            check("C-STORE tool", result.ok and bool(record_study) and orthanc_study(record_study) is not None,
                  "test image stored and found on the server", result.summary)

            # --- C-FIND tool -------------------------------------------------------------------------------------
            result = get_tool("c-find").run(local, orthanc, {"patient_id": PATIENT_ID})
            hit = [r for r in result.records if r.get("study_instance_uid") == study]
            check("C-FIND tool: by Patient ID", result.ok and len(result.records) == 1 and len(hit) == 1,
                  f"1 study, Accession {ACCESSION}", f"{len(result.records)} record(s): {result.summary}")
            result = get_tool("c-find").run(local, orthanc, {"patient_name": "ZZ*", "accession_number": ACCESSION})
            check("C-FIND tool: wildcard name + accession", result.ok and len(result.records) == 1,
                  "wildcard matched the study", result.summary)
            result = get_tool("c-find").run(local, orthanc, {"patient_id": PATIENT_ID + "-NOPE"})
            check("C-FIND tool: no match is an empty result, not an error", result.ok and not result.records,
                  "0 records", result.summary)

            # --- Dicomtag Analytics, three levels ---------------------------------------------------------------
            today = time.strftime("%Y%m%d")

            def analytics(level: str, **keys: str) -> str:
                data = {"remote_id": orthanc.id, "level": level, "key_StudyDate": today,
                        "include": ["PatientName", "PatientID", "StudyDate"], **keys}
                return client.post("/tools/c-find-advanced/run", data=data, headers=HX).text

            html = analytics("STUDY", key_PatientID=PATIENT_ID)
            check("Dicomtag Analytics: Study level", PATIENT_ID in html and "returned 1 study" in html,
                  "1 study returned", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))[:200])
            html = analytics("SERIES", key_StudyInstanceUID=study, include=["SeriesInstanceUID", "Modality", "SeriesDescription"])
            check("Dicomtag Analytics: Series level", "Tool test series" in html, "series found by Study UID",
                  re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))[:200])
            html = analytics("IMAGE", key_StudyInstanceUID=study, key_SeriesInstanceUID=series,
                             include=["SOPInstanceUID", "InstanceNumber"])
            check("Dicomtag Analytics: Image level", sum(uid in html for uid in fixture_sops) == 3,
                  "all 3 images listed", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))[:200])

            # --- Modality Worklist -------------------------------------------------------------------------------
            result = get_tool("mwl-find").run(local, orthanc, {})
            all_items = len(result.records)
            check("MWL C-FIND: accepted and answered", result.ok, f"{all_items} worklist item(s) on the server", result.summary)
            result = get_tool("mwl-find").run(local, orthanc, {"patient_name": "ZZ*"})
            check("MWL C-FIND: a filter is honoured", result.ok and len(result.records) == 0,
                  "0 items for a name filter nothing matches", result.summary)

            # --- PDF to DICOM -----------------------------------------------------------------------------------------
            result = get_tool("pdf-store").run(local, orthanc, {
                "patient_name": PATIENT_NAME, "patient_id": PATIENT_ID, "accession_number": ACCESSION, "send": True,
                "same_study": False, "study_description": "PDF test (temporary)",
                "pdfs": [{"filename": "proof.pdf", "content": MINIMAL_PDF}]})
            pdf_study = (result.records[0].get("study_instance_uid") if result.records else "") or ""
            if pdf_study:
                created_studies.add(pdf_study)
            pdf_ok = False
            if pdf_study and (rec := orthanc_study(pdf_study)):
                classes = {rest.call(f"/instances/{i['ID']}/metadata/SopClassUid", accept="text/plain").decode().strip()
                           for i in rest.instances_of(rec["ID"])}
                pdf_ok = "1.2.840.10008.5.1.4.1.1.104.1" in classes
            check("PDF to DICOM: Encapsulated PDF stored", result.ok and pdf_ok,
                  "Encapsulated PDF Storage object found on the server", result.summary)

            # --- Dicom Anonymizer (C-GET, then export) -------------------------------------------------------------------
            out_dir = work / "anonymized"
            run = client.post("/tools/anonymize/run", data={
                "action": "run", "remote_id": orthanc.id, "level": "STUDY", "study_uid": [study], "mode": "remove_patient",
                "remove_patient_action": "erase", "output_dir": str(out_dir), "archive": "zip"})
            zips = list(out_dir.glob("*.zip"))
            anon_files = []
            if zips:
                with zipfile.ZipFile(zips[0]) as archive:
                    anon_files = [pydicom.dcmread(io.BytesIO(archive.read(n))) for n in archive.namelist() if n.endswith(".dcm")]
            expected = instance_count(study)
            check("Anonymizer: retrieves by C-GET and exports a ZIP", run.status_code == 200 and "Anonymized and exported" in run.text
                  and len(anon_files) == expected, f"{len(anon_files)} of {expected} images exported",
                  re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", run.text))[-300:])
            if anon_files:
                no_name = all(PATIENT_NAME not in str(getattr(d, "PatientName", "")) for d in anon_files)
                new_uid = all(str(d.StudyInstanceUID) != study for d in anon_files)
                same_pixels = all(d.PixelData == bytes([200]) * (ROWS * COLS) for d in anon_files if "PixelData" in d) and len(anon_files) == 3
                check("Anonymizer: identity removed, new Study UID, pixels untouched", no_name and new_uid and same_pixels,
                      "name erased, Study UID replaced, pixel data identical", f"name erased={no_name}, new UID={new_uid}, pixels={same_pixels}")

            # --- Dicom Pixel Redact (C-GET, redact, C-STORE back) --------------------------------------------------------
            # UID mode "new" gives each redacted copy a new SOP Instance UID but keeps the Study and Series UID, so the
            # copies land next to the originals (see _renumber_for_new_uid in app/tools/pixel_redact.py).
            study_rec = orthanc_study(study)
            originals = {i["ID"] for i in rest.instances_of(study_rec["ID"])}
            run = client.post("/tools/dicom-pixel-redact/run", data={
                "action": "run", "remote_id": orthanc.id, "level": "STUDY", "study_uid": [study], "region_x": "0", "region_y": "0",
                "region_width": "32", "region_height": "16", "region_label": "", "uid_mode": "new", "destination_remote_id": orthanc.id})
            now = {i["ID"]: i for i in rest.instances_of(orthanc_study(study)["ID"])}
            added = [now[i] for i in set(now) - originals]
            check("Pixel Redact: retrieves, redacts and stores the copies", "Redacted and sent" in run.text and len(added) == 3,
                  f"{len(added)} new instances stored in the same study (new SOP Instance UIDs)",
                  f"{len(added)} new instances: " + re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", run.text))[-250:])
            pixel_ok = []
            for inst in added:
                ds = pydicom.dcmread(io.BytesIO(rest.call(f"/instances/{inst['ID']}/file", accept="application/dicom")))
                arr = ds.pixel_array
                pixel_ok.append(bool((arr[:16, :32] != 200).all()) and bool((arr[16:, :] == 200).all()) and bool((arr[:, 32:] == 200).all()))
            check("Pixel Redact: only the chosen region changed", len(added) == 3 and all(pixel_ok),
                  f"region blanked, rest unchanged, on all {len(added)} copies; the originals are still there",
                  f"{len(added)} copies, region/rest check {pixel_ok}")
            for inst in added:  # take the copies out again so the later steps see the original three images only
                rest.call(f"/instances/{inst['ID']}", method="DELETE")

            # "Same UID" sends the redacted copy back under the original SOP Instance UID, meant to replace it. A PACS that keeps
            # the first copy (Orthanc with OverwriteInstances off) will not replace anything, and the unredacted original stays.
            run = client.post("/tools/dicom-pixel-redact/run", data={
                "action": "run", "remote_id": orthanc.id, "level": "STUDY", "study_uid": [study], "region_x": "0", "region_y": "0",
                "region_width": "32", "region_height": "16", "region_label": "", "uid_mode": "same", "destination_remote_id": orthanc.id})
            current = rest.instances_of(orthanc_study(study)["ID"])
            still_original = 0
            for inst in current:
                ds = pydicom.dcmread(io.BytesIO(rest.call(f"/instances/{inst['ID']}/file", accept="application/dicom")))
                still_original += bool((ds.pixel_array == 200).all())
            if still_original == 3 and len(current) == 3:
                record("WARN", "Pixel Redact 'Same UID': the unredacted originals are still on the server",
                       "the tool says " + ("sent" if "Redacted and sent" in run.text else "something else") +
                       ", but Orthanc keeps the first copy of an instance (OverwriteInstances is off), so nothing was replaced. "
                       "Use 'New UID' with a PACS that does not overwrite, then delete the originals.")
            else:
                check("Pixel Redact 'Same UID': the originals were replaced", still_original == 0 and len(current) == 3,
                      "all 3 instances now carry the redacted pixels", f"{still_original} of {len(current)} instances still original")

            # --- Dicom Send (Orthanc -> a local sink) ---------------------------------------------------------------------------
            sink_received.clear()
            run = client.post("/tools/dicom-send/run", data={"action": "run", "remote_id": orthanc.id, "level": "STUDY",
                                                            "study_uid": [study], "destination_remote_id": sink_node.id})
            got = {str(d.SOPInstanceUID) for d in sink_received}
            expected_sops = {i["MainDicomTags"]["SOPInstanceUID"] for i in rest.instances_of(orthanc_study(study)["ID"])}
            check("Dicom Send: study retrieved by C-GET and delivered", "Sent" in run.text and got == expected_sops and len(got) >= 3,
                  f"{len(got)} instances arrived at the destination, UIDs unchanged",
                  f"sink got {len(got)} of {len(expected_sops)}: " + re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", run.text))[-200:])

            # --- Dicom Router: one rule run, Orthanc -> local sink -------------------------------------------------------------------------
            sink_received.clear()
            rule = store.add_route_rule(RouteRule(name="Tool test", source_remote_id=orthanc.id, date_scope="all", level="STUDY",
                                                  extra_query={"StudyInstanceUID": study}, destination_remote_ids=[sink_node.id]))
            scheduler = RouterScheduler(store, WorklistSCP(store))
            run = scheduler.run_rule(rule)
            status = run.matches[0].status if run.matches else "no match"
            got = {str(d.SOPInstanceUID) for d in sink_received}
            check("Router: finds the study by query, retrieves by C-GET and forwards it",
                  run.ok and run.new_count == 1 and status == "forwarded" and len(got) == 3,
                  f"1 new study found, status {status}, {len(got)} instances delivered",
                  f"ok={run.ok} new={run.new_count} status={status} delivered={len(got)} error={run.error}")
            again = scheduler.run_rule(store.get_route_rule(rule.id))
            check("Router: a second run does not forward the same study again", again.ok and again.new_count == 0,
                  "0 new studies (already seen)", f"new={again.new_count}")

            # --- Node health: the scheduled check's C-ECHO -----------------------------------------------------------------------------
            ok, ms, reason = check_node(local, orthanc)
            check("Node health: check of a working node", ok and not reason, f"answers in {ms:.0f} ms", reason)
            dead = RemoteNode(name="Nothing here", ae_title="NOBODY", host="127.0.0.1", port=free_port())
            ok, ms, reason = check_node(local, dead)
            check("Node health: a dead node is reported with a reason", (not ok) and bool(reason), f"failed as it should: {reason[:90]}", "no failure reported")

            # --- Tag Editor: seed, fetch, push (written for one vendor's private tags; here only to see how Orthanc treats it) ---------------
            tag_opts = {"_listen_ae": args.calling_ae, "_storage_enabled": False, "_storage_running": False}
            tag = get_tool("tag-editor")
            seeded = tag.run(local, orthanc, {"action": "seed_test", **tag_opts})
            seeds = {r["variant"]: r["study_instance_uid"] for r in seeded.records}
            created_studies |= set(seeds.values())
            check("Tag Editor: seeds two throwaway studies", seeded.ok and len(seeds) == 2, "2 studies stored", seeded.summary)
            present = seeds.get("present, blank value", "")
            absent = seeds.get("not present at all", "")
            if present:
                fetched = tag.run(local, orthanc, {"action": "fetch", "study_uid": present, **tag_opts})
                check("Tag Editor: fetch retrieves by C-GET and reads the tags",
                      fetched.ok and fetched.records and fetched.records[0]["final_sign_timestamp"] == "(present, empty)",
                      "both tags read back as present and empty", fetched.summary)
                pushed = tag.run(local, orthanc, {"action": "push", "study_uid": present, "final_sign_timestamp": "2026-12-14T10:00:00",
                                                  "last_composed_by": "tool-test", **tag_opts})
                after = tag.run(local, orthanc, {"action": "fetch", "study_uid": present, **tag_opts})
                changed = bool(after.records) and after.records[0]["last_composed_by"] == "tool-test"
                if changed:
                    check("Tag Editor: push replaces the values on the server", pushed.ok, "values read back changed", pushed.summary)
                else:
                    record("WARN", "Tag Editor: push says " + ("done" if pushed.ok else "failed") + " but the values did not change",
                           "Orthanc ignores a re-sent instance with the same SOP Instance UID (OverwriteInstances is off), "
                           f"so a push cannot replace a value there. Tool said: {pushed.summary[:110]}")
            if absent:
                refused = tag.run(local, orthanc, {"action": "push", "study_uid": absent, "final_sign_timestamp": "2026-12-14T10:00:00", **tag_opts})
                check("Tag Editor: refuses to push a tag the study does not have", not refused.ok, "nothing pushed, and it says why", refused.summary)

            # --- Send Image: C-STORE and STOW-RS -------------------------------------------------------------------
            order = {"PatientName": PATIENT_NAME, "PatientID": PATIENT_ID, "AccessionNumber": ACCESSION, "StudyInstanceUID": study}
            for label, node in (("C-STORE", orthanc), ("STOW-RS", orthanc_stow)):
                n_before = instance_count(study)
                result = get_tool("send-image").run(local, node, {"action": "run", "order": order, "modality": "OT",
                                                                  "destination_remote_id": node.id, "_remotes": {node.id: node},
                                                                  "study_instance_uid": study})
                check(f"Send Image over {label}", result.ok and instance_count(study) == n_before + 1,
                      f"image added to the study ({n_before} -> {n_before + 1} instances)", result.summary)

            # --- Dicom Import (folder -> Orthanc) -----------------------------------------------------------------------------------
            import_study = generate_uid()
            import_pid = f"{PATIENT_ID}-IMP"
            folder = work / "import"
            (folder / "sub").mkdir(parents=True)
            import_series = generate_uid()
            for n in (1, 2):
                ds = make_instance(import_study, import_series, n, patient_id=import_pid)
                ds.save_as(folder / "sub" / f"IM{n}.dcm", enforce_file_format=True)
            created_studies.add(import_study)
            scan = client.post("/tools/dicom-import/scan", data={"folder": str(folder)}, follow_redirects=False)
            if check("Dicom Import: folder scan starts", scan.status_code == 303, "scan started", f"HTTP {scan.status_code}"):
                sid = scan.headers["location"].rsplit("/", 1)[1]
                body = ""
                deadline = time.time() + 20
                while time.time() < deadline and "What was found" not in body:
                    body = client.get(f"/tools/dicom-import/{sid}/body", headers=HX).text
                    time.sleep(0.1)
                fields = {m.group(1): m.group(2) for m in re.finditer(r'<input [^>]*?name="([ps]\d+_[a-z_]+)" value="([^"]*)"', body)}
                studies = re.findall(r'name="send_study" value="([^"]+)"', body)
                client.post(f"/tools/dicom-import/{sid}/send", data={**fields, "remote_id": orthanc.id, "decompress": "on",
                                                                   "send_study": studies}, headers=HX)
                done = ""
                deadline = time.time() + 30
                while time.time() < deadline and "were stored" not in done and "stored" not in done[-400:]:
                    done = client.get(f"/tools/dicom-import/{sid}/body", headers=HX).text
                    time.sleep(0.2)
                found = rest.find_studies(PatientID=import_pid)
                check("Dicom Import: files scanned, reviewed and stored on the PACS",
                      len(found) == 1 and len(rest.instances_of(found[0]["ID"])) == 2,
                      "2 files imported into one new study", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", done))[-250:])
    finally:
        # --- Cleanup: only what this run created ------------------------------------------------------------------------------------
        deleted = 0
        for uid in sorted(created_studies):
            try:
                hits = rest.call("/tools/lookup", data=uid.encode(), method="POST")
                for hit in hits:
                    if hit["Type"] == "Study":
                        rest.delete_study(hit["ID"])
                        deleted += 1
            except (urllib.error.URLError, KeyError):
                pass
        for leftover in rest.find_studies(PatientID=f"{PATIENT_ID}*"):  # anything else carrying this run's marker
            rest.delete_study(leftover["ID"])
            deleted += 1
        if sink is not None:
            sink.shutdown()
        shutil.rmtree(work, ignore_errors=True)

    after = rest.stats()
    same = all(after[k] == before[k] for k in ("CountStudies", "CountSeries", "CountInstances", "CountPatients"))
    record("INFO", "Cleanup", f"{deleted} study/studies this run created were deleted")
    check("Server back to its original content", same,
          f"{after['CountStudies']} studies, {after['CountInstances']} instances, {after['CountPatients']} patients, as before",
          f"before {before['CountStudies']}/{before['CountInstances']}/{before['CountPatients']}, "
          f"after {after['CountStudies']}/{after['CountInstances']}/{after['CountPatients']}")

    failed = [r for r in rows if r[0] == "FAIL"]
    print(f"\n{sum(r[0] == 'PASS' for r in rows)} passed, {len(failed)} failed in {time.time() - started:.0f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
