// Video 9: the HL7 tab. Read and check a message in the HL7 Analyzer, then send one with HL7 send.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const OV = require('./lib/overlay.js');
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
    S('structure', "The Structure tab shows the same message as a tree of segments. And As FHIR converts it to a FHIR resource.",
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
    S('islink', "If you send to a Philips I S Link, the interface engine behind Vue PACS, open this note. The host and the port are the listener's Host I P and Port Number, under I S Link Configuration, Listeners. Often port ten thousand and ten. Not a virtual I P, and not a Mirth server. The Control Port, often two one one two, is not M L L P. Never send to it. After a send, look in Queues and Notifications in I S Link. The Listeners page only holds settings. And the ACK carries the name of the system that answered, in M S H 3.",
      async (p, h) => {
        await h.click(p.locator('summary:has-text("Sending to Philips IS Link")')); await h.sleep(2500);
        await h.moveTo(p.locator('text=Host IP >> visible=true').first(), 1000); await h.sleep(3500);
        await h.moveTo(p.locator('text=Control Port >> visible=true').first(), 1000); await h.sleep(4500);
        await h.moveTo(p.locator('text=Queues & Notifications >> visible=true').first(), 1000); await h.sleep(4000);
        await h.moveTo(p.locator('text=MSH-3 >> visible=true').first(), 1000); await h.sleep(2500);
        await h.click(p.locator('summary:has-text("Sending to Philips IS Link")')); await h.sleep(600);
      }),
    S('message', "The message is listed one segment per row. Edit a field right here, or use Add segment. Save message keeps it as a draft.",
      async (p, h) => {
        await h.moveTo(p.locator('text=MSH >> visible=true').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.getByRole('button', { name: 'Save message' }), 1000); await h.sleep(1200);
      }),
    S('adjust', "Now the important part. Step three, Adjust before sending. Open Fields rewritten on send. These options change fields that the message already has, just before it leaves. They never add an O R C or an O B R segment that is missing.",
      async (p, h) => {
        await h.click(p.locator('[data-hl7-stamps] > summary')); await h.sleep(2500);
        await h.moveTo(p.locator('.stamp-list'), 1200); await h.sleep(3500);
      }),
    S('control', "First, New Message Control I D. That is M S H 10, the unique number of this one send. Here it is, in the M S H segment.",
      async (p, h) => {
        await OV.field(p, 'MSH', 10, 'MSH-10  Message Control ID'); await h.moveTo(p.locator('.ov-hl'), 1400); await h.sleep(2500);
      }),
    S('control2', "Many interface engines answer a repeat of the same number with an accept, and then quietly ignore it as a duplicate. So when you resend a test and nothing happens, tick this.",
      async (p, h) => {
        await h.sleep(2500); await OV.clearField(p);
        await h.moveTo(p.locator('label:has(input[name=new_control_id])'), 1200); await h.sleep(800);
        await h.click(p.locator('label:has(input[name=new_control_id])')); await h.sleep(1500);
      }),
    S('control3', "It stamps a fresh M S H 10, and a fresh time in M S H 7, so the resend counts as a new message. It does not change any order codes.",
      async (p, h) => {
        await OV.field(p, 'MSH', 7, 'MSH-7  Date and time'); await h.sleep(3500); await OV.clearField(p);
        await h.click(p.locator('.stamp:has(input[name=new_control_id]) summary:has-text("Details")')); await h.sleep(1500);
      }),
    S('order', "Second, Change existing order. This is O R C 1, the order control, here in the O R C segment. Untick it, and the message is sent as it is, usually a new order.",
      async (p, h) => {
        await OV.field(p, 'ORC', 1, 'ORC-1  Order control'); await h.moveTo(p.locator('.ov-hl'), 1400); await h.sleep(3500);
      }),
    S('order2', "Tick it, to send an update for an accession number that already exists. Pick the code. N W is a new order. S C updates the order. C A cancels it. Those three are the only ones the I S Link specification for Vue defines.",
      async (p, h) => {
        await OV.clearField(p);
        await h.click(p.locator('label:has(input[name=change_order])')); await h.sleep(1500);
        await h.click(p.locator('select[name=orc_control]').locator('xpath=..').locator('button').first()); await h.sleep(4500);
        await p.keyboard.press('Escape'); await h.sleep(500);
      }),
    S('order3', "X O and X X come from standard H L 7. Vue often ignores X O, while a Mirth channel in front still answers with an accept. Repeating N W is usually accepted and then skipped. The option also stamps O R C 9, the transaction time.",
      async (p, h) => {
        await OV.field(p, 'ORC', 9, 'ORC-9  Transaction time'); await h.moveTo(p.locator('.ov-hl'), 1200); await h.sleep(3000);
        await OV.clearField(p);
        await h.click(p.locator('.stamp:has(input[name=change_order]) summary:has-text("Details")')); await h.sleep(3000);
      }),
    S('order4', "And remember, I S Link replaces the whole segment on an update. A field that had a value, and is empty in the later message, is deleted. So always send the complete O R C and O B R, never only the fields you want to change.",
      async (p, h) => {
        await h.moveTo(p.locator('text=IS Link replaces the whole segment >> visible=true').first(), 1200); await h.sleep(9000);
      }),
    S('reason', "Third, Reason for Study. This sets O B R 31 to a code, a caret, and a text. It lives in the O B R segment, and in this sample message it is still empty.",
      async (p, h) => {
        await OV.field(p, 'OBR', 31, 'OBR-31  Reason for study'); await h.moveTo(p.locator('.ov-hl'), 1400); await h.sleep(3000);
      }),
    S('reason2', "Leave both boxes empty to keep the current reason, and only repair its format. A space in the code, or an empty code, is often ignored by the receiver, so the format matters.",
      async (p, h) => {
        await OV.clearField(p);
        await h.click(p.locator('label:has(input[name=obr_reason_ce])')); await h.sleep(1500);
        await h.click(p.locator('.stamp:has(input[name=obr_reason_ce]) summary:has-text("Details")')); await h.sleep(3000);
      }),
    S('reason3', "The I S Link specification points at a DICOM tag for this field that is really the callback phone number, so check on your own system where the reason ends up. The description you see in Vue is often the study description from the images, not this field.",
      async (p, h) => {
        await h.moveTo(p.locator('text=Order Callback Phone Number >> visible=true').first(), 1200); await h.sleep(7000);
        await h.click(p.locator('label:has(input[name=obr_reason_ce])')); await h.sleep(500);
      }),
    S('status', "Fourth, Set exam status. This writes O B R 25, the result status, and O R C 5, the order status. Both are in the message.",
      async (p, h) => {
        await OV.field(p, 'OBR', 25, 'OBR-25  Result status'); await h.moveTo(p.locator('.ov-hl'), 1400); await h.sleep(2500);
        await OV.field(p, 'ORC', 5, 'ORC-5  Order status'); await h.moveTo(p.locator('.ov-hl'), 1200); await h.sleep(2500);
      }),
    S('status2', "It is meant for tests only. For example, to see whether Vue skips an update to an exam that is already final. The choices are the H L 7 result statuses, such as P preliminary and F final, and for O R C 5 the I S Link values, S C scheduled and C A cancelled. It does not rewrite images that are already stored in the packs.",
      async (p, h) => {
        await OV.clearField(p);
        await h.click(p.locator('label:has(input[name=obr_in_progress])')); await h.sleep(1500);
        await h.click(p.locator('select[name=obr_status]').locator('xpath=..').locator('button').first()); await h.sleep(3500);
        await p.keyboard.press('Escape'); await h.sleep(300);
        await h.click(p.locator('.stamp:has(input[name=obr_in_progress]) summary:has-text("Details")')); await h.sleep(4000);
        await h.click(p.locator('label:has(input[name=obr_in_progress])')); await h.sleep(500);
      }),
    S('mix', "For this demonstration, I keep a new control I D, and an S C update of the order. Two options, one send.",
      async (p, h) => {
        await h.moveTo(p.locator('label:has(input[name=new_control_id])'), 900); await h.sleep(1000);
        await h.moveTo(p.locator('label:has(input[name=change_order])'), 900); await h.sleep(1500);
      }),
    S('send', "Click Send H L 7.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Send HL7' }));
        await p.locator('text=ACK AA >> visible=true').first().waitFor({ timeout: 15000 }); await h.sleep(600);
      }),
    S('result', "The receiver answered with an A C K, A A, application accept. So the interface took the message. An A C K only means the message arrived and was accepted. It does not prove that the receiving system, such as the P A C S, has updated its data. The details list the fields as they were sent, so you can check what was rewritten.",
      async (p, h) => { await h.moveTo(p.locator('text=ACK AA >> visible=true').first(), 1000); await h.sleep(3500); await h.click(p.locator('summary:has-text("Show details")')); await h.sleep(2500); }),
    S('outro', "That is the H L 7 tab. Read and check a message in the analyzer, and send one with H L 7 send. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
