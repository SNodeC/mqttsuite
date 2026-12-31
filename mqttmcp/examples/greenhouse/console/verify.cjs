const assert = require('node:assert/strict')
const path = require('node:path')
const {pathToFileURL} = require('node:url')
const {chromium} = require('playwright-core')
const mqtt = require('mqtt')

const url = pathToFileURL(path.resolve(process.env.PAGE || '../static/greenhouse/index.html')).href

async function hybrid(browser,peer) {
  const page = await browser.newPage({viewport:{width:1366,height:840}})
  page.setDefaultTimeout(7500)
  const errors = []
  const frames = []
  page.on('pageerror',error => { errors.push(error.message) })
  page.on('websocket',socket => {
    socket.on('framesent',({payload}) => { frames.push(Buffer.from(payload)) })
  })
  const send = (suffix,text,retain=false) => peer.publishAsync('greenhouse/'+suffix,text,{qos:1,retain})
  const waitValue = (id,value) => page.waitForFunction(([name,v]) => document.getElementById(name).value === v,[id,value])
  const waitConnected = () => page.waitForSelector('#status:text("Connected")')
  const soil = page.locator('#soil_moisture')
  const moisture = 'sensor/soil_moisture'
  const all = page.locator('#all')
  const connect = page.locator('#connectNow')
  try {
    await send(moisture,'12',true)
    await page.goto(url)
    await page.click('#connection')
    await page.fill('#endpoint','ws://127.0.0.1:'+process.argv[3]+'/ws')
    await connect.click()
    await waitConnected()
    assert.equal(Buffer.concat(frames)[8],0x84)
    await page.waitForSelector('#events .event b:text("Retained")',{state:'attached'})
    assert.equal(await soil.inputValue(),'24')
    await send(moisture,'',true)

    await send(moisture,'38')
    await waitValue('soil_moisture','38')
    assert(await page.isEnabled('#send-soil_moisture'))
    await soil.press('ArrowRight')
    assert.equal(await soil.inputValue(),'39')
    await send(moisture,'42.5')
    await waitValue('soil_moisture','42.5')
    assert.equal(await page.textContent('#soil_moisture-value'),'42.5%')
    await page.locator('#solar_east').press('End')

    for (const body of ['null','{','{"humidity":60,"extra":2}','{"humidity":60,"humidity":61}','{"humidity":60,"daylight":0.5}']) {
      await send('measurements',body)
    }
    await send('sensor/humidity','101')
    await send('sensor/humidity','"60"')
    await send('measurements','{"temperature_outside":-6.5,"cloud_cover":0,"daylight":0}')
    await waitValue('temperature_outside','-6.5')
    assert.equal(await page.inputValue('#humidity'),'82')
    assert.equal(await page.inputValue('#cloud_cover'),'0')
    assert.equal(await page.textContent('#daylight-value'),'Night')
    assert.equal(await page.inputValue('#solar_east'),'1500')
    assert.equal(await soil.inputValue(),'42.5')
    assert.equal(await page.locator('#inputs button:visible').count(),8)
    assert.equal(frames.filter(frame => (frame[0]>>4) === 3).length,0)

    await peer.subscribeAsync('greenhouse/measurements',{qos:1})
    const published = new Promise(resolve => peer.once('message',(topic,payload) => resolve(JSON.parse(payload))))
    await all.click()
    assert.deepEqual(await published,{temperature:34.8,temperature_outside:-6.5,humidity:82,soil_moisture:42.5,solar_east:1500,solar_west:180,cloud_cover:0,daylight:0})
    await peer.unsubscribeAsync('greenhouse/measurements')
    await page.waitForSelector('#progress button')
    await page.click('#progress button')
    assert.equal(await page.locator('.event').filter({hasText:'Received'}).filter({hasText:'1500'}).count(),0)

    const snapshot = {temperature:26.4,humidity:76,temperature_outside:-8.5,solar_east:14,solar_west:15,soil_moisture:0,cloud_cover:95,daylight:1}
    await send('measurements',JSON.stringify(snapshot))
    await waitValue('humidity','76')
    for (const [name,n] of Object.entries(snapshot)) {
      assert.equal(await page.inputValue('#'+name),String(n))
    }
    assert.equal(await page.textContent('#daylight-value'),'Day')
    assert.equal(await page.locator('.sensor.draft').count(),0)
    assert.equal(frames.filter(frame => (frame[0]>>4) === 3).length,1)
    await page.click('#connection')
    await page.click('#disconnect')
    await page.uncheck('#loopPrevention')
    frames.length = 0
    await connect.click()
    await waitConnected()
    assert.equal(Buffer.concat(frames)[8],4)
    await send(moisture,'16')
    await send('assessment','Standard connection')
    await page.waitForSelector('#assessment:text("Standard connection")')
    assert.equal(await soil.inputValue(),'16')
    assert.equal(frames.filter(frame => (frame[0]>>4) === 3).length,0)
    assert.deepEqual(errors,[])
    console.log('PASS  Bridge and ordinary CONNECT, automatic slider updates, validation, precise partial and complete readings, no echoes or automatic sends.')
  } finally {
    await page.close()
  }
}

