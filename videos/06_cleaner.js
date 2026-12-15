// Video 6: black out burned-in patient text in the pixels.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const radio = (p, text) => p.locator('label.find-level-tab', { hasText: text }).first();
const findStudy = async (p, h) => {
  await h.click(p.locator('#query-date'), 800, 0.08); await p.keyboard.type('12042026', { delay: 130 }); await h.sleep(400);
  await h.click(p.getByRole('button', { name: 'Find studies' })); await p.locator('input[name=study_uid]').first().waitFor({ state: 'attached' });
};
module.exports = {
  slug: '06-black-out-burned-in-text',
  title: 'Dicommunication: black out burned-in patient text with the Cleaner',
  scenes: [
    S('intro', "Some images carry patient details inside the picture itself. Ultrasound and X-ray systems often burn the name and the patient I D into the pixels. Removing the tags does not remove that text. The Dicom Cleaner blacks it out.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('find', "Open Dicom Cleaner. It works like the Anonymizer. Choose the PACS, enter a study date, and click Find studies.",
      async (p, h) => { await h.click(link(p, 'Dicom Cleaner')); await h.sleep(800); await findStudy(p, h); }),
    S('pick', "Tick the study. This one is a chest X-ray. You can retrieve the whole study, or a single series, or a single image.",
      async (p, h) => {
        await h.click(p.locator('input[name=study_uid]').last()); await h.sleep(600);
        await h.moveTo(radio(p, 'Series'), 900); await h.moveTo(radio(p, 'Image'), 700); await h.sleep(500);
      }),
    S('region', "Step three is the region to redact. By default, it is a band one hundred pixels high across the top, where modalities usually burn in their text. But you do not have to guess. Open Pick the region on an image, and load an image from the study.",
      async (p, h) => {
        await h.moveTo(p.locator('#cleaner-region-height'), 1000); await h.sleep(1800);
        await h.click(p.locator('summary', { hasText: 'Pick the region' })); await h.sleep(600);
        await h.click(p.getByRole('button', { name: 'Browse images in first checked study' })); await p.locator('[data-cleaner-preview-select]').waitFor(); await h.sleep(900);
        await h.click(p.getByRole('button', { name: 'Load image' })); await p.locator('#cleaner-preview-canvas-wrap canvas').first().waitFor(); await h.sleep(1200);
      }),
    S('drag', "Here is the image. The name, the patient I D, and the date of birth are part of the picture. Drag a rectangle over the text, and the fields above follow.",
      async (p, h) => {
        const c = p.locator('#cleaner-preview-canvas-wrap canvas').first(); await c.scrollIntoViewIfNeeded(); await h.sleep(1500);
        const b = await c.boundingBox();
        await h.glide(b.x + 4, b.y + 4, 900); await h.sleep(300); await p.mouse.down();
        await h.glide(b.x + b.width - 6, b.y + b.height * 0.2, 1400); await p.mouse.up(); await h.sleep(1500);
        await p.mouse.wheel(0, -450); await h.sleep(900);
        await h.moveTo(p.locator('#cleaner-region-height'), 900); await h.sleep(1200);
      }),
    S('sendback', "Step four decides how the cleaned images go back. With New U I D, they are stored next to the originals, so the PACS always accepts them. Same U I D asks the PACS to replace the original, and what happens then depends on the PACS. You can also send them to a different node.",
      async (p, h) => {
        await h.moveTo(radio(p, 'New UID'), 1000); await h.sleep(3500);
        await h.moveTo(radio(p, 'Same UID'), 800); await h.sleep(3500);
        await h.moveTo(p.locator('#cleaner-destination'), 900); await h.sleep(800);
      }),
    S('run', "Click Clean selected, and confirm. The app warns you that this changes pixel data on real images.",
      async (p, h) => {
        p.once('dialog', async d => { await h.sleep(1300); await d.accept(); });
        await h.click(p.locator('button[name=action][value=run]')); await p.locator('text=Redacted and sent').first().waitFor(); await h.sleep(600);
      }),
    S('details', "Open Show details. After the retrieve, the Cleaner redacts the region. Then it re-reads every cleaned image, and checks that the region really is blacked out. Only then does it send them, and finally it reads back from the PACS, to check that all the images are stored.",
      async (p, h) => {
        await h.click(p.locator('text=Show details').first()); await h.sleep(800);
        for (const t of ['Redact', 'Verify', 'C-STORE', 'Read back']) { await h.moveTo(p.locator('.steps li', { hasText: t }).first(), 900); await h.sleep(1500); }
      }),
    S('originals', "One important note. The original images, with the text still in them, stay on the PACS. The cleaned copies are stored next to them. If the originals must not remain, remove them on the PACS.",
      async (p, h) => { await h.moveTo(p.locator('.steps li', { hasText: 'Originals' }).first(), 1000); await h.sleep(3500); }),
    S('proof', "Let's look at the result. Find the study again, and browse its images. There are now eight. Load one of the new ones.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Cleaner')); await h.sleep(700); await findStudy(p, h);
        await h.click(p.locator('input[name=study_uid]').last()); await h.sleep(400);
        await h.click(p.locator('summary', { hasText: 'Pick the region' })); await h.sleep(400);
        await h.click(p.getByRole('button', { name: 'Browse images in first checked study' })); await p.locator('[data-cleaner-preview-select]').waitFor(); await h.sleep(1200);
        await h.moveTo(p.locator('[data-cleaner-preview-select]'), 900); await h.sleep(500);
        const sel = p.locator('[data-cleaner-preview-select]'); const n = await sel.locator('option').count();
        await sel.selectOption({ index: n - 1 }); await h.sleep(800);
        await h.click(p.getByRole('button', { name: 'Load image' })); await p.locator('#cleaner-preview-canvas-wrap canvas').first().waitFor(); await h.sleep(1500);
      }),
    S('after', "The text is gone. The top of the picture is now a solid black band, and the rest of the image is untouched.",
      async (p, h) => { const c = p.locator('#cleaner-preview-canvas-wrap canvas').first(); await c.scrollIntoViewIfNeeded(); await h.sleep(800); const b = await c.boundingBox(); await h.glide(b.x + b.width * 0.5, b.y + 40, 1200); await h.sleep(1200); await h.glide(b.x + b.width * 0.5, b.y + b.height * 0.6, 1400); await h.sleep(800); }),
    S('outro', "Always check cleaned images by eye. Remember that the Cleaner removes one rectangle of pixels. It does not touch the DICOM tags. For those, use the Anonymizer. In the next video, we look at Dicom Send. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
