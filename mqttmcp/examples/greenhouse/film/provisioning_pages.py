"""Prepare film artwork exclusively from the recorded revision and public templates."""
import hashlib
import json
import re
import subprocess as sp
import tomllib
from pathlib import Path
from paths import BUILD, INPUTS, RECIPE, RECORDING as QUALIFIED, REVIEW, read_json as load

REPO = RECIPE.parents[3]
from art import frame, write, ft, insert, card, arrow, plot, bg, ink, minor, amber, sage, paper, edge, S, P
from PIL import Image, ImageDraw

FILES = [
    ('base.md', "The agent's fundamental role"),
    ('developer.md','Behavioural instructions'),
    ('AGENTS.md','Knowledge of the installation'),
    ('SKILL.md','Interpretation and decision-making'),
    ('first-turn.md','Initialisation'),
    ('agent.json','Incoming observations and inference triggers'),
    ('deployment.json','Architecture, connections and permissions'),
    ('mqttmcp.conf','Technical configuration'),
]
public_reference='50117eb708c7aad9d07beaeeea2c3fe523088fcc'
def git_text(path):
    return sp.check_output(['git','-C',REPO,'show',public_reference+':'+path])
sources={n:(INPUTS / "provisioning" / n).read_bytes() for n,_ in FILES}
units=dict(FILES)
pages={}
def txt(im,x,y,s,size=32,style='r',color=ink):
    assert x+ft(size,style).getlength(s) < 1905,(s,x,size)
    write(im,x,y,s,size,style,color)
def plate(key,im):
    im.save(P/(key+'.png'),compress_level=3)
def witness(key):
    return {m['topic']:m['payload'] for m in load(QUALIFIED/('evidence/'+key+'.json'))['messages']}
def verify():
    e=QUALIFIED/'private/env'; dep=load(e/'deployment.json'); cfg=tomllib.loads((e/'case/profile/config.toml').read_text())
    for name in list(sources)[:5]:
        assert sources[name]==(e/'instructions'/name).read_bytes(),name
    actual={'base.md':(e/'case/base.md').read_bytes(),'developer.md':cfg['developer_instructions'].encode(),'AGENTS.md':(e/'case/work/AGENTS.md').read_bytes(),'SKILL.md':(e/'case/work/.agents/skills/mqtt-reading/SKILL.md').read_bytes(),'first-turn.md':(e/'case/first-turn.md').read_bytes()}
    assert all(v==sources[k] for k,v in actual.items())
    template=json.loads(sources['deployment.json']); agent=json.loads(sources['agent.json']); active=load(e/'case/run/agent.json')
    assert all(v==active[k] for k,v in agent.items())
    assert len(agent['commissions'])==len(agent['allowSubscribe'])==9
    assert Path(dep['mqttmcp']['config']).read_bytes()==sources['mqttmcp.conf']
    for k in ('app-server','codex-ui'): assert template[k]==dep[k]
    assert set(template)==set(dep)
    for k in ('bridge','mqttbroker','mqttmcp','setup'):
        for field in template[k]:
            if (k,field) in [('bridge','path'),('mqttbroker','port'),('mqttmcp','port'),('setup','directory'),('setup','instructions')]: continue
            if (k,field) in [('mqttmcp','agent'),('mqttmcp','config')]:
                assert Path(dep[k][field]).name==template[k][field]
            else: assert dep[k][field]==template[k][field]
    assert len(template['mqttmcp']['mcp']['allow-publish'])==9
    assert not any(re.search(rb'/home/|/tmp/|Bearer |sk-[A-Za-z0-9]|[0-9a-f]{8}-[0-9a-f]{4}',v) for v in sources.values())
    book=git_text('mqttmcp/docs/user-guide.md').decode().split('## 16. A low-flow alarm')[1]
    assert all(t in book for t in ['factory/pump-07/alarm','factory/pump-07/assessment','"flow_l_min":12','"limit_l_min":20','cause is unknown'])
    broker_schema=json.loads(git_text('mqttmcp/bootstrap/deployment.schema.json'))
    assert {'$ref':'#/$defs/ipv4Endpoint'} in broker_schema['$defs']['mqttbroker']['allOf']
    assert broker_schema['$defs']['ipv4Endpoint']['$ref']=='#/$defs/ipEndpoint' and 'host' in broker_schema['$defs']['ipEndpoint']['properties']
    status=load(QUALIFIED/'evidence/startup-status.json')
    assert status['connected'] and status['mcpReady'] and all(status['agent'][k] for k in ['providerReady','controller','bindingReady'])
    assert witness('sunset')['greenhouse/sensor/daylight']==0
    return {'revision':'221105f9d59c485464cadcd7174279827536dc0b','digests':{n:hashlib.sha256(v).hexdigest() for n,v in sources.items()},'template_differences':['private paths and ports'],'loaded_markdown_identical':list(actual),'status':status}

