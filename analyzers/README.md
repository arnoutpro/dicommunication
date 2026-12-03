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

**A new release of the shared repository opens a pull request here by itself.** Its *Release* workflow builds the
files, runs `analyzers/vendor.py --changelog` on a clone of this repository, pushes a branch `analyzers/v<version>` and
opens a pull request with the six files, the new `UPSTREAM.json` and a line in the CHANGELOG. The *Analyzers check*
workflow runs the analyzer tests on that pull request on Linux and Windows. You review it and merge it; nothing is
merged for you. After merging, run **Windows MSI** on `main` as for any change.

That needs one secret, **`DICOMMUNICATION_TOKEN`**, in the shared repository (Settings → Secrets and variables →
Actions): a fine-grained personal access token for this repository only, with *Contents: read and write* and *Pull
requests: read and write*. Without it the release still works and only says so in its log. The token expires; when it
does, the release's log says it could not push, and a new token goes in the same place.

To take a release in by hand (or when the automatic pull request did not come):

1. Download the release's files (or run `npm run build` in a checkout of that tag of the shared repository).
2. Run

   ```bash
   python3 analyzers/vendor.py /path/to/dist/dicommunication --changelog
   ```

   It checks every file against the build's `manifest.json`, copies them to the places above, rewrites `UPSTREAM.json`
   and adds the CHANGELOG line.
3. Run the tests and commit.

Changing the analyzers themselves is done in the shared repository (test it there with `npm test`, bump `version` in its
`package.json`, merge, publish a release). `tests/test_analyzers.py` fails when one of the six files was edited here
instead (it checks them against `UPSTREAM.json`, ignoring line endings). Anything specific to Dicommunication, such as
the wrapper attributes or a different look, belongs in the shared repository's `targets/dicommunication/` and
`src/targets/dicommunication/`, not here.
