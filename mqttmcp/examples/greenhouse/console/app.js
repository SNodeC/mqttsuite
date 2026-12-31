import {connect} from 'mqtt'
import {sensors,actuators,inputTopic,targets,cases} from './readings.js'
import {lights,setTarget} from './views.js'
import {paintIcons} from './icons.js'

const el = id => document.getElementById(id)
const dialog = el('connectDialog')
const topics = Object.fromEntries(sensors.map(([name]) => [name,'greenhouse/sensor/'+name]))
const subscriptions = [...Object.keys(targets),inputTopic,...Object.values(topics)]
let mode = 'preview'
let client
let broker
let current = cases[0].readings
let publishing
let pending

function time() {
  return new Date().toLocaleTimeString('en-GB')
}

function record(direction,topic,payload,stamp = time()) {
  const events = el('events')
  if (!events.childElementCount) {
    events.textContent = ''
  }
  const line = document.createElement('div')
  line.className = 'event'
  for (const [tag,value] of [['time',stamp],['b',direction],['code',topic],['code',payload]]) {
    const item = document.createElement(tag)
    item.textContent = value
    line.append(item)
  }
  events.prepend(line)
  if (events.childElementCount > 100) {
    events.lastElementChild.remove()
  }
  el('count').textContent = events.childElementCount
}

function showValue([key,,unit,min,max,step]) {
  const range = el(key)
  const value = range.valueAsNumber
  range.style.setProperty('--pct',(value-min)*100/(max-min)+'%')
  range.closest('.sensor').classList.toggle('draft',value !== current[key])
  const format = n => key === 'daylight' ? (n ? 'Day' : 'Night') : step === .1 && Number.isInteger(n) ? n.toFixed(1) : String(n)
  range.title = current[key] === undefined ? 'Unsent' : ('Last reading · '+format(current[key])+' '+unit).trimEnd()
  const label = format(value)
  el(key+'-value').innerHTML = label+'<span>'+unit+'</span>'
  range.setAttribute('aria-valuetext',(label+' '+unit).trimEnd())
}

function edit(readings) {
  for (const sensor of sensors) {
    const [key,,,,,step] = sensor
    if (Object.hasOwn(readings,key)) {
      const range = el(key)
      // Preserve a probe's precision until the next manual edit.
      range.step = 'any'
      range.value = readings[key]
      if (Number.isInteger(readings[key]*(1/step))) {
        range.step = step
      }
      showValue(sensor)
    }
  }
}

function outcome(key,value,instant = false,stamp = '') {
  el(key+'-request').textContent = value === null ? '—' : value + (key === 'water' ? ' mL' : '%')
  el(key+'-unit').textContent = value === null ? '' : actuators[key][3]
  el(key+'-seen').textContent = stamp
  setTarget(key,value ?? 0,instant)
}

function assess(text,stamp) {
  el('assessment').textContent = text
  el('stamp').textContent = stamp
}

function preview(readings,initial = false,only) {
  current = readings
  sensors.forEach(showValue)
  lights(current)
  const example = cases.find(sample => sensors.every(([key]) => sample.readings[key] === current[key]))
  if (example) {
    for (const [key,value] of Object.entries(example.commands)) {
      if (key !== 'water' || !only || only === 'soil_moisture') {
        outcome(key,value,initial)
      }
    }
    const skipDose = only && only !== 'soil_moisture' && example.commands.water
    assess(skipDose ? 'Conditions match the dry morning example. No new soil reading was submitted, so no dose is requested.' : example.text,'Example · '+example.label)
  } else {
    assess('These readings have no preset response. Connect MQTT and send them to the agent, or load a preset and publish all sensors to play an example. The last actuator positions are still shown.','Offline preview')
  }
}

