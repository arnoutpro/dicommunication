// Video 9: the HL7 tab. Read and check a message in the HL7 Analyzer, then send one with HL7 send.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
module.exports = {
  slug: '09-read-and-send-hl7-messages',
  title: 'Dicommunication: read, check and send HL7 messages',
  scenes: [
    S('intro', "Hospital systems talk to each other in H L 7. The order from the radiology information system, the patient update from the hospital system. The H L 7 tab has two tools. The H L 7 Analyzer reads and checks a message. H L 7 send delivers a message to an interface.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open the H L 7 tab, and then the H L 7 Analyzer. It starts with a sample order message. You can also paste your own, load another sample, or import a file. Everything runs in your browser. Nothing is uploaded.",
      async (p, h) => {
        await h.click(link(p, 'HL7')); await h.sleep(900);
        await h.click(link(p, 'HL7 Analyzer')); await p.locator('[data-hl7-input]').waitFor(); await h.sleep(1200);
        await h.moveTo(p.locator('[data-hl7-input]'), 1100); await h.sleep(1500);
        await h.moveTo(p.locator('[data-hl7-samples]').locator('xpath=..').locator('button').first(), 1000); await h.sleep(1200);
      }),
    S('overview', "The Inspect column reads the message. This is a radiology order, an O R M, new order, for a C T head. Below it, the checks. The analyzer tests the structure, the required fields, dates and tables, and adds hints about how orders and accession numbers are usually handled in imaging.",
      async (p, h) => {
        await h.moveTo(p.locator('text=Radiology / clinical order >> visible=true').first(), 1000); await h.sleep(1800);
        await h.moveTo(p.locator('text=Control ID >> visible=true').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.locator('text=No errors or warnings >> visible=true').first(), 1100); await h.sleep(2800);
      }),
    S('fields', "Every field is listed with its tag, a description, and its value. Use the filter to find what you need. For example, type P I D, to see the patient fields.",
      async (p, h) => {
        await h.type(p.locator('#hl7-inspect-search'), 'PID', 900); await h.sleep(1500);
        await h.moveTo(p.locator('td:has-text("DOE^JANE")').first(), 1000); await h.sleep(1500);
        await p.locator('#hl7-inspect-search').fill(''); await p.locator('#hl7-inspect-search').dispatchEvent('input'); await h.sleep(500);
      }),
    S('structure', "The Structure tab shows the same message as a tree of segments. And As F H I R converts it to a FHIR resource.",
      async (p, h) => {
        await h.click(p.locator('[data-hl7-inspect-tab=structure]')); await h.sleep(2500);
        await h.click(p.locator('[data-hl7-inspect-tab=fhir]')); await h.sleep(2800);
        await h.click(p.locator('[data-hl7-inspect-tab=overview]')); await h.sleep(600);
      }),
    S('scrub', "Before you share a message, click Scrub P H I. It replaces the identifying details, and keeps the routing fields. It lists exactly what it changed, so review the result before you pass it on. Undo scrub brings the original back.",
      async (p, h) => {
        await h.click(p.locator('[data-hl7-scrub]')); await h.sleep(1500);
        await h.moveTo(p.locator('text=Scrubbed PID-3 >> visible=true').first(), 1000); await h.sleep(3500);
        await h.click(p.getByRole('button', { name: 'Undo scrub' })); await h.sleep(1200);
      }),
    S('ack', "On the right, the A C K builder prepares the reply for this message. Choose the code, accepted, error, or rejected, and add error text if you need it. The reply is a starting point, so check it before you send it anywhere.",
      async (p, h) => {
        await h.moveTo(p.locator('[data-hl7-ack-out]'), 1100); await h.sleep(2500);
        await h.moveTo(p.locator('#hl7-ack-code').locator('xpath=..').locator('button').first(), 1000); await h.sleep(2500);
      }),
    S('tosend', "Now let's send a message. Click Open in H L 7 send, and the message moves over.",
      async (p, h) => {
        await h.click(p.locator('[data-hl7-send-from=input]'));
        await p.waitForURL(/hl7-send/); await p.locator('#hl7-host').waitFor(); await h.sleep(1200);
      }),
    S('dest', "Under Destination, type the host of the receiving interface, and its port. Most interfaces use M L L P framing, which wraps each message in start and end bytes. Raw T C P sends it bare.",
      async (p, h) => {
        await h.type(p.locator('#hl7-host'), '127.0.0.1', 800); await h.sleep(600);
        await h.moveTo(p.locator('#hl7-port'), 900); await h.sleep(1500);
        await h.moveTo(p.locator('#hl7-mllp'), 900); await h.sleep(1800);
      }),
    S('message', "The message is listed one segment per row. Edit a field right here, or use Add segment. Save message keeps it as a draft. And under Adjust before sending, you can rewrite fields such as the date and the message control I D.",
      async (p, h) => {
        await h.moveTo(p.locator('text=MSH >> visible=true').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.getByRole('button', { name: 'Save message' }), 1000); await h.sleep(1200);
        await h.click(p.locator('summary:has-text("Nothing is rewritten")')); await h.sleep(3000);
      }),
    S('send', "Click Send H L 7.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Send HL7' }));
        await p.locator('text=ACK AA >> visible=true').first().waitFor({ timeout: 15000 }); await h.sleep(600);
      }),
    S('result', "The receiver answered with an A C K, A A, application accept. So the interface took the message. An A C K only means the message arrived and was accepted. It does not prove that the receiving system, such as the P A C S, has updated its data.",
      async (p, h) => { await h.moveTo(p.locator('text=ACK AA >> visible=true').first(), 1000); await h.sleep(3500); await h.click(p.locator('summary:has-text("Show details")')); await h.sleep(2500); }),
    S('outro', "That is the H L 7 tab. Read and check a message in the analyzer, and send one with H L 7 send. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
