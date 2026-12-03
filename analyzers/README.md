# Analyzers

The **HL7 Analyzer** and **FHIR Analyzer** pages run a script in the browser: a message is pasted into the page and
parsed, checked, scrubbed, compared and answered there. Nothing runs on the server, and nothing is kept.

**The code is not edited here.** It lives in its own repository,
[`arnoutpro/hl7-fhir-message-analyzers`](https://github.com/arnoutpro/hl7-fhir-message-analyzers) (private for now), which
builds what Dicommunication takes. The scripts began as the analyzers of [pacsadministration.com](https://pacsadministration.com)
(same author); Dicommunication is the only site that builds from the shared repository so far.

What is here, all taken from a build of that repository:

| In Dicommunication | |
| --- | --- |
| `app/static/js/analyzers/hl7-analyzer.js`, `fhir-analyzer.js` | The two scripts. |
| `app/static/css/analyzer.css`, `analyzer-page.css` | Their styling, scoped to a wrapper element `<div class="az-app">`. |
| `app/templates/partials/hl7_analyzer_body.html`, `fhir_analyzer_body.html` | The pages' markup, plain HTML. |
| `analyzers/UPSTREAM.json` | Which release and commit they came from and the checksum of each file. |
| `analyzers/vendor.py` | Takes a new build in. |

They are committed, so running, testing and packaging Dicommunication needs no Node and no access to that repository.

## How the pages use them

`app/templates/hl7_analyzer.html` and `fhir_analyzer.html` wrap the markup in
`<div class="az-app az-page" data-az-host data-az-send-url=… data-az-fhir-url=… data-az-hl7-url=…>`. The script reads
those three attributes to find the other pages (**Open in HL7 send**, **Open in FHIR Analyzer**, the link back to the
HL7 Analyzer); a button that points nowhere is removed. The script keeps nothing in the browser (no remembered message,
no saved snippets, no theme of its own) and makes no request: `tests/test_analyzers.py` checks that. A message is handed
to the HL7 send page (and a Bundle to the FHIR Analyzer) in the same tab through `sessionStorage`, removed when read; the
HL7 send page reads it in `app/static/js/app.js`.

## Updating

1. Change the code in the shared repository, test it there (`npm test`), bump `version` in its `package.json`, merge, and
   tag `v<version>`; its *Release* workflow builds and attaches the files.
2. Download the release's files (or run `npm run build` in a checkout of that tag) and take them in:

   ```bash
   python3 analyzers/vendor.py /path/to/dist/dicommunication
   ```

   It checks every file against the build's `manifest.json`, copies them to the places above and rewrites
   `UPSTREAM.json`.
3. Run the tests and commit the changed files with `UPSTREAM.json`.

`tests/test_analyzers.py` fails when one of the six files was edited here instead of in the shared repository (it checks
them against `UPSTREAM.json`, ignoring line endings), so a hand edit cannot go unnoticed. Anything specific to
Dicommunication, such as the wrapper attributes or a different look, belongs in the shared repository's
`targets/dicommunication/` and `src/targets/dicommunication/`, not here.
