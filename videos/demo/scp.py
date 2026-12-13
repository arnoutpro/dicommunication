"""A small fake DICOM node for recordings: C-ECHO, C-STORE (discarded) and Study Root C-FIND over made-up studies.
usage: scp.py AE_TITLE PORT"""
import sys
from pydicom.dataset import Dataset
from pynetdicom import AE, evt, StoragePresentationContexts
from pynetdicom.sop_class import Verification, StudyRootQueryRetrieveInformationModelFind

STUDIES = [
    ("DOE^JANE", "PT0001", "19680412", "F", "CT", "CT CHEST WITH CONTRAST", "20261203"),
    ("ROE^RICHARD", "PT0002", "19540921", "M", "MR", "MR KNEE LEFT", "20261203"),
    ("SMITH^ALEX", "PT0003", "19910130", "O", "CR", "XR CHEST PA", "20261204"),
    ("JANSEN^MARIA", "PT0004", "19770615", "F", "US", "US ABDOMEN", "20261205"),
    ("DE VRIES^PIETER", "PT0005", "19620202", "M", "CT", "CT HEAD", "20261205"),
    ("BAKKER^SOPHIE", "PT0006", "20010818", "F", "MR", "MR BRAIN", "20261206"),
    ("MULLER^HANS", "PT0007", "19480309", "M", "DX", "XR HIP RIGHT", "20261207"),
    ("TEST^ANON", "PT0008", "19800101", "O", "CT", "CT ABDOMEN PELVIS", "20261208"),
]

def on_find(event):
    q = event.identifier
    for i, (nm, pid, dob, sex, mod, desc, date) in enumerate(STUDIES, 1):
        pat = str(q.get("PatientName", "") or "*")
        if pat not in ("", "*") and not str(nm).startswith(pat.rstrip("*")): continue
        ds = Dataset()
        ds.QueryRetrieveLevel = "STUDY"; ds.PatientName = nm; ds.PatientID = pid; ds.PatientBirthDate = dob
        ds.PatientSex = sex; ds.StudyDate = date; ds.StudyTime = "093000"; ds.StudyDescription = desc
        ds.AccessionNumber = f"ACC{1000 + i}"; ds.StudyInstanceUID = f"1.2.826.0.1.3680043.8.498.{i}"
        ds.ModalitiesInStudy = mod; ds.NumberOfStudyRelatedSeries = 2; ds.NumberOfStudyRelatedInstances = 40 * i
        yield 0xFF00, ds

ae = AE(ae_title=sys.argv[1])
ae.add_supported_context(Verification)
ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
for cx in StoragePresentationContexts: ae.add_supported_context(cx.abstract_syntax)
ae.start_server(("127.0.0.1", int(sys.argv[2])), block=True,
                evt_handlers=[(evt.EVT_C_FIND, on_find), (evt.EVT_C_STORE, lambda e: 0x0000)])