def header(im,name):
    txt(im,72,48,name,54,'h')
    txt(im,72,117,units[name],35,'r',minor)
    if name=='deployment.json':
        ImageDraw.Draw(im).rounded_rectangle((1480,58,1850,121),18,fill='#f4e9d4')
        txt(im,1510,73,'Example template',33,'b')
def table(key, focus=None):
    im=frame();d=ImageDraw.Draw(im)
    txt(im,92,63,'Greenhouse provisioning',58,'h')
    txt(im,101,205,'File',35,'b'); txt(im,675,205,'What the viewer learns',35,'b')
    for i,(name,job) in enumerate(FILES):
        y=276+i*90
        if name==focus: d.rounded_rectangle((76,y-13,1844,y+59),15,fill='#f5e8c9');d.rectangle((76,y-9,83,y+53),fill=amber)
        txt(im,101,y,name,37,'m');txt(im,675,y,job,36)
        if key.startswith('return-'):
            program='codex app-server' if i < 5 else ('mqttmcp · codex-bridge · codex app-server' if i==6 else 'mqttmcp')
            txt(im,102,y+42,program,19,'m',minor)
        d.line((96,y+69,1824,y+69),fill=edge,width=1)
    plate(key,im)

def wrapped(line,width):
    result=[]
    while len(line)>width:
        cut=line.rfind(' ',1,width)
        if cut<1:cut=width
        else:cut+=1
        result.append(line[:cut]);line=line[cut:]
    return result+[line]

