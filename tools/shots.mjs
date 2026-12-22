import puppeteer from 'puppeteer-core'
import fs from 'node:fs'

const OUT = process.argv[2] || '/tmp/shots'
const BASE = process.argv[3] || 'http://127.0.0.1:8000'
fs.mkdirSync(OUT, { recursive: true })

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function clickText(page, text, { tag = 'button', wait = 45000 } = {}) {
  await page.waitForFunction(
    (text, tag) =>
      [...document.querySelectorAll(tag)].some(
        (n) => (n.innerText || '').toLowerCase().includes(text.toLowerCase()) && !n.disabled,
      ),
    { timeout: wait, polling: 250 },
    text,
    tag,
  )
  const found = await page.evaluate(
    (text, tag) => {
      const nodes = [...document.querySelectorAll(tag)]
      const hit = nodes.find((n) => (n.innerText || '').toLowerCase().includes(text.toLowerCase()))
      if (!hit) return false
      hit.setAttribute('data-shot-target', '1')
      return true
    },
    text,
    tag,
  )
  if (!found) throw new Error(`no element with text: ${text}`)
  await page.click('[data-shot-target="1"]')
  await page.evaluate(() => document.querySelectorAll('[data-shot-target]').forEach((n) => n.removeAttribute('data-shot-target')))
  await sleep(400)
}

async function shot(page, name) {
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: false })
  console.log('shot', name)
}

const browser = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--force-device-scale-factor=1'],
  defaultViewport: { width: 1360, height: 900 },
})
const page = await browser.newPage()
page.setDefaultNavigationTimeout(90000); page.setDefaultTimeout(90000);
page.on('console', (m) => {
  if (m.type() === 'error') console.log('page error:', m.text())
})

await page.goto(BASE, { waitUntil: 'networkidle2' })
await sleep(800)
await shot(page, '01-landing')

await clickText(page, 'Open the farmer app')
await sleep(600)
await shot(page, '02-farmer')

await clickText(page, 'Authorise')
await sleep(900)
await shot(page, '03-token')

await clickText(page, 'Simulate the scan')
await sleep(5000)
await shot(page, '04-live')

await clickText(page, 'Stop the pump')
await sleep(2500)
await shot(page, '05-receipt')

await clickText(page, 'Owner dashboard', { tag: 'button' })
await sleep(900)
try {
  await clickText(page, 'Sign in as Selvaraj')
  await sleep(1500)
} catch (err) {
  console.log('owner already signed in')
}
await shot(page, '06-owner')

await browser.close()
console.log('done')
