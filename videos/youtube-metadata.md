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
0:16 What Dicommunication is
0:32 The dashboard
0:48 Nodes
0:59 DIMSE tools
1:10 Status board
1:21 Dicomtag Analytics
1:32 Reading results
1:41 HL7 tab
1:54 Studies
2:04 Router
2:12 Dicom Send, Cleaner and Dicom Import
2:28 Node health
2:37 Configuration
2:50 Themes
2:58 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 01-connect-first-pacs

**Title:** Connect your first PACS and verify it with C-ECHO | Dicommunication

**Description:**

Add a PACS as a node, enter its AE title, host and port, test it and run a C-ECHO to confirm DICOM connectivity.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:13 The empty node list
0:20 Entering the node details
0:32 Testing the connection
0:41 Reading the test report
0:54 Saving the node
0:58 Opening C-ECHO
1:04 Running the echo
1:11 The result

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 02-find-studies-with-c-find

**Title:** Find studies on a PACS with C-FIND | Dicommunication

**Description:**

Query a PACS with C-FIND: open the query page, read the results, use advanced filters such as modality and patient name wildcards, and save a query.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:12 Opening the query
0:21 Reading the results
0:34 Advanced settings
0:40 Filling in the filters
0:49 Filtering by modality
0:56 Results by modality
1:02 Wildcards in names
1:14 Results by name
1:20 Saving a query
1:32 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 03-store-images-with-c-store

**Title:** Test C-STORE and send an image to a PACS | Dicommunication

**Description:**

Check that a PACS accepts images with C-STORE, verify the stored test image with a query, and send a single image to a node.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:12 Opening C-STORE
0:22 The store result
0:41 Verifying with a query
0:55 Finding the test image
1:03 Send Image to PACS
1:17 Describing the image
1:29 Sending it
1:35 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 04-anonymize-a-study

**Title:** Anonymise a DICOM study for research or teaching | Dicommunication

**Description:**

Find a study, choose an anonymisation mode, export the result and check that names and IDs are gone, using Dicommunication's Anonymizer.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:13 Finding the study
0:21 Selecting it
0:33 Anonymisation modes
0:53 Export options
1:03 Running it
1:09 The result
1:17 Verifying
1:28 Checking the tags
1:40 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 05-automate-with-the-router

**Title:** Automate DICOM forwarding with the Router | Dicommunication

**Description:**

Create a route that forwards new studies from one node to another on a schedule, then check the run history and the destination.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:12 Opening the Router
0:22 Creating the rule
0:36 Scheduling
0:48 Forwarding options
1:02 Saving the rule
1:06 Run history
1:17 Running again
1:25 Verifying on the destination
1:36 Studies arrived
1:43 The rule folder
1:54 Status dashboard
2:05 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 06-black-out-burned-in-text

**Title:** Black out burned-in patient data in DICOM images | Dicommunication

**Description:**

Remove patient names burned into image pixels: select a region, black it out, send the cleaned images back and prove the pixels are gone.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:14 Finding the study
0:22 Selecting images
0:29 Choosing the region
0:44 Drawing the region
0:54 Where to send the result
1:11 Running the Cleaner
1:18 Reading the details
1:34 The originals
1:46 Proof: before and after
2:06 Checking the PACS
2:13 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 07-copy-studies-with-dicom-send

**Title:** Copy studies between PACS and archives with Dicom Send | Dicommunication

**Description:**

Copy studies from one DICOM node to another with Dicom Send, keeping the original UIDs. Includes the AE title setting that most often makes sends fail.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:15 Archive is empty
0:31 Opening Dicom Send
0:39 Important: the AE title
0:53 Finding studies
1:01 Choosing studies
1:08 Sending
1:14 The result
1:22 Querying the archive again
1:35 Both studies are there
1:40 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging