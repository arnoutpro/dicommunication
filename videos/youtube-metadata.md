# YouTube metadata – Dicommunication tutorial series

Channel: https://youtube.com/@arnoutpro

Suggested playlist: **Dicommunication – DICOM tools for radiology IT** (upload in the order below). Captions: upload each `.srt` in YouTube Studio → Subtitles (British English).

Adjust the *Links* line and the GitHub URL to whatever you want to publish; I did not assume a public release.


---

## 00-introduction

**Title:** Dicommunication: Free DICOM Connectivity & PACS Admin Toolkit (Overview)

**Description:**

A three-minute tour of Dicommunication, a web-based toolkit for radiology IT and biomedical engineers: nodes, C-ECHO, C-FIND, C-STORE, HL7, routing, anonymising, cleaning, import and health monitoring.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:19 What Dicommunication is
0:35 The dashboard
0:51 Nodes
1:02 DIMSE tools
1:14 Status board
1:24 Dicomtag Analytics
1:35 Reading results and HL7 tab
1:58 Studies and Router
2:15 Dicom Send and Dicom Import
2:32 Node health and Configuration
2:54 Themes and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 01-connect-first-pacs

**Title:** Connect your first PACS and verify it with C-ECHO | Dicommunication

**Description:**

Add a PACS as a node, enter its AE title, host and port, test it and run a C-ECHO to confirm DICOM connectivity.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:16 The empty node list and Entering the node details
0:34 Testing the connection and Reading the test report
0:57 Saving the node and Running the echo
1:14 The result

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 02-find-studies-with-c-find

**Title:** Find studies on a PACS with C-FIND | Dicommunication

**Description:**

Query a PACS with C-FIND: open the query page, read the results, use advanced filters such as modality and patient name wildcards, and save a query.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:15 Opening the query and Reading the results
0:37 Advanced settings and Filling in the filters
0:52 Filtering by modality and Results by modality
1:05 Wildcards in names
1:17 Results by name and Saving a query
1:35 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 03-store-images-with-c-store

**Title:** Test C-STORE and send an image to a PACS | Dicommunication

**Description:**

Check that a PACS accepts images with C-STORE, verify the stored test image with a query, and send a single image to a node.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:15 Opening C-STORE and The store result
0:44 Verifying with a query
0:58 Finding the test image and Send Image to PACS
1:20 Describing the image
1:32 Sending it and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 04-anonymize-a-study

**Title:** Anonymise a DICOM study for research or teaching | Dicommunication

**Description:**

Find a study, choose an anonymisation mode, export the result and check that names and IDs are gone, using Dicommunication's Anonymizer.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:16 Finding the study and Selecting it
0:37 Anonymisation modes
0:56 Export options
1:07 Running it and The result
1:20 Verifying
1:31 Checking the tags
1:44 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 05-automate-with-the-router

**Title:** Automate DICOM forwarding with the Router | Dicommunication

**Description:**

Create a route that forwards new studies from one node to another on a schedule, then check the run history and the destination.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:15 Opening the Router and Creating the rule
0:40 Scheduling
0:52 Forwarding options
1:06 Saving the rule and Run history
1:29 Running again and Verifying on the destination
1:50 Studies arrived and The rule folder
2:08 Status dashboard
2:19 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 06-black-out-burned-in-text

**Title:** Black out burned-in patient data in DICOM images | Dicommunication

**Description:**

Remove patient names burned into image pixels: select a region, black it out, send the cleaned images back and prove the pixels are gone.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:17 Finding the study and Selecting images
0:33 Choosing the region
0:47 Drawing the region
0:57 Where to send the result
1:14 Running the Cleaner and Reading the details
1:37 The originals
1:48 Proof: before and after
2:09 Checking the PACS and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 07-copy-studies-with-dicom-send

**Title:** Copy studies between PACS and archives with Dicom Send | Dicommunication

**Description:**

Copy studies from one DICOM node to another with Dicom Send, keeping the original UIDs. Includes the AE title setting that most often makes sends fail.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:18 Archive is empty
0:34 Opening Dicom Send and Important: the AE title
0:57 Finding studies and Choosing studies
1:12 Sending and The result
1:26 Querying the archive again
1:39 Both studies are there and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 08-import-a-cd-or-folder-with-dicom-import

**Title:** Import a CD or folder into your PACS and attach it to a worklist order | Dicommunication

**Description:**

A patient arrives with a CD from another hospital, and your department already has an order for them. Dicom Import scans the folder, ZIP or CD, lets you attach the study to a worklist order, and sends the images to your PACS. The PACS then files the study under the order's patient and accession number. The files on disk are never changed.

Attaching a study to an order is new in Dicommunication 0.23.0.

In this video:
- Add the examination to the local worklist
- Scan a folder that holds DICOM files
- Search the worklist and pick the order the study belongs to
- Preview the change with "Check changes" before anything is sent
- Choose the destination and the New UIDs option
- Confirm on the PACS that the study carries the order's patient ID and accession number

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English). All patients in the demo are made up.

Chapters:

0:00 Introduction
0:24 The worklist order
0:44 Scanning the folder
0:55 What was found and Attach to a worklist order
1:13 Searching for the order and Picking the order
1:35 Checking the change and Destination and New UIDs
1:50 Sending and Checking the PACS
2:10 The study is there and Wrap-up

#DICOM #PACS #RadiologyIT #DICOMImport #Worklist #Dicommunication #HealthIT
