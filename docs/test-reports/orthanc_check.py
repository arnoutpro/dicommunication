#!/usr/bin/env python3
"""Check a DICOM server (written against Orthanc) with this project's own client code, and print a report.

Run it from the repository root, with the project's virtual environment:

    .venv/bin/python docs/test-reports/orthanc_check.py --host orthanc.example --calling-ae DICOMM
    .venv/bin/python docs/test-reports/orthanc_check.py --host orthanc.example --stow --mask-host

What it does (read-only unless you pass --stow):

  1. Orthanc REST: version, AE Title, plugins, counts.
  2. The app's own *Test connection* logic (app.node_test): association, C-ECHO, C-FIND, C-GET, QIDO-RS, WADO-RS.
  3. A real C-GET of one whole study, compared against what QIDO-RS says the study contains.
  4. A real WADO-RS download of the same study.
  5. With --stow: sends one tiny synthetic instance with STOW-RS, checks it with QIDO-RS and WADO-RS, and then
     deletes exactly that study again through Orthanc's REST API (Orthanc-specific; skipped for other servers
     with --keep-stow-data).

The server has to know the calling AE Title: for Orthanc add it to DicomModalities, otherwise C-GET and C-MOVE are
rejected ("This AET is not listed in configuration option DicomModalities").

Exit code 0 when every check passed, 1 when one failed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pydicom.dataset import Dataset, FileMetaDataset  # noqa: E402
from pydicom.uid import (  # noqa: E402
    DeflatedExplicitVRLittleEndian,
    ExplicitVRLittleEndian,
    ImplicitVRLittleEndian,
    JPEG2000,
    JPEG2000Lossless,
    JPEGBaseline8Bit,
    JPEGLosslessSV1,
    RLELossless,
    SecondaryCaptureImageStorage,
    generate_uid,
)
from pynetdicom import AE, build_role, evt  # noqa: E402
from pynetdicom.sop_class import StudyRootQueryRetrieveInformationModelGet  # noqa: E402

from app import __version__  # noqa: E402
from app.models import LocalAE, RemoteNode  # noqa: E402
from app.node_test import test_remote  # noqa: E402
from app.stow import stow_datasets  # noqa: E402

TRANSFER_SYNTAXES = [
    ExplicitVRLittleEndian, ImplicitVRLittleEndian, DeflatedExplicitVRLittleEndian,
    JPEGBaseline8Bit, JPEGLosslessSV1, JPEG2000Lossless, JPEG2000, RLELossless,
]
VALID_UID = re.compile(r"^[0-9]+(\.[0-9]+)+$")

rows: list[tuple[str, str, str]] = []
mask = {"host": ""}


def show(text: str) -> str:
    return text.replace(mask["host"], "<host>") if mask["host"] else text


def record(status: str, name: str, detail: str = "") -> None:
    rows.append((status, name, show(detail)))
    print(f"[{status:4}] {name}" + (f": {show(detail)}" if detail else ""), flush=True)


class Web:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")

    def get(self, path: str, accept: str = "application/json", timeout: float = 20):
        req = urllib.request.Request(self.base + path, headers={"Accept": accept})
        with urllib.request.urlopen(req, timeout=timeout) as reply:
            return reply.status, reply.headers.get("Content-Type", ""), reply.read()

    def json(self, path: str, **kw):
        status, _type, body = self.get(path, **kw)
        return json.loads(body) if body else None


def tag(item: dict, key: str) -> str:
    value = (item.get(key) or {}).get("Value") or [""]
    return str(value[0])


def pick_study(dicomweb: Web, wanted: str = "") -> tuple[str, list[dict]] | None:
    """The wanted study, or else the first study with a well-formed Study Instance UID, and its instances."""
    if wanted:
        return wanted, dicomweb.json(f"/studies/{wanted}/instances") or []
    for study in dicomweb.json("/studies?limit=50") or []:
        uid = tag(study, "0020000D")
        if VALID_UID.match(uid):
            return uid, dicomweb.json(f"/studies/{uid}/instances") or []
    return None


def check_rest(rest: Web) -> None:
    try:
        system = rest.json("/system")
        plugins = rest.json("/plugins")
        stats = rest.json("/statistics")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", "Orthanc REST", f"not reachable: {exc}")
        return
    record("PASS", "Orthanc REST /system", f"Orthanc {system.get('Version')}, AE Title {system.get('DicomAet')}, "
           f"DICOM port {system.get('DicomPort')}, HTTP port {system.get('HttpPort')}")
    record("INFO", "Plugins", ", ".join(plugins))
    record("INFO", "Content", f"{stats['CountStudies']} studies, {stats['CountSeries']} series, "
           f"{stats['CountInstances']} instances, {stats['TotalDiskSizeMB']} MB")


def check_node_test(local: LocalAE, remote: RemoteNode) -> None:
    result = test_remote(local, remote, dest_ae=local.ae_title, storage_ready=False)
    status_map = {"ok": "PASS", "warn": "WARN", "fail": "FAIL", "info": "INFO"}
    for check in result.checks:
        record(status_map.get(check.status, check.status.upper()), "Test connection / " + check.name, check.message)
    record("INFO", "Test connection / conclusion", result.conclusion)


def check_cget(local: LocalAE, remote: RemoteNode, study_uid: str, instances: list[dict]) -> None:
    expected = {tag(i, "00080018") for i in instances}
    classes = sorted({tag(i, "00080016") for i in instances})
    received: dict[str, int] = {}
    syntaxes: set[str] = set()
    out = Path(tempfile.mkdtemp(prefix="cget-"))

    def on_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        path = out / f"{ds.SOPInstanceUID}.dcm"
        ds.save_as(path, enforce_file_format=True)
        received[str(ds.SOPInstanceUID)] = path.stat().st_size
        syntaxes.add(str(event.file_meta.TransferSyntaxUID))
        return 0x0000

    ae = AE(ae_title=local.ae_title)
    ae.acse_timeout = ae.dimse_timeout = ae.network_timeout = 30
    ae.add_requested_context(StudyRootQueryRetrieveInformationModelGet)
    roles = []
    for sop in classes:
        ae.add_requested_context(sop, TRANSFER_SYNTAXES)
        roles.append(build_role(sop, scp_role=True))
    started = time.perf_counter()
    assoc = ae.associate(remote.host, remote.port, ae_title=remote.ae_title, ext_neg=roles,
                         evt_handlers=[(evt.EVT_C_STORE, on_store)])
    if not assoc.is_established:
        record("FAIL", "C-GET association", "not established (is the calling AE Title allowed on the server?)")
        return
    final = None
    query = Dataset()
    query.QueryRetrieveLevel = "STUDY"
    query.StudyInstanceUID = study_uid
    for status, _identifier in assoc.send_c_get(query, StudyRootQueryRetrieveInformationModelGet):
        if status and "Status" in status:
            final = (int(status.Status), status.get("NumberOfCompletedSuboperations"),
                     status.get("NumberOfFailedSuboperations"))
    assoc.release()
    elapsed = time.perf_counter() - started
    if final is None:
        record("FAIL", "C-GET retrieve", "no status from the server (rejected or aborted; see the server log)")
    elif final[0] != 0x0000 or final[2]:
        record("FAIL", "C-GET retrieve", f"status 0x{final[0]:04X}, completed {final[1]}, failed {final[2]}")
    else:
        record("PASS", "C-GET retrieve", f"status 0x0000, {final[1]} sub-operation(s) completed, 0 failed, "
               f"{sum(received.values()) / 1e6:.2f} MB in {elapsed:.1f} s")
    missing = expected - set(received)
    record("PASS" if not missing and received else "FAIL", "C-GET completeness",
           f"{len(received)} of {len(expected)} instance(s) received; transfer syntax(es) {', '.join(sorted(syntaxes)) or '-'}")
    for path in out.glob("*.dcm"):
        path.unlink()
    out.rmdir()


def check_wado(dicomweb: Web, study_uid: str, instances: list[dict]) -> None:
    started = time.perf_counter()
    try:
        status, ctype, body = dicomweb.get(f"/studies/{study_uid}", accept='multipart/related; type="application/dicom"',
                                           timeout=60)
    except Exception as exc:  # noqa: BLE001
        record("FAIL", "WADO-RS study", str(exc))
        return
    parts = body.count(b"Content-Type: application/dicom")
    ok = status == 200 and parts == len(instances)
    record("PASS" if ok else "FAIL", "WADO-RS study", f"HTTP {status}, {ctype.split(';')[0]}, {parts} part(s) "
           f"of {len(instances)} expected, {len(body) / 1e6:.2f} MB in {time.perf_counter() - started:.1f} s")


def check_stow(local: LocalAE, remote: RemoteNode, rest: Web, dicomweb: Web, keep: bool) -> None:
    study, series, sop = generate_uid(), generate_uid(), generate_uid()
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPClassUID, ds.SOPInstanceUID = SecondaryCaptureImageStorage, sop
    ds.StudyInstanceUID, ds.SeriesInstanceUID = study, series
    ds.PatientName, ds.PatientID = "ZZ^STOWTEST", "STOWTEST-DELETE-ME"
    ds.StudyDescription, ds.Modality, ds.StudyDate = "STOW-RS test (temporary)", "OT", "20000101"
    ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
    ds.Rows = ds.Columns = 16
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit, ds.PixelRepresentation = 7, 0
    ds.PixelData = bytes(256)
    ds.is_little_endian, ds.is_implicit_VR = True, False

    stored, message = stow_datasets(local, remote, [ds])
    record("PASS" if stored == 1 and not message else "FAIL", "STOW-RS store", f"{stored} stored" + (f", {message}" if message else ""))
    if stored != 1:
        return
    found = dicomweb.json(f"/studies?StudyInstanceUID={study}") or []
    record("PASS" if len(found) == 1 else "FAIL", "STOW-RS verified with QIDO-RS", f"{len(found)} study found")
    try:
        meta = dicomweb.json(f"/studies/{study}/series/{series}/instances/{sop}/metadata") or [{}]
        record("PASS" if tag(meta[0], "00100020") == "STOWTEST-DELETE-ME" else "FAIL", "STOW-RS verified with WADO-RS metadata",
               "Patient ID read back")
    except Exception as exc:  # noqa: BLE001
        record("FAIL", "STOW-RS verified with WADO-RS metadata", str(exc))
    if keep:
        record("INFO", "STOW-RS cleanup", "skipped (--keep-stow-data); delete study " + study + " yourself")
        return
    try:
        request = urllib.request.Request(rest.base + "/tools/lookup", data=study.encode(), method="POST")
        with urllib.request.urlopen(request, timeout=20) as reply:
            hits = json.loads(reply.read())
        orthanc_id = next(h["ID"] for h in hits if h["Type"] == "Study")
        request = urllib.request.Request(f"{rest.base}/studies/{orthanc_id}", method="DELETE")
        with urllib.request.urlopen(request, timeout=20):
            pass
        gone = dicomweb.json(f"/studies?StudyInstanceUID={study}") or []
        record("PASS" if not gone else "FAIL", "STOW-RS cleanup", "test study deleted again through the Orthanc REST API"
               if not gone else "test study is still there")
    except (urllib.error.URLError, StopIteration) as exc:
        record("FAIL", "STOW-RS cleanup", f"could not delete the test study {study}: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", required=True)
    parser.add_argument("--dicom-port", type=int, default=4242)
    parser.add_argument("--http-port", type=int, default=8042)
    parser.add_argument("--ae", default="ORTHANC", help="AE Title of the server")
    parser.add_argument("--calling-ae", default="DICOMM", help="AE Title this check presents (must be allowed on the server)")
    parser.add_argument("--dicomweb-root", default="/dicom-web")
    parser.add_argument("--study-uid", default="", help="Study Instance UID for the retrieve tests (default: the first well-formed study)")
    parser.add_argument("--stow", action="store_true", help="also run the STOW-RS write test (sends one synthetic instance, then deletes it)")
    parser.add_argument("--keep-stow-data", action="store_true", help="with --stow: do not delete the test study afterwards")
    parser.add_argument("--mask-host", action="store_true", help="print <host> instead of the address, for sharing the output")
    args = parser.parse_args()
    if args.mask_host:
        mask["host"] = args.host

    base = f"http://{args.host}:{args.http_port}"
    rest, dicomweb = Web(base), Web(base + args.dicomweb_root)
    local = LocalAE(ae_title=args.calling_ae)
    remote = RemoteNode(name="Check target", ae_title=args.ae, host=args.host, port=args.dicom_port, kind="pacs",
                        dicomweb_url=base + args.dicomweb_root, query_method="qido-rs", retrieve_method="auto",
                        store_method="stow-rs" if args.stow else "c-store")

    print(f"Dicommunication {__version__} | calling AE {args.calling_ae} -> {args.ae} at "
          f"{show(args.host)}:{args.dicom_port} (DICOM), :{args.http_port}{args.dicomweb_root} (DICOMweb)")
    print(time.strftime("Run on %Y-%m-%d %H:%M:%S %Z"))
    print()
    check_rest(rest)
    check_node_test(local, remote)
    picked = None
    try:
        picked = pick_study(dicomweb, args.study_uid)
    except Exception as exc:  # noqa: BLE001
        record("FAIL", "QIDO-RS study list", str(exc))
    if picked:
        study_uid, instances = picked
        record("INFO", "Study used for retrieve tests", f"{len(instances)} instance(s), SOP Class(es) "
               + ", ".join(sorted({tag(i, '00080016') for i in instances})))
        check_cget(local, remote, study_uid, instances)
        check_wado(dicomweb, study_uid, instances)
    else:
        record("WARN", "Retrieve tests", "no study with a well-formed Study Instance UID on the server")
    if args.stow:
        check_stow(local, remote, rest, dicomweb, args.keep_stow_data)

    failed = [r for r in rows if r[0] == "FAIL"]
    print()
    print(f"{sum(r[0] == 'PASS' for r in rows)} passed, {len(failed)} failed, "
          f"{sum(r[0] == 'WARN' for r in rows)} warning(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
