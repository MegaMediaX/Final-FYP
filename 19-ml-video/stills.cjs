// Renders the last frame of every caption into check/ for a layout review.
const path = require('path');
const {bundle} = require('@remotion/bundler');
const {selectComposition, renderStill, openBrowser} = require('@remotion/renderer');
(async () => {
  const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
  const browser = await openBrowser('chrome');
  const composition = await selectComposition({serveUrl, id: 'ML', puppeteerInstance: browser});
  const frames = composition.defaultProps.checkFrames;
  console.log('seconds', composition.durationInFrames / composition.fps, 'stills', frames.length);
  for (let i = 0; i < frames.length; i += 6) {
    await Promise.all(frames.slice(i, i + 6).map((frame, j) => renderStill({serveUrl, composition, frame, puppeteerInstance: browser,
      output: path.resolve(`check/s${String(i + j).padStart(2, '0')}.png`), scale: 0.5})));
  }
  await browser.close({silent: true});
})();
