import * as T from 'three'
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'

const V = T.Vector3
const pi = Math.PI
const up = new V(0, 1, 0)
const pine = 0x10453f
const trim = 0x34716a
const steel = 0xa1baba
const charcoal = 0x132c30
const width = 8
const depth = 5
const half = depth/2
const eave = 3.04
const ridge = 4.30
const rollerX = .83
const slope = Math.atan2(ridge-eave, width/2-rollerX)
const run = Math.hypot(width/2-rollerX, ridge-eave)
const hingeX = -.625
export const paneWidth = 1.25
const seat = ridge+.12
const truss = 1.54
const rows = [-truss,0,truss]
const slabWidth = 9.32
const slabDepth = 6.29
const underside = -.328
const foot = .49
const braceHeight = ridge-.65
const pinX = paneWidth-.074
const pinY = -.039
export const lift = {
    x:foot-hingeX, y:braceHeight-seat,
    pinDiameter:.098, pinColor:charcoal,
    footDiameter:.123, footColor:pine,
    length:.706,
    stages:[
        {diameter:.084,color:0x526669},
        {diameter:.063,color:0x9dacae},
        {diameter:.046,color:0xe7eeed}
    ]
}

// The two telescopes have the same section through the hinge, brace and moving pin.
export function ventPose(opening) {
    const angle = opening*.011
    const cos = Math.cos(angle)
    const sin = Math.sin(angle)
    const dx = pinX*cos-pinY*sin-lift.x
    const dy = pinX*sin+pinY*cos-lift.y
    const span = Math.hypot(dx,dy)

    return {angle,tilt:Math.atan2(-dx,dy),middle:span/2,inner:span-lift.length/2}
}

// Only the visible grow-light beam gets a logarithmic response at low power.
export function beamOpacity(power,heating) {
    return heating ? power : Math.log10(1+9*power)
}

