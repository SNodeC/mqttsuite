import {Vector3, Plane, Raycaster} from 'three'
import {greenhouse} from './model.js'

const {scene,hatch,pose} = greenhouse()
const pane = hatch.getObjectByName('Rigid pane')
const rams = scene.getObjectsByProperty('name','Lift strut')
const pins = scene.getObjectsByProperty('name','Lift attachment')
const slopes = ['East shade','West shade'].map(name=>scene.getObjectByName(name))
const roller = hatch.getObjectByName('Vent shade')
const cover = roller.getObjectByName('Fabric')
const blind = cover.children[0]
const bar = roller.getObjectByName('Leading bar')
let combinations = 0
let clearance = Infinity
const worst = {}
let hinge

function near(name,value) {
    if (!Number.isFinite(value) || Math.abs(value)>1e-8) {
        throw new Error(name+' error '+value)
    }
    worst[name] = Math.max(worst[name]||0, Math.abs(value))
}

function point(mesh,x,y,z) {
    return new Vector3(x,y,z).applyMatrix4(mesh.matrixWorld)
}

if (rams.length!==2 || pins.length!==2 || scene.getObjectsByProperty('name','Fabric').length!==3) {
    throw new Error('Unexpected assembly count')
}

const lights = scene.children.filter(item=>item.isPointLight)
const heater = lights.find(light=>light.position.x===0)
const beds = [-2.37,2.37].map(x=>lights.filter(light=>light.position.x===x).sort((a,b)=>a.position.z-b.position.z))
if (!heater || lights.length!==7 || beds.some(bed=>bed.length!==3)) {
    throw new Error('Expected three grow lights over each bed and one central heater')
}

for (const bed of beds) {
    for (const [row,light] of bed.entries()) {
        const plantZ = [-1.48,-.09,1.30][row]
        if (Math.abs(light.position.z-plantZ)>.25 || light.position.y<2.35) {
            throw new Error('Grow light missed its plant row')
        }
        near('level lamps',light.position.y-beds[0][0].position.y)
    }
}

const beams = scene.children.filter(item=>item.material?.isShaderMaterial)
if (beams.length!==7) {
    throw new Error('Missing fixture beam')
}

for (const [eastLED,westLED] of [[100,0],[0,100],[45,85],[100,100],[0,0],[10,25],[50,75]]) {
    pose({east:0,west:0,roof:0,ventShade:0,water:0,flow:1,eastLED,westLED,heater:70,solar_east:0,solar_west:0})
    for (const [side,bed] of beds.entries()) {
        const level = side===0 ? eastLED : westLED
        for (const light of bed) {
            near('bed power',light.intensity-6.2*level/100)
        }
    }
    near('independent heater',heater.intensity-2.4*.7)

    for (const beam of beams) {
        const level = beam.position.x<0 ? eastLED : westLED
        const opacity = beam.material.uniforms.opacity.value
        if (beam.position.x===0) {
            near('heater beam',opacity-.7)
        } else if (level===0 || level===100) {
            near('grow light endpoints',opacity-level/100)
        } else if (!(opacity>level/100 && opacity<1)) {
            throw new Error('Dim grow lights should remain visible without reaching full glow')
        }
    }
}

for (let i=0;i<=100;i++) {
    const settings = {east:i,west:100-i,roof:i,ventShade:0,water:50,flow:.5,eastLED:45,westLED:85,heater:70,solar_east:820,solar_west:180}
    pose(settings)
    scene.updateMatrixWorld(true)

    const [a,b,c,d] = [[-.5,-.5],[-.5,.5],[.5,.5],[.5,-.5]].map(([x,z])=>point(pane,x,0,z))
    const plane = new Plane().setFromCoplanarPoints(a,b,c)
    hinge ??= [a,b]
    near('hinge drift',Math.max(a.distanceTo(hinge[0]),b.distanceTo(hinge[1])))
    near('pane width',a.distanceTo(d)-1.25)
    near('pane span',a.distanceTo(b)-5)
    near('equal diagonals',a.distanceTo(c)-b.distanceTo(d))
    near('right angle',b.clone().sub(a).dot(d.clone().sub(a)))
    near('opening angle',Math.atan2(d.y-a.y,d.x-a.x)-i*.011)
    near('end heights',c.y-d.y)
    for (let j=0;j<=10;j++) {
        const z = j/10-.5
        const edge = point(pane,.5,0,z)
        near('flatness',plane.distanceToPoint(edge))
        near('straight edge',edge.distanceTo(d.clone().lerp(c,j/10)))
    }

    rams.forEach((ram,index)=>{
        const tip = point(ram.children[2],0,.5,0)
        near('lift contact',tip.distanceTo(point(pins[index],0,0,0)))
    })

    slopes.forEach((track,index)=>{
        const group = track.getObjectByName('Fabric')
        const extension = index===0?i:100-i
        const cloth = group.children[0]
        const length = point(cloth,.5,0,0).distanceTo(point(cloth,-.5,0,0))
        const leading = point(group.parent.getObjectByName('Leading bar'),0,0,0)
        const end = point(cloth,index===0?-.5:.5,0,0)
        near('shade coverage',point(cloth,0,0,-.5).distanceTo(point(cloth,0,0,.5))-5)
        near('shade end alignment',end.distanceTo(leading))
        near('shade travel',length-Math.hypot(3.17,1.26)*extension/100)
        near('fabric visible',Number(group.visible)-Number(extension>0))
    })

    // Test the moving shade in the pane's frame, independently of its tilt.
    const toPane = hatch.matrixWorld.clone().invert()
    const anchor = point(roller,0,0,0)
    for (const track of slopes) {
        const distance = anchor.distanceTo(point(track,0,0,0))
        const radii = .135*(track.scale.y+roller.scale.y)
        clearance = Math.min(clearance,distance-radii)
    }
    for (let percent=0;percent<=100;percent++) {
        pose({...settings,ventShade:percent})
        scene.updateMatrixWorld(true)
        const start = point(blind,-.5,0,0)
        const end = point(blind,.5,0,0)
        const centre = point(bar,0,0,0)
        const local = centre.clone().applyMatrix4(toPane)
        near('vent shade visibility',Number(cover.visible)-Number(percent>0))
        near('vent shade span',point(blind,0,0,.5).distanceTo(point(blind,0,0,-.5))-5)
        near('vent shade fixed edge',anchor.distanceTo(start))
        near('vent shade bar',centre.distanceTo(end))
        near('vent shade travel',local.x-(.087+(1.25-.087)*percent/100))
        near('vent shade plane offset',local.y-.087)
        near('vent shade across glass',local.z)
        near('vent pose independence',point(pane,.5,0,-.5).distanceTo(d))
        for (const z of [-.5,.5]) {
            for (const x of [-.5,.5]) {
                const bottom = point(blind,x,-.5,z).applyMatrix4(toPane)
                if (bottom.y<=.0465 || bottom.x<0 || bottom.x>1.25+1e-8) {
                    throw new Error('Fabric left the exterior face of the vent')
                }
            }
        }
        combinations++
    }
}

for (const {position} of rams) {
    for (const x of [-.4,0,.4]) {
        const above = new Vector3(x,position.y+.1,position.z)
        const probe = new Raycaster(above,new Vector3(0,-1,0),0,.1)
        if (!probe.intersectObject(scene).length) {
            throw new Error('Gap in the horizontal support below the vent')
        }
    }
}

if (clearance<=0) {
    throw new Error('Vent roller contacts a roof roller')
}
document.body.textContent=JSON.stringify({settings:101,shadeChecks:202,combinations,clearance,worst})
