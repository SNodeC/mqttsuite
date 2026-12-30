import {beamOpacity,lift,paneWidth,ventPose} from './model.js'

const leaf = `<g id="sprig">
  <path d="M0 0Q-16-29-44-22Q-42 6 0 0" fill="#28754a"/>
  <path d="M0 0Q-13-17-44-22Q-13-5 0 0" fill="#6fb743"/>
  <path d="M-23-8Q-21-26-33-36Q-47-28-23-8" fill="#3c9651"/>
  <path d="M-10-4Q-28 15-41 4Q-34-10-10-4" fill="#228154"/>
  <path d="M2 2Q-22-9-33-16" fill="none" stroke="#285d32" stroke-width="1.6"/>
</g>`
const fruit = `<g id="fruit">
  <circle r="10.6" fill="url(#tomato)"/>
  <path d="M0-8l-7-2 5-1 2-5 2 5 6 1-7 2-1 4Z" fill="#235637"/>
  <ellipse cx="-4.2" cy="-4" rx="2.1" ry="1.4" fill="#ffb88a"/>
</g>`

function repeat(n,render) {
  return Array.from({length:n},(_,i) => render(i)).join('')
}

function plant(i) {
  const x = 186+i*85+(i>2 ? 200 : 0)
  const h = [1,1.22,.96,1.13,.91,1.22][i]
  const leaves = repeat(10,j => {
    const sign = j%2 === 0 ? 1 : -1
    const scale = 1.17-j*.035

    return `<use href="#sprig" transform="translate(${4*Math.sin(j)} ${-j*13-9}) rotate(${Math.cos(j+i)*21}) scale(${sign*scale} ${scale})"/>`
  })
  const tomatoes = repeat(2,k => {
    const fx = ((i+k)%2 ? 1 : -1)*(14+i%3*3)

    return `<g transform="translate(${fx} ${-30-k*54}) scale(${1/h+.04})">
      <path d="M${-fx} -25Q0 -30 0 0" stroke="#4d7733" stroke-width="3" fill="none"/>
      <use href="#fruit" x="-7" y="-4"/><use href="#fruit" x="10"/><use href="#fruit" y="12"/>
    </g>`
  })

  return `<g transform="translate(${x} 431) scale(1 ${h})">
    <path d="M-6 0V-153" stroke="#cca675" stroke-width="5"/>
    <path d="M0 0C11-37-15-97 5-145" stroke="#3f7b3b" fill="none" stroke-width="5"/>
    ${leaves}${tomatoes}</g>`
}

function landscape() {
  const hills = repeat(20,i => `<g transform="translate(${i*57-38} 414) scale(${.6+.47*Math.sin(i*31)**2})">
    <path d="M0 -48V24" stroke="#619e80" stroke-width="8"/>
    <ellipse cy="-63" rx="31" ry="62" fill="${i%2 ? '#7cb799' : '#9dceb0'}"/>
    <path d="M0 2v-95m0 61 19-25M0-50l-15-17" stroke="#609f7f" stroke-width="4" fill="none" opacity=".66"/>
  </g>`)
  const grass = repeat(100,i => `<path d="M${i*11} ${464+64*Math.cos(i*33)**2}l-5 -12 7 6 3 -13 1 11 8 -6 -5 14Z" fill="${i%2 ? '#84b962' : '#69a958'}"/>`)

  return `<svg viewBox="0 0 1000 590" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#b9e3f6"/><stop offset=".62" stop-color="#f8fcf0"/></linearGradient>
      <linearGradient id="lawn" x2="0" y2="1"><stop stop-color="#bcd98a"/><stop offset="1" stop-color="#83bf70"/></linearGradient>
      <path id="cloud" d="M0 0Q-30-35 16-39Q37-89 84-59Q110-61 115-30Q154-26 145 0Z" fill="#fff" opacity=".76"/>
    </defs>
    <rect width="1000" height="590" fill="url(#sky)"/>
    <use href="#cloud" transform="translate(255 122) scale(.8)"/>
    <use href="#cloud" transform="translate(755 172) scale(1.05)"/>
    <use href="#cloud" transform="translate(-60 226) scale(1.25)"/>
    <path d="M0 322Q185 121 427 352Q713 119 1000 294V480H0" fill="#bddcca"/>
    <path d="M0 244Q272 276 521 387Q808 234 1000 328V475H0" fill="#9dceb7"/>
    <path d="M0 328Q572 438 1000 284V475H0" fill="#88bfa7"/>
    ${hills}
    <path d="M0 389Q330 370 650 390T1000 385V590H0" fill="url(#lawn)"/>
    ${grass}
  </svg>`
}

