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
0:26 What Dicommunication is
0:42 The dashboard
0:58 Nodes
1:09 DIMSE tools
1:21 Status board
1:31 Dicomtag Analytics
1:42 Reading results and HL7 tab
2:05 Studies and Router
2:22 Dicom Send and Dicom Import
2:39 Node health and Configuration
3:01 Themes and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 01-connect-first-pacs

**Title:** Connect your first PACS and verify it with C-ECHO | Dicommunication

**Description:**

Add a PACS as a node, enter its AE title, host and port, test it and run a C-ECHO to confirm DICOM connectivity.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:23 The empty node list and Entering the node details
0:41 Testing the connection and Reading the test report
1:04 Saving the node and Running the echo
1:21 The result

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 02-find-studies-with-c-find

**Title:** Find studies on a PACS with C-FIND | Dicommunication

**Description:**

Query a PACS with C-FIND: open the query page, read the results, use advanced filters such as modality and patient name wildcards, and save a query.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:22 Opening the query and Reading the results
0:44 Advanced settings and Filling in the filters
0:59 Filtering by modality and Results by modality
1:12 Wildcards in names
1:24 Results by name and Saving a query
1:42 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 03-store-images-with-c-store

**Title:** Test C-STORE and send an image to a PACS | Dicommunication

**Description:**

Check that a PACS accepts images with C-STORE, verify the stored test image with a query, and send a single image to a node.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:22 Opening C-STORE and The store result
0:51 Verifying with a query
1:05 Finding the test image and Send Image to PACS
1:27 Describing the image
1:39 Sending it and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 04-anonymize-a-study

**Title:** Anonymise a DICOM study for research or teaching | Dicommunication

**Description:**

Find a study, choose an anonymisation mode, export the result and check that names and IDs are gone, using Dicommunication's Anonymizer.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:23 Finding the study and Selecting it
0:44 Anonymisation modes
1:03 Export options
1:14 Running it and The result
1:27 Verifying
1:38 Checking the tags
1:51 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 05-automate-with-the-router

**Title:** Automate DICOM forwarding with the Router | Dicommunication

**Description:**

Create a route that forwards new studies from one node to another on a schedule, then check the run history and the destination.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:22 Opening the Router and Creating the rule
0:47 Scheduling
0:59 Forwarding options
1:13 Saving the rule and Run history
1:36 Running again and Verifying on the destination
1:57 Studies arrived and The rule folder
2:15 Status dashboard
2:26 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 06-black-out-burned-in-text

**Title:** Black out burned-in patient data in DICOM images | Dicommunication

**Description:**

Remove patient names burned into image pixels: select a region, black it out, send the cleaned images back and prove the pixels are gone.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:24 Finding the study and Selecting images
0:40 Choosing the region
0:54 Drawing the region
1:04 Where to send the result
1:21 Running the Cleaner and Reading the details
1:44 The originals
1:55 Proof: before and after
2:16 Checking the PACS and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 07-copy-studies-with-dicom-send

**Title:** Copy studies between PACS and archives with Dicom Send | Dicommunication

**Description:**

Copy studies from one DICOM node to another with Dicom Send, keeping the original UIDs. Includes the AE title setting that most often makes sends fail.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:25 Archive is empty
0:41 Opening Dicom Send and Important: the AE title
1:04 Finding studies and Choosing studies
1:19 Sending and The result
1:33 Querying the archive again
1:46 Both studies are there and Wrap-up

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
0:31 The worklist order
0:51 Scanning the folder
1:02 What was found and Attach to a worklist order
1:20 Searching for the order and Picking the order
1:42 Checking the change and Destination and New UIDs
1:57 Sending and Checking the PACS
2:17 The study is there and Wrap-up

#DICOM #PACS #RadiologyIT #DICOMImport #Worklist #Dicommunication #HealthIT
