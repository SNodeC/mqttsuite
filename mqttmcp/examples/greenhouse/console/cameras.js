import * as T from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {greenhouse} from './model.js'

export function makeModel(plot) {
  const renderer = new T.WebGLRenderer({antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1,2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  const {scene,pose} = greenhouse()
  plot.append(renderer.domElement)

  function update(position) {
    renderer.shadowMap.needsUpdate = pose(position)
  }

  return {
    canvas:renderer.domElement,
    draw:camera => { renderer.render(scene,camera) },
    resize:(w,h) => { renderer.setSize(w,h,false) },
    update
  }
}

export function makeCameras(plot,model) {
  const surface = model.canvas ?? plot
  surface.tabIndex = 0

  function camera(spatial) {
    const lens = new T.OrthographicCamera(-1,1,1,-1,.1,65)
    const controls = new OrbitControls(lens,surface)
    controls.minZoom = .65
    controls.maxZoom = 3.5

    if (spatial) {
      controls.target.y = 2.33
      lens.position.set(-3.5,9.2,17).add(controls.target)
      controls.minPolarAngle = .15
      controls.maxPolarAngle = Math.PI/2
    } else {
      controls.target.y = model.canvas ? 2.555 : 0
      lens.position.set(0,controls.target.y,20)
      controls.enableRotate = false
      controls.mouseButtons.LEFT = T.MOUSE.PAN
      controls.touches.ONE = T.TOUCH.PAN
      controls.listenToKeyEvents(surface)
    }

    controls.update()
    controls.saveState()
    controls.addEventListener('change',draw)

    return controls
  }

  const front = camera(false)
  const orbit = model.canvas && camera(true)
  const frames = [[front,10.1,6.32]]
  if (orbit) {
    frames.push([orbit,11.8,9.01246])
  }
  let active = front

  function draw() {
    model.draw(active.object)
  }

  function select(spatial) {
    active = spatial ? orbit : front
    for (const [controls] of frames) {
      controls.enabled = controls === active
    }

    surface.setAttribute('aria-label',spatial ? '3D greenhouse. Drag or use arrow keys to rotate. Shift-drag or use two fingers to pan.' : '2D greenhouse. Drag or use arrow keys to pan.')
    draw()
  }

  function zoom(multiplier) {
    const lens = active.object
    lens.zoom = T.MathUtils.clamp(lens.zoom*multiplier,active.minZoom,active.maxZoom)
    lens.updateProjectionMatrix()
    draw()
  }

  surface.addEventListener('keydown',event => {
    const keys = {ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.08],ArrowDown:[0,.08]}
    const delta = keys[event.key]
    if (delta && active === orbit) {
      event.preventDefault()
      const v = new T.Spherical().setFromVector3(orbit.object.position.clone().sub(orbit.target))
      v.theta += delta[0]
      v.phi += delta[1]
      orbit.object.position.setFromSpherical(v).add(orbit.target)
      orbit.update()
    }
  })

  new ResizeObserver(() => {
    const {clientWidth:w,clientHeight:h} = plot
    if (w && h) {
      model.resize(w,h)
      // The scale of each view is independent of its current pose.
      for (const [{object:lens},width,height] of frames) {
        const halfH = Math.max(height,width*h/w)/2
        const halfW = halfH*w/h
        Object.assign(lens,{left:-halfW,right:halfW,top:halfH,bottom:-halfH})
        lens.updateProjectionMatrix()
      }
      draw()
    }
  }).observe(plot)

  function reset() {
    active.reset()
  }

  return {select,zoom,draw,reset}
}