function bed(x, label) {
  return `<g transform="translate(${x} 0)">
    <path d="M0 428h260v63H0Z" fill="#b46535"/>
    <rect y="431" width="260" height="24" rx="2" fill="#d48a4b"/>
    <rect y="458" width="260" height="23" rx="2" fill="#cb7e44"/>
    <rect x="-3" y="420" width="266" height="12" rx="3" fill="#edaa65"/>
    <rect x="74" y="438" width="112" height="38" rx="8" fill="#205743" stroke="#f1e4be" stroke-width="2"/>
    <text x="130" y="464" fill="#fffdf0" font-size="21" font-weight="680" text-anchor="middle" letter-spacing="2">${label}</text>
    ${repeat(2,i=>`<g transform="translate(${i*235+5} 0)"><rect y="431" width="15" height="57" rx="2" fill="#645948"/>
      <circle cx="7" cy="440" r="2" fill="#c6bd92"/><circle cx="7" cy="476" r="2" fill="#c6bd92"/></g>`)}
  </g>`
}

function roof(side, name) {
  return `<g transform="translate(500 134) scale(${side} 1) rotate(19)">
    <rect width="400" height="10" y="9" fill="#498184"/>
    <g transform="translate(55 2)">
      <g id="${name}-cloth">
        <rect y="-5" width="327" height="13" fill="#bb6d19"/>
        <rect y="-11" width="327" height="13" fill="url(#stripes)" rx="1"/>
        <rect y="-3" width="327" height="3" fill="#ffc149"/>
      </g>
      <rect id="${name}-end" y="-14" width="7" height="23" fill="#365951" rx="3"/>
      <circle r="14" fill="#2c5851"/>
      <circle r="9" fill="#ffc858"/>
      <circle r="4" fill="#98622d"/>
    </g></g>`
}