export function greenhouse() {
    const scene = new T.Scene()
    const block = new T.BoxGeometry()
    const soft = new RoundedBoxGeometry(1,1,1,1,.032)
    const rod = new T.CylinderGeometry(.5,.5,1,20)
    const stem = new T.CylinderGeometry(.5,.5,1,6)
    const fruit = new T.SphereGeometry(.5,16,12)
    const stone = new T.IcosahedronGeometry(.5,0)
    const metal = new T.MeshPhongMaterial({shininess:34,specular:0x344446})
    const matte = new T.MeshLambertMaterial({side:T.DoubleSide})
    const gloss = new T.MeshPhongMaterial({specular:0x876353,shininess:35})
    const panels = new T.MeshBasicMaterial({color:0xb8edff,opacity:.125,transparent:true,depthWrite:false,side:T.DoubleSide})
    const fixed = new Map()
    let seed = 891

    function rand() {
        seed = (seed * 16807) % 2147483647

        return seed / 2147483647
    }

    function group(name, x=0, y=0, z=0, parent=scene) {
        const assembly = new T.Group()
        assembly.name = name
        assembly.position.set(x,y,z)
        parent.add(assembly)

        return assembly
    }

    // Only fixed parts are batched. Each moving assembly retains its own transform.
    function part(shape, color, x,y,z, w,h,d, parent=scene, material=metal) {
        const mesh = new T.Mesh(shape,material)
        mesh.position.set(x,y,z)
        mesh.scale.set(w,h,d)
        if (parent === scene && color !== null) {
            const key = shape.id + '/' + material.id
            if (!fixed.has(key)) {
                fixed.set(key,[])
            }
            fixed.get(key).push([mesh,color])
        } else {
            if (color !== null) {
                mesh.material = material.clone()
                mesh.material.color.setHex(color)
                mesh.castShadow = true
                mesh.receiveShadow = true
            }
            parent.add(mesh)
        }

        return mesh
    }

    function link(shape, color, a,b, radius, parent=scene, material=metal) {
        const diff = new V(...b).sub(new V(...a))
        const mid = new V(...a).addScaledVector(diff,.5)
        const mesh = part(shape,color,...mid,radius,diff.length(),radius,parent,material)
        mesh.quaternion.setFromUnitVectors(up,diff.normalize())

        return mesh
    }

    function rail(a,b,size,color=trim,parent=scene) {
        return link(block,color,a,b,size,parent)
    }

    function tube(a,b,size,color=steel,parent=scene) {
        return link(rod,color,a,b,size,parent)
    }

    function sheet(parent,w,h,material,x,y,z) {
        const plane = new T.Mesh(new T.PlaneGeometry(w,h),material)
        plane.position.set(x,y,z)
        parent.add(plane)

        return plane
    }

    const room = new T.HemisphereLight(0xfffdf5,0xb59e8b,1.5)
    const sun = new T.DirectionalLight(0xfff3db,1.86)
    sun.position.set(-5,9,7)
    sun.castShadow = true
    sun.shadow.mapSize.set(2048,2048)
    Object.assign(sun.shadow.camera,{left:-7,right:7,bottom:-7,top:7,near:1,far:28})
    sun.shadow.normalBias = .012
    sun.shadow.bias = -.00012
    const rim = new T.DirectionalLight(0xbde9ff,1.8)
    rim.position.set(1,5,-5)
    scene.add(room,sun,rim)

    const shades = []

    function mountShade(track,key,travel,scale=1) {
        track.scale.set(scale,scale,1)
        const reach = travel/scale
        const length = Math.abs(reach)

        // Fixed-width cloth with a moving batten parallel to the full length of the roller.
        const cloth = group('Fabric',0,0,0,track)
        part(block,0xf6a71d,reach/2,0,0,length,.105,depth,cloth,matte)
        for (let k=0;k<14;k++) {
            const z = -half + (k+.5)*depth/14
            part(block,0xffcf56,reach/2,.054,z,length,.009,.137,cloth,matte)
            part(block,0xffe6a3,reach/2,.055,z+.076,length,.009,.012,cloth,matte)
        }
        part(block,0xffdd76,reach/2,0,half+.003,length,.036,.01,cloth)

        const batten = group('Leading bar',0,0,0,track)
        tube([0,0,-half-.03],[0,0,half+.03],.135,pine,batten)
        tube([0,0,-half-.02],[0,0,half+.02],.237,0xffb523,track)
        for (const end of [-1,1]) {
            tube([0,0,end*half],[0,0,end*(half+.068)],.27,pine,track)
            tube([0,0,end*(half+.068)],[0,0,end*(half+.08)],.183,0xffc442,track)
            tube([0,0,end*(half+.08)],[0,0,end*(half+.09)],.069,charcoal,track)
            tube([0,0,end*half],[0,0,end*(half+.06)],.16,trim,batten)
        }
        shades.push({key,cloth,batten,reach})
    }

    for (const side of [-1,1]) {
        const x = side*width/2
        const base = side*rollerX
        for (const z of [-half,half]) {
            part(soft,pine,x,eave/2,z,.135,eave,.135)
            part(soft,steel,x,.22,z,.17,.28,.17)
            part(soft,trim,x,.17,z,.18,.27,.18)
            part(soft,pine,x,eave,z,.18,.18,.18)
            part(block,trim,x-side*.05,eave/2,z+.065,.018,eave-.15,.012)
        }
        rail([x,eave,-half],[x,eave,half],.12,pine)
        rail([x,.11,-half],[x,.11,half],.14,pine)
        rail([base,ridge,-half],[base,ridge,half],.1,pine)
        for (const z of [-half,...rows,half]) {
            const outside = Math.abs(z)===half
            rail([base,ridge,z],[x,eave,z],outside ? .114 : .042,outside?pine:trim)
            if (Math.abs(z)===truss) {
                const end = rollerX+(ridge-braceHeight)/Math.tan(slope)
                rail([side*foot,braceHeight,z],[side*end,braceHeight,z],.05,trim)
                rail([side*foot,braceHeight,z],[side*.625,ridge,z],.056,pine)
            }
            if (!outside) {
                part(block,trim,x,1.5,z,.042,3,.045)
            }
        }

        sheet(scene,depth,eave-.12,panels,x,1.54,0).rotation.y = pi/2
        const roofGlass = sheet(scene,run,depth,panels,(x+base)/2,(eave+ridge)/2+.035,0)
        roofGlass.rotation.set(-pi/2,0,-side*slope,'ZXY')
        const track = group(side<0?'East shade':'West shade',base,ridge+.14,0)
        track.rotation.z = -side*slope
        mountShade(track,side<0?'east':'west',side*run)
    }

    for (const z of [-half,half]) {
        rail([-rollerX,ridge,z],[rollerX,ridge,z],.112,pine)
        rail([-4,eave,z],[4,eave,z],.074,pine)
        for (const sign of [-1,1]) {
            rail([sign*2.7,eave,z],[sign*4,eave-.68,z],.054,trim)
        }
    }

    for (const x of [hingeX,hingeX+paneWidth]) {
        part(block,pine,x,seat-.111,0,.104,.123,depth)
    }
    // One fixed hinge axis and one rigid body for the entire sash.
    const hatch = group('Ridge vent',hingeX,seat,0)
    const glass = new T.MeshPhongMaterial({
        color:0x91cbe0,transparent:true,opacity:.52,shininess:55,specular:0xe9fdff,side:T.DoubleSide,depthWrite:false
    })
    const pane = part(block,null,paneWidth/2,0,0,paneWidth,.024,depth,hatch,glass)
    pane.name = 'Rigid pane'
    for (const x of [0,paneWidth]) {
        rail([x,0,-half],[x,0,half],.076,pine,hatch)
        rail([x,.04,-half],[x,.04,half],.018,steel,hatch)
    }
    for (const z of [-half,half]) {
        rail([0,0,z],[paneWidth,0,z],.093,pine,hatch)
        rail([0,.009,z+Math.sign(z)*.048],[paneWidth,.009,z+Math.sign(z)*.048],.028,0xa4e3eb,hatch)
    }
    tube([hingeX,seat,-half-.06],[hingeX,seat,half+.06],.113,trim)
    tube([hingeX,seat,half+.06],[hingeX,seat,half+.07],.065,steel)

    // The compact roller and its brackets sit on the outer face of the sash.
    const inset = .087
    const cover = group('Vent shade',inset,inset,0,hatch)
    for (const z of [-half,half]) {
        rail([inset,0,z],[inset,inset,z],.05,trim,hatch)
    }
    mountShade(cover,'ventShade',paneWidth-inset,.38)

    const lifts = []
    const {length,stages,pinDiameter,footDiameter} = lift
    for (const z of [-truss,truss]) {
        tube([hingeX,seat,z-.097],[hingeX,seat,z+.097],.146,steel)
        const pin = group('Lift attachment',pinX,pinY,z,hatch)
        part(fruit,lift.pinColor,0,0,0,pinDiameter,pinDiameter,pinDiameter,pin)
        const ram = group('Lift strut',foot,braceHeight,z)
        const [,middle,inner] = stages.map(({diameter,color}) =>
            part(rod,color,0,length/2,0,diameter,length,diameter,ram))
        part(fruit,lift.footColor,foot,braceHeight,z,footDiameter,footDiameter,footDiameter)
        lifts.push({ram,middle,inner})
    }

    function roof(state) {
        const vent = ventPose(state.roof)
        let changed = hatch.rotation.z!==vent.angle
        for (const {key,cloth,batten,reach} of shades) {
            const extension = state[key]/100
            changed ||= cloth.scale.x!==extension
            cloth.visible = extension>0
            cloth.scale.x = extension
            batten.position.x = reach*extension
        }

        hatch.rotation.z = vent.angle
        for (const {ram,middle,inner} of lifts) {
            ram.rotation.z = vent.tilt
            middle.position.y = vent.middle
            inner.position.y = vent.inner
        }

        return changed
    }

    // Shared slab, paved aisle and the planted verge.
    part(soft,0x697f7e,0,underside+.104,0,slabWidth-.02,.207,slabDepth-.03)
    part(soft,0xdbcdb1,0,-.112,0,slabWidth,.155,slabDepth)
    part(block,0x6da44e,0,-.022,0,9.21,.06,6.15)
    part(block,0xa69b85,0,.026,0,8.05,.071,5.06)
    for (let i=0;i<8;i++) {
        for (let j=0;j<7;j++) {
            if (j<6 || i===3 || i===4) {
                part(soft,[0xe7d6b7,0xd1c4aa,0xe2d6c1][(i+j)%3],i-3.5,.07,j*.812-2.125,.986,.036,j===6 ? .61 : .795)
            }
        }
    }

    for (let i=0;i<365;i++) {
        const s = i%2?1:-1
        const x = i%4<2?s*(4.15+rand()*.41):s*(1.12+rand()*3.36)
        const z = i%4<2?rand()*5.82-2.91:(i%8>=4?1:-1)*(2.68+rand()*.34)
        const h = .07+rand()*.13
        for (let j=-1;j<2;j++) {
            const blade = part(stone,[0x548c36,0x8dbc41,0x367f39][1+j],x+j*.033,h*.42,z,.042,h,.056,scene,matte)
            blade.rotation.z = j*-.66
        }
        if (i%6===0) {
            for (let j=0;j<5;j++) {
                part(stone,0xfffceb,x+.036*Math.cos(j*2*pi/5),h+.024+.03*Math.sin(j*2*pi/5),z,.052,.052,.052)
            }
            part(stone,0xffba24,x,h+.024,z+.023,.04,.04,.04)
        }
    }

    function plaque(x, text) {
        const canvas = document.createElement('canvas')
        canvas.width = 480
        canvas.height = 144
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = '#0c4440'
        ctx.fillRect(0,0,480,144)
        ctx.strokeStyle = '#fadd9c'
        ctx.lineWidth = 6
        ctx.strokeRect(6,6,468,132)
        ctx.fillStyle = '#fff6db'
        ctx.font = 'bold 92px sans-serif'
        ctx.textAlign = 'center'
        ctx.fillText(text,240,105)
        const map = new T.CanvasTexture(canvas)
        map.colorSpace = T.SRGBColorSpace
        map.anisotropy = 4
        sheet(scene,1.14,.342,new T.MeshBasicMaterial({map}),x,.427,2.371)
    }

    // One curved, folded blade shared by all leaf clusters.
    const leaf = new T.BufferGeometry()
    const blade = []
    const triangles = []
    for (let i=0;i<=6;i++) {
        const u = i/6
        for (const edge of [-1,0,1]) {
            const envelope = Math.sin(pi*u)**.74
            blade.push(u,.16*envelope-.074*Math.abs(edge)*envelope-.085*u*u,.295*edge*envelope)
        }
        if (i<6) {
            for (const j of [3*i,3*i+1]) {
                triangles.push(j,j+1,j+3,j+3,j+1,j+4)
            }
        }
    }
    leaf.setAttribute('position',new T.Float32BufferAttribute(blade,3))
    leaf.setIndex(triangles)
    leaf.computeVertexNormals()

    function sprig(x,y,z,angle,size,lift) {
        const green = [0x2a873b,0x468f23,0x72aa27,0x299741,0x216135,0x60b538][Math.floor(rand()*6)]
        const obj = part(leaf,green,x,y,z,size,size,size,scene,matte)
        obj.rotation.set(rand()*.96-.48,-angle,lift,'YZX')
    }

    function vine(x,z,h) {
        const root = .747
        link(stem,0x598531,[x,root,z],[x,root+h,z],.05)
        link(stem,0xd2ab70,[x+.06,root,z-.06],[x+.06,root+h+.14,z-.06],.032)
        for (let b=0;b<11;b++) {
            const a = b*2.39+x+z
            const length = (.26+rand()*.17)*(1-b*.039)
            const y = root+h*(.12+b*.084)
            const dx = Math.cos(a)*length
            const dz = Math.sin(a)*length
            link(stem,0x50852d,[x,y,z],[x+dx,y+.129,z+dz],.021)
            sprig(x+dx,y+.129,z+dz,a,.46+rand()*.20,.07+rand()*.65)
            for (const side of [-1,1]) {
                sprig(x+dx*.7,y+.1,z+dz*.7,a+side*.97,length*1.28,.4-rand()*.8)
            }
        }

        for (let bunch=0;bunch<2;bunch++) {
            const y = root+h*(.44+bunch*.39)
            const dx = (bunch ? .29 : -.246)*Math.sign(x)
            const zf = z+.38
            link(stem,0x578028,[x,y,z],[x+dx,y-.029,zf],.024)
            for (let j=0;j<3;j++) {
                const px = x+dx+(j-1)*.112
                const py = y-(j===1 ? .26 : .09)-rand()*.044
                const pz = zf+(j===1 ? .1 : 0)
                const red = [0xe53513,0xff481b,0xed2814,0xff6021,0xf5451a][Math.floor(rand()*5)]
                part(fruit,red,px,py,pz,.242,.225,.236,scene,gloss)
                part(stone,0x41712b,px,py+.109,pz,.168,.049,.153,scene,matte)
                link(stem,0x36662f,[x+dx,y,zf],[px,py+.1,pz],.013)
            }
        }
    }

    const eastLights = []
    const westLights = []
    for (const [side,lights] of [[-1,eastLights],[1,westLights]]) {
        const x = 2.37*side
        part(block,0x493222,x,.415,0,2.365,.663,4.36,scene,matte)
        for (const end of [-1,1]) {
            for (let j=0;j<3;j++) {
                const y = .2+j*.214
                const color = [0xb96736,0xd88341,0xe49c56][j]
                part(soft,color,x,y,end*2.235,2.55,.208,.114)
                part(soft,color,x+end*1.236,y,0,.102,.208,4.46)
            }
            for (let k=0;k<8;k++) {
                part(block,0xca793a,x,.205+k*.064,end*2.293,2.307,.006,.003,scene,matte)
            }
            part(soft,0xf0af6c,x,.757,end*2.228,2.674,.107,.18)
            part(soft,0xf0af6c,x+end*1.237,.757,0,.171,.107,4.424)
            for (const edge of [-1,1]) {
                part(soft,0x496261,x+edge*1.185,.409,end*2.276,.132,.649,.113)
                for (const y of [.196,.643]) {
                    part(fruit,steel,x+edge*1.185,y,end*2.339,.061,.061,.032)
                }
            }
        }
        plaque(x,side<0?'E A S T':'W E S T')
        for (const [i,z] of rows.entries()) {
            lights.push(fixture(x,2.644,z,2.34,false))
            for (let j=-1;j<2;j++) {
                vine(x+j*.776,-1.48+i*1.39,1.16+rand()*.48)
            }
        }
    }

    // Irrigation and test pot in the front aisle.
    const zPot = 2.245
    part(new T.CylinderGeometry(.405,.307,.571,48),0xb35434,0,.377,zPot,1,1,1)
    part(rod,0xee8044,0,.665,zPot,.899,.15,.899)
    part(rod,0x47312a,0,.742,zPot,.78,.018,.78)
    part(soft,steel,.232,.967,zPot,.041,.45,.041)
    part(soft,0x365966,.232,1.167,zPot,.196,.146,.069)
    part(block,0x94d8c6,.232,1.167,zPot+.037,.139,.08,.008)
    tube([-.156,.75,zPot],[-.156,1.11,zPot],.026,0x4d9634)
    for (let j=0;j<5;j++) {
        sprig(-.156,.835+j*.064,zPot,j*2.37,.318,.94-rand()*.61)
    }
    tube([.7,.1,zPot],[.7,1.978,zPot],.085,pine)
    tube([.7,1.978,zPot],[.036,1.978,zPot],.085,pine)
    tube([.036,1.978,zPot],[.036,1.858,zPot],.085,pine)
    for (const x of [.036,.7]) {
        part(fruit,pine,x,1.978,zPot,.099,.099,.099)
    }
    part(rod,0x17637f,.036,1.83,zPot,.186,.126,.186)
    const water = group('Water dose',.036,.76,zPot)
    const dropShape = new T.LatheGeometry([
        new T.Vector2(0,-.073),new T.Vector2(.048,-.059),new T.Vector2(.067,-.023),
        new T.Vector2(.062,.014),new T.Vector2(.026,.062),new T.Vector2(0,.122)
    ],16)
    const blue = new T.MeshPhongMaterial({color:0x138ffe,emissive:0x1098ef,emissiveIntensity:.52,specular:0xffffff})
    for (let i=0;i<4;i++) {
        const drop = group('Drop',0,0,0,water)
        part(dropShape,null,0,0,.028,1,1,1,drop,blue)
        part(fruit,0xe3ffff,-.018,.001,.09,.024,.04,.019,drop)
    }
    for (let i=0;i<12;i++) {
        const a = i*pi/6
        const splash = part(fruit,null,.103*Math.cos(a),.053+rand()*.064,.106*Math.sin(a),.033,.084,.033,water,blue)
        splash.rotation.set(0,-a,-.74,'YXZ')
    }

    // Cutaway beams are attached to the same physical fixtures seen by both cameras.
    function fixture(x,y,z,length,heating) {
        const color = heating?0xff8226:0xffedb5
        const base = new T.MeshBasicMaterial()
        const lamp = new T.PointLight(color,0,heating?2.36:2.65,1.4)
        lamp.position.set(x,y-.182,z)
        scene.add(lamp)
        if (heating) {
            for (const sign of [-1,1]) {
                part(soft,steel,sign*.55,2.896,z,.08,.28,.085)
            }
            part(soft,steel,x,y,z,1.65,.365,.54)
            part(soft,0xb5c4ba,x,y-.156,z+.134,1.69,.048,.327)
            part(soft,charcoal,x,y,z+.25,1.508,.316,.125)
            for (const dy of [-.074,.039]) {
                part(soft,null,x,y+dy,z+.317,1.376,.057,.032,scene,base)
            }
            for (let j=-5;j<=5;j++) {
                part(block,pine,j*.135,y,z+.335,.018,.273,.015)
            }
        } else {
            for (const dx of [-.839,.839]) {
                const px = x+dx
                const top = ridge-(Math.abs(px)-rollerX)*Math.tan(slope)
                tube([px,y,z],[px,top,z],.021,steel)
                part(rod,steel,px,y+.079,z,.083,.15,.083)
                part(soft,pine,px,top-.036,z,.106,.106,.242)
            }
            part(soft,pine,x,y,z,length,.131,.361)
            part(soft,steel,x,y+.066,z,length-.087,.018,.324)
            for (let j=-8;j<=8;j++) {
                part(soft,0xffffff,x+j*.126,y-.077,z+.048,.093,.068,.36,scene,base)
            }
        }

        // Blend the near face of each expanding beam over the foliage. Opaque frame members still occlude it.
        const light = new T.ShaderMaterial({
            transparent:true,depthWrite:false,side:heating ? T.DoubleSide : T.FrontSide,

            uniforms:{opacity:{value:0},tint:{value:new T.Color(color)}},
            vertexShader:`
                varying vec2 tex;
                void main() {
                    tex=normal.y==0.0 ? uv : vec2(0.);
                    vec3 p=position;
                    p.z*=1.0+5.4*(1.0-uv.y);
                    p.x*=1.0+.43*(1.0-uv.y);
                    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
                }
            `,
            fragmentShader:`
                varying vec2 tex;
                uniform float opacity;
                uniform vec3 tint;
                void main() {
                    float edge=smoothstep(.0,.20,min(tex.x,1.-tex.x));
                    float fade=${heating ? 'tex.y*tex.y*.72' : 'pow(tex.y,.4)'};
                    vec3 glow=${heating ? 'tint' : 'mix(tint,vec3(1.,1.,.96),smoothstep(.63,.98,tex.y))'};
                    gl_FragColor=vec4(glow,opacity*edge*fade);
                }
            `
        })
        if (heating) {
            sheet(scene,length,1.24,light,x,y-.78,z+.16)
        } else {
            const beam = new T.Mesh(new T.BoxGeometry(length,1.84,.36),light)
            beam.position.set(x,y-1,z)
            scene.add(beam)
        }

        return level => {
            const power = level/100
            const opacity = beamOpacity(power,heating)
            base.color.setHex(0x415853).lerp(new T.Color(heating?0xff8216:0xffffff),Math.min(1,opacity*1.6))
            light.uniforms.opacity.value = opacity
            lamp.intensity = power*(heating?2.4:6.2)
        }
    }

    const heat = fixture(0,2.699,half,1.57,true)
    const shimmer = group('Radiant heat',0,3.126,half+.04)
    const amber = new T.MeshBasicMaterial({color:0xffac33})
    for (const x of [-.188,0,.188]) {
        const path = new T.CatmullRomCurve3(Array.from({length:13},(_,k)=>
            new V(x+Math.sin(k/12*pi*2)*.034,k*.023,0)))
        part(new T.TubeGeometry(path,15,.021,7,false),null,0,0,0,1,1,1,shimmer,amber)
    }

    for (const items of fixed.values()) {
        const first = items[0][0]
        const batch = new T.InstancedMesh(first.geometry,first.material,items.length)
        batch.castShadow = true
        batch.receiveShadow = true
        items.forEach(([mesh,color],i)=>{
            mesh.updateMatrix()
            batch.setMatrixAt(i,mesh.matrix)
            batch.setColorAt(i,new T.Color(color))
        })
        scene.add(batch)
    }
    fixed.clear()

    function pose(state) {
        const moved = roof(state)
        eastLights.forEach(setPower=>setPower(state.eastLED))
        westLights.forEach(setPower=>setPower(state.westLED))
        heat(state.heater)
        shimmer.visible = state.heater>0
        water.visible = state.water>0 && state.flow<1
        for (let i=0;i<4;i++) {
            const t = (state.flow*state.water/8+i/4)%1
            water.children[i].position.y = .94-.87*t*t
        }

        const direction = T.MathUtils.clamp((state.solar_west-state.solar_east)/120,-8,8)
        const changed = moved || direction!==sun.position.x
        sun.position.x = direction
        sun.intensity = 1.1 + Math.min(Math.max(state.solar_east,state.solar_west)/900,1.35)

        return changed
    }

    return {scene,pose,hatch}
}
