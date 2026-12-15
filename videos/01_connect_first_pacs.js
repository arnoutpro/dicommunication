// Video 1: connect a first PACS and verify it with C-ECHO.
const B = (p, path) => p.goto(process.env.BASE + path);
module.exports = {
  slug: '01-connect-first-pacs',
  title: 'Dicommunication: connect your first PACS and verify it with C-ECHO',
  scenes: [
    { id: 'intro',
      say: "Welcome to Dicommunication, a toolkit for PACS administrators, imaging I T, and biomedical engineers. In this first video, we will connect to a PACS, and prove that the connection works, using a C-echo.",
      async run(p, h) { await B(p, '/'); await h.sleep(1500); await h.moveTo(p.getByRole('link', { name: 'DIMSE' }).first(), 900); await h.moveTo(p.getByRole('link', { name: 'Dicom Router' }).first(), 1200); } },
    { id: 'empty',
      say: "The dashboard is empty, because we have not yet told Dicommunication about any other DICOM node. Let's add one.",
      async run(p, h) { await h.moveTo(p.locator('text=No remote nodes yet'), 900); await h.click(p.getByRole('link', { name: 'Add a remote node' }).first()); await h.sleep(800); } },
    { id: 'fill',
      say: "Give the node a display name that your colleagues will recognise. Then enter its A E Title, its I P address, and the port it listens on for DICOM.",
      async run(p, h) {
        await h.type(p.locator('#name'), 'Main PACS');
        await h.type(p.locator('#ae_title'), 'ORTHANC');
        await h.type(p.locator('#host'), '127.0.0.1');
        await h.click(p.locator('#port')); await p.keyboard.press('Control+a'); await p.keyboard.type('4242', { delay: 90 });
        await h.sleep(500);
      } },
    { id: 'test',
      say: "Before saving, press Test connection. Dicommunication opens an association with the node, sends a C-echo, and checks which services it offers.",
      async run(p, h) { await h.click(p.getByRole('button', { name: 'Test connection' })); await p.locator('text=Reachable').first().waitFor(); await h.sleep(800); } },
    { id: 'report',
      say: "The association succeeded, and the node answers the C-echo. The amber lines are not errors. They just tell us that this small test server does not offer queries or retrieval. A full PACS would show those as green.",
      async run(p, h) { await p.mouse.wheel(0, 380); await h.sleep(1200); await h.moveTo(p.locator('text=The node answers Verification.'), 1000); await h.sleep(3500); await h.moveTo(p.locator('text=Study Root Query (C-FIND) is not accepted').first(), 1100); } },
    { id: 'save',
      say: "That is good enough for now. Click Add remote node to save it.",
      async run(p, h) { await p.mouse.wheel(0, -2000); await h.sleep(600); await h.click(p.getByRole('button', { name: 'Add remote node' })); await h.sleep(1200); } },
    { id: 'goecho',
      say: "Now let's run the C-echo properly. Open D I M S E, and choose C-echo.",
      async run(p, h) {
        await h.click(p.getByRole('link', { name: 'DIMSE' }).first());
        await h.sleep(500);
        await h.click(p.getByRole('link', { name: 'C-ECHO', exact: true }).first());
      } },
    { id: 'run',
      say: "Select the node we just added. The calling A E Title stays as this workstation. Then click Run C-echo.",
      async run(p, h) {
        await h.pick('tool-remote', 'Main PACS');
        await h.sleep(900);
        await h.click(p.getByRole('button', { name: 'Run C-ECHO' }));
        await h.sleep(1500);
      } },
    { id: 'result', tail: 1.5,
      say: "A successful C-echo means the network path, the A E Titles, and the port are all correct. It does not prove that the PACS will accept images, or answer queries. Those are separate services, and we will test them in the next videos. Thanks for watching.",
      async run(p, h) { await h.sleep(800); await h.glide(1100, 560, 900); } },
  ],
};
