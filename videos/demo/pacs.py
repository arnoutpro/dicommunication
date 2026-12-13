"""A small fake PACS for recordings, holding synthetic studies with real (tiny) images.
Answers C-ECHO, Study Root C-FIND at STUDY / SERIES / IMAGE level, C-GET, and takes C-STORE.
All patients and pixels are made up.   usage: pacs.py AE_TITLE PORT"""
import fnmatch, sys
import numpy as np
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
from pynetdicom import AE, evt, ALL_TRANSFER_SYNTAXES, StoragePresentationContexts
from pynetdicom.sop_class import (Verification, StudyRootQueryRetrieveInformationModelFind,
                                  StudyRootQueryRetrieveInformationModelGet)

CT, MR, CR, US, DX = ("1.2.840.10008.5.1.4.1.1.2", "1.2.840.10008.5.1.4.1.1.4", "1.2.840.10008.5.1.4.1.1.1",
                      "1.2.840.10008.5.1.4.1.1.6.1", "1.2.840.10008.5.1.4.1.1.1.1")
CLASS = {"CT": CT, "MR": MR, "CR": CR, "US": US, "DX": DX}
STUDIES = [
    ("DOE^JANE", "PT0001", "19680412", "F", "CT", "CT CHEST WITH CONTRAST", "20261203", "Dr. A. Visser"),
    ("ROE^RICHARD", "PT0002", "19540921", "M", "MR", "MR KNEE LEFT", "20261203", "Dr. B. Smit"),
    ("SMITH^ALEX", "PT0003", "19910130", "O", "CR", "XR CHEST PA", "20261204", "Dr. C. Mulder"),
    ("JANSEN^MARIA", "PT0004", "19770615", "F", "US", "US ABDOMEN", "20261205", "Dr. D. Bos"),
    ("DE VRIES^PIETER", "PT0005", "19620202", "M", "CT", "CT HEAD", "20261205", "Dr. A. Visser"),
    ("BAKKER^SOPHIE", "PT0006", "20010818", "F", "MR", "MR BRAIN", "20261206", "Dr. B. Smit"),
    ("MULLER^HANS", "PT0007", "19480309", "M", "DX", "XR HIP RIGHT", "20261207", "Dr. C. Mulder"),
    ("TEST^ANON", "PT0008", "19800101", "O", "CT", "CT ABDOMEN PELVIS", "20261208", "Dr. D. Bos"),
]

def _pixels(seed, n=96):
    y, x = np.mgrid[0:n, 0:n]
    r = np.hypot(x - n / 2 - seed * 3, y - n / 2)
    return (np.clip(1500 - r * 22, 0, 1500) + x * 3).astype("<u2")

def build():
    """All instances, in memory: list of Datasets."""
    out = []
    for i, (nm, pid, dob, sex, mod, desc, date, doc) in enumerate(STUDIES, 1):
        stuid = f"1.2.826.0.1.3680043.8.498.{i}"
        for s in (1, 2) if mod in ("CT", "MR") else (1,):
            seuid = f"{stuid}.{s}"
            for n in range(1, 5):
                ds = Dataset()
                ds.file_meta = FileMetaDataset()
                ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
                ds.SOPClassUID = CLASS[mod]; ds.SOPInstanceUID = f"{seuid}.{n}"
                ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID; ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
                ds.PatientName = nm; ds.PatientID = pid; ds.PatientBirthDate = dob; ds.PatientSex = sex
                ds.PatientAddress = "12 DEMO STREET, EXAMPLETOWN"; ds.OtherPatientIDs = f"MRN{i:05d}"
                ds.StudyInstanceUID = stuid; ds.SeriesInstanceUID = seuid; ds.StudyDate = date; ds.StudyTime = "093000"
                ds.AccessionNumber = f"ACC{1000 + i}"; ds.StudyDescription = desc
                ds.SeriesDescription = f"{desc} series {s}"; ds.SeriesNumber = s; ds.InstanceNumber = n
                ds.Modality = mod; ds.ReferringPhysicianName = doc.replace("Dr. ", "").replace(" ", "^")
                ds.InstitutionName = "DEMO HOSPITAL"; ds.StationName = f"{mod}01"; ds.OperatorsName = "OPERATOR^DEMO"
                ds.Rows = ds.Columns = 96; ds.SamplesPerPixel = 1; ds.PhotometricInterpretation = "MONOCHROME2"
                ds.BitsAllocated = 16; ds.BitsStored = 12; ds.HighBit = 11; ds.PixelRepresentation = 0
                ds.PixelData = _pixels(n + s).tobytes()
                out.append(ds)
    return out

