"""Two views of one illustrative site, preserving the original alarm route."""
from provisioning_pages import *
from PIL import ImageDraw

tool_call=[(1462,855),(1462,584),(1154,584)]
tool_result=[(1154,651),(1380,651),(1380,855)]

def label(im,x,y,s,size=28,color=minor):
    txt(im,x,y,s,size,'r',color)
def box(im,x,y,w,h,title,detail,accent=False):
    col='#f4ead2' if accent else paper
    d=ImageDraw.Draw(im);d.rounded_rectangle((x,y,x+w,y+h),19,fill=col,outline=amber if accent else edge,width=3)
    write(im,x+w/2,y+34,title,34,'b',ink,'mt')
    write(im,x+w/2,y+86,detail,24,'r',minor,'mt')
def line(im,points,col):
    ImageDraw.Draw(im).line(points,fill=col,width=5,joint='curve');arrow(im,points[-2],points[-1],col)
def site(key,joined=False,assessment=False):
    im=frame('Your existing MQTT system')
    txt(im,1585,84,'Illustration',30,'b',minor)
    for x,w,n,m in [(72,376,'Pump monitor','Publishes an alarm'),(770,380,'Your MQTT broker','Routes publications'),(1469,380,'Operator’s display','Subscribed to alarms')]:
        box(im,x,220,w,142,n,m)
    line(im,[(451,291),(764,291)],minor);line(im,[(1154,291),(1465,291)],minor)
    write(im,606,237,'alarm',27,'m',minor,'mt');write(im,1310,237,'alarm',27,'m',minor,'mt')
    txt(im,76,155,'factory/pump-07/alarm',30,'m',minor)
    if joined:
        box(im,770,549,380,137,'MQTTMCP','Commissioned alarm input',True)
        line(im,[(857,366),(857,545)],minor);label(im,619,447,'Alarm copy',27)
        if assessment:
            line(im,[(1055,546),(1055,366)],amber);label(im,1080,415,'Assessment',26,amber)
            line(im,[(767,332),(515,332),(515,474),(263,474),(263,544)],amber)
            box(im,72,549,386,137,'Next-shift reader','Subscribed to assessments',True)
            txt(im,76,717,'factory/pump-07/assessment',27,'m',minor)
        box(im,770,860,380,140,'codex-bridge','AISuite')
        box(im,1250,860,310,140,'Codex app-server','Agent runtime')
        box(im,1647,860,200,140,'Model','Inference')
        line(im,[(903,689),(903,856)],minor);label(im,923,765,'stdio',23)
        line(im,[(1153,918),(1245,918)],minor);line(im,[(1246,949),(1155,949)],minor)
        write(im,1201,967,'stdio',23,'m',minor,'mt')
        line(im,[(1564,918),(1640,918)],minor);line(im,[(1640,949),(1564,949)],minor)
        blue='#2f647d'
        line(im,tool_call,blue)
        line(im,tool_result,blue)
        label(im,1183,542,'MCP call / HTTP',25,blue);label(im,1183,670,'Tool result',25,blue)
        if assessment:
            txt(im,75,807,'12 L/min measured',34,'b')
            txt(im,75,861,'20 L/min lower limit',34,'b')
            txt(im,75,923,'8 L/min below limit',34,'b',amber)
            txt(im,75,981,'Cause unknown',29,'r',minor)
    plate(key,im)
def pump():
    site('site-before');site('site-joined',True);site('site-assessment',True,True)
    motions=load(P/'motion.json')
    motions['site-before']=[[451,291,764,291],[1154,291,1465,291]]
    motions['site-joined']=motions['site-before']+[[857,366,857,545],[903,689,903,856],[1153,918,1245,918],[1564,918,1640,918],[1640,949,1564,949]]
    motions['site-assessment']=[[*a,*b] for a,b in zip(tool_call,tool_call[1:])]+[[1055,546,1055,366],[767,332,515,332],[515,332,515,474],[515,474,263,474],[263,474,263,544]]
    (P/'motion.json').write_text(json.dumps(motions))

