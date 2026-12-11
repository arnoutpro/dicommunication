# DICOM Tag Compare

The **DICOM Tag Compare** page (`/tools/dicom-compare`, group **General**) runs a script in the browser: tag dumps of one
to three DICOM objects are pasted into the page and compared there. Nothing runs on the server and nothing is kept.

**The code is not edited here.** It is developed in a separate
project, which builds what Dicommunication takes. It
began as the DICOM Tag Compare of [pacsadministration.com](https://pacsadministration.com) (same author); Dicommunication
is the only site that builds from that project so far.

| In Dicommunication | |
| --- | --- |
| `app/static/js/tagcompare/dicom-compare.js` | The script. |
| `app/static/css/dicom-compare.css`, `dicom-compare-page.css` | Its styling, scoped to a wrapper element `<div class="dcmp-app">`. |
| `app/templates/partials/dicom_compare_body.html` | The page's markup, plain HTML. |
| `tagcompare/UPSTREAM.json` | Which release and commit they came from and the checksum of each file. |
| `tagcompare/vendor.py` | Takes a new build in. |

They are committed, so running, testing and packaging Dicommunication needs no Node and no access to that repository.
`tests/test_tagcompare.py` checks that the script keeps nothing in the browser, makes no request and that the files match
`UPSTREAM.json`.

## Updating

These files are not edited here. A new build of the separate project is taken in with `vendor.py`, which checks every
file against the build's `manifest.json`, copies it to the place above, rewrites `UPSTREAM.json` and adds a line to the
CHANGELOG:

```bash
python3 tagcompare/vendor.py /path/to/dist/dicommunication --changelog
```

Then run the tests and commit. `tests/test_tagcompare.py` fails when one of the files was edited here instead.