async function measureLift(page) {
  const view = await page.locator('#strut').evaluate(strut => {
    const pane = document.querySelector('#hatch path')
    const foot = new DOMPoint().matrixTransform(strut.getCTM())
    const brace = strut.parentElement.querySelector('path')
    const hinge = new DOMPoint().matrixTransform(pane.getCTM())
    const midpoint = new DOMPoint((foot.x+hinge.x)/2,foot.y)
    const supported = brace.isPointInStroke(midpoint.matrixTransform(brace.getCTM().inverse()))

    const ends = [...strut.querySelectorAll('rect')].map(stage => {
      const box = stage.getBBox()

      return new DOMPoint(0,box.y+box.height).matrixTransform(stage.getCTM())
    })
    const contact = pane.isPointInStroke(ends[0].matrixTransform(pane.getCTM().inverse()))
    const spans = ends.map(tip => Math.hypot(tip.x-foot.x,tip.y-foot.y))

    return {contact,supported,foot:[foot.x,foot.y],spans}
  })
  assert(view.contact,'The rod must reach the vent pane')
  assert(view.supported,'The horizontal brace must span the gap below the vent')
  assert.equal(view.spans.length,3)

  return view
}

async function test(browser,peer) {
  const page = await browser.newPage({viewport:{width:1366,height:840}})
  await page.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function(type,...args) {
      return type === 'webgl2' ? null : getContext.call(this,type,...args)
    }
  })
  page.setDefaultTimeout(7500)
  const errors = []
  const sent = []
  const endpoint = 'ws://127.0.0.1:'+process.argv[3]+'/ws'
  const value = id => page.locator('#'+id).textContent()
  const wait = (id,expected) => page.waitForFunction(([selector,text]) => document.getElementById(selector).textContent === text,[id,expected])

  page.on('pageerror',error => {
    errors.push(error.message)
    console.error(error.message)
  })
  peer.on('message',(topic,message,packet) => {
    if (topic === 'greenhouse/measurements' || topic.startsWith('greenhouse/sensor/')) {
      sent.push({topic,body:JSON.parse(message),qos:packet.qos,retain:packet.retain})
    }
  })
  await peer.subscribeAsync(['greenhouse/measurements','greenhouse/sensor/+'],{qos:1})
  const reply = (suffix,body,retain=false) => peer.publishAsync('greenhouse/'+suffix,body,{qos:1,retain})
  await reply('water/pot/set','50',true)

  try {
    await page.goto(url)
    assert(await page.isDisabled('#three'))
    assert.equal(await page.getAttribute('#two','aria-pressed'),'true')
    assert.match(await value('hint'),/Drag to pan.*Scroll to zoom/)
    await page.click('#expand')
    assert.equal((await page.locator('#section').boundingBox()).width,1366)
    await page.keyboard.press('Escape')
    const section = page.locator('#section')
    const home = await section.boundingBox()
    await page.mouse.move(home.x+180,home.y+210)
    await page.mouse.down()
    await page.mouse.move(home.x+230,home.y+245)
    await page.mouse.up()
    const moved = await section.boundingBox()
    assert(Math.abs(moved.x-home.x-50)<1 && Math.abs(moved.y-home.y-35)<1)
    await page.click('#plus')
    assert((await section.boundingBox()).width>home.width)
    await page.click('#home')
    assert.deepEqual(await section.boundingBox(),home)
    const open = await measureLift(page)
    await page.click('#connection')
    await page.fill('#endpoint',endpoint)
    await page.click('#connectNow')
    await wait('status','Connected')
    await page.waitForFunction(() => document.getElementById('events').textContent.includes('Retained'))
    assert.equal(await value('water-request'),'—')
    assert.equal(await page.isVisible('#dose'),false)
    const closed = await measureLift(page)
    await reply('water/pot/set','',true)

    await page.click('#presets')
    await page.click('#choices button:last-child')
    await page.focus('#temperature')
    await page.keyboard.press('ArrowRight')
    await page.focus('#humidity')
    await page.keyboard.press('End')
    assert.equal(await page.locator('#daylight').count(),1)
    await page.locator('#daylight').click({position:{x:6,y:12}})
    assert.equal(await value('daylight-value'),'Night')
    await page.waitForTimeout(140)
    assert.equal(sent.length,0)
    await page.click('#send-temperature')
    await page.waitForFunction(() => document.getElementById('events').textContent.includes('PUBACK'))
    assert.deepEqual(sent,[{topic:'greenhouse/sensor/temperature',body:21.1,qos:1,retain:false}])
    assert.equal(await page.inputValue('#humidity'),'100')
    assert.equal(await page.inputValue('#daylight'),'0')
    assert.equal(await page.isDisabled('#all'),true)
    console.log('PASS  No retained watering or automatic sends. One row commits one value and preserves the other drafts. QoS 1, PUBACK observed.')

    await reply('shade/east/set','120')
    await reply('vent/roof/set','12.4')
    await reply('water/pot/set','-1')
    await reply('water/pot/set','25')
    await reply('shade/vent/set','105')
    await reply('heating/infrared/set','-3')
    await reply('shade/west/set','70')
    await wait('west-request','70%')
    for (const id of ['east','roof','water','ventShade','heater']) {
      assert.equal(await value(id+'-request'),'—')
    }
    const report = 'Assessment <b>from test peer</b> — 21.1 °C'
    await reply('shade/east/set','9')
    await reply('shade/vent/set','72')
    await reply('light/east/set','35')
    await reply('light/west/set','42')
    await reply('heating/infrared/set','89')
    await reply('assessment',report)
    await reply('vent/roof/set','40')
    await wait('assessment',report)
    assert.equal(await value('water-request'),'—')
    assert.equal(await page.isEnabled('#all'),true)
    await page.click('#all')
    await page.waitForFunction(() => document.getElementById('events').textContent.split('PUBACK').length === 3)
    const snapshot = {temperature:21.1,temperature_outside:16,humidity:100,soil_moisture:38,solar_east:60,solar_west:65,cloud_cover:15,daylight:0}
    assert.deepEqual(sent[1],{topic:'greenhouse/measurements',body:snapshot,qos:1,retain:false})
    await reply('assessment',report)
    for (const [topic,v] of [['shade/west',70],['light/east',35],['light/west',42],['heating/infrared',89],['shade/vent',72],['shade/east',9],['vent/roof',40]]) {
      await reply(topic+'/set',String(v))
    }
    await wait('heater-request','89%')
    assert(await page.isDisabled('#all'))
    await reply('water/pot/set','50')
    await wait('water-request','50 mL')
    assert.equal(await page.locator('#assessment b').count(),0)
    assert.equal(await page.isEnabled('#all'),true)
    assert.equal(await page.isVisible('#dose'),true)
    await page.waitForFunction(() => document.querySelector('#east-cloth').getAttribute('transform') === 'scale(0.09 1)')
    assert.equal(await page.getAttribute('#west-cloth','transform'),'scale(0.7 1)')
    assert.match(await page.getAttribute('#hatch','transform'),/rotate\(-25/)
    assert.equal(await page.getAttribute('#rain','visibility'),'visible')
    assert.equal(await page.getAttribute('#hatch #vent-fabric','width'),String(101*.72))
    for (const [id,level,opacity] of [['eastLED',35,.6180481],['westLED',42,.6794279],['heater',89,.89]]) {
      assert.equal(await value(id+'-request'),level+'%')
      assert(Math.abs(Number(await page.getAttribute('#'+id,'opacity'))-opacity)<1e-7)
    }

    const partial = await measureLift(page)
    for (const pose of [partial,open]) {
      const [rod,sleeve,barrel] = pose.spans
      assert.deepEqual(pose.foot,closed.foot)
      assert(Math.abs(barrel-closed.spans[2])<.01)
      assert(rod>sleeve+5 && sleeve>barrel+5,'Both stages should be exposed')
    }
    for (const stage of [0,1]) {
      assert(closed.spans[stage]<partial.spans[stage] && partial.spans[stage]<open.spans[stage])
    }
    console.log('PASS  Out-of-order feedback, invalid input rejection, plain text, SVG telescope contact and travel, shade and watering.')

    await page.click('#all')
    await page.waitForFunction(() => document.getElementById('events').textContent.split('PUBACK').length === 4)
    assert.deepEqual(sent[2].body,snapshot)
    const previous = await value('west-seen')
    assert.match(previous,/^\d{2}:\d{2}:\d{2}$/)
    await reply('assessment','Delayed report from another observer')
    await wait('assessment','Delayed report from another observer')
    assert.match(await value('stamp'),/^Assessment seen/)
    assert.equal(await value('west-seen'),previous)
    assert.equal(await value('west-request'),'70%')
    assert.equal(await page.isVisible('#receiptNote'),true)
    assert.match(await value('receiptNote'),/No measurement ID or device confirmation/)
    assert.equal(await page.isDisabled('#all'),true)
    await reply('water/pot/set','0')
    await wait('water-request','0 mL')
    assert.equal(await page.isVisible('#dose'),false)
    await page.click('#progress button')
    await page.click('#connection')
    await page.click('#disconnect')
    await page.click('#connectNow')
    await wait('status','Connected')
    await page.waitForTimeout(160)
    assert.equal(sent.length,3)
    for (const [k,v] of Object.entries(snapshot)) {
      assert.equal(await page.locator('#'+k).evaluate(el=>el.valueAsNumber),v)
    }
    for (const [k,v] of Object.entries({soil_moisture:100,temperature_outside:-8.5,humidity:83,solar_east:123,solar_west:321,cloud_cover:95,daylight:1})) {
      const n = sent.length
      await page.locator('#'+k).evaluate((el,val) => {
        el.value = val
        el.dispatchEvent(new Event('input',{bubbles:true}))
      },v)
      await page.click('#send-'+k)
      await page.waitForFunction(count => document.getElementById('events').textContent.split('PUBACK').length === count+2,n)
      assert.deepEqual(sent.slice(n),[{topic:'greenhouse/sensor/'+k,body:v,qos:1,retain:false}])
      await reply('assessment','Received '+k)
      await wait('assessment','Received '+k)
      assert(await page.isEnabled('#all'))
    }
    console.log('PASS  Publish all, explicit zero, partial reply recovery and reconnect without replay or lost baseline.')
    await page.click('#connection')
    await page.click('#preview')
    await page.click('#presets')
    await page.click('#choices button:nth-child(3)')
    await page.click('#all')
    await wait('west-request','80%')
    assert.equal(await value('east-request'),'15%')
    assert.equal(await value('stamp'),'Example · Afternoon')
    assert.equal(sent.length,10)
    await page.focus('#humidity')
    await page.keyboard.press('Home')
    await page.click('#send-humidity')
    assert.match(await value('assessment'),/no preset response/)
    assert.equal(await value('west-request'),'80%')
    assert.deepEqual(errors,[])
    console.log('PASS  Offline preset and custom reading isolation.')
  } finally {
    console.log(await value('status'),await value('alert'),await value('progress'))
    await page.close()
  }
}

async function run() {
  assert(![18883,18080].includes(Number(process.argv[2])) && ![18883,18080].includes(Number(process.argv[3])))
  const peer = await mqtt.connectAsync('mqtt://127.0.0.1:'+process.argv[2],{reconnectPeriod:0,connectTimeout:4000})
  const browser = await chromium.launch({executablePath:process.env.CHROME || '/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader']})
  try {
    await hybrid(browser,peer)
    await test(browser,peer)
  } finally {
    await peer.endAsync(true)
    await browser.close()
  }
}
run().catch(error => {
  console.error(error)
  process.exitCode = 1
})
