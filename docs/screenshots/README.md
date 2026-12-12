# Screenshots

Images used on the GitHub README and the website. They come from a demo setup with made-up nodes and synthetic patient names, not clinical data.

- `0.14/light/` and `0.14/dark/`: every page of 0.14 in the light and dark theme, with the same file name in both. 2880 px wide (a 1440 px window at 2x), full page height.
- `0.18/light/` and `0.18/dark/`: a Cleaner run and an Anonymizer run with their Verify steps (against a small test PACS on the same machine, with a synthetic image), the DICOMweb checks page (run against a saved node) and Configuration, Remote nodes with the DICOMweb section. The DICOMweb server in them is a small test server on the same machine, so its address is `127.0.0.1`. Same size as 0.14.
- `0.19/light/` and `0.19/dark/`: Configuration, Remote nodes with the DICOM TLS section and a Test connection that fails because the test node's certificate is self-signed, and Configuration, Local DICOM AE with the DICOM TLS section. The node in them is a small TLS test server on the same machine (`127.0.0.1`). Same size as 0.14.
- `0.20/light/` and `0.20/dark/`: the Node health status page (demo nodes on the same machine: two answering, one switched off, one left out of the checks) and its settings page under Configuration. The folder name is the next version, which is not released yet. Same size as 0.14.
- `0.20/light/config-remotes-test-report.png` and the dark one: the result of Test connection on a demo node that only answers C-ECHO, with the *Download a report (.txt)* link, cropped to the node list and its result. Same size as the others otherwise.
- `0.21/light/` and `0.21/dark/`: the About page and the Updates settings page of the optional update check, with a made-up newer release (v0.21.0, served by a fake release list on this machine) so the banner and the sidebar note show. The folder name is the next version, which is not released yet. Same size as 0.14.

