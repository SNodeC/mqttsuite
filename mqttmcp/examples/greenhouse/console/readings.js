export const sensors = [
  ['temperature','Indoor temperature','°C',-10,60,.1,'thermometer','#ed7542'],
  ['temperature_outside','Outside temperature','°C',-30,60,.1,'thermometer','#4784b9'],
  ['humidity','Air humidity','%',0,100,1,'drop','#3293d7'],
  ['soil_moisture','Soil moisture','%',0,100,1,'leaf','#319b6c'],
  ['solar_east','Solar east','W/m²',0,1500,1,'sun','#e8a01c'],
  ['solar_west','Solar west','W/m²',0,1500,1,'sun','#e8a01c'],
  ['cloud_cover','Cloud cover','%',0,100,1,'cloud','#8092aa'],
  ['daylight','Daylight','',0,1,1,'sun','#e8a01c']
]
export const actuators = {
  east:['shade/east/set','East shade','shade','closed'],
  west:['shade/west/set','West shade','shade','closed'],
  ventShade:['shade/vent/set','Vent shade','shade','closed'],
  roof:['vent/roof/set','Roof vent','vent','open'],
  eastLED:['light/east/set','East LEDs','lamp','power'],
  westLED:['light/west/set','West LEDs','lamp','power'],
  heater:['heating/infrared/set','Infrared heater','heat','power'],
  water:['water/pot/set','Water dose','tap','']
}
export const inputTopic = 'greenhouse/measurements'
export const targets = {'greenhouse/assessment':'assessment'}
for (const [name,[suffix]] of Object.entries(actuators)) {
  targets['greenhouse/'+suffix] = name
}

// Fixed demonstration rounds. Custom readings require the agent.
export const cases = [
  ['Morning',[34.8,24,82,24,820,180,15,1],[80,15,55,80,0,0,0,50],
    'Strong morning sun hits the east bed. Close the east shade to 80%, west to 15% and vent shade to 55%. Open the vent to 80% to release heat and humidity. The soil reads 24%, so request 50 mL.'],
  ['Pot rechecked',[34.8,24,82,38,820,180,15,1],[80,15,55,80,0,0,0,0],
    'The soil probe now reads 38%, so skip watering. Keep the three shades in position and the vent 80% open.'],
  ['Afternoon',[34.8,24,82,38,180,820,15,1],[15,80,55,80,0,0,0,0],
    'The brighter side has moved west. Close the west shade to 80%, east to 15% and vent shade to 55%. Keep the vent 80% open. The pot needs no water.'],
  ['Cloud cover',[34.8,24,82,38,60,65,95,1],[0,0,0,80,80,75,0,0],
    'With 95% cloud cover, retract all three shades and give the dimmer east bed a little more light. Keep the vent 80% open while the air is hot and humid.'],
  ['Cool air',[21,15,82,38,60,65,95,1],[0,0,0,40,80,75,0,0],
    'At 21 °C only humidity calls for ventilation. Open the vent to 40%. Keep the grow lights on and leave the heater off.'],
  ['Freezing winter',[15.4,-8.5,74,42,65,45,95,1],[0,0,0,0,85,90,95,0],
    'Outside it is −8.5 °C and the greenhouse is down to 15.4 °C. Close the vent and request 95% heat. Retract all shades and give the west bed more light. The soil is moist.'],
  ['Dark day',[21,16,72,38,0,0,100,1],[0,0,0,0,100,100,0,0],
    'It is daytime, but both beds receive 0 W/m² under 100% cloud. Retract the shades and run all six grow lights at full power.'],
  ['Night',[21,16,72,38,0,0,100,0],[0,0,0,0,0,0,0,0],
    'The sun is below the horizon. All six grow lights stay off despite the same 100% cloud cover and zero sunlight.'],
  ['Evening',[21,16,72,38,60,65,15,1],[0,0,0,0,0,0,0,0],
    'With fading light and little cloud, leave the shades retracted and the lamps off. Close the vent. No heating or water is needed.']
].map(([label,values,commands,text]) => ({
  label, text,
  readings:Object.fromEntries(sensors.map(([name],index) => [name,values[index]])),
  commands:Object.fromEntries(Object.keys(actuators).map((name,index) => [name,commands[index]]))
}))
