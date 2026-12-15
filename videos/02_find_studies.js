// Video 2: searching a PACS with C-FIND.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
module.exports = {
  slug: '02-find-studies-with-c-find',
  title: 'Dicommunication: search a PACS with C-FIND',
  scenes: [
    S('intro', "In the first video, we proved that a PACS answers a C-echo. But a C-echo only tells you that the node is listening. It does not tell you that it can search its archive. For that, we use a C-find.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open D I M S E, and choose C-find. Select the node, and click Run C-find.",
      async (p, h) => {
        await h.click(link(p, 'DIMSE')); await h.sleep(500);
        await h.click(link(p, 'C-FIND')); await h.sleep(600);
        await h.pick('tool-remote', 'Main PACS');
        await h.click(p.getByRole('button', { name: 'Run C-FIND' })); await p.locator('text=Returned / stored records').waitFor();
      }),
    S('result', "A pass means the node accepted a Study Root query, and answered it. Here it returned eight studies. Note that an empty result would still count as a pass, because the query itself worked. There was simply nothing to match.",
      async (p, h) => { await h.moveTo(p.locator('text=Study Root C-FIND returned 8 studies').first(), 1000); await h.sleep(2500); await h.moveTo(p.locator('td:has-text("DOE^JANE")').first(), 1200); await h.glide(1000, 560, 1800); }),
    S('adv', "This page is a quick check. To really search an archive, open Dicomtag Analytics.",
      async (p, h) => { await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1500); }),
    S('form', "Choose the node. The study date is required, so we enter a range that covers December. The format is year, month, day, then a dash, then the end date.",
      async (p, h) => { await h.type(p.locator('input[name=key_StudyDate]'), '20261201-20261231', 900); await h.sleep(800); }),
    S('modality', "Then we narrow it down with the Modalities in Study field. We only want C T. Click Run query.",
      async (p, h) => { await h.type(p.locator('input[name=key_ModalitiesInStudy]'), 'CT', 900); await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=Returned records').waitFor(); }),
    S('res1', "Three C T studies come back. The PACS did the filtering, and only the matching studies were returned.",
      async (p, h) => { await h.moveTo(p.locator('text=Returned records').first(), 900); await h.sleep(1500); await h.moveTo(p.locator('td:has-text("CT HEAD")').first(), 1100); await h.sleep(1500); }),
    S('names', "Click Edit query to refine the search. Under More filters, you can match on the patient name, and wildcards work. A star matches any characters. So D star finds every name that starts with D.",
      async (p, h) => {
        await h.click(p.getByRole('button', { name: /Edit query/ }).or(p.getByRole('link', { name: /Edit query/ })).first()); await h.sleep(900);
        const pn = p.locator('input[name=key_PatientName]');
        if (!(await pn.isVisible())) { await h.click(p.locator('text=More filters').first()); await h.sleep(600); }
        await h.type(pn, 'D*', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=Returned records').waitFor();
      }),
    S('res2', "Two studies match: Doe, and De Vries. Both are C T, and both names start with D.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("DOE^JANE")').first(), 1000); await h.sleep(1200); await h.moveTo(p.locator('td:has-text("DE VRIES^PIETER")').first(), 900); await h.sleep(1200); }),
    S('save', "If you run the same search often, save it. Give it a name, and it appears in the sidebar under Saved queries. You can also export the results.",
      async (p, h) => {
        await h.click(p.locator('text=Save this query').first()); await h.sleep(500);
        await h.type(p.locator('input[placeholder*="Lab PACS"]'), 'CT studies, names starting with D', 900);
        await h.click(p.getByRole('button', { name: 'Save query', exact: true })); await h.sleep(1200);
        await h.moveTo(p.getByRole('button', { name: /Export/ }).first(), 900); await h.sleep(800);
      }),
    S('outro', "One last tip. If the C-echo passes but the C-find fails, the network is fine. Check that the PACS allows your A E Title to query, and that it accepts the Study Root query class. In the next video, we send images with C-store. Thanks for watching.",
      async (p, h) => { await h.moveTo(p.locator('text=Saved queries').first(), 1100); await h.sleep(1500); }, { tail: 1.5 }),
  ],
};
