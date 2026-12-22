import puppeteer from 'puppeteer-core'

const b = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox'],
  defaultViewport: { width: 1280, height: 800 },
})
const p = await b.newPage()
p.setDefaultTimeout(90000)
await p.goto('https://flowfair.onrender.com', { waitUntil: 'networkidle2' })
const click = async (t) => {
  const ok = await p.evaluate((t) => {
    const el = [...document.querySelectorAll('button')].find(
      (n) => (n.innerText || '').toLowerCase().includes(t.toLowerCase()) && !n.disabled,
    )
    if (!el) return false
    el.click()
    return true
  }, t)
  console.log('click', t, ok)
  await new Promise((r) => setTimeout(r, 2500))
}
await click('Open the farmer app')
console.log('--- TEXT AFTER FARMER ---')
console.log((await p.evaluate(() => document.body.innerText)).slice(0, 1200))
console.log('--- BUTTONS ---')
console.log(await p.evaluate(() => [...document.querySelectorAll('button')].map((b) => `${b.innerText.replace(/\n/g, ' ')}|${b.disabled}`)))
await b.close()
