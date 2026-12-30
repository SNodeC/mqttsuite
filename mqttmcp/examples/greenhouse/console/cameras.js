import * as T from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {greenhouse} from './model.js'

export function makeModel(plot) {
  const renderer = new T.WebGLRenderer({antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1,2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  renderer.shadowMap.autoUpdate = false
  const canvas = renderer.domElement
  const {scene,pose} = greenhouse()
  plot.append(canvas)

  const front = new T.OrthographicCamera(-1,1,1,-1,.1,65)
  const orbit = front.clone()
  const controls = new OrbitControls(orbit,canvas)
  controls.enablePan = false
  controls.minPolarAngle = .15
  controls.maxPolarAngle = Math.PI/2
  controls.minZoom = .65
  controls.maxZoom = 3.5
  let camera = orbit
  let detail = false

  function draw() {
    renderer.render(scene,camera)
  }

  function frame() {
    const {clientWidth:w,clientHeight:h} = plot
    if (w && h) {
      // The overview keeps the home view's scale at every orbit angle.
      const frames = detail ? [[orbit,3.9,4.4],[front,3.9,3.9]] : [[orbit,11.8,9.01246],[front,10.1,6.32]]
      for (const [view,width,height] of frames) {
        const halfH = Math.max(height,width*h/w)/2
        const halfW = halfH*w/h
        Object.assign(view,{left:-halfW,right:halfW,top:halfH,bottom:-halfH})
        view.updateProjectionMatrix()
      }
    }
  }

  function select(spatial) {
    camera = spatial ? orbit : front
    controls.enabled = spatial
    canvas.tabIndex = spatial ? 0 : -1
    canvas.setAttribute('aria-label',spatial ? '3D greenhouse. Drag or use arrow keys to rotate.' : 'Greenhouse front elevation')
    draw()
  }

  function reset(closeup) {
    detail = closeup
    front.position.set(0,detail ? 4.76 : 2.555,20)
    controls.target.set(0,detail ? 4.61 : 2.33,0)
    orbit.position.set(detail ? 1.6 : -3.5,detail ? 9.6 : 9.2,17).add(controls.target)
    orbit.zoom = 1
    frame()
    controls.update()
    draw()
  }

  function zoom(multiplier) {
    orbit.zoom = T.MathUtils.clamp(orbit.zoom*multiplier,controls.minZoom,controls.maxZoom)
    orbit.updateProjectionMatrix()
    draw()
  }

  function update(position) {
    renderer.shadowMap.needsUpdate = pose(position)
    draw()
  }

  controls.addEventListener('change',draw)
  canvas.addEventListener('keydown',event => {
    const keys = {ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.08],ArrowDown:[0,.08]}
    const delta = keys[event.key]
    if (delta && controls.enabled) {
      event.preventDefault()
      const v = new T.Spherical().setFromVector3(orbit.position.clone().sub(controls.target))
      v.theta += delta[0]
      v.phi += delta[1]
      orbit.position.setFromSpherical(v).add(controls.target)
      controls.update()
    }
  })
  new ResizeObserver(() => {
    renderer.setSize(plot.clientWidth,plot.clientHeight,false)
    frame()
    draw()
  }).observe(plot)
  reset(false)

  return {select,reset,zoom,update}
}
