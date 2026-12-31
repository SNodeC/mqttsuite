import {makeModel,makeCameras} from './cameras.js'
import {actuators} from './readings.js'
import {makeIllustration} from './illustration.js'
import {paintIcons} from './icons.js'

const el = id => document.getElementById(id)
const motion = matchMedia('(prefers-reduced-motion: reduce)')

let model
try {
  model = makeModel(el('plot'))
} catch (error) {
  model = makeIllustration(el('plot'))
  el('three').disabled = true
  el('three').title = '3D requires WebGL 2'
  el('three').textContent = '3D unavailable'
  console.warn('Using 2D because WebGL could not start',error)
}

const cameras = makeCameras(el('plot'),model)

let frame
let irrigation
const position = Object.fromEntries(Object.keys(actuators).map(key => [key,0]))
Object.assign(position,{solar_east:0,solar_west:0,flow:1})
const moves = {}

function animate(time) {
  for (const [key,move] of Object.entries(moves)) {
    const t = Math.max(0, Math.min(1,(time-move.start)/1100))
    position[key] = move.from+(move.to-move.from)*t*t*(3-2*t)
    if (t >= 1) {
      delete moves[key]
    }
  }

  if (irrigation) {
    position.flow = Math.min(1,Math.max(0,(time-irrigation.start)/irrigation.duration))
    const volume = Math.ceil(position.flow*position.water)
    el('dose').textContent = `${volume} / ${position.water} mL`
    if (position.flow >= 1) {
      irrigation = null
      el('dose').hidden = true
    }
  }

  model.update(position)
  cameras.draw()
  frame = irrigation || Object.keys(moves).length ? requestAnimationFrame(animate) : null
}

export function lights(readings) {
  position.solar_east = readings.solar_east ?? 0
  position.solar_west = readings.solar_west ?? 0
  frame ??= requestAnimationFrame(animate)
}

export function setTarget(key,value,instant = false) {
  if (key === 'water') {
    position.water = value
    const play = value && !instant && !motion.matches
    irrigation = play ? {start:performance.now(),duration:2000+value*72} : null
    position.flow = play ? 0 : 1
    el('dose').hidden = !play
  } else if (instant || motion.matches || position[key] === value) {
    position[key] = value
    delete moves[key]
  } else {
    moves[key] = {from:position[key],to:value,start:performance.now()}
  }

  frame ??= requestAnimationFrame(animate)
}

function view(spatial) {
  spatial = spatial && !el('three').disabled
  cameras.select(spatial)
  const touch = matchMedia('(pointer:coarse)').matches
  const pan = touch ? 'Two fingers to pan' : 'Shift-drag to pan'
  const drag = spatial ? 'Drag to rotate · '+pan : 'Drag to pan'
  el('hint').lastElementChild.textContent = drag+(touch ? ' · Pinch to zoom' : ' · Scroll to zoom')
  el('three').setAttribute('aria-pressed',String(spatial))
  el('two').setAttribute('aria-pressed',String(!spatial))
  el('stage').classList.toggle('flat',!spatial)
}

function expand() {
  const full = el('stage').classList.toggle('full')
  el('expand').firstElementChild.dataset.icon = full ? 'close' : 'expand'
  el('expand').title = full ? 'Exit expanded view' : 'Expand greenhouse'
  el('expand').setAttribute('aria-label',el('expand').title)
  for (const selector of ['header','.sensors','.response','.log','#actuators']) {
    document.querySelector(selector).inert = full
  }
  paintIcons()
}

el('two').onclick = () => { view(false) }
el('three').onclick = () => { view(true) }
el('plus').onclick = () => { cameras.zoom(1.15) }
el('minus').onclick = () => { cameras.zoom(1/1.15) }
el('home').onclick = cameras.reset
el('expand').onclick = expand
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && el('stage').classList.contains('full')) {
    expand()
  }
})

const systemTheme = matchMedia('(prefers-color-scheme: dark)')

function applyTheme(dark) {
  document.documentElement.classList.toggle('dark',dark)
  el('theme').firstElementChild.dataset.icon = dark ? 'sun' : 'moon'
  el('theme').setAttribute('aria-pressed',String(dark))
  paintIcons()
}

systemTheme.onchange = event => { applyTheme(event.matches) }
el('theme').onclick = () => {
  systemTheme.onchange = null
  applyTheme(!document.documentElement.classList.contains('dark'))
}
applyTheme(systemTheme.matches)
view(location.hash !== '#2d')