function progress() {
  const previewing = mode === 'preview'
  const connected = mode === 'live'
  const busy = publishing || Boolean(pending)
  const enabled = previewing || (connected && !busy)
  const labels = {preview:'Offline preview', connecting:'Connecting…', live:'Connected', offline:'Disconnected'}
  el('status').textContent = labels[mode]
  document.body.classList.toggle('live',connected)
  const button = el('connection')
  button.lastElementChild.textContent = connected || client ? 'MQTT settings' : 'Connect MQTT'
  button.setAttribute('aria-label',button.lastElementChild.textContent)
  el('connectForm').hidden = Boolean(client)
  el('disconnect').hidden = !client
  el('preview').hidden = previewing
  for (const control of document.querySelectorAll('.slide button,#all')) {
    control.disabled = !enabled
  }

  let note = 'Connect MQTT to publish measurements.'
  if (previewing) {
    note = 'Local preview only. No MQTT messages are sent.'
  } else if (publishing) {
    note = 'Waiting for broker acknowledgement…'
  } else if (pending) {
    note = 'Broker acknowledged. Watching subscribed topics…'
  } else if (connected) {
    note = 'Send publishes one value. Publish all sends one message.'
  }
  el('feedback').textContent = note
  el('progress').replaceChildren()
  if (pending) {
    const waiting = [...pending].map(key => actuators[key]?.[1] || 'Assessment')
    el('progress').textContent = `Topics still unseen · ${waiting.join(', ')}. `
    if (!publishing) {
      const stop = document.createElement('button')
      stop.textContent = 'Stop waiting'
      stop.onclick = () => {
        pending = null
        progress()
        el('progress').textContent = 'Wait ended. Late replies can still arrive without a measurement ID.'
      }
      el('progress').append(stop)
    }
  }
}

function receiveReadings(topic,text,packet) {
  const single = sensors.find(([key]) => topics[key] === topic)
  let data
  try {
    const value = JSON.parse(text)
    data = single ? {[single[0]]:value} : value
  } catch {
    data = null
  }

  // A valid combined reading is a flat numeric object. Each field has exactly one colon.
  const entries = Object.entries(data ?? {})
  const valid = entries.length && (single || (topic === inputTopic && text.split(':').length === entries.length+1)) &&
    entries.every(([name,value]) => {
      const row = sensors.find(([key]) => key === name)

      return row && Number.isFinite(value) && value >= row[3] && value <= row[4] && (name !== 'daylight' || Number.isInteger(value))
    })
  if (packet.retain || packet.dup || !valid) {
    record(packet.retain ? 'Retained' : packet.dup ? 'Duplicate' : 'Invalid',topic,text)
  } else {
    record('Received',topic,text)
    // A delayed PUBACK must not overwrite a newer observation.
    if (publishing) {
      for (const [name] of entries) {
        delete publishing[name]
      }
    }
    Object.assign(current,data)
    edit(data)
    lights(current)
  }
}

function receive(topic,bytes,packet) {
  const key = targets[topic]
  const text = bytes.toString()
  const valid = key === 'assessment' ? Boolean(text.trim()) :
    key === 'water' ? /^(0|50)$/.test(text) : Object.hasOwn(actuators,key) && /^\d{1,3}$/.test(text) && Number(text) <= 100
  if (packet.retain || !valid || (key === 'water' && packet.dup)) {
    const reason = packet.retain ? 'Retained' : valid ? 'Duplicate' : 'Invalid'
    record(reason,topic,text)
  } else {
    const stamp = time()
    record('Received',topic,text,stamp)
    if (key === 'assessment') {
      assess(text,'Assessment seen · '+stamp)
    } else {
      outcome(key,Number(text),false,stamp)
    }
    if (pending) {
      pending.delete(key)
      if (!pending.size) {
        pending = null
      }
    }
    progress()
  }
}

function offline(reason) {
  const previous = client
  client = null
  previous?.end(!previous.connected)
  const uncertain = publishing ? ' Delivery is unknown. Nothing will be resent.' : ''
  mode = 'offline'
  publishing = null
  pending = null
  el('alert').textContent = reason+uncertain
  assess(reason+uncertain,'Disconnected')
  progress()
}

function send(only) {
  const readings = only
    ? {[only]:el(only).valueAsNumber}
    : Object.fromEntries(sensors.map(([name]) => [name,el(name).valueAsNumber]))
  const topic = only ? topics[only] : inputTopic
  const payload = JSON.stringify(only ? readings[only] : readings)
  if (mode === 'preview') {
    record('Preview',topic,payload)
    preview({...current,...readings},false,only)
  } else if (mode === 'live' && client?.connected && !publishing && !pending) {
    const session = client
    publishing = readings
    pending = new Set(only ? ['assessment'] : Object.values(targets))
    assess('Watching for an assessment. Earlier requests stay visible until another command arrives.','MQTT')
    progress()
    record('Sending',topic,payload)
    session.publish(topic,payload,{qos:1,retain:false},error => {
      if (client === session) {
        if (error) {
          offline('Publish failed.')
        } else {
          Object.assign(current,publishing)
          publishing = null
          sensors.forEach(showValue)
          lights(current)
          record('PUBACK',topic,'Broker acknowledged the measurement.')
          progress()
        }
      }
    })
  }
}

