// Video 0: what Dicommunication is, and a tour of it.
const B = (p, path) => p.goto(process.env.BASE + path);
const link = (p, name) => p.getByRole('link', { name, exact: true }).first();
const S = (id, say, run, extra = {}) => ({ id, say, run, ...extra });
module.exports = {
  slug: '00-introduction',
  title: 'Dicommunication: an introduction',
  scenes: [
    S('hook', "Imagine it is Monday morning. A new C T scanner cannot send its images to the archive, the radiologists are waiting, and nobody can say whether the problem is the network, the settings, or the PACS. This is exactly the kind of problem Dicommunication is built for.",
      async (p, h) => { await B(p, '/'); await h.sleep(2500); await h.glide(900, 330, 1500); }),
    S('what', "Dicommunication is a free toolkit for PACS administrators, imaging I T, and biomedical engineers. It runs in your browser, on Windows, on macOS, or in Docker. It tests DICOM connections, and it works on studies, without any scripting.",
      async (p, h) => { await h.moveTo(p.getByRole('link', { name: 'Dicommunication' }).first(), 900); await h.glide(1500, 300, 1400); await h.sleep(800); }),
    S('dash', "This is the dashboard. It lists the nodes this workstation talks to: your PACS, archives, and modalities. It also shows this workstation's own A E Title, which is how the other nodes see you, whether Node health is switched on, and how many routing rules are running.",
      async (p, h) => {
        for (const t of ['Remote nodes', 'This workstation', 'Node health', 'Dicom Router']) {
          await h.moveTo(p.locator('main').getByText(t, { exact: true }).first(), 1000); await h.sleep(2200);
        }
      }),
    S('nodes', "Further down, every node has a status, and shortcuts to test it with a ping, a C-echo, or the full testbench. Three of our four nodes are answering. The old M R I is down.",
      async (p, h) => { await p.mouse.wheel(0, 500); await h.sleep(900); await h.moveTo(p.locator('table').getByText('Main PACS', { exact: true }).first(), 1000); await h.sleep(1500); await h.moveTo(p.locator('table').getByText('Old MRI', { exact: true }).first(), 1100); await h.sleep(1500); }),
    S('dimse', "The tools are grouped into tabs, which you pick at the top of the sidebar. D I M S E holds the DICOM network tools: Network ping, C-echo, DICOM web checks, C-find, C-store, and more.",
      async (p, h) => {
        await p.mouse.wheel(0, -1000);
        await h.click(link(p, 'DIMSE')); await h.sleep(800);
        for (const t of ['Network PING', 'C-ECHO', 'DICOMweb checks', 'C-FIND', 'C-STORE']) { await h.moveTo(link(p, t), 700); await h.sleep(900); }
      }),
    S('board', "The C-echo board checks every node in one go. One click, and you can see which nodes answer, and how fast.",
      async (p, h) => {
        await h.click(p.getByRole('link', { name: 'Dicommunication' }).first()); await h.sleep(500);
        await h.click(link(p, 'C-ECHO board')); await h.sleep(700);
        await h.click(p.getByRole('button', { name: /C-ECHO all nodes/ })); await h.sleep(3500);
      }),
    S('analytics', "Dicomtag Analytics queries a PACS on any DICOM tag. Pick a node, choose the columns you want back, give it a study date range, and run the query.",
      async (p, h) => {
        await h.click(link(p, 'Dicomtag Analytics')); await h.sleep(1200);
        await h.type(p.locator('input[placeholder*="YYYYMMDD"]').first(), '20261201-20261231', 900);
        await h.click(p.getByRole('button', { name: 'Run query' })); await h.sleep(2500);
      }),
    S('results', "The results come back as a table. You can save the query for next time, export the results, or click a row to drill down to the series and images of that study.",
      async (p, h) => { await p.mouse.wheel(0, 450); await h.sleep(1500); await h.glide(900, 600, 1500); await h.glide(1200, 700, 1500); }),
    S('hl7', "The H L 7 tab sends test messages over M L L P, and analyses them. The fire tab inspects FHIR resources. So the same toolbox also covers the messages around your images.",
      async (p, h) => { await h.click(link(p, 'HL7')); await h.sleep(2800); await h.click(link(p, 'FHIR')); await h.sleep(2500); }),
    S('studies', "Then there are the tools that work on whole studies. Starting with the Anonymizer, which removes patient details in four different modes, before images are shared.",
      async (p, h) => { await h.click(link(p, 'Dicom Anonymizer')); await h.sleep(1500); }),
    S('router', "The Router moves new studies from one archive to another on a schedule, or forwards files as they land in a watched folder.",
      async (p, h) => { await h.click(link(p, 'Dicom Router')); await h.sleep(1500); }),
    S('send', "Dicom Send copies selected studies from one archive to another.",
      async (p, h) => { await h.click(link(p, 'Dicom Send')); await h.sleep(1200); }),
    S('cleaner', "The Cleaner blacks out burned-in text in the pixel data, and sends the result back.",
      async (p, h) => { await h.click(link(p, 'Dicom Cleaner')); await h.sleep(1200); }),
    S('import', "And Dicom Import loads a folder, a zip, or a seven-zip file of DICOM images into a PACS.",
      async (p, h) => { await h.click(link(p, 'Dicom Import')); await h.sleep(1200); }),
    S('health', "Node health keeps a history. It checks your nodes on a schedule, shows how quickly each one answers, and can raise an alert when a node stops responding.",
      async (p, h) => { await h.click(p.getByRole('link', { name: 'Dicommunication' }).first()); await h.sleep(500); await h.click(link(p, 'Node health')); await h.sleep(2500); await h.moveTo(p.locator('table').getByText('Old MRI', { exact: true }).first(), 1000); }),
    S('config', "Everything the tools share lives under Configuration: this workstation's A E Title, extra virtual A E Titles to impersonate a modality, the remote nodes, users, security, and the audit log.",
      async (p, h) => {
        await h.click(p.getByRole('link', { name: 'Configuration' }).first()); await h.sleep(1200);
        for (const t of ['Virtual AEs', 'Remote nodes', 'Users', 'Security', 'Audit log']) { await h.moveTo(link(p, t), 700); await h.sleep(900); }
      }),
    S('themes', "There is a built-in manual under Help, and a choice of themes, including a dark mode for those long shifts.",
      async (p, h) => {
        await h.moveTo(p.getByRole('link', { name: 'Help' }).first(), 900); await h.sleep(800);
        await h.click(p.locator('#theme-toggle')); await h.click(p.locator('.theme-menu-item', { hasText: 'Dark mode' }).first()); await h.sleep(2500);
      }),
    S('outro', "That was a quick tour. In the next videos, we will go through the tools step by step, starting with connecting your first PACS. Thanks for watching.",
      async (p, h) => { await B(p, '/'); await h.sleep(1000); await h.glide(1000, 500, 1500); }, { tail: 1.5 }),
  ],
};
