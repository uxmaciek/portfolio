const { chromium } = require('playwright');
(async () => {
  const [,, svg, out, w, h, dpr] = process.argv;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(dpr || 1) });
  await p.goto('file://' + svg, { waitUntil: 'load', timeout: 120000 });
  await p.waitForTimeout(1500);
  await p.screenshot({ path: out, fullPage: false, clip: {x:0,y:0,width:+w,height:+h} });
  await b.close();
})();
