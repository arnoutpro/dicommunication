// Video 3: sending an image with C-STORE, and checking that it arrived.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
module.exports = {
  slug: '03-store-images-with-c-store',
  title: 'Dicommunication: send an image with C-STORE and check it arrived',
  scenes: [
    S('intro', "A C-echo proves that a node is listening, and a C-find proves that it can search. The next question is the one your radiologists care about: can the PACS accept an image, and keep it? That is a C-store.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open D I M S E, and choose C-store. Select the node, and click Run C-store.",
      async (p, h) => {
        await h.click(link(p, 'DIMSE')); await h.sleep(500);
        await h.click(link(p, 'C-STORE')); await h.sleep(600);
        await h.pick('tool-remote', 'Main PACS');
        await h.click(p.getByRole('button', { name: 'Run C-STORE' })); await p.locator('text=Returned / stored records').waitFor();
      }),
    S('result', "The test sends a tiny Secondary Capture image, for a made-up patient called ARNPRO test bench. A pass means the PACS accepted the image, and answered with a success status. The table shows the identifiers that were sent. This is not the same as a C-echo. The PACS must accept the Secondary Capture storage class.",
      async (p, h) => { await h.moveTo(p.locator('text=Stored test instance').first(), 1000); await h.sleep(2500); await h.moveTo(p.locator('td:has-text("ARNPRO^TESTBENCH")').first(), 1100); await h.sleep(3000); await h.moveTo(p.locator('td:has-text("Secondary Capture")').first(), 1100); }),
    S('verify', "Do not just trust the status. Ask the archive for the image. In Dicomtag Analytics, enter a study date range, and search for the patient name ARNPRO, followed by a star.",
      async (p, h) => {
        await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1200);
        await h.type(p.locator('input[name=key_StudyDate]'), '20261201-20261231', 900);
        await h.click(p.locator('text=More filters').first()); await h.sleep(500);
        await h.type(p.locator('input[name=key_PatientName]'), 'ARNPRO*', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=Returned records').waitFor();
      }),
    S('found', "There it is. The PACS now holds a study for that patient, with the same accession number. So the image was not only accepted, it was stored.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("ARNPRO^TESTBENCH")').first(), 1100); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("TB0")').first(), 900); await h.sleep(1500); }),
    S('sendimage', "Sometimes you need to test against a real order. Send Image to PACS finds a study that already exists, and stores a placeholder image that carries that study's identifiers. Search for the patient, and pick the study.",
      async (p, h) => {
        await h.click(link(p, 'DIMSE')); await h.sleep(500);
        await h.click(link(p, 'Send Image to PACS')); await h.sleep(800);
        await h.type(p.locator('#si-name'), 'DOE*', 900);
        await h.click(p.getByRole('button', { name: 'Find studies' })); await p.locator('input[name=order_index]').first().waitFor();
        await h.click(p.locator('input[name=order_index]').first()); await h.sleep(500);
      }),
    S('describe', "Then say what kind of image it is. Here, a C T. You can also fill in the study description, and choose a different destination. Click Send image, and confirm that you want to store it.",
      async (p, h) => {
        await h.pick('si-image-mod', 'CT'); await h.sleep(600);
        await h.type(p.locator('#si-image-desc'), 'CT CHEST WITH CONTRAST', 900); await h.sleep(500);
        // The app asks for confirmation (a browser dialog, which does not show in the recording); accept it.
        p.once('dialog', async d => { await h.sleep(900); await d.accept(); });
        await h.click(p.getByRole('button', { name: 'Send image' })); await p.locator('text=Stored').first().waitFor(); await h.sleep(800);
      }),
    S('sent', "The result confirms that one C T image was stored on the PACS, against that study's accession number.",
      async (p, h) => { await p.mouse.wheel(0, 600); await h.sleep(900); await h.moveTo(p.locator('text=Stored 1 CT image').first(), 1100); await h.sleep(1200); await h.moveTo(p.locator('td:has-text("ACC1001")').last(), 1000); await h.sleep(800); }),
    S('outro', "If a C-store fails while the C-echo passes, the usual suspects are a PACS that does not accept the storage class, or one that does not know your A E Title. In the next videos, we will look at the tools that work on whole studies, starting with the Anonymizer. Thanks for watching.",
      async (p, h) => { await h.sleep(1500); }, { tail: 1.5 }),
  ],
};