def source(key,name,start,end,highlight=(),foot=None,existing=False,context=None,full=True):
    im=frame();header(im,name)
    narrow=bool(context or existing or key=='deployment-broker')
    right=1260 if narrow else 1848
    panel=(68,194,right,1008)
    d=ImageDraw.Draw(im);d.rounded_rectangle(panel,24,fill=paper,outline=edge,width=2)
    raw=sources[name].decode().splitlines(); first=raw[start-1:end]
    size=32 if len(first)<=13 else 31
    pitch=42 if len(first)<=16 else 40
    width=int((right-199)/ft(size,'m').getlength('M'))
    lines=[(idx,wrapped(l,width)) for idx,l in enumerate(first,start)]
    count=sum(len(items) for _,items in lines)
    pitch=min(pitch,769//count)
    assert pitch>=size+5,(key,count,size)
    assert count*pitch<=769,(key,count,width,pitch)
    y=223
    for num,items in lines:
        assert ''.join(items)==raw[num-1]
        for j,s in enumerate(items):
            if num in highlight:
                d.rectangle((158,y-4,right-16,y+pitch-4),fill='#f4eacd')
            if j==0:write(im,139,y+2,str(num),25,'m',minor,'rt')
            txt(im,171,y,s,size,'m')
            assert 171+ft(size,'m').getlength(s)<right-13,(name,num)
            y+=pitch
    if existing:
        txt(im,1322,405,'Existing broker',37,'b')
        txt(im,1322,487,'mqttbroker.host',37,'m',amber)
    if context:
        title,still,rows=context
        if still:
            crop=(296,330,622,556) if key in ('skill-water','recall-pot') else (12,62,860,570)
            insert(im,plot(still),(1290,231,1845,640),crop=crop)
        txt(im,1299,663 if still else 295,title,31,'b')
        for i,t in enumerate(rows):txt(im,1299,(730 if still else 388)+i*63,t,25,'m',minor)
    if foot and y<790:
        d.line((171,833,right-40,833),fill=edge,width=2)
        txt(im,172,883,foot,29,'b',minor)
    plate(key,im);pages[key]={'file':name,'start':start,'end':end,'lines':lines,'walkthrough':full,'template':name=='deployment.json','existing_broker_note':existing,'source_size_px':size,'last_baseline':y-pitch}
def artwork():
    verified=verify()
    for prefix in ['files','enter-base']:table(prefix,'base.md' if prefix=='enter-base' else None)
    for k in ('agent.json','AGENTS.md','SKILL.md','deployment.json'):table('return-'+k,k)
    def sc(k,n,a,b,h=(),**kwargs):source(k,FILES[n][0],a,b,h,**kwargs)
    sc('base-role',0,1,3,[1],context=('Dark day','dark-after',['Daylight     1','Solar east   0 W/m²','Solar west   0 W/m²']))
    sc('developer-origin',1,1,3,[1],foot='A typed question receives a conversational reply.')
    sc('agents-site',2,1,5,[1,5],context=('At sunset','sunset-after',['Daylight     0','Solar east   0 W/m²','Solar west   0 W/m²']))
    sc('skill-format',3,1,12,[8,10,11])
    sc('skill-fields',3,13,23,[22])
    sc('skill-valid',3,24,27,[24,26])
    sc('skill-air',3,28,34,[33,34])
    sc('skill-night',3,35,35,[35],context=('Sunset requests','sunset-after',['East lamps    0%','West lamps    0%']))
    sc('skill-water',3,36,37,[36],context=('Test pot','sunset-after',['Fresh soil reading','Dose in millilitres']))
    sc('skill-complete',3,38,45,[40,42])
    sc('skill-dest',3,46,57,[52,53,57])
    sc('first-message',4,1,1,[1])
    sc('agent-subscriptions',5,1,14,[3,7,11,14])
    for k,a,b,h in [('agent-combined',15,28,[16]),('agent-climate',29,42,[30,37]),('agent-soil',43,56,[44]),('agent-daylight',57,77,[72]),('agent-turn',78,81,[79])]:
        sc(k,5,a,b,h)
    sc('deployment-roles',6,1,10,[3,6,8,10])
    sc('deployment-broker',6,11,17,[11,12])
    sc('deployment-existing',6,11,17,[11,12],existing=True,full=False)
    sc('deployment-grants',6,18,30,[19,25,26])
    sc('deployment-session',6,31,37,[36])
    sc('deployment-setup',6,38,44,[38,39,41])
    sc('listener',7,1,1,[1])
    sc('recall-developer',1,1,1,[1],full=False)
    sc('recall-grants',6,24,28,[25,26],full=False)
    sc('recall-conf',6,15,18,[17],full=False)
    sc('recall-shade',3,32,32,[32],context=('Afternoon inputs','afternoon-before',['Solar east   '+str(witness('afternoon')['greenhouse/measurements']['solar_east'])+' W/m²','Solar west   '+str(witness('afternoon')['greenhouse/measurements']['solar_west'])+' W/m²']),full=False)
    sc('recall-winter',3,33,34,[33,34],context=('Freezing winter','winter-before',['Outside   −8.5 °C','Inside    '+str(witness('winter')['greenhouse/measurements']['temperature'])+' °C']),full=False)
    sc('recall-pot',3,36,36,[36],context=('Watering comparison','winter-after',['Soil moisture   27%']),full=False)
    im=frame();header(im,'SKILL.md')
    lines=(QUALIFIED/'evidence/live-skill.diff').read_text().splitlines()
    for i,l in enumerate(lines[-2:]):
        assert l[0] in '-+' and ('30%' if i==0 else '25%') in l
        y=242+i*320
        txt(im,82,y,'Original' if not i else 'Changed threshold',33,'b',minor)
        d=ImageDraw.Draw(im);d.rounded_rectangle((66,y+54,1850,y+280),16,fill=paper,outline=edge,width=2)
        for j,t in enumerate(wrapped(l,98)):txt(im,94,y+77+j*45,t,29,'m',ink if not i else '#386342')
    txt(im,86,947,'Same input to both agents     •     soil_moisture = 27%',36,'b')
    plate('water-rule',im)
    im=frame();header(im,'SKILL.md')
    binary=load(QUALIFIED/'evidence/installed-tools.json')['installed']['mqttmcp']['sha256']
    assert load(QUALIFIED/'evidence/take-register.json')['binaries']['mqttmcp']['sha256']==binary
    txt(im,85,285,'Same MQTTMCP executable',46,'b');txt(im,86,367,'SHA-256',27,'m',minor);txt(im,86,418,binary,34,'m')
    for i,t in enumerate(['30% threshold    →    50 mL requested','25% threshold    →     0 mL requested']):
        txt(im,85,591+i*116,t,50,'m')
    plate('water-binary',im)
    im=frame('Before the first reading')
    for i,(key,value) in enumerate([('connected',True),('mcpReady',True),*verified['status']['agent'].items()]):
        y=234+125*i;txt(im,86,y,key,40,'m');txt(im,727,y,str(value).lower(),39,'b',minor)
    src=Image.open(S/'ready-desktop.jpg');insert(im,src,(931,255,1840,840),crop=(1390,154,2555,510))
    plate('verified-ready',im)
    # Keep the header and topic out of the diagram's node and edge area.
    for k in ('route-existing','route-mqtt','one-more-store','one-more-agent'):
        im=Image.open(P/(k+'.png')).convert('RGB')
        if k.startswith('route-'):
            ImageDraw.Draw(im).rectangle((51,33,1865,150),fill=bg)
            txt(im,76,61,'greenhouse/sensor/daylight     0',50,'m')
        else:
            txt(im,1100,65,'greenhouse/sensor/daylight    0',30,'m',minor)
        plate('zero-'+k,im)
    im=Image.open(P/'sunset-receipt.png').convert('RGB')
    txt(im,89,990,'greenhouse/sensor/daylight    0',31,'m',minor)
    plate('sunset-zero',im)
    for name,_ in FILES:
        ls=[r for r in pages.values() if r['walkthrough'] and r['file']==name]
        assert [i for r in ls for i in range(r['start'],r['end']+1)]==list(range(1,len(sources[name].splitlines())+1))
    (REVIEW/'provisioning-sources.json').write_text(json.dumps({'verification':verified,'files':FILES,'pages':pages},ensure_ascii=False,indent=2))
if __name__=='__main__':artwork()
