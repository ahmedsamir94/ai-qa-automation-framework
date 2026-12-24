// Press Tab until this element has the focus, the way a person without a mouse gets there.
export async function tabTo(page, target) {
  // Safari on a Mac moves to buttons with Option and Tab.
  const browser = page.context().browser().browserType().name();
  const key = browser === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab';
  for (let press = 0; press < 120; press++) {
    await page.keyboard.press(key);
    if (await target.evaluate((node) => node === document.activeElement)) return;
  }
  throw new Error(`The keyboard never reached ${target}`);
}