def build():
    pump()
    im=frame('One executable, two applications')
    txt(im,1460,87,'Pump illustration',28,'b',minor)
    groups=[('Commissioned input','greenhouse/sensor/daylight','factory/pump-07/alarm'),
            ('Agent instructions','Interpret daylight and sunlight.','Compare flow with its lower limit.'),
            ('Permitted output','greenhouse/light/east/set','factory/pump-07/assessment')]
    txt(im,85,224,'Greenhouse',42,'b');txt(im,1000,224,'Pump monitor',42,'b')
    for i,(tag,a,b) in enumerate(groups):
        y=330+166*i;txt(im,85,y,tag,25,'b',minor);txt(im,85,y+50,a,34,'m');txt(im,1000,y+50,b,34,'m')
        if i==2:txt(im,85,y+99,'greenhouse/light/west/set',34,'m')
    ImageDraw.Draw(im).line((82,884,1830,884),fill=edge,width=2)
    txt(im,85,927,'MQTTMCP     /     AISuite codex-bridge     /     Codex app-server     /     model',29,'m')
    plate('transfer-files',im)
    # A crop of the genuine first reply, without timestamps or profile identifiers.
    ready=Image.open(S/'ready-desktop.jpg')
    for key in ('first-message','verified-ready'):
        im=Image.open(P/(key+'.png')).convert('RGB');d=ImageDraw.Draw(im)
        if key=='first-message': bound=(210,607,1610,941)
        else: bound=(948,345,1820,716);d.rectangle((925,265,1850,855),fill=bg)
        insert(im,ready,bound,crop=(1427,285,1647,359))
        plate('first-message-ready' if key=='first-message' else key,im)
    im=Image.open(P/'listener.png').convert('RGB')
    box(im,200,578,470,140,'Codex app-server','MCP client')
    box(im,1212,578,470,140,'MQTTMCP','HTTP listener',True)
    line(im,[(675,640),(1206,640)],'#2f647d')
    write(im,940,570,'MCP tool call / HTTP',29,'m',minor,'mt')
    plate('listener',im)
    # Configuration, the runner’s tool approval and the site broker ACL have different owners.
    im=Image.open(P/'deployment-setup.png').convert('RGB')
    txt(im,173,803,'Tool approval  /  setup.approve',30,'b',minor)
    txt(im,173,872,'Destination grants  /  allow-publish',30,'r',minor)
    txt(im,173,937,'Broker access rules  /  configured at the broker',30,'r',minor)
    plate('deployment-setup',im)
    for key,which,title,topic in [('afternoon-vent','afternoon','Afternoon','greenhouse/vent/roof/set'),('winter-heater','winter','Freezing winter','greenhouse/heating/infrared/set')]:
        im=frame(title)
        insert(im,plot(which+'-after'),(35,183,1237,984),crop=(12,62,860,570))
        txt(im,1268,400,'Roof vent' if which=='afternoon' else 'Infrared heater',43,'b')
        txt(im,1268,509,str(witness(which)[topic])+'%',68,'h')
        plate(key,im)
    # This annotation occupies the blank bottom margin. The receipt pixels stay intact.
    plate('sunset-receipt',Image.open(P/'sunset-zero.png'))
    im=frame('Local control')
    for x,w,title,detail in [(77,410,'Sensor','Local feedback'),(704,520,'Existing controller','Fast control and safeguards'),(1440,390,'Equipment','Actuator')]:
        box(im,x,433,w,175,title,detail,accent=(x==704))
    line(im,[(491,525),(698,525)],minor);line(im,[(1228,525),(1436,525)],minor)
    plate('local-controller',im)
    motions=load(P/'motion.json')
    for k in ('route-existing','route-mqtt','one-more-store','one-more-agent'):
        motions['zero-'+k]=motions.get(k,[])
    import xml.etree.ElementTree as ET
    svg=ET.parse(P/'route-return.svg')
    def edge_path(names):
        out=[]
        for name in names:
            node=svg.find(".//*[@id='"+name+"']")
            out.append([float(node.get(k)) for k in ('x1','y1','x2','y2')])
        return out
    motions['zero-one-more-store']=edge_path(['measurement-ws','archive-delivery','archive-write','independent-reader'])
    motions['zero-one-more-agent']=edge_path(['measurement-ws','observation','gateway-turn','bridge-turn'])
    (P/'motion.json').write_text(json.dumps(motions))
if __name__=='__main__':build()
