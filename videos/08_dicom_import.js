// Video 8: import a CD or folder with Dicom Import, and attach the study to a worklist order (v0.23.0).
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const FOLDER = process.env.IMPORT_DIR || '/tmp/claude-0/s/436087868667/scratchpad/cd_export';
module.exports = {
  slug: '08-import-a-cd-or-folder-with-dicom-import',
  title: 'Dicommunication: import a CD or folder with Dicom Import, and attach it to an order',
  scenes: [
    S('intro', "A patient arrives with a C D from another hospital. Your department already has an order for this patient. Dicom Import reads the folder, a zip file or the C D, and sends the images to your P A C S. And since version zero point twenty-three, it can attach the study to a worklist order, so the P A C S files it under the right patient and accession number.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('order', "First, the order. In the local worklist, we add the examination that was requested. The patient's name and I D, birth date, accession number, the procedure, and the modality.",
      async (p, h) => {
        await p.goto(process.env.BASE + '/worklist'); await h.sleep(900);
        await h.type(p.locator('#we-name'), 'VISSER^LIEKE', 600);
        await h.type(p.locator('#we-pid'), 'PT0100', 700);
        await h.click(p.locator('#we-birth'), 600, 0.08); await p.locator('#we-birth').fill('1985-06-23'); await h.sleep(400);
        await p.locator('#we-sex').selectOption('F'); await h.moveTo(p.locator('#we-sex'), 700); await h.sleep(300);
        await h.type(p.locator('#we-acc'), 'ACC9001', 700);
        await h.type(p.locator('#we-proc'), 'MR KNEE RIGHT', 600);
        await h.click(p.locator('#we-mod')); await p.keyboard.press('Control+a'); await p.keyboard.type('MR', { delay: 120 });
        await h.click(p.getByRole('button', { name: 'Add to local worklist' }));
        await p.waitForURL(/saved=entry/); await h.sleep(1500);
      }),
    S('open', "Now open Dicom Import. Type the path of the folder, a zip file, or a seven-zip file, and click Scan.",
      async (p, h) => {
        await p.evaluate(() => window.scrollTo(0, 0));
        await h.click(link(p, 'Dicom Import')); await h.sleep(900);
        await h.type(p.locator('#import-folder-input'), FOLDER, 650); await h.sleep(500);
        await h.click(p.getByRole('button', { name: 'Scan', exact: true }));
        await p.locator('text=What was found').first().waitFor(); await h.sleep(800);
      }),
    S('found', "The scan finds one study, an M R knee, with eight images. But it carries the other hospital's patient I D, and its own accession number.",
      async (p, h) => {
        await h.moveTo(p.locator('.import-totals').first(), 1000); await h.sleep(1200);
        await h.moveTo(p.locator('table.import-table td').first(), 1000); await h.sleep(2500);
      }),
    S('attach', "Open Attach to a worklist order. Choose the worklist to search. This workstation's worklist, or a remote node that provides one.",
      async (p, h) => {
        await h.click(p.locator('summary:has-text("Attach to a worklist order")')); await h.sleep(700);
        await h.moveTo(p.locator('#imp-q-source-0'), 1000); await h.sleep(2500);
      }),
    S('search', "The patient I D is the external one, so it will not match. Clear it, and search by name instead. Then click Find orders.",
      async (p, h) => {
        const pid = p.locator('#imp-q-pid-0');
        await h.click(pid); await p.keyboard.press('Control+a'); await p.keyboard.press('Delete'); await h.sleep(500);
        await h.type(p.locator('#imp-q-name-0'), 'VISSER*', 800); await h.sleep(300);
        await h.click(p.getByRole('button', { name: 'Find orders' }));
        await p.locator('input[name=s0_order]').nth(1).waitFor(); await h.sleep(800);
      }),
    S('pick', "There is the order. Select it. The images will now carry the order's patient, accession number, and study U I D. The app warns that the patient I D differs from the one in the images, so you can check that it really is the same person.",
      async (p, h) => {
        await h.click(p.locator('input[name=s0_order]').nth(1)); await h.sleep(1500);
        await h.moveTo(p.locator('.import-warning').first(), 1000); await h.sleep(3500);
      }),
    S('check', "Click Check changes. It lists what will change, and sends nothing.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Check changes' }));
        await p.locator('text=Nothing has been sent').first().waitFor(); await h.sleep(500);
        await h.moveTo(p.locator('.flash.ok').first(), 900); await h.sleep(1800);
      }),
    S('options', "Choose the destination. With New U I Ds on, the series and images get new identities, but the study keeps the U I D of the order. We leave it off.",
      async (p, h) => {
        await h.moveTo(p.locator('#imp-remote'), 1000); await h.sleep(1500);
        await h.moveTo(p.locator('#imp-newuids'), 1000); await h.sleep(2500);
      }),
    S('send', "Click Send to the P A C S.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Send to the PACS' }));
        await p.locator('text=were stored').first().waitFor({ timeout: 20000 }); await h.sleep(600);
      }),
    S('result', "All eight images were stored, and the study was attached to the worklist order.",
      async (p, h) => { await h.moveTo(p.locator('.import-totals').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('.flash.ok').first(), 900); await h.sleep(1000); }),
    S('verify', "Let's confirm it on the P A C S. In Dicomtag Analytics, query the Main P A C S for the study date.",
      async (p, h) => {
        await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1000);
        await h.pick('find-remote', 'Main PACS');
        await h.type(p.locator('input[name=key_StudyDate]'), '20261210', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=VISSER').first().waitFor(); await h.sleep(800);
      }),
    S('found2', "The study is there, under our own patient I D, and with the accession number of the order.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("PT0100")').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("ACC9001")').first(), 1000); await h.sleep(1500); }),
    S('outro', "That is Dicom Import. A folder, a C D, or an archive in, attached to its order, and the images on your P A C S. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