import os
DATA = [] if os.environ.get("EMPTY") else build()
EXTRA = {}  # studies received with C-STORE (found again by C-FIND, not served)

def _match(val, pat):
    pat = str(pat or "").strip()
    return pat in ("", "*") or fnmatch.fnmatchcase(str(val).upper(), pat.upper())

def _date(val, pat):
    pat = str(pat or "").strip()
    if not pat: return True
    if "-" in pat:
        lo, hi = pat.split("-", 1); return (not lo or val >= lo) and (not hi or val <= hi)
    return val == pat

def _hit(ds, q):
    for kw in ("PatientName", "PatientID", "AccessionNumber", "StudyDescription", "StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID"):
        if kw in q and not _match(ds.get(kw, ""), q.get(kw)): return False
    if "ModalitiesInStudy" in q and not _match(ds.Modality, q.ModalitiesInStudy): return False
    if "Modality" in q and not _match(ds.Modality, q.Modality): return False
    return _date(ds.StudyDate, q.get("StudyDate"))

def on_find(event):
    q = event.identifier; level = str(q.get("QueryRetrieveLevel", "STUDY")).upper()
    seen = set()
    for ds in DATA:
        if not _hit(ds, q): continue
        key = {"STUDY": ds.StudyInstanceUID, "SERIES": ds.SeriesInstanceUID, "IMAGE": ds.SOPInstanceUID}.get(level, ds.StudyInstanceUID)
        if key in seen: continue
        seen.add(key)
        r = Dataset(); r.QueryRetrieveLevel = level
        for kw in ("PatientName", "PatientID", "PatientBirthDate", "PatientSex", "StudyDate", "StudyTime", "StudyDescription",
                   "AccessionNumber", "StudyInstanceUID", "ReferringPhysicianName"): r[kw] = ds[kw]
        sibs = [d for d in DATA if d.StudyInstanceUID == ds.StudyInstanceUID]
        r.ModalitiesInStudy = ds.Modality
        r.NumberOfStudyRelatedSeries = len({d.SeriesInstanceUID for d in sibs}); r.NumberOfStudyRelatedInstances = len(sibs)
        if level in ("SERIES", "IMAGE"):
            r.SeriesInstanceUID = ds.SeriesInstanceUID; r.Modality = ds.Modality; r.SeriesNumber = ds.SeriesNumber
            r.SeriesDescription = ds.SeriesDescription
            r.NumberOfSeriesRelatedInstances = len([d for d in sibs if d.SeriesInstanceUID == ds.SeriesInstanceUID])
        if level == "IMAGE": r.SOPInstanceUID = ds.SOPInstanceUID; r.InstanceNumber = ds.InstanceNumber
        yield 0xFF00, r
    if level == "STUDY":
        for t in EXTRA.values():
            if _match(t["PatientName"], q.get("PatientName")) and _date(t["StudyDate"], q.get("StudyDate")):
                r = Dataset(); r.QueryRetrieveLevel = "STUDY"
                for k, v in t.items(): setattr(r, k, v)
                yield 0xFF00, r

def on_get(event):
    q = event.identifier
    hits = [d for d in DATA if all(str(d.get(k, "")) == str(q[k].value) for k in ("StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID") if k in q and q[k].value)]
    yield len(hits)
    for d in hits:
        if event.is_cancelled: yield 0xFE00, None; return
        yield 0xFF00, d

def on_store(event):
    ds = event.dataset
    EXTRA[str(ds.StudyInstanceUID)] = dict(PatientName=str(ds.get("PatientName", "")), PatientID=str(ds.get("PatientID", "")),
        PatientBirthDate=str(ds.get("PatientBirthDate", "")), PatientSex=str(ds.get("PatientSex", "")), ModalitiesInStudy=str(ds.get("Modality", "OT")),
        StudyDescription=str(ds.get("StudyDescription", "")), StudyDate=str(ds.get("StudyDate", "")),
        AccessionNumber=str(ds.get("AccessionNumber", "")), StudyInstanceUID=str(ds.StudyInstanceUID))
    return 0x0000

if __name__ == "__main__":
    ae = AE(ae_title=sys.argv[1])
    ae.add_supported_context(Verification)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelGet)
    for cx in StoragePresentationContexts:
        ae.add_supported_context(cx.abstract_syntax, ALL_TRANSFER_SYNTAXES, scp_role=True, scu_role=True)
    ae.start_server(("127.0.0.1", int(sys.argv[2])), block=True, evt_handlers=[
        (evt.EVT_C_FIND, on_find), (evt.EVT_C_GET, on_get), (evt.EVT_C_STORE, on_store)])
