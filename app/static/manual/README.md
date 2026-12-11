# PDF manual

Help is the PDF manual: the Help button opens `/manual.pdf`. Without a file here that address redirects to the
hosted copy (`MANUAL_ONLINE_URL` in `app/routes/misc.py`), which needs internet access from the browser.

To ship the manual inside the app (for workstations without internet), put it here as
`Dicommunication-manual.pdf`. `/manual.pdf` then serves it from this installation at `/manual.pdf`, and the
Windows and macOS installers and the Docker image carry it, because they ship the whole `app/static` folder.
Make sure it is the manual of the version you release.
