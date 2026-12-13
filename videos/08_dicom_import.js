// Video 8: import studies from a folder, CD or ZIP with Dicom Import.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const FOLDER = process.env.IMPORT_DIR || '/tmp/claude-0/s/436087868667/scratchpad/cd_export';
module.exports = {
  slug: '08-import-a-cd-or-folder-with-dicom-import',
  title: 'Dicommunication: import a CD or folder with Dicom Import',
  scenes: [
    S('intro', "A patient arrives with a C D from another hospital. Or a colleague sends a zip file of images. Dicom Import reads the folder or archive, lets you correct the details, and sends the images to your P A C S. The files on disk are never changed.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open Dicom Import. Type the path of the folder, a zip file, or a seven-zip file. Or use the Folder and Archive buttons to browse. A folder can hold a D I C O M D I R, loose files, and sub-folders, all at once. Then click Scan.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Import')); await h.sleep(900);
        await h.moveTo(p.locator('[data-import-browse]').first(), 1000); await h.sleep(1500);
        await h.type(p.locator('#import-folder-input'), FOLDER, 700); await h.sleep(500);
        await h.click(p.getByRole('button', { name: 'Scan', exact: true }));
        await p.locator('text=What was found').first().waitFor(); await h.sleep(800);
      }),
    S('found', "The scan shows what is in the folder. One patient, one study, two series, and eight images. This is an M R knee from another hospital, so the patient I D is not one of ours.",
      async (p, h) => {
        await h.moveTo(p.locator('.import-totals').first(), 1000); await h.sleep(1500);
        await h.moveTo(p.locator('table.import-table td').first(), 1000); await h.sleep(1500);
        await h.click(p.locator('table.import-table summary').first()); await h.sleep(2500);
      }),
    S('change', "Under Change patient details, replace the external patient I D with the one used in your hospital. Only the fields you change are written, and only while the images are sent.",
      async (p, h) => {
        await h.click(p.locator('summary:has-text("Change patient details")')); await h.sleep(700);
        const f = p.locator('#imp-p0_patient_id');
        await h.click(f); await f.fill(''); await h.type(f, 'PT0100', 900); await h.sleep(800);
      }),
    S('check', "Click Check changes first. It reports what will change, and nothing is sent yet.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Check changes' }));
        await p.locator('text=Nothing has been sent').first().waitFor(); await h.sleep(500);
        await h.moveTo(p.locator('.flash.ok').first(), 900); await h.sleep(1800);
      }),
    S('options', "Choose the destination. The new U I Ds option gives every study, series and image a new identity. Use it when the P A C S may already hold these images, and they must not merge or overwrite. We leave it off.",
      async (p, h) => {
        await h.moveTo(p.locator('#imp-remote'), 1000); await h.sleep(1500);
        await h.moveTo(p.locator('#imp-newuids'), 1000); await h.sleep(3000);
      }),
    S('send', "Click Send to the P A C S.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: 'Send to the PACS' }));
        await p.locator('text=were stored').first().waitFor({ timeout: 20000 }); await h.sleep(600);
      }),
    S('result', "All eight images were stored, and one detail change was applied.",
      async (p, h) => { await h.moveTo(p.locator('.import-totals').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('.flash.ok').first(), 900); await h.sleep(1000); }),
    S('verify', "Let's confirm it on the P A C S. In Dicomtag Analytics, query the Main P A C S for the study date.",
      async (p, h) => {
        await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1000);
        await h.pick('find-remote', 'Main PACS');
        await h.type(p.locator('input[name=key_StudyDate]'), '20261210', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=VISSER').first().waitFor(); await h.sleep(800);
      }),
    S('found2', "There it is. The M R knee for Lieke Visser, now stored under our own patient I D.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("VISSER^LIEKE")').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("PT0100")').first(), 1000); await h.sleep(1500); }),
    S('outro', "That is Dicom Import. A folder, a C D, or an archive in, corrected details, and the images on your P A C S. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
