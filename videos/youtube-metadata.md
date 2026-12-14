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
0:27 What Dicommunication is
0:44 The dashboard
1:02 Nodes
1:13 DIMSE tools
1:26 Status board
1:36 Dicomtag Analytics
1:48 Reading results
1:58 HL7 tab
2:12 Studies
2:23 Router and Dicom Send
2:35 Cleaner and Dicom Import
2:48 Node health and Configuration
3:12 Themes and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 01-connect-first-pacs

**Title:** Connect your first PACS and verify it with C-ECHO | Dicommunication

**Description:**

Add a PACS as a node, enter its AE title, host and port, test it and run a C-ECHO to confirm DICOM connectivity.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:24 The empty node list and Entering the node details
0:44 Testing the connection
0:54 Reading the test report
1:08 Saving the node and Opening C-ECHO
1:19 Running the echo and The result

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 02-find-studies-with-c-find

**Title:** Find studies on a PACS with C-FIND | Dicommunication

**Description:**

Query a PACS with C-FIND: open the query page, read the results, use advanced filters such as modality and patient name wildcards, and save a query.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:22 Opening the query
0:33 Reading the results
0:47 Advanced settings and Filling in the filters
1:03 Filtering by modality and Results by modality
1:17 Wildcards in names
1:30 Results by name and Saving a query
1:49 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 03-store-images-with-c-store

**Title:** Test C-STORE and send an image to a PACS | Dicommunication

**Description:**

Check that a PACS accepts images with C-STORE, verify the stored test image with a query, and send a single image to a node.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:23 Opening C-STORE
0:34 The store result
0:55 Verifying with a query
1:10 Finding the test image and Send Image to PACS
1:33 Describing the image
1:46 Sending it and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 04-anonymize-a-study

**Title:** Anonymise a DICOM study for research or teaching | Dicommunication

**Description:**

Find a study, choose an anonymisation mode, export the result and check that names and IDs are gone, using Dicommunication's Anonymizer.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:24 Finding the study and Selecting it
0:46 Anonymisation modes
1:07 Export options
1:18 Running it and The result
1:33 Verifying
1:44 Checking the tags
1:59 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 05-automate-with-the-router

**Title:** Automate DICOM forwarding with the Router | Dicommunication

**Description:**

Create a route that forwards new studies from one node to another on a schedule, then check the run history and the destination.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:23 Opening the Router
0:34 Creating the rule
0:51 Scheduling
1:04 Forwarding options
1:19 Saving the rule and Run history
1:46 Running again and Verifying on the destination
2:08 Studies arrived and The rule folder
2:28 Status dashboard
2:40 Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 06-black-out-burned-in-text

**Title:** Black out burned-in patient data in DICOM images | Dicommunication

**Description:**

Remove patient names burned into image pixels: select a region, black it out, send the cleaned images back and prove the pixels are gone.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:25 Finding the study and Selecting images
0:42 Choosing the region
0:57 Drawing the region
1:08 Where to send the result
1:26 Running the Cleaner and Reading the details
1:50 The originals
2:02 Proof: before and after
2:25 Checking the PACS and Wrap-up

#DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #HL7 #MedicalImaging

---

## 07-copy-studies-with-dicom-send

**Title:** Copy studies between PACS and archives with Dicom Send | Dicommunication

**Description:**

Copy studies from one DICOM node to another with Dicom Send, keeping the original UIDs. Includes the AE title setting that most often makes sends fail.

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English).

Chapters:

0:00 Introduction
0:26 Archive is empty
0:44 Opening Dicom Send and Important: the AE title
1:08 Finding studies and Choosing studies
1:24 Sending and The result
1:40 Querying the archive again
1:54 Both studies are there and Wrap-up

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
0:32 The worklist order
0:54 Scanning the folder
1:08 What was found and Attach to a worklist order
1:27 Searching for the order and Picking the order
1:51 Checking the change and Destination and New UIDs
2:07 Sending and Checking the PACS
2:29 The study is there and Wrap-up

#DICOM #PACS #RadiologyIT #DICOMImport #Worklist #Dicommunication #HealthIT


---

## 09-read-and-send-hl7-messages

**Title:** Read, check and send HL7 messages with the HL7 tab | Dicommunication

**Description:**

Hospital and radiology systems exchange orders and patient updates as HL7 v2 messages. The HL7 tab in Dicommunication has two tools: the HL7 Analyzer, which reads and checks a message, and HL7 send, which delivers one to an interface. Nothing you paste into the analyzer is uploaded; it runs in your browser.