export function makeIllustration(plot) {
  const ventScale = 107/paneWidth
  const [barrel,sleeve,piston] = lift.stages.map(({diameter,color}) =>
    `<rect x="${-diameter/2}" y="${-lift.length/2}" width="${diameter}" height="${lift.length}" fill="#${color.toString(16)}"/>`)

  const section = document.createElement('div')
  section.id = 'section'
  section.innerHTML = landscape() + `<svg viewBox="0 0 1000 590" role="img" aria-label="Front section of the tomato greenhouse">
  <defs>
    <linearGradient id="grow-beam" x2="0" y2="1">
      <stop stop-color="#fffff5"/>
      <stop offset=".32" stop-color="#ffec96" stop-opacity=".87"/>
      <stop offset=".72" stop-color="#ffda64" stop-opacity=".64"/>
      <stop offset=".9" stop-color="#ffda64" stop-opacity=".4"/>
      <stop offset="1" stop-color="#ffda64" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="tomato" cx=".35" cy=".29" r=".8"><stop stop-color="#ff7540"/><stop offset=".58" stop-color="#ec3820"/><stop offset="1" stop-color="#ae2717"/></radialGradient>
    <linearGradient id="panes" x2="0" y2="1"><stop stop-color="#effaff"/><stop offset=".7" stop-color="#ccede6"/><stop offset="1" stop-color="#a1ceb0"/></linearGradient>
    <pattern id="stripes" width="26" height="10" patternUnits="userSpaceOnUse"><rect width="26" height="10" fill="#ffaf26"/><rect width="13" height="10" fill="#ffe59a"/></pattern>
    ${leaf}${fruit}
    <clipPath id="frame"><path d="M120 275 500 144 880 275V487H120Z"/></clipPath>
  </defs>
  <g id="sky-sun" transform="translate(150 145)">
    <circle r="66" fill="#fffcbd" opacity=".28"/><circle r="44" fill="#fff5a8"/>
    <circle r="38" fill="#ffce55"/>
    ${repeat(12,i=>`<path d="M0 51v9" stroke="#ffdc70" stroke-width="5" stroke-linecap="round" transform="rotate(${i*30})"/>`)}
  </g>
  <path d="M673 95q10-2 16 7 3-10 15-12M711 113q6-2 10 5 3-7 10-8" fill="none" stroke="#548ba0" stroke-width="3" stroke-linecap="round"/>
  <ellipse cx="505" cy="501" rx="430" ry="24" fill="#335c38" opacity=".27"/>
  <rect x="95" y="486" width="810" height="20" rx="5" fill="#629085"/>
  <rect x="95" y="484" width="810" height="12" rx="5" fill="#e1e6d6"/>
  <g clip-path="url(#frame)">
    <rect x="110" y="130" width="780" height="360" fill="url(#panes)" opacity=".84"/>
    <rect id="east-light" x="115" y="140" width="385" height="350" fill="#fff29d"/>
    <rect id="west-light" x="500" y="140" width="385" height="350" fill="#fff29d"/>
    <path d="M110 458H890V496H110Z" fill="#b6b99b"/>
    <path d="M110 472H890M404 490l33-32M596 490l-33-32" fill="none" stroke="#fef8d5" stroke-width="3"/>
    <path d="M225 172 110 413M303 160 133 493M628 142 449 490M811 180 676 473" stroke="white" opacity=".38" stroke-width="28"/>
    <path d="M246 223V488M374 182V488M500 143V487M626 182V488M754 223V488M120 365H880" stroke="#83aaa4" opacity=".7" stroke-width="6"/>
    <path d="M246 223V488M374 182V488M500 143V487M626 182V488M754 223V488" stroke="#f3fcf4" opacity=".86" stroke-width="3"/>
    <path d="M120 278H880" stroke="#527b74" stroke-width="9"/>
    <path d="M120 276H880" stroke="#e9f4e9" stroke-width="5"/>
    <rect x="433" y="239" width="134" height="34" rx="6" fill="#294847"/>
    <g id="heater"><path d="M438 273H562L594 345H406Z" fill="#ffb053" opacity=".42"/>
      <path d="M445 249H555 M445 262H555" stroke="#ff8f2f" stroke-width="6" stroke-dasharray="8 3"/></g>
    ${repeat(6,plant)}
    ${['eastLED','westLED'].map((key,i)=>`<g transform="translate(${270+i*460} 257)">
      <path d="M-65 -24V0 M65 -60V0" stroke="#487267" stroke-width="3"/>
      <rect x="-104" y="-10" width="208" height="13" rx="4" fill="#204b49"/>
      <g id="${key}"><path d="M-94 3 H94 L145 172 H-145Z" fill="url(#grow-beam)" filter="blur(4px)"/>
        <path d="M-96 2 H96" stroke="#fff" stroke-dasharray="9 3" stroke-width="8"/></g></g>`).join('')}
    ${bed(141,'EAST')}${bed(599,'WEST')}
    <path d="M581 460V329H505V348" fill="none" stroke="#205269" stroke-width="8" stroke-linejoin="round"/>
    <rect x="492" y="342" width="26" height="11" rx="4" fill="#147ba1"/>
    <path d="M457 432h87l-10 52h-67Z" fill="#af512e"/>
    <path d="M466 438h63l-8 43h-48Z" fill="#d86d40"/>
    <rect x="452" y="422" width="97" height="16" rx="4" fill="#f19259"/>
    <ellipse cx="500" cy="424" rx="44" ry="5" fill="#543526"/>
    <path d="M480 424v-18M528 422v-26" stroke="#376445" stroke-width="4"/>
    <rect x="519" y="384" width="19" height="18" rx="3" fill="#5a7470"/>
    <rect x="522" y="387" width="13" height="7" rx="2" fill="#c0ebbb"/>
    <use href="#sprig" transform="translate(481 414) scale(.74)"/><use href="#sprig" transform="translate(480 407) rotate(50) scale(.65)"/>
    <g id="rain" fill="#008ee8">${repeat(4,()=>'<path d="M0 -9Q-9 3 0 4Q9 3 0 -9"/>')}</g>
  </g>
  <path d="M118 487V275L500 143 882 275V487" stroke="#315953" fill="none" stroke-width="16" stroke-linejoin="round"/>
  <path d="M120 487V277L500 146 880 277V487" stroke="#eef8ee" fill="none" stroke-width="7"/>
  <path d="M111 475h18m742 0h18" stroke="#355954" stroke-width="21"/>
  ${roof(-1,'east')}${roof(1,'west')}
  <g transform="translate(447 140)">
    <g id="hatch"><path d="M0 0H107" stroke="#28544e" stroke-width="12" stroke-linecap="round"/><path d="M1 -2H106" stroke="#a1edee" stroke-width="4"/>
      <rect id="vent-fabric" x="6" y="-13" width="101" height="6" fill="url(#stripes)"/>
      <circle cx="6" cy="-10" r="6" fill="#d78a1c"/></g>
    <g transform="scale(${ventScale} ${-ventScale}) translate(${lift.x} ${lift.y})">
      <path d="M1.63 0H${-lift.spacing-1.63}M.09 .49L0 0M${-lift.spacing} 0l-.09 .49" fill="none" stroke="#315953" stroke-width=".054"/>
      <g id="strut" stroke="#243f42" stroke-width=".008">
        <g id="piston">${piston}
          <circle cy="${lift.length/2}" r="${lift.pinDiameter/2}" fill="#${lift.pinColor.toString(16)}"/>
        </g>
        <g id="sleeve">${sleeve}</g>
        <g transform="translate(0 ${lift.length/2})">${barrel}</g>
        <circle r="${lift.footDiameter/2}" fill="#${lift.footColor.toString(16)}"/>
      </g>
    </g>
  </g>
  </svg>`
  plot.append(section)

  function resize(w,h) {
    const scale = Math.min(w/1000,h/590)
    const backdrop = section.firstElementChild
    backdrop.style.height = scale*590+'px'
    backdrop.style.top = (h-scale*590)/2+'px'
  }

  function draw(camera) {
    const x = -50*camera.position.x/camera.right
    const y = 50*camera.position.y/camera.top
    section.style.transform = `scale(${camera.zoom}) translate(${x}%,${y}%)`
  }

  const find = id => section.querySelector('#'+id)

  function update(data) {
    for (const name of ['east','west']) {
      const fraction = data[name]/100
      find(name+'-cloth').setAttribute('transform',`scale(${fraction} 1)`)
      find(name+'-end').setAttribute('x',327*fraction-4)
      find(name+'-light').setAttribute('opacity', Math.min(1,data['solar_'+name]/1100)*(1-fraction*.8))
    }
    for (const key of ['eastLED','westLED','heater']) {
      find(key).setAttribute('opacity',beamOpacity(data[key]/100,key==='heater'))
    }

    find('vent-fabric').setAttribute('width',101*data.ventShade/100)
    const vent = ventPose(data.roof)
    find('hatch').setAttribute('transform',`rotate(${-vent.angle*180/Math.PI})`)
    find('strut').setAttribute('transform',`rotate(${vent.tilt*180/Math.PI})`)
    find('sleeve').setAttribute('transform',`translate(0 ${vent.middle})`)
    find('piston').setAttribute('transform',`translate(0 ${vent.inner})`)

    const sun = find('sky-sun')
    sun.setAttribute('transform',`translate(${data.solar_east >= data.solar_west ? 150 : 850} 145)`)
    sun.setAttribute('opacity', Math.min(1,Math.max(data.solar_east,data.solar_west)/450))
    const rain = find('rain')
    rain.setAttribute('visibility',data.flow < 1 && data.water > 0 ? 'visible' : 'hidden')
    Array.from(rain.children).forEach((drop,i) => {
      const t = (data.flow*data.water/8+i/4)%1
      drop.setAttribute('transform',`translate(${502+(i%2)*6} ${358+62*t*t})`)
    })
  }

  return {resize,draw,update}
}
