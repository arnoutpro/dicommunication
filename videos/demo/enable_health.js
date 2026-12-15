// Switches Node health on (used before recording the introduction video).
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const B='http://127.0.0.1:8080';
await p.goto(B+'/config/node-health');await p.locator('input[name=enabled]').evaluate(e=>e.click());await p.fill('input[name=interval_minutes]','1').catch(()=>{});await p.click('button:has-text("Save")');await p.waitForTimeout(1500);await b.close()})()
