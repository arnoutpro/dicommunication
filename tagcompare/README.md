# DICOM Tag Compare

The **DICOM Tag Compare** page (`/tools/dicom-compare`, group **General**) runs a script in the browser: tag dumps of one
to three DICOM objects are pasted into the page and compared there. Nothing runs on the server and nothing is kept.

**The code is not edited here.** It lives in its own repository,
[`arnoutpro/dicomtagcompare`](https://github.com/arnoutpro/dicomtagcompare), which builds what Dicommunication takes. It
began as the DICOM Tag Compare of [pacsadministration.com](https://pacsadministration.com) (same author); Dicommunication
is the only site that builds from the shared repository so far.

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

**A new release of the shared repository opens a pull request here by itself.** Its *Release* workflow builds the files,
runs `tagcompare/vendor.py --changelog` on a clone of this repository, pushes a branch `tagcompare/v<version>` and opens a
pull request with the four files, the new `UPSTREAM.json` and a line in the CHANGELOG. The *Tag Compare check* workflow
tests that pull request on Linux and Windows. You review and merge it; nothing is merged for you. After merging, run
**Windows MSI** on `main` as for any change.

That needs one secret, **`DICOMMUNICATION_TOKEN`**, in the shared repository (Settings, Secrets and variables, Actions):
a fine-grained personal access token for this repository only, with *Contents: read and write* and *Pull requests: read
and write* (the same value as in the analyzers repository). Without it the release still works and only says so in its
log. The token expires; a new one goes in the same place.

To take a release in by hand:

```bash
python3 tagcompare/vendor.py /path/to/dist/dicommunication --changelog
```

It checks every file against the build's `manifest.json`, copies them to the places above, rewrites `UPSTREAM.json` and
adds the CHANGELOG line. Then run the tests and commit.
