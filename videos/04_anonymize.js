// Video 4: anonymize a study straight from the PACS.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const radio = (p, text) => p.locator('label.find-level-tab', { hasText: text }).first();
module.exports = {
  slug: '04-anonymize-a-study',
  title: 'Dicommunication: anonymize a study straight from the PACS',
  scenes: [
    S('intro', "Sometimes images have to leave the hospital: for a vendor support case, for research, or for a teaching file. Before they do, the patient details must go. The Dicom Anonymizer does this straight from the PACS, in a few clicks.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('find', "Open Dicom Anonymizer. Choose the PACS, and enter a study date. Here we use the fifth of December. Then click Find studies.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Anonymizer')); await h.sleep(800);
        await h.click(p.locator('#query-date'), 800, 0.08); await p.keyboard.type('12052026', { delay: 130 }); await h.sleep(500);
        await h.click(p.getByRole('button', { name: 'Find studies' })); await p.locator('input[name=study_uid]').first().waitFor({ state: 'attached' });
      }),
    S('pick', "Two studies were found. Tick the one you want: the C T head. Under Show series, you can see that it holds two series. You can anonymize the whole study, or go down to single series or images.",
      async (p, h) => {
        await h.click(p.locator('input[name=study_uid][value$=".5"]')); await h.sleep(500);
        await h.click(p.locator('text=Show series').nth(1)); await h.sleep(2500);
        await h.moveTo(radio(p, 'Series'), 900); await h.moveTo(radio(p, 'Image'), 700); await h.sleep(500);
      }),
    S('modes', "Then choose how. Nuke keeps only what a viewer needs to open the image, and drops every other tag. Fuzz keeps every tag, but scrambles names, dates, and I Ds. Remove patient information changes only the patient tags. And Custom lets you decide, tag by tag.",
      async (p, h) => {
        await h.moveTo(radio(p, 'Nuke all information'), 900); await h.sleep(2800);
        await h.click(radio(p, 'Fuzz all data')); await h.sleep(2800);
        await h.click(radio(p, 'Remove patient information')); await h.sleep(2200);
        await h.click(radio(p, 'Custom')); await h.sleep(2500);
        await h.click(radio(p, 'Nuke all information')); await h.sleep(600);
      }),
    S('export', "Finally, type the folder to write to. It is a folder on the computer where Dicommunication runs. You can also choose the folder layout, or write a zip file instead.",
      async (p, h) => {
        await h.type(p.locator('#anon-output'), '/srv/dicom/anonymized', 900); await h.sleep(600);
        await h.moveTo(radio(p, 'All files in one folder'), 900); await h.sleep(900);
        await h.moveTo(p.locator('#anon-archive').locator('xpath=..').locator('button').first(), 900); await h.sleep(900);
      }),
    S('run', "Click Anonymize selected. The app asks you to confirm, because this retrieves data from the PACS.",
      async (p, h) => {
        p.once('dialog', async d => { await h.sleep(1200); await d.accept(); });
        await h.click(p.locator('button[name=action][value=run]')); await p.locator('text=Anonymized and exported').first().waitFor(); await h.sleep(500);
      }),
    S('done', "Done. Eight images were retrieved with C-get, anonymized, and written to the folder. Open Show details to see each step.",
      async (p, h) => { await h.moveTo(p.locator('text=Anonymized and exported').first(), 1000); await h.sleep(2500); await h.click(p.locator('text=Show details').first()); await h.sleep(800); }),
    S('verify', "The last step is Verify. It re-reads the files that were written, and checks that none of them still holds the original patient name, I Ds, accession number, or U I Ds.",
      async (p, h) => { await h.moveTo(p.locator('.steps li', { hasText: 'Verify' }).first(), 1100); await h.sleep(3500); }),
    S('check', "To see for yourself, scan the folder with Dicom Import. There is no patient name, no patient I D, no accession number, and no study date.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Import')); await h.sleep(700);
        await h.type(p.locator('#import-folder-input'), '/srv/dicom/anonymized', 900);
        await h.click(p.getByRole('button', { name: 'Scan', exact: true })); await p.locator('text=What was found').waitFor(); await h.sleep(700);
        await h.moveTo(p.locator('text=(no name)').first(), 1100); await h.sleep(2500);
      }),
    S('outro', "Always check the result against your own organisation's privacy rules before you share anything. In the next video, we will automate work like this with the Router. Thanks for watching.",
      async (p, h) => { await h.glide(1100, 600, 1500); await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
