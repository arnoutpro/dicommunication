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

def _pixels(seed, n=96, burn=None):
    y, x = np.mgrid[0:n, 0:n]
    r = np.hypot(x - n / 2 - seed * 3 * n / 96, y - n / 2)
    img = (np.clip(1500 - r * 22 * 96 / n, 0, 1500) + x * 3 * 96 / n).astype("<u2")
    if burn:  # burned-in annotation, as ultrasound and X-ray systems do: text drawn into the pixels
        from PIL import Image, ImageDraw, ImageFont
        layer = Image.new("L", (n, n), 0); d = ImageDraw.Draw(layer)
        f = ImageFont.load_default(size=13)
        for i, line in enumerate(burn): d.text((6, 4 + i * 15), line, fill=255, font=f)
        img = np.where(np.asarray(layer) > 90, 3800, img).astype("<u2")
    return img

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
                big = mod in ("US", "CR", "DX")   # these carry burned-in text, so they are bigger
                n_px = 256 if big else 96
                ds.Rows = ds.Columns = n_px; ds.SamplesPerPixel = 1; ds.PhotometricInterpretation = "MONOCHROME2"
                ds.BitsAllocated = 16; ds.BitsStored = 12; ds.HighBit = 11; ds.PixelRepresentation = 0
                ds.PixelData = _pixels(n + s, n_px, (nm.replace("^", " "), f"{pid}   {dob[6:]}-{dob[4:6]}-{dob[:4]}") if big else None).tobytes()
                out.append(ds)
    return out

import os
DATA = [] if os.environ.get("EMPTY") else build()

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
    if "ModalitiesInStudy" in q and not _match(ds.get("Modality", ""), q.ModalitiesInStudy): return False
    if "Modality" in q and not _match(ds.get("Modality", ""), q.Modality): return False
    return _date(str(ds.get("StudyDate", "")), q.get("StudyDate"))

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
                   "AccessionNumber", "StudyInstanceUID", "ReferringPhysicianName"): setattr(r, kw, ds.get(kw, ""))
        sibs = [d for d in DATA if d.StudyInstanceUID == ds.StudyInstanceUID]
        r.ModalitiesInStudy = ds.get("Modality", "")
        r.NumberOfStudyRelatedSeries = len({d.SeriesInstanceUID for d in sibs}); r.NumberOfStudyRelatedInstances = len(sibs)
        if level in ("SERIES", "IMAGE"):
            r.SeriesInstanceUID = ds.SeriesInstanceUID; r.Modality = ds.get("Modality", ""); r.SeriesNumber = ds.get("SeriesNumber", 1)
            r.SeriesDescription = ds.get("SeriesDescription", "")
            r.NumberOfSeriesRelatedInstances = len([d for d in sibs if d.SeriesInstanceUID == ds.SeriesInstanceUID])
        if level == "IMAGE": r.SOPInstanceUID = ds.SOPInstanceUID; r.InstanceNumber = ds.get("InstanceNumber", 1)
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
    ds.file_meta = event.file_meta
    uid = str(ds.SOPInstanceUID)
    DATA[:] = [d for d in DATA if str(d.SOPInstanceUID) != uid] + [ds]   # same UID replaces, as a PACS would
    return 0x0000

if __name__ == "__main__":
    ae = AE(ae_title=sys.argv[1])
    ae.add_supported_context(Verification)
    if not os.environ.get("ECHO_ONLY"):  # ECHO_ONLY=1: a node that answers C-ECHO and nothing else (video 1)
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelGet)
        for cx in StoragePresentationContexts:
            ae.add_supported_context(cx.abstract_syntax, ALL_TRANSFER_SYNTAXES, scp_role=True, scu_role=True)
    ae.start_server(("127.0.0.1", int(sys.argv[2])), block=True, evt_handlers=[
        (evt.EVT_C_FIND, on_find), (evt.EVT_C_GET, on_get), (evt.EVT_C_STORE, on_store)])
