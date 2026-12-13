// Video 5: automate moving studies with the Router.
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
const ruleLink = p => p.locator('main a', { hasText: 'CT studies to the archive' }).first();
let ruleUrl = '';
module.exports = {
  slug: '05-automate-with-the-router',
  title: 'Dicommunication: automate moving studies with the Router',
  scenes: [
    S('intro', "Imagine that every morning, someone copies the new C T studies from the main PACS to the archive. It works, until that person is on holiday. The Router does this on a schedule, so nobody has to remember.",
      async (p, h) => { await p.goto(process.env.BASE + '/'); await h.sleep(2500); await h.glide(900, 400, 1500); }),
    S('open', "Open Dicom Router. There are no rules yet. A rule is either a query rule, which asks a PACS for new studies, or a folder rule, which watches a folder for files.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Router')); await h.sleep(900);
        await h.click(p.locator('#rule-kind').locator('xpath=..').locator('button').first()); await h.sleep(2800);
        await h.click(p.locator('#rule-kind').locator('xpath=..').locator('.theme-menu-item', { hasText: /^Query a PACS/ })); await h.sleep(500);
      }),
    S('fill', "Let's build a query rule. Give it a name, and choose the source PACS. We only want C T, from the last fourteen days.",
      async (p, h) => {
        await h.type(p.locator('#rule-name'), 'CT studies to the archive', 900);
        await h.pick('rule-source', 'Main PACS');
        await h.type(p.locator('#rule-modality'), 'CT', 700);
        await h.pick('rule-date-scope', 'Last N days');
        await h.click(p.locator('#rule-days')); await p.keyboard.press('Control+a'); await p.keyboard.type('14', { delay: 120 }); await h.sleep(500);
      }),
    S('schedule', "Under Schedule, choose how often the rule runs. Either every so many minutes, or at fixed times of the day. We keep the default of fifteen minutes.",
      async (p, h) => {
        await h.click(p.locator('summary', { hasText: 'Schedule' })); await h.sleep(900);
        await h.pick('rule-mode', 'Time(s) of day'); await h.sleep(1800);
        await h.pick('rule-mode', 'Every N minutes'); await h.sleep(800);
      }),
    S('forward', "To move the studies on, open Forwarding, and tick the destination. For every new study, the Router retrieves the images from the source, and stores them on the destination. Leave it empty, and the rule only keeps track of new studies.",
      async (p, h) => {
        await h.click(p.locator('summary', { hasText: 'Forwarding' })); await h.sleep(900);
        await h.click(p.locator('label:has(input[name=destination_remote_ids])').nth(1)); await h.sleep(1500);
      }),
    S('save', "Click Add route rule.",
      async (p, h) => { await h.click(p.getByRole('button', { name: 'Add route rule' })); await p.locator('text=Saved.').first().waitFor(); await h.sleep(1200); await h.moveTo(p.locator('text=Active').first(), 900); }),
    S('history', "The rule was due straight away, so it has already run. Open the rule to see its history. Three studies matched, all three were new, and all three were forwarded.",
      async (p, h) => {
        await h.click(ruleLink(p)); await p.waitForURL(/\/runs/); ruleUrl = p.url();
        for (let i = 0; i < 20 && !(await p.locator('text=Forwarded: 3').count()); i++) { await h.sleep(2000); await p.reload(); }
        await h.moveTo(p.locator('text=3 matched').first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('text=Forwarded: 3').first(), 900); await h.sleep(800);
      }),
    S('again', "Click Run now to run it again. This time the same three studies match, but none are new, because the Router remembers what it has already handled.",
      async (p, h) => {
        await h.click(p.getByRole('link', { name: 'Run now' }).or(p.getByRole('button', { name: 'Run now' })).first()); await h.sleep(3500);
        await p.goto(ruleUrl); await p.locator('text=0 new').first().waitFor();
        await h.moveTo(p.locator('text=0 new').first(), 900); await h.sleep(1500);
      }),
    S('verify', "To confirm that the archive really received them, query it. In Dicomtag Analytics, choose the archive, enter a date range, and run the query.",
      async (p, h) => {
        await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1000);
        await h.pick('find-remote', 'Archive');
        await h.type(p.locator('input[name=key_StudyDate]'), '20261201-20261231', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await p.locator('text=Returned records').waitFor();
      }),
    S('found', "Three C T studies are now in the archive. The rule did that by itself.",
      async (p, h) => { await h.moveTo(p.locator('td:has-text("DOE^JANE")').first(), 1000); await h.sleep(1200); await h.moveTo(p.locator('td:has-text("DE VRIES^PIETER")').first(), 900); await h.sleep(1000); await h.moveTo(p.locator('td:has-text("TEST^ANON")').first(), 900); await h.sleep(800); }),
    S('folder', "The Router can also watch a folder. A folder rule picks up new P D Fs, or DICOM files, including study folders, zip files, and seven-zip files, and sends them to a PACS.",
      async (p, h) => {
        await h.click(link(p, 'Dicom Router')); await h.sleep(800);
        await h.click(p.getByRole('link', { name: 'Add route rule' })); await h.sleep(900);
        await h.pick('rule-kind', 'Watch a folder for DICOM files'); await h.sleep(2500);
      }),
    S('dash', "Back in the Router, the Status dashboard shows a card for each rule: when it last checked, how many studies matched, and a chart of exams per day.",
      async (p, h) => {
        await p.goto(process.env.BASE + '/router'); await h.sleep(600);
        await p.evaluate(() => document.querySelectorAll('a[href$="/lite"]').forEach(a => a.removeAttribute('target')));  // open in this tab so the recording follows
        await h.click(p.getByRole('link', { name: 'Status dashboard' })); await p.waitForURL(/\/lite/); await h.sleep(1500);
        await h.click(p.getByText('14 days', { exact: true })); await h.sleep(2500);
        await h.moveTo(p.locator('text=Exams per day').first(), 1000); await h.sleep(1500);
      }),
    S('outro', "That is the Router. Set a rule up once, and let it work. You can pause or stop a rule at any time. In the next video, we look at the Cleaner. Thanks for watching.",
      async (p, h) => { await h.glide(900, 500, 1500); await h.sleep(800); }, { tail: 1.5 }),
  ],
};