In this video:
- Open a sample order message (ORM^O01) in the HL7 Analyzer
- Read the overview, the checks and the hints for imaging orders
- Filter the flat field list, and switch to the segment tree and the FHIR view
- Scrub the patient data from a message, and undo it
- Prepare an ACK reply with the ACK builder
- Send the message with HL7 send: host, port and MLLP framing
- Sending to a Philips IS Link (Vue PACS): the listener host and port, why not to use the Control Port, and where to look afterwards
- The rewrite options explained: new Message Control ID (MSH-10), change existing order (ORC-1: NW, SC, CA, XO, XX), Reason for Study (OBR-31) and exam status (OBR-25, ORC-5)
- Read the ACK that comes back, and what it does and does not prove

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English). All patients and messages in the demo are made up.

Chapters:

0:00 Introduction
0:29 The HL7 Analyzer
0:45 Reading the message
1:03 Filtering the fields
1:14 Structure and As FHIR
1:25 Scrubbing patient data
1:41 The ACK builder
1:56 Open in HL7 send and Destination and framing
2:16 Sending to Philips IS Link
2:51 The message editor and Adjust before sending
3:16 New Message Control ID (MSH-10)
3:47 Change existing order (ORC-1)
4:47 Reason for Study (OBR-31)
5:28 Set exam status (OBR-25 and ORC-5)
6:01 Choosing the options and Sending
6:11 Reading the ACK
6:32 Wrap-up

#HL7 #DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #Interoperability


---

## 10-read-and-check-fhir-resources

**Title:** Read, check and scrub FHIR resources with the FHIR Analyzer | Dicommunication

**Description:**

FHIR (Fast Healthcare Interoperability Resources, pronounced "fire") is the web-based standard that newer healthcare systems use to exchange data. In imaging you meet it in orders (ServiceRequest), studies (ImagingStudy) and results (DiagnosticReport). The FHIR tab in Dicommunication holds the FHIR Analyzer, which reads and checks a resource or bundle. Nothing you paste is uploaded; it runs in your browser.

In this video:
- Load a sample ServiceRequest (an imaging order) in the FHIR Analyzer
- Read the key facts and the checks, and filter the flat list of paths
- Follow the nesting in the Structure tab
- Scrub the patient data from a resource, and undo it
- Open a Bundle and see its entries
- Convert FHIR XML to JSON with Format
- Prepare an OperationOutcome reply, and export the flat list

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English). All patients and resources in the demo are made up.

Chapters:

0:00 Introduction
0:32 The FHIR Analyzer
0:46 Loading a sample and Reading the resource
1:10 Filtering the paths
1:22 The structure tree and Scrubbing patient data
1:44 Bundles
1:55 Converting XML to JSON
2:08 The OperationOutcome builder
2:23 Export and Wrap-up

#FHIR #HL7 #DICOM #PACS #RadiologyIT #HealthIT #Dicommunication #Interoperability

---

## 11-how-hl7-reaches-vue-pacs-through-is-link

**Title:** How an HL7 message reaches Vue PACS through Philips IS Link | Dicommunication

**Description:**

What really happens when you send an HL7 order to a Philips Vue PACS? This video follows a message step by step with animated sequence diagrams: the IS Link listener, the ACK, the queue and the order in Vue. It builds on the HL7 send video.

In this video:
- The path of an order: listener, ACK (MSH-3), queue and Vue, and why the ACK arrives before anything is applied
- Where to look when an order is missing: Queues and Notifications in IS Link
- Why you must not send to the Control Port
- Why a resend with the same Message Control ID (MSH-10) is ignored as a duplicate
- What ORC-1 does: NW, SC, CA and XO
- Why an update replaces the whole segment, and what that does to fields you leave empty

Part of the Dicommunication tutorial series for radiology IT, PACS administrators and biomedical engineers. Screen recording with synthetic voice-over (British English). All patients and messages in the demo are made up.

Chapters:

0:00 Introduction
0:25 The path of an order into Vue
1:25 Why a resend is ignored (MSH-10)
2:09 What ORC-1 tells Vue to do
2:43 An update replaces the whole segment
3:15 Wrap-up

#HL7 #PACS #Philips #ISLink #RadiologyIT #HealthIT #Dicommunication #Interoperability