function start(address) {
  if (address !== broker) {
    current = {}
  }
  broker = address
  mode = 'connecting'
  sensors.forEach(showValue)
  lights(current)
  for (const key of Object.keys(actuators)) {
    outcome(key,null,true)
  }
  const session = connect(address,{manualConnect:true,protocolVersion:4,clean:true,connectTimeout:8000,reconnectPeriod:0,queueQoSZero:false})
  client = session
  progress()
  assess('Opening a WebSocket connection to the greenhouse broker…','MQTT')
  // mqtt-packet reads the private bridge bit from CONNECT itself.
  session.once('packetsend',packet => {
    packet.bridgeMode = el('loopPrevention').checked
  })
  session.on('connect',() => {
    session.subscribe(subscriptions,{qos:1},(error,grants) => {
      if (client === session) {
        if (error || grants?.length !== subscriptions.length || grants.some(g => g.qos !== 1)) {
          offline('Could not subscribe to all requested greenhouse topics.')
        } else {
          mode = 'live'
          dialog.close()
          assess('Send one reading or publish all sensors for one assessment. Daylight distinguishes a dark day from night. Watering requires a fresh soil reading.','MQTT · Ready')
          progress()
        }
      }
    })
  })
  session.on('message',(topic,payload,packet) => {
    if (session === client) {
      if (Object.hasOwn(targets,topic)) {
        receive(topic,payload,packet)
      } else {
        receiveReadings(topic,payload.toString(),packet)
      }
    }
  })
  session.on('error',() => {
    if (session === client) {
      offline('Connection failed. Check the WebSocket URL and broker support for loop prevention.')
    }
  })
  session.on('close',() => {
    if (session === client) {
      offline('The broker connection closed. Check the WebSocket listener.')
    }
  })
  session.connect()
}

for (const [name,[,label,icon]] of Object.entries(actuators)) {
  el('actuators').insertAdjacentHTML('beforeend',`<div class="output">
    <i data-icon="${icon}"></i><div><small>${label}</small>
    <b id="${name}-request"></b> <span id="${name}-unit"></span><time id="${name}-seen"></time></div></div>`)
}
for (const sensor of sensors) {
  const [name,label,,min,max,step,icon,color] = sensor
  el('inputs').insertAdjacentHTML('beforeend',`<div class="sensor" style="--accent:${color}">
    <div class="reading"><label for="${name}"><i data-icon="${icon}"></i>${label}</label>
    <output for="${name}" id="${name}-value"></output></div>
    <div class="slide"><input type="range" id="${name}" min="${min}" max="${max}" step="${step}">
    <button id="send-${name}" aria-label="Send ${label.toLowerCase()}"><i data-icon="send"></i>Send</button></div></div>`)
  el(name).oninput = () => {
    el(name).step = step
    showValue(sensor)
  }
  el('send-'+name).onclick = () => { send(name) }
}
el('all').onclick = () => { send() }
el('connection').onclick = () => { dialog.showModal() }
el('connectForm').onsubmit = event => {
  event.preventDefault()
  el('alert').textContent = ''
  try {
    const endpoint = new URL(el('endpoint').value)
    if (!['ws:','wss:'].includes(endpoint.protocol) || endpoint.username || endpoint.password || endpoint.hash) {
      el('alert').textContent = 'Use a ws:// or wss:// URL without embedded credentials or fragments.'
    } else {
      start(endpoint.href)
    }
  } catch {
    offline('Could not open this WebSocket URL.')
  }
}
el('disconnect').onclick = () => { offline('Disconnected by user.') }
el('preview').onclick = () => {
  offline('')
  mode = 'preview'
  broker = null
  dialog.close()
  preview(cases[0].readings,true)
  progress()
}
for (const button of document.querySelectorAll('.close')) {
  button.onclick = () => { button.closest('dialog').close() }
}

el('presets').onclick = () => { el('samples').showModal() }
for (const {label,readings} of cases) {
  const choice = document.createElement('button')
  choice.innerHTML = `${label}<span>${readings.temperature} °C in · ${readings.temperature_outside} °C out · ${readings.cloud_cover}% cloud</span>`
  choice.onclick = () => {
    edit(readings)
    el('samples').close()
  }
  el('choices').append(choice)
}
paintIcons()
edit(current)
preview(current,true)
progress()
