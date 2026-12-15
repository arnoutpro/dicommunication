// Video 7: copy studies from one archive to another with Dicom Send.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const queryArchive = async (p, h) => {
  await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1000);
  await h.pick('find-remote', 'Archive');
  await h.type(p.locator('input[name=key_StudyDate]'), '20261201-20261231', 900);
  await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=Returned records').or(p.locator('text=returned 0')).first().waitFor();
};
module.exports = {
  slug: '07-copy-studies-with-dicom-send',
  title: 'Dicommunication: copy studies between archives with Dicom Send',
  scenes: [
    S('intro', "Sometimes a study has to be in two places. A copy for another archive, a study that was sent to the wrong node, or a migration to a new system. Dicom Send copies selected studies from one archive to another, with their original U I Ds.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('before', "First, let's see what the destination holds. In Dicomtag Analytics, query the archive for December. It is empty.",
      async (p, h) => { await queryArchive(p, h); await h.sleep(1500); await h.glide(1000, 500, 1200); await h.sleep(800); }),
    S('open', "Now open Dicom Send. Under Send from, choose the archive that holds the studies. Under Send to, choose the destination.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Send')); await h.sleep(900);
        await h.moveTo(p.locator('#query-remote').locator('xpath=..').locator('button').first(), 900); await h.sleep(900);
        await h.pick('send-destination', 'Archive');
      }),
    S('warning', "Notice the warning. The receiving archive must know this workstation's A E Title, with its address and port, and be allowed to store. Otherwise it rejects the association, and the send fails. That is a common reason for a failed send.",
      async (p, h) => { await h.moveTo(p.locator('text=The receiving archive must know this AE').first(), 1100); await h.sleep(4000); await h.glide(1000, 420, 1000); }),
    S('find', "Step two is the same query form as Dicomtag Analytics, at Study level. Enter a study date range, and click Find studies.",
      async (p, h) => {
        await h.type(p.locator('input[name=key_StudyDate]'), '20261203-20261208', 900); await h.sleep(500);
        await h.click(p.getByRole('button', { name: 'Find studies' })); await p.locator('input[name=study_uid]').first().waitFor({ state: 'attached' }); await h.sleep(800);
      }),
    S('choose', "Tick the studies you want to send. Here, the C T chest for Jane Doe, and the chest X-ray for Alex Smith.",
      async (p, h) => {
        await h.click(p.locator('input[name=study_uid]').nth(0)); await h.sleep(900);
        await h.click(p.locator('input[name=study_uid]').nth(2)); await h.sleep(900);
      }),
    S('send', "Click Send selected, and confirm. The studies are put on the destination, so the app asks first.",
      async (p, h) => {
        p.once('dialog', async d => { await h.sleep(1300); await d.accept(); });
        await h.click(p.locator('button[name=action][value=run]')); await p.locator('text=Sent 12 instance').first().waitFor(); await h.sleep(600);
      }),
    S('result', "Twelve images were retrieved from the Main PACS, and stored on the archive. Every image is listed, with its status.",
      async (p, h) => { await h.moveTo(p.locator('text=Sent 12 instance').first(), 1000); await h.sleep(2000); await h.moveTo(p.locator('td:has-text("sent")').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("sent")').last(), 1100); await h.sleep(800); }),
    S('after', "Let's check the destination again. This time, the archive holds both studies.",
      async (p, h) => { await queryArchive(p, h); await h.sleep(800); }),
    S('found', "Jane Doe's C T, and Alex Smith's X-ray, are now on the archive.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("DOE^JANE")').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("SMITH^ALEX")').first(), 900); await h.sleep(1200); }),
    S('outro', "The studies keep their original U I Ds, so the copy on the archive is the same study as the original. Both archives only need to be reachable from this workstation. In the next video, we look at Dicom Import. Thanks for watching.",
      async (p, h) => { await h.sleep(1000); }, { tail: 1.5 }),
  ],
};
