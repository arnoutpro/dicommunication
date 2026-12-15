// Video 11: what happens on the wire when HL7 reaches a Philips Vue PACS through IS Link. Animated waterfall (sequence) diagrams over the HL7 send page.
const OV = require('./lib/overlay.js');
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const L3 = [{ name: 'Dicommunication', sub: 'HL7 send (or your RIS)' }, { name: 'Interface engine', sub: 'IS Link listener, MLLP' }, { name: 'Vue PACS', sub: 'the order list' }];
const step = (...a) => async (p, h) => { for (const s of a) { await OV.step(p, s); await h.sleep(1300); } };
module.exports = {
  slug: '11-how-hl7-reaches-vue-pacs-through-is-link',
  title: 'Dicommunication: how an HL7 message reaches Vue PACS through IS Link',
  scenes: [
    S('intro', "In the H L 7 videos we looked at the screen. In this video we look at what happens behind it. Step by step, with diagrams, we follow an H L 7 order from Dicommunication into a Philips Vue PACS, through I S Link.",
      async (p, h) => { await p.goto(process.env.BASE + '/tools/hl7-send'); await p.locator('#hl7-host').waitFor(); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('path1', "This is the path of an order. Dicommunication, or your radiology information system, opens a connection to the listener of I S Link, and sends the message with M L L P framing.",
      async (p, h) => {
        await OV.diagram(p, { title: 'The path of an order into Vue', sub: 'Each arrow is one step. Time runs from top to bottom.', rh: 96, rows: 6,
          lanes: [{ name: 'Dicommunication', sub: 'HL7 send or your RIS' }, { name: 'IS Link listener', sub: 'Host IP : port, MLLP' }, { name: 'IS Link queues', sub: 'Queues & Notifications' }, { name: 'Vue PACS', sub: 'orders and studies' }] });
        await h.sleep(1500); await OV.step(p, { from: 0, to: 1, label: 'ORM^O01 over MLLP', num: 1 }); await h.sleep(1500);
      }),
    S('path2', "The listener answers at once, with an ACK. In that ACK, M S H 3 names the system that answered. So the ACK tells you that the listener took the message.",
      async (p, h) => { await h.sleep(1200); await OV.step(p, { from: 1, to: 0, label: 'ACK AA  (MSH-3 = who answered)', tone: 'ok', num: 2 }); await h.sleep(1500); }),
    S('path3', "Only after that does the message go into the queue. And from the queue, Vue applies the order. So the ACK arrives before anything has been applied.",
      async (p, h) => { await h.sleep(1000); await OV.step(p, { from: 1, to: 2, label: 'message queued', num: 3 }); await h.sleep(2600); await OV.step(p, { from: 2, to: 3, label: 'order applied in Vue', tone: 'ok', num: 4 }); await h.sleep(800); }),
    S('path4', "So when an order is missing in Vue, don't stop at the ACK. Look in Queues and Notifications, in I S Link. That is where a message that failed after the ACK shows up.",
      async (p, h) => { await h.sleep(1500); await OV.step(p, { from: 2, to: 2, label: 'A failed message shows up here', tone: 'warn' }); await h.sleep(1500); }),
    S('path5', "And never send to the Control Port, often two one one two. It is not M L L P, so it is not a place for H L 7.",
      async (p, h) => { await h.sleep(800); await OV.step(p, { from: 0, to: 1, label: 'Control Port (often 2112): not MLLP', tone: 'bad' }); await h.sleep(1500); }),
    S('path6', "Use the listener's Host I P and port number, often ten thousand and ten.",
      async (p, h) => { await h.sleep(5000); await OV.hide(p); await h.sleep(600); }),

    S('dup1', "Now the message control I D, M S H 10. A first send goes to the interface engine, with the number M S G, zero zero zero zero one. The engine answers with an ACK, and the order is applied.", 
      async (p, h) => {
        await OV.diagram(p, { title: 'Why a resend can be ignored', sub: 'The message control ID in MSH-10 identifies one send.', lanes: L3, rh: 76, rows: 9 });
        await h.sleep(1500);
        await OV.step(p, { from: 0, to: 1, label: 'Send 1:  MSH-10 = MSG00001', num: 1 }); await h.sleep(1800);
        await OV.step(p, { from: 1, to: 0, label: 'ACK AA', tone: 'ok' }); await h.sleep(1500);
        await OV.step(p, { from: 1, to: 2, label: 'order applied', tone: 'ok' }); await h.sleep(1000);
      }, { cap: "Now the message control ID, MSH-10. A first send goes to the interface engine, with the number MSG00001. The engine answers with an ACK, and the order is applied." }),
    S('dup2', "Now you send the very same message again. The same number. The engine still answers with an ACK. But it recognises the number, and drops the message as a duplicate. Nothing reaches Vue.",
      async (p, h) => {
        await h.sleep(1200); await OV.step(p, { from: 0, to: 1, label: 'Resend:  MSH-10 = MSG00001', num: 2 }); await h.sleep(2300);
        await OV.step(p, { from: 1, to: 0, label: 'ACK AA', tone: 'ok' }); await h.sleep(2000);
        await OV.step(p, { from: 1, to: 1, label: 'same ID, dropped as a duplicate', tone: 'bad' }); await h.sleep(1500);
      }),
    S('dup3', "Tick New Message Control I D, and the resend carries a new number. Now it counts as a new message, and it is applied.",
      async (p, h) => {
        await h.sleep(1500); await OV.step(p, { from: 0, to: 1, label: 'Resend:  MSH-10 = MSG00002 (new)', num: 3 }); await h.sleep(1800);
        await OV.step(p, { from: 1, to: 0, label: 'ACK AA', tone: 'ok' }); await h.sleep(1200);
        await OV.step(p, { from: 1, to: 2, label: 'order applied', tone: 'ok' }); await h.sleep(1500);
      }),
    S('dup4', "So the ACK is the same every time. Only the control I D decides whether the engine treats the message as new.",
      async (p, h) => { await h.sleep(4500); await OV.hide(p); await h.sleep(500); }),

    S('ord1', "Next, O R C 1, the order control. It tells the receiver what to do with the order. N W creates a new order. S C updates it.",
      async (p, h) => {
        await OV.diagram(p, { title: 'ORC-1: what should Vue do with the order?', sub: 'IS Link for Vue defines three codes: NW, SC and CA.', rh: 76, rows: 9,
          lanes: [{ name: 'Dicommunication', sub: 'HL7 send' }, { name: 'IS Link', sub: 'listener and interface' }, { name: 'Order in Vue', sub: 'by accession number' }] });
        await h.sleep(1200);
        await OV.step(p, { from: 0, to: 1, label: 'ORC-1 = NW', num: 1 }); await h.sleep(1200);
        await OV.step(p, { from: 1, to: 2, label: 'order created', tone: 'ok' }); await h.sleep(1800);
        await OV.step(p, { from: 0, to: 1, label: 'ORC-1 = SC', num: 2 }); await h.sleep(1200);
        await OV.step(p, { from: 1, to: 2, label: 'order updated', tone: 'ok' }); await h.sleep(800);
      }),
    S('ord2', "C A cancels the order.",
      async (p, h) => { await h.sleep(300); await OV.step(p, { from: 0, to: 1, label: 'ORC-1 = CA', num: 3 }); await h.sleep(900); await OV.step(p, { from: 1, to: 2, label: 'order cancelled', tone: 'warn' }); await h.sleep(500); }),
    S('ord3', "X O, change order request, comes from standard H L 7. Vue often ignores it, while a Mirth channel in front still answers with an ACK. So an ACK does not mean the order changed.",
      async (p, h) => {
        await h.sleep(1000); await OV.step(p, { from: 0, to: 1, label: 'ORC-1 = XO', num: 4 }); await h.sleep(1800);
        await OV.step(p, { from: 1, to: 0, label: 'ACK AA', tone: 'ok' }); await h.sleep(1500);
        await OV.step(p, { from: 2, to: 2, label: 'often ignored by Vue: nothing changes', tone: 'bad' }); await h.sleep(1500);
      }),
    S('ord4', "Repeating N W for an order that already exists is usually accepted, and then skipped. If you want to change an order, use S C.",
      async (p, h) => { await h.sleep(4500); await OV.hide(p); await h.sleep(500); }),

    S('rep1', "One more thing that surprises people. I S Link replaces the whole segment on an update. First, a new order with a reason for study, in O B R 31, and a procedure in O B R 4. Both are stored.",
      async (p, h) => {
        await OV.diagram(p, { title: 'An update replaces the whole segment', sub: 'IS Link does not merge fields. What you leave out is deleted.', rh: 76, rows: 9,
          lanes: [{ name: 'Dicommunication', sub: 'HL7 send' }, { name: 'IS Link', sub: 'listener and interface' }, { name: 'Stored order', sub: 'OBR in Vue' }] });
        await h.sleep(1200);
        await OV.step(p, { from: 0, to: 1, label: 'NW:  OBR-4 = CT head,  OBR-31 = chest pain', num: 1 }); await h.sleep(1500);
        await OV.step(p, { from: 1, to: 2, label: 'stored', tone: 'ok' }); await h.sleep(800);
        await OV.step(p, { from: 2, to: 2, label: 'OBR-4 and OBR-31 both set', tone: 'ok' }); await h.sleep(500);
      }, { cap: "One more thing that surprises people. IS Link replaces the whole segment on an update. First, a new order with a reason for study, in OBR-31, and a procedure in OBR-4. Both are stored." }),
    S('rep2', "Now you send an update, with S C, but you leave the reason empty, because you only wanted to change something else. I S Link replaces the segment. The reason is deleted.",
      async (p, h) => {
        await h.sleep(800); await OV.step(p, { from: 0, to: 1, label: 'SC:  OBR-31 left empty', num: 2 }); await h.sleep(2800);
        await OV.step(p, { from: 1, to: 2, label: 'segment replaced', tone: 'warn' }); await h.sleep(1500);
        await OV.step(p, { from: 2, to: 2, label: 'OBR-31 is now empty: deleted', tone: 'bad' }); await h.sleep(1000);
      }),
    S('rep3', "So always send the complete O R C and O B R, with every field you want to keep.",
      async (p, h) => {
        await h.sleep(800); await OV.step(p, { from: 0, to: 1, label: 'SC:  complete OBR, OBR-31 included', num: 3, tone: 'ok' }); await h.sleep(1500);
        await OV.step(p, { from: 2, to: 2, label: 'OBR-31 kept', tone: 'ok' }); await h.sleep(1500); await OV.hide(p);
      }),
    S('outro', "That is how an H L 7 message travels into Vue through I S Link. The ACK only says that the listener accepted it. Look in the queues. Use a new control I D when you resend. And send complete segments on an update. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
