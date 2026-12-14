// Video 10: the FHIR tab. The FHIR Analyzer reads, checks and scrubs a FHIR resource, and builds an OperationOutcome.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const loadSample = async (p, h, label) => {
  const toggle = p.locator('[data-fhir-samples]').locator('xpath=..').locator('button.choice-toggle').first();
  await h.moveTo(toggle, 900); await h.sleep(500);
  await p.locator('[data-fhir-samples]').selectOption({ label }); await h.sleep(900);
  await h.click(p.locator('[data-fhir-load-sample]')); await h.sleep(1200);
};
module.exports = {
  slug: '10-read-and-check-fhir-resources',
  title: 'Dicommunication: read, check and scrub FHIR resources',
  scenes: [
    S('intro', "FHIR stands for Fast Healthcare Interoperability Resources, and it is pronounced FIRE. It is the web-based way that newer healthcare systems exchange data. An imaging order is a Service Request. A study is an Imaging Study. The result is a Diagnostic Report. The FHIR tab holds one tool, the FHIR Analyzer, which reads and checks them.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open the FHIR tab. The analyzer starts empty. Paste a FHIR R 4 resource or bundle, as J S O N or as X M L. Or load a sample. Everything runs in your browser. Nothing is uploaded.",
      async (p, h) => {
        await h.click(link(p, 'FHIR')); await h.sleep(900);
        await h.click(link(p, 'FHIR Analyzer')); await p.locator('[data-fhir-input]').waitFor(); await h.sleep(1200);
        await h.moveTo(p.locator('[data-fhir-input]'), 1100); await h.sleep(1500);
        await h.moveTo(p.locator('[data-fhir-privacy-open]'), 1000); await h.sleep(1200);
      }),
    S('sample', "Let's load the sample imaging order, a Service Request.",
      async (p, h) => { await loadSample(p, h, 'ServiceRequest — imaging order'); await h.sleep(500); }),
    S('overview', "The Inspect column reads the resource. The key facts show the status, the intent, the code, the accession number, and the subject. Below it, the checks. The analyzer tests the required fields, common codes, dates and references. It is not a full FHIR validation.",
      async (p, h) => {
        await h.moveTo(p.locator('text=Key facts >> visible=true').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.locator('text=Accession / id >> visible=true').first(), 1000); await h.sleep(1800);
        await h.moveTo(p.locator('text=No issues found >> visible=true').first(), 1100); await h.sleep(2500);
      }),
    S('fields', "Below, a flat list of the important paths, so you do not have to dig through nested J S O N. Use the filter to find what you need. For example, type subject, to see who the order is for.",
      async (p, h) => {
        await h.type(p.locator('#fhir-inspect-search'), 'subject', 900); await h.sleep(1500);
        await h.moveTo(p.locator('td:has-text("Patient/pat-jane-doe")').first(), 1000); await h.sleep(1500);
        await p.locator('#fhir-inspect-search').fill(''); await p.locator('#fhir-inspect-search').dispatchEvent('input'); await h.sleep(500);
      }),
    S('structure', "The Structure tab shows the same resource as a tree, so you can follow the nesting.",
      async (p, h) => {
        await h.click(p.locator('[data-fhir-inspect-tab=structure]')); await h.sleep(3500);
        await h.click(p.locator('[data-fhir-inspect-tab=overview]')); await h.sleep(600);
      }),
    S('scrub', "Before you share a resource, click Scrub P H I. It replaces the identifying details, and lists what it changed. Review the result before you pass it on. Undo scrub brings the original back.",
      async (p, h) => {
        await h.click(p.locator('[data-fhir-scrub]')); await h.sleep(2500);
        await h.moveTo(p.locator('[data-fhir-input]'), 1000); await h.sleep(2000);
        await h.click(p.getByRole('button', { name: 'Undo scrub' })); await h.sleep(1200);
      }),
    S('bundle', "A bundle holds several resources. Load the search result sample, and the bundle entries are listed under the message. Here, one patient.",
      async (p, h) => {
        await loadSample(p, h, 'Bundle — searchset');
        await h.moveTo(p.locator('text=Bundle entries >> visible=true').first(), 1000); await h.sleep(3000);
      }),
    S('xml', "Some systems send X M L. Load the X M L sample, and click Format. The analyzer converts it to J S O N, and changes nothing else.",
      async (p, h) => {
        await loadSample(p, h, 'Patient — FHIR XML'); await h.sleep(1800);
        await h.click(p.locator('[data-fhir-format]')); await h.sleep(3000);
      }),
    S('outcome', "On the right, the Operation Outcome builder prepares the reply for a resource. Choose the severity and the code, and add diagnostics, and the path of the element it is about. The reply is a stub, so check it before you send it anywhere.",
      async (p, h) => {
        await h.moveTo(p.locator('text=OperationOutcome builder >> visible=true').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.getByRole('button', { name: 'Copy outcome' }), 1000); await h.sleep(3000);
      }),
    S('export', "Export saves the flat list as C S V or J S O N, for a spreadsheet or a report.",
      async (p, h) => {
        await h.click(p.locator('summary:has-text("Export")')); await h.sleep(3000);
        await h.click(p.locator('summary:has-text("Export")')); await h.sleep(500);
      }),
    S('outro', "That is the FHIR Analyzer. Read, check and scrub a resource, convert X M L, and prepare a reply. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
