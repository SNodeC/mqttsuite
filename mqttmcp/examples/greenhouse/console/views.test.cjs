const assert = require('node:assert/strict')
const path = require('node:path')
const {pathToFileURL} = require('node:url')
const {chromium} = require('playwright-core')
const browserOptions = {executablePath:process.env.CHROME || '/usr/bin/google-chrome'}
const url = pathToFileURL(path.resolve(process.env.PAGE || '../static/greenhouse/index.html')).href

async function check(browser) {
  const page = await browser.newPage({viewport:{width:1440,height:940}})
  const errors = []
  page.on('pageerror',err => { errors.push(err.message) })
  page.on('websocket',() => { errors.push('Preview opened a socket') })
  page.setDefaultTimeout(20000)
  // Measure the projection submitted to WebGL, excluding the shadow map.
  await page.addInitScript(() => {
    const gl = WebGL2RenderingContext.prototype
    const locate = gl.getUniformLocation
    const upload = gl.uniformMatrix4fv
    const projection = new WeakSet()
    gl.getUniformLocation = function(program,name) {
      const handle = locate.call(this,program,name)
      if (handle && name === 'projectionMatrix') {
        projection.add(handle)
      }

      return handle
    }

    gl.uniformMatrix4fv = function(handle,...args) {
      if (projection.has(handle) && !this.getParameter(this.FRAMEBUFFER_BINDING)) {
        window.viewHeight = 2/args[1][5]
      }
      upload.call(this,handle,...args)
    }
  })
  await page.goto(url)
  assert.equal(await page.title(),'Greenhouse Console · AI-Driven MQTT Greenhouse')
  assert.equal(await page.textContent('h1'),'Greenhouse Console')
  const reading = page.waitForEvent('popup')
  await page.getByRole('link',{name:'Documentation'}).click()
  const guide = await reading
  await guide.waitForLoadState()
  assert.equal(await guide.locator('article h2').count(),19)
  assert.equal(await guide.locator('nav a').count(),20)
  assert(await guide.evaluate(() => Array.from(document.images).every(image => image.naturalWidth>0)))
  await guide.close()

  const shots = process.env.SHOTS
  const screen = async name => {
    if (shots) {
      await page.screenshot({path:path.join(shots,name+'.png'),fullPage:true})
    }
  }

  const canvas = page.locator('#plot canvas')
  await canvas.waitFor()
  const span = () => page.evaluate(() => window.viewHeight)
  await page.waitForFunction(() => window.viewHeight > 0)
  const initial = await span()
  assert(Math.abs(initial-9.01246)<.001)
  await screen('3D')
  const before = await canvas.screenshot()
  const bounds = await canvas.boundingBox()
  const cx = bounds.x + bounds.width/2
  const cy = bounds.y + bounds.height/2
  await page.mouse.move(cx,cy)
  await page.mouse.down()
  await page.mouse.move(cx+160,cy-15,{steps:3})
  await page.mouse.up()
  assert(!before.equals(await canvas.screenshot()))
  assert.equal(await span(),initial)
  await canvas.press('ArrowUp')
  assert.equal(await span(),initial)
  await page.click('#home')
  await page.click('#plus')
  const magnified = await span()
  assert(Math.abs(initial/magnified-1.15)<.001)
  assert(!before.equals(await canvas.screenshot()))
  await canvas.press('ArrowLeft')
  assert.equal(await span(),magnified)
  await page.setViewportSize({width:1366,height:800})
  await page.waitForFunction(() => document.querySelector('#plot canvas').width === document.querySelector('#plot').clientWidth)
  assert.equal(await span(),magnified)
  await page.setViewportSize({width:1440,height:940})
  await page.click('#minus')
  assert.equal(await span(),initial)
  await page.mouse.move(cx,cy)
  await page.mouse.wheel(0,-120)
  await page.waitForFunction(h => window.viewHeight < h,initial)
  const wheelZoom = await span()
  assert(wheelZoom<initial)
  await canvas.press('ArrowRight')
  assert.equal(await span(),wheelZoom)
  assert.equal(await page.getByRole('button',{name:'Vent detail'}).count(),0)
  await page.click('#home')
  assert.equal(await span(),initial)

  await page.click('#two')
  assert.equal(await page.getByRole('button',{name:'Vent detail'}).count(),0)
  await screen('2D')
  assert(!before.equals(await canvas.screenshot()))
  assert.equal(await page.locator('#inputs input').count(),8)
  assert.equal(await page.locator('#actuators .output').count(),8)
  await page.click('#send-cloud_cover')
  assert.match(await page.textContent('#assessment'),/no dose is requested/)
  assert.equal(await page.isVisible('#dose'),false)

  const front = await canvas.screenshot()
  await page.click('#expand')
  assert.equal((await canvas.boundingBox()).width,1440)
  await page.keyboard.press('Escape')
  const results = [
    [80,15,55,80,0,0,0,50], [80,15,55,80,0,0,0,0], [15,80,55,80,0,0,0,0],
    [0,0,0,80,80,75,0,0], [0,0,0,40,80,75,0,0], [0,0,0,0,85,90,95,0],
    [0,0,0,0,100,100,0,0], [0,0,0,0,0,0,0,0], [0,0,0,0,0,0,0,0]
  ]
  for (const [i,targets] of results.entries()) {
    await page.click('#presets')
    await page.locator('#choices button').nth(i).click()
    await page.click('#all')
    const actual = await page.locator('.output b').evaluateAll(nodes => nodes.map(n => parseInt(n.textContent)))
    assert.deepEqual(actual,targets)
    if (i===0) {
      await page.waitForSelector('#dose')
      await page.waitForFunction(() => parseInt(document.getElementById('dose').textContent)>0)
      assert(!front.equals(await canvas.screenshot()))
      await screen('Watering')
    } else if (i===5) {
      await page.waitForTimeout(1400)
      await screen('Winter')
      assert(!front.equals(await canvas.screenshot()))
    } else if (i===6) {
      assert.equal(await page.inputValue('#solar_east'),'0')
      assert.equal(await page.inputValue('#solar_west'),'0')
      assert.equal(await page.inputValue('#cloud_cover'),'100')
      assert.equal(await page.textContent('#daylight-value'),'Day')
      await page.locator('#daylight').press('Home')
      assert.equal(await page.textContent('#daylight-value'),'Night')
      assert.equal(await page.textContent('#eastLED-request'),'100%')
      await page.click('#send-daylight')
      assert.equal(await page.textContent('#stamp'),'Example · Night')
      assert.equal(await page.textContent('#eastLED-request'),'0%')
      assert.equal(await page.textContent('#westLED-request'),'0%')
      assert.equal(await page.isVisible('#dose'),false)
      await page.locator('#daylight').press('End')
      await page.click('#send-daylight')
      assert.equal(await page.textContent('#stamp'),'Example · Dark day')
      assert.equal(await page.textContent('#eastLED-request'),'100%')
      assert.equal(await page.textContent('#westLED-request'),'100%')
    }
  }
  await page.focus('#solar_east')
  await page.keyboard.press('End')
  await page.click('#three')
  assert.equal(await page.inputValue('#solar_east'),'1500')
  assert.equal(await page.textContent('#stamp'),'Example · Evening')
  await page.click('#theme')
  await page.setViewportSize({width:390,height:844})
  await page.waitForTimeout(350)
  await screen('Phone-3D')
  await page.click('#two')
  await page.click('#theme')
  await screen('Phone-2D')
  for (const width of [320,390,700,780,931,1024,1280,1600]) {
    await page.setViewportSize({width,height:820})
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)
    assert.equal(overflow,false,'Horizontal overflow at '+width)
    assert(await page.locator('.sensor,.overlay,.output').evaluateAll(elements=>elements.every(el=>el.clientWidth>=el.scrollWidth-1)))
  }
  assert.deepEqual(errors,[])
  console.log('PASS  Fixed orbit scale, explicit zoom, reset, expand, nine presets, day/night, irrigation, responsive layout and offline isolation.')
  await page.close()

  const geometry = await browser.newPage()
  const {build} = require('esbuild')
  const bundle = await build({entryPoints:['geometry.test.js'],bundle:true,write:false,nodePaths:require.resolve.paths('three')})
  geometry.on('pageerror',err => { errors.push(err.message) })
  await geometry.addScriptTag({content:bundle.outputFiles[0].text})
  assert.deepEqual(errors,[])
  const result = JSON.parse(await geometry.textContent('body'))
  assert.equal(result.combinations,10201)
  assert.equal(result.shadeChecks,202)
  assert(result.clearance>0)
  console.log('PASS  All 10,201 vent and vent-shade positions plus east and west coverage.')
  await geometry.close()
}

async function run() {
  const {sensors,inputTopic,targets} = await import('./readings.js')
  const scenario = path.resolve(process.env.SCENARIO_DIR || '../provisioning')
  const agent = require(path.join(scenario,'agent.json'))
  const deployment = require(path.join(scenario,'deployment.json'))
  const inputs = [inputTopic,...sensors.map(([name]) => 'greenhouse/sensor/'+name)].sort()
  assert.equal(new Set(agent.commissions.map(c => c.source)).size,9)
  assert.deepEqual(agent.allowSubscribe.sort(),inputs)
  assert.deepEqual(agent.commissions.map(c => c.filter).sort(),inputs)
  assert(agent.commissions.every(c => c.qos === 1 && c.retained === false))
  assert.deepEqual(deployment.mqttmcp.mcp['allow-publish'].sort(),Object.keys(targets).sort())
  console.log('PASS  Greenhouse Console topics match the commissioned inputs and allowed replies.')

  const browser = await chromium.launch({...browserOptions,args:['--enable-unsafe-swiftshader']})
  try {
    await check(browser)
  } finally {
    await browser.close()
  }
}
run().catch(error => {
  console.error(error)
  process.exitCode = 1
})
