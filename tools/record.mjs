import puppeteer from 'puppeteer-core'
import fs from 'node:fs'

const BASE = process.argv[2] || 'https://flowfair.onrender.com'
const OUT = process.argv[3] || '/tmp/rec'
const PART = process.argv[4] || 'a'

fs.mkdirSync(OUT, { recursive: true })

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const browser = await puppeteer.launch({
  executablePath: '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--force-device-scale-factor=1', '--hide-scrollbars'],
  defaultViewport: { width: 1280, height: 800 },
})
const page = await browser.newPage()
page.setDefaultTimeout(40000)
page.setDefaultNavigationTimeout(60000)

const cdp = await page.createCDPSession()
let frameNo = 0
const marks = []
const t0 = Date.now()

cdp.on('Page.screencastFrame', async ({ data, sessionId }) => {
  frameNo += 1
  const at = (Date.now() - t0) / 1000
  fs.writeFileSync(`${OUT}/${PART}-f${String(frameNo).padStart(5, '0')}.jpg`, Buffer.from(data, 'base64'))
  fs.appendFileSync(`${OUT}/${PART}-frames.txt`, `${frameNo} ${at.toFixed(3)}\n`)
  try {
    await cdp.send('Page.screencastFrameAck', { sessionId })
  } catch {}
})

function mark(label) {
  marks.push({ label, at: Number(((Date.now() - t0) / 1000).toFixed(2)) })
  console.log('mark', label, marks[marks.length - 1].at)
}

async function clickText(text, tag = 'button', wait = 30000) {
  await page.waitForFunction(
    (text, tag) =>
      [...document.querySelectorAll(tag)].some(
        (n) => (n.innerText || '').toLowerCase().includes(text.toLowerCase()) && !n.disabled,
      ),
    { timeout: wait, polling: 200 },
    text,
    tag,
  )
  const clicked = await page.evaluate(
    (text, tag) => {
      const hit = [...document.querySelectorAll(tag)].find(
        (n) => (n.innerText || '').toLowerCase().includes(text.toLowerCase()) && !n.disabled,
      )
      if (!hit) return false
      hit.click()
      return true
    },
    text,
    tag,
  )
  if (!clicked) throw new Error(`could not click: ${text}`)
  await sleep(400)
}

async function start() {
  await page.goto(BASE, { waitUntil: 'networkidle2' })
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 72, maxWidth: 1280, maxHeight: 800, everyNthFrame: 1 })
}

async function finish() {
  await cdp.send('Page.stopScreencast')
  fs.writeFileSync(`${OUT}/${PART}-marks.json`, JSON.stringify(marks, null, 1))
  console.log('frames', frameNo)
  await browser.close()
}

try {
  if (PART === 'a') {
    await fetch(`${BASE}/api/demo/reset`, { method: 'POST' })
    await start()
    await sleep(2200)
    mark('intro')
    await clickText('Open the farmer app')
    await sleep(2200)
    mark('farmer')
    await clickText('100 L')
    await sleep(900)
    await clickText('Authorise')
    await sleep(2200)
    mark('token')
    await clickText('Simulate the scan')
    await sleep(5500)
    mark('metering')
    await clickText('Stop the pump')
    await sleep(3200)
    mark('receipt')
    await sleep(1800)
  } else {
    await start()
    await sleep(1500)
    await clickText('Open the farmer app')
    await page.waitForFunction(() => document.body.innerText.includes('Borewell 2'), { timeout: 45000, polling: 200 })
    await sleep(1500)
    await clickText('Borewell 2')
    await sleep(900)
    await clickText('Authorise')
    await sleep(1800)
    await clickText('Simulate the scan')
    await sleep(3500)
    mark('second-session')
    await clickText('Owner dashboard')
    await sleep(2500)
    await clickText('Sign in as Selvaraj', 'button', 30000)
    await page.waitForFunction(() => document.body.innerText.includes('PUMPS'), { timeout: 30000, polling: 200 })
    await sleep(1500)
    mark('owner')
    await sleep(1200)
    await page.waitForFunction(
      () => [...document.querySelectorAll('button')].some((n) => (n.innerText || '').includes('Trip a dry run') && !n.disabled),
      { timeout: 30000, polling: 200 },
    )
    await clickText('Trip a dry run')
    await sleep(9000)
    mark('fault')
    await sleep(2000)
  }
} catch (err) {
  console.log('ERROR', err.message)
  await page.screenshot({ path: `${OUT}/${PART}-fail.png` }).catch(() => {})
  fs.writeFileSync(`${OUT}/${PART}-fail-text.txt`, await page.evaluate(() => document.body.innerText).catch(() => ''))
}

await finish()
