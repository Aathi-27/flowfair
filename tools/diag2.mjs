import puppeteer from 'puppeteer-core'

const b = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox'],
  defaultViewport: { width: 1280, height: 800 },
})
const p = await b.newPage()
p.setDefaultTimeout(90000)
p.on('console', (m) => console.log('console:', m.type(), m.text().slice(0, 300)))
p.on('pageerror', (e) => console.log('pageerror:', String(e).slice(0, 400)))
p.on('requestfailed', (r) => console.log('reqfail:', r.url().slice(0, 120), r.failure()?.errorText))
await p.goto('https://flowfair.onrender.com', { waitUntil: 'networkidle2' })
await new Promise((r) => setTimeout(r, 1500))
const ok = await p.evaluate(() => {
  const el = [...document.querySelectorAll('button')].find((n) =>
    (n.innerText || '').toLowerCase().includes('open the farmer app'),
  )
  if (!el) return 'no button'
  el.click()
  return 'clicked'
})
console.log('click result:', ok)
await new Promise((r) => setTimeout(r, 6000))
console.log('storage:', await p.evaluate(() => JSON.stringify(localStorage)))
console.log('view text:', (await p.evaluate(() => document.body.innerText)).slice(0, 400).replace(/\n/g, ' | '))
await b.close()
