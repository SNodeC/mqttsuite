"""A4 operator sheets and clipboard edition, built from the same Atlas command blocks."""
from firstuse import *
import base64, json, shutil, subprocess, html, io, os
import cairo
from pypdf import PdfWriter, PdfReader
from pypdf.annotations import Link
figures=Path(__file__).resolve().parents[1] / 'diagrams'
order=['A'+str(i) for i in range(1,12)]+['P'+str(i) for i in range(1,9)]
variants=['tcp4','tcp6','tls4','tls6','ws4','ws6','wss4','wss6','provider4','provider6','httpsP','httpsA']
fence=chr(96)*3
def scripts(book,page):
    segment=book.split('id="sheet-%02d"'%page)[1].split('<a id=')[0]
    return re.findall('^'+fence+'bash\n(.*?)\n'+fence,segment,re.M|re.S)
def credentials():
    return '''set -C
openssl rand -hex 32 > "$RUNTIME_DIR/ordinary.token"
openssl rand -hex 32 > "$RUNTIME_DIR/agent.token"'''
def route(book,key):
    case=key if key in order else 'A6' if key.startswith('provider') else 'P2' if key=='httpsP' else 'A5'
    num=int(case[1:])
    agent=case[0]=='A'
    http=num<=6 if agent else num%2==0
    private=agent and not http
    secure=key.startswith(('wss','tls','https'))
    https=key.startswith('https')
    front=key in variants[:8]
    provider=key.startswith('provider')
    page=(8 if num<=6 else 30)+num if agent else 14+num
    initial=scripts(book,page)
    count=2 if case=='A11' else 1
    registration='\n'.join(initial[:count])
    cmds=[cmd for cmd in initial[count:] if 'mcp get mqtt' not in cmd]
    if front:
        cmds=scripts(book,24+variants.index(key))
    elif provider:
        p,b=scripts(book,32)[2 if key.endswith('4') else 3].split('\n\n# Separate bridge terminal\n')
        cmds[1]=cmds[1].split('\n')[0]+'\n'+p
        cmds[2]=b
    elif https:
        registration=registration.replace('http://127.0.0.1:3337','https://127.0.0.1:3338')
        cmds[0]=cmds[0].replace('mcp-http local --host 127.0.0.1 --port 3337','mcp-https local --host 127.0.0.1 --port 3338 \\\n    tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem"').replace('--transport http ','--transport https ')
    if http:
        setup=credentials()
        if agent:
            setup+='\n'+scripts(book,8)[2]
    elif agent:
        setup=scripts(book,23)[0]
    else:
        setup=''
    if setup:
        setup=consumer(key,setup)
    registration=consumer(key,'test -s "$CASE_DIR/thread-id"\n'+registration+'\n"$CODEX_BIN" mcp get mqtt')
    ui=(agent and num in [3,4,7,8]) or (not agent and num<=4)
    ext=(agent and (num%2==0 or num==11)) or (not agent and num in (3,4,7,8))
    owned=case in ('A1','A2','A11')
    owner='MQTTMCP starts the bridge' if owned else 'CodexUI starts the bridge' if ui else 'Independent bridge'
    title=owner+' · '+('external' if ext else 'child')+' app-server'
    title=title.replace('Independent bridge · external app-server','Independent bridge and app-server')
    if key=='A11':
        title='MQTTMCP starts the bridge from MCP stdio'
    if front or provider:
        title=('Provider WS' if provider else key[:-1].upper()+' frontends')+' over IPv'+key[-1]
    if https:
        title='HTTPS for '+('agent tools' if agent else 'ordinary tools')
    link=(key[:-1].upper()+' over IPv'+key[-1]) if front else 'Unix sockets'
    meaning=('MQTTMCP owns the bridge over stdio. CodexUI joins over Unix.' if owned else 'CodexUI starts its bridge over stdio.' if ui else 'CodexUI connects to a standalone bridge over '+link+'.')
    meaning+=' '+(('The bridge connects to the app-server by WebSocket over '+('IPv'+key[-1] if provider else 'Unix')+'.') if ext else 'The bridge starts the app-server over stdio.')
    meaning+=' '+(('The app-server calls MQTTMCP over '+('HTTPS' if https else 'HTTP')+'.') if http else 'The app-server launches MQTTMCP over stdio when it needs the session.')
    if agent and not owned:
        meaning+=' MQTTMCP controls the bridge over '+link+'.'
    if case=='A11':
        meaning='The independent app-server launches MQTTMCP over stdio. MQTTMCP starts its bridge over stdio. The bridge connects back over WebSocket on Unix. CodexUI joins the bridge over Unix.'
    transport='HTTPS' if https else 'HTTP' if http else 'stdio'
    groups=[]
    def group(title):
        groups.append([title,[]])
    def add(kind,title,value=''):
        groups[-1][1].append((kind,title,value))
    def command(label,code):
        add('bash',label,code)
    def explain(s):
        add('p',s)
    group('Common setup   /   Private workspace')
    add('fig','','')
    add('intro','2   Connections',meaning)
    explain('Use desktop Bash and the existing broker on 127.0.0.1 port 1883. On restart skip setup.')
    command('3.1   Common setup · create once in the setup terminal',start(key,case))

    group('Common setup   /   Instructions and login')
    explain('Continue only if the previous step printed Private profile ready. If the directory exists, stop and inspect the saved setup. Keep the normal desktop display. No CodexUI instance is needed yet.')
    command('3.2   Set the base instructions, developer instructions and workspace rules',profile(key,agent))
    explain('The base file replaces the Codex base instructions in this profile. The developer instruction sets the MQTT task. AGENTS.md supplies the workspace guidance. No skill is required.')
    command('3.3   Sign in to this isolated profile',login(key))
    explain('Complete the browser sign-in and return to Bash. Continue only after login status confirms access. If browser sign-in is unavailable and your account permits device authorization, use this alternative for the same profile.')
    command('Alternative sign-in only · skip after successful login',consumer(key,'"$CODEX_BIN" login --device-auth\n"$CODEX_BIN" login status'))
    add('warn','Before the first turn','The next block uses the signed-in Codex service and consumes a model turn. It does not use the test adapter or a local model. Keep the profile directory and bearer files private.')
    group('Common setup   /   Create the conversation')
    explain('This is the first point at which a thread ID can exist. A temporary Codex app-server accepts the opening prompt before MCP registration. It exits when the setup client closes stdin.')
    command('3.4   Save the returned ID and name the thread “MQTT '+case+'”',create(key))
    add('note','Wait for the Saved line','The created ID is recorded in creation/id immediately. The file thread-id is written once the opening turn and naming succeed. Never repeat an uncertain thread/start. If interrupted, inspect the receipt and reconcile the existing conversation first.')
    if secure:
        group('Common setup   /   Local TLS')
        explain('Create a private issuer and a 30-day server certificate for localhost, 127.0.0.1 and ::1. The private key stays in this scenario directory. Use the existing system CA bundle plus this CA for outbound HTTPS.')
        command('3.5   Issue and verify the certificate',certs(key))
        add('note','Check all three identities','Each verification must report server.pem: OK. '+('The app-server trusts the MCP HTTPS endpoint through SSL_CERT_FILE.' if https else 'Both frontends pass the CA explicitly and use localhost for SNI.')+' Broker traffic still uses plain MQTT on port 1883.')
    group('Common setup   /   MCP registration')
    step=6 if secure else 5
    if setup:
        command('3.'+str(step)+'   '+('Prepare MQTTMCP and bind the saved conversation' if agent else 'Generate the HTTP credentials'),setup)
        step+=1
    explain(('Use the returned conversation ID for this private MCP child. Each invocation has its own subscriptions. Let the app-server manage the child.' if private else 'This registration tells the app-server where to find the '+transport+' endpoint. The launcher supplies the bearer from the private token file.' if http else 'Ordinary tools have no agent configuration. This records the child command for the app-server. Do not separately start MQTTMCP.'))
    command('3.'+str(step)+'   Register once and inspect the saved mqtt entry',registration)
    step+=1
    expect=('https://127.0.0.1:3338/mcp' if https else 'http://127.0.0.1:3337/mcp') if http else 'the agent-enabled mqttmcp executable with --transport stdio'+(' and --agent-config' if private else ' without --agent-config')
    add('note','Common setup is complete','Check for '+expect+'. Use the next blocks in separate terminals. Each source line loads the existing setup. On restart skip directly to Runtime terminals.')
    group('Start the processes   /   Runtime terminals')
    sequence=[]
    for cmd in cmds:
        if '"$CODEXUI_BIN"' in cmd:
            if case=='A11':
                sequence.append(('Session client',resume(key),'Use the next block only if the app-server has not already opened this session. It uses the installed Python websockets package. It resumes the saved thread without a new turn. Keep it open.'))
            name='CodexUI'
            wait='Use the regular desktop. Wait for the thread list to load.'
            if owned or not ui:
                wait='Start once the bridge is listening. Use the normal desktop and wait for the conversation list.'
        elif 'app-server --listen' in cmd:
            name='Codex app-server'
            wait='Leave the provider running. Wait for the listener before starting the next terminal.'
        elif '"$MQTTMCP_BIN"' in cmd:
            name='MQTTMCP'
            wait='Wait for the bridge socket, then start CodexUI.' if owned else 'Start the next terminal after the MCP listener opens. Do not wait for agent readiness yet.' if agent else 'Leave the HTTP listener running while the other processes start.'
        else:
            name='Codex bridge'
            wait='Leave this process running. Wait for its listener before starting CodexUI.'
        if case=='A11' and name=='CodexUI':
            cmd='test -S "$BRIDGE_SOCKET" || { echo "Bridge socket not ready"; exit 1; }\n'+cmd
        sequence.append((name,consumer(key,cmd),wait))
    for k,(name,commandline,instructions) in enumerate(sequence,1):
        if name=='Session client':
            explain(instructions)
        command('3.'+str(step)+'   Terminal '+str(k)+' · '+name,commandline)
        step+=1
        if name!='Session client':
            explain(instructions)
    group('Use the conversation   /   Check and restart')
    command('3.'+str(step)+'   Setup terminal · display the saved thread',consumer(key,'printf "MQTT %s   %s\\n" "$SCENARIO" "$THREAD_ID"'))
    step+=1
    explain('In CodexUI, find “MQTT '+case+'”. Right-click the row and choose Copy thread ID to compare it with the printed value. '+('Choose Claim control, select the row, wait for the thread to resume, then choose Release control.' if private and case!='A11' else 'Select that row and leave control with MQTTMCP.' if agent else 'Select the row and retain control for your prompt.'))
    if http and not https:
        check='export MCP_BEARER_TOKEN="$(cat "$RUNTIME_DIR/'+('agent' if agent else 'ordinary')+'.token")"\n'
        check+='for tool in mqtt_status mqtt_subscriptions; do\n  snodec-mcp-client --config-file /dev/null --log-console stderr \\\n    mcp-client-http remote --host 127.0.0.1 --port 3337 \\\n    client --command call --name "$tool"\ndone'
        command('3.'+str(step)+'   Setup terminal · confirm the broker and subscription',consumer(key,check))
        step+=1
        explain('Require connected and active coverage of test/in. '+('Confirm agent.controller, providerReady, bindingReady and agent.conversation against the saved ID. A ready file alone does not establish broker coverage.' if agent else 'The ordinary tool server should be connected and subscribed before publication.'))
    if agent:
        if http and https:
            command('3.'+str(step)+'   Setup terminal · check the agent binding',consumer(key,'cat "$RUNTIME_DIR/ready"'))
            step+=1
            explain('Expect ready. Check broker subscription acceptance separately. The ready signal covers only the binding.')
        if private:
            explain('Wait for the app-server to start its MCP child, for MQTTMCP to hold control and for the broker to accept the test/in subscription. A second MQTTMCP would be a different process.')
    else:
        if not http or https:
            add('prompt','CodexUI · first confirm the ordinary subscription','Use mqtt_status and mqtt_subscriptions. Is test/in active? Do not publish.')
        explain('Wait until the mqtt tool server is connected. If Codex requests permission, review the named read-only tool and its arguments.')
    add('note','Manual broker test','Publish one fresh, non-retained message on test/in with the value 705 kPa, QoS 1. Use your existing publisher. '+('The publication should start the next turn. No second user prompt is needed.' if agent else 'A publication alone starts no ordinary user turn. Enter the following in CodexUI after the message arrives.'))
    if not agent:
        add('prompt','CodexUI composer','Use mqtt_peek with filter test/in. Report the topic, value and unit.')
    if case=='A11':
        add('warn','A11 display limitation','The live check completed inference but the observer window did not update automatically. Use Reload on the same thread to see the answer.')
    explain('Look for test/in and 705 kPa in the selected conversation. If the ID is different, stop before another publication and check the profile and bridge.')
    add('note','Stop and restart','Close CodexUI and stop the other runtime terminals in reverse order with Ctrl+C. Keep the scenario directory. Next time, run just the numbered runtime terminals in the same order, then repeat the UI checks. Skip setup and registration.')
    return dict(case=case,key=key,heading=title,transport=transport,groups=groups,fig=figures/(key+'.png'),role='Agent' if agent else 'Ordinary tools')

PAGE_W,PAGE_H=595.276,841.89
margin=29
span=PAGE_W-2*margin
navy='#102e43'
teal='#006958'
muted='#465f73'
blue='#20589f'
pale='#f1f5f8'
mint='#e5f4ed'
amber='#97480c'
sand='#fff2df'
white='#ffffff'
rule='#cedde6'
def color(hex):
    ctx.set_source_rgb(*[int(hex[i:i+2],16)/255 for i in [1,3,5]])
def box(x,y,w,h,tint):
    ctx.rectangle(x,y,w,h)
    color(tint)
    ctx.fill()
def font(size,bold=False,mono=False):
    ctx.select_font_face('DejaVu Sans Mono' if mono else 'Inter',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
def width(t):
    return ctx.text_extents(t).x_advance
def line(x,y,v,size=10,tint=navy,bold=False,mono=False,align=False,cap=span):
    font(size,bold,mono)
    if width(v)>cap:
        size*=cap/width(v)
        font(size,bold,mono)
    assert size>=8.15,(size,v)
    color(tint)
    ctx.move_to(x-width(v) if align else x,y)
    ctx.show_text(v)
def wrap(v,maxwidth,size):
    font(size)
    lines=['']
    for word in v.split():
        trial=(lines[-1]+' '+word).strip()
        if width(trial)>maxwidth:
            lines.append(word)
        else:
            lines[-1]=trial
    return lines
def titlebar(left,right,title):
    box(margin,23,span,1.8,teal)
    line(margin,39,left,8.6,teal,True,cap=370)
    line(PAGE_W-margin,39,right,8.5,muted,True,align=True,cap=150)
    line(margin,65,title,19.5,navy,True)
def footer(key,total,pg):
    box(margin,804,span,0.7,rule)
    line(margin,822,'MQTTMCP     /     '+key+'     •     '+total,8.6,muted,True)
    line(PAGE_W-margin,822,'Index     /     '+str(pg).zfill(3),8.6,teal,True,align=True)
def pagebody(r,blocks,sz):
    y=80
    for kind,h,v in blocks:
        if kind=='fig':
            line(margin,y+10,'1   Launch diagram',10.7,teal,True)
            y+=16
            fig=cairo.ImageSurface.create_from_png(str(r['fig']))
            scale=span/fig.get_width()
            ctx.save()
            ctx.translate(margin,y)
            ctx.scale(scale,scale)
            ctx.set_source_surface(fig,0,0)
            ctx.paint()
            ctx.restore()
            y+=scale*fig.get_height()+5
        elif kind in ('p','intro'):
            if kind=='intro':
                line(margin,y+10,h,10.7,teal,True)
                y+=15
            for q in wrap(h if kind=='p' else v,span,10.1):
                line(margin,y+10,q,10.1,muted if kind=='p' else navy)
                y+=13.35
            y+=7.5
        elif kind in ('warn','note'):
            lines=wrap(v,span-20,10)
            col=amber if kind=='warn' else teal
            box(margin,y,span,28+13.5*len(lines),sand if kind=='warn' else mint)
            line(margin+10,y+15,h,10.4,col,True)
            y+=20
            for q in lines:
                line(margin+10,y+11,q,10,navy)
                y+=13.5
            y+=18
        else:
            rows=v.splitlines()
            line(margin,y+11,h,10.65,teal,True,cap=span-58)
            line(PAGE_W-margin,y+11,'BASH' if kind=='bash' else 'PROMPT',8.4,muted,True,align=True)
            y+=17
            gap=sz*1.27
            box(margin,y,span,len(rows)*gap+13,pale)
            box(margin,y,1.6,len(rows)*gap+13,blue)
            y+=6
            for row in rows:
                line(margin+8,y+sz,row,sz,navy,False,True,cap=span-16)
                y+=gap
            y+=18
    return y
def paper(out,routes,offset):
    global ctx
    spans=[]
    number=2
    for r in routes:
        r['first']=number
        for n,(name,bs) in enumerate(r['groups'],1):
            spans.append((r,n,name,bs))
            number+=1
    pdf=cairo.PDFSurface(str(out/'pages.pdf'),PAGE_W,PAGE_H)
    ctx=cairo.Context(pdf)
    titlebar('SNODE.C   /   MQTTMCP     •     FIRST START','A4     /     OPERATOR GUIDE','Start with an empty profile')
    for i,ln in enumerate(['Choose one row. Run its common setup once, then paste one block per runtime terminal.', 'Open MQTTMCP-full-bootstrap.html for copy buttons. Use the existing broker on port 1883.']):
        line(margin,87+14*i,ln,10,muted)
    links=[]
    y=114
    for ix,r in enumerate(routes):
        if ix in (0,11,19):
            box(margin,y,span,20,navy)
            line(margin+8,y+13.5,{0:'Agents     /     MQTT starts the turn',11:'Ordinary tools     /     You enter the prompt',19:'Transport variants     /     Complete procedures'}[ix],9.6,white,True)
            y+=20
        if ix%2==0:
            box(margin,y,span,18,pale)
        line(margin+8,y+12.6,r['key'],9.4,teal,True)
        line(margin+80,y+12.6,r['heading'],9.35,navy)
        line(margin+430,y+12.6,r['transport'],9.1,muted)
        line(PAGE_W-margin-8,y+12.6,str(offset+r['first']).zfill(3),9.35,blue,True,align=True)
        links.append((0,(margin,PAGE_H-y-18,PAGE_W-margin,PAGE_H-y),r['first']-1))
        y+=18
    line(margin,770,'Setup signs in to Codex and uses one opening turn. No existing conversation or UI is required.',9.35,teal,True)
    line(margin,787,'Applications use local builds on this desktop. Transport variants keep the broker on 127.0.0.1:1883.',9.2,muted)
    footer('First start','31 recipes',offset+1)
    ctx.show_page()
    for pg,(r,n,name,bs) in enumerate(spans,2):
        sz=9.65
        ctx.save()
        ctx.rectangle(0,0,1,1)
        ctx.clip()
        height=pagebody(r,bs,sz)
        while height>799 and sz>8.3:
            sz-=0.15
            height=pagebody(r,bs,sz)
        ctx.restore()
        assert height<=799,(r['key'],name,height)
        heading=r['heading'] if n==1 else name
        titlebar('MQTTMCP    /    '+r['key']+'    •    '+r['role'].upper()+'    /    MCP '+r['transport'],f'PART {n} OF '+str(len(r['groups'])),heading)
        height=pagebody(r,bs,sz)
        footer(r['key'],r['role']+'   /   MCP '+r['transport'],offset+pg)
        links.append((pg-1,(447,8,569,39),0))
        ctx.show_page()
    pdf.finish()
    return links
def safe(v):
    return html.escape(v)
style="""body{font:16px/1.53 system-ui,sans-serif;background:#f0f5f8;color:#112e43;margin:0}
main,nav{max-width:980px;margin:auto;padding:20px}nav{background:#112e43;color:#fff;position:sticky;top:0;display:flex;align-items:center;gap:12px;flex-wrap:wrap;z-index:2}nav strong{margin-right:auto}button,select{font:600 14px system-ui;cursor:pointer;padding:9px 13px;border:0;border-radius:5px;color:white;background:#006958}select{background:white;color:#112e43;max-width:68vw}h1{font-size:29px;line-height:1.18}h2{font-size:20px;color:#006958}h3{font-size:16px;margin:0}section{scroll-margin-top:135px;background:white;padding:22px;border-radius:10px;box-shadow:0 2px 6px #19314b10;margin:18px 0}article[hidden]{display:none}pre{overflow-x:auto;background:#f1f5f8;padding:15px;border-left:3px solid #20589f;font:14px/1.5 'DejaVu Sans Mono',monospace;tab-size:4}img{width:100%;margin-bottom:5px}header{display:flex;align-items:center;gap:10px;justify-content:space-between;margin-top:22px}aside{background:#e5f4ed;border-radius:6px;padding:15px;margin-top:16px}aside.warn{background:#fff1dd}button:focus{outline:2px solid #30beab}small{color:#496477}.accent{color:#006958;font-weight:650}nav button{background:#dafff1;color:#005947}code{overflow-wrap:anywhere}body{padding-bottom:50px}@media print{body{background:white}nav,button{display:none}pre{white-space:pre-wrap;font-size:8pt}section{box-shadow:none;padding:0;break-before:page}section:first-of-type{break-before:auto}}@page{size:A4;margin:13mm}"""
behavior="""const pick=document.querySelector('select');
function show(){
  const wanted=location.hash.slice(1);
  pick.value=document.getElementById(wanted)?.tagName==='ARTICLE'?wanted:'A1';
  document.querySelectorAll('article').forEach(el=>{el.hidden=el.id!==pick.value});
  window.scrollTo(0,0)
}
pick.onchange=()=>{location.hash=pick.value};
window.onhashchange=show;show();
async function copyText(btn,text){
  let done=false;
  try {await navigator.clipboard.writeText(text); done=true} catch {
    const field=document.createElement('textarea');field.value=text;
    document.body.append(field);field.select();done=document.execCommand('copy');field.remove();
  }
  const old=btn.textContent;btn.textContent=done?'Copied':'Select the block manually';
  setTimeout(()=>{btn.textContent=old},1700)
}
document.querySelectorAll('header button').forEach(btn=>{btn.onclick=()=>copyText(btn,btn.parentElement.nextElementSibling.textContent)});
document.getElementById('go').onclick=()=>document.querySelector('article:not([hidden]) .launch').scrollIntoView();
document.querySelector('nav button').onclick=function(){
  const commands=Array.from(document.querySelectorAll('article:not([hidden]) .setup pre:not(.alt)'),el=>el.textContent);
  copyText(this,'(\\nset -eu\\n'+commands.join('\\n')+'\\n)')
}"""
def clipboard(out,routes):
    sel=''.join('<option value="'+r['key']+'">'+r['key']+' · '+safe(r['heading'])+' · '+r['transport']+'</option>' for r in routes)
    web=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>MQTTMCP · Full bootstrap</title><style>'+style+'</style><nav><strong>MQTTMCP</strong><select aria-label="Scenario">'+sel+'</select><button>Copy common setup</button><button id="go">Runtime terminals</button></nav><main>']
    md=['# MQTTMCP · Full bootstrap','Choose one scenario. Complete common setup **once** in Bash. Then open the indicated runtime terminals. The desktop, broker on 127.0.0.1 port 1883 and local binaries must be available. Sign-in requires your own authorized account. The opening prompt consumes a turn.',' · '.join('['+r['key']+'](#start-'+r['key']+')' for r in routes)]
    (out/'diagrams').mkdir(exist_ok=True)
    for r in routes:
        key=r['key']
        label=key+'   /   '+r['heading']
        md+=['<a id="start-'+key+'"></a>','## '+label]
        web+=['<article id="'+key+'" hidden><h1>'+safe(label)+'</h1><p class="accent">'+r['role']+' &nbsp; / &nbsp; MCP '+r['transport']+' &nbsp; / &nbsp; '+str(len(r['groups']))+' A4 pages</p>']
        setups=[]
        for j,(group,blocks) in enumerate(r['groups']):
            section='setup' if group.startswith('Common setup') else 'launch'
            web+=['<section class="'+section+'">']
            if j:
                web+=['<h2>'+safe(group)+'</h2>']
                md+=['### '+group]
            for kind,title,content in blocks:
                if kind=='fig':
                    raw=base64.b64encode(r['fig'].read_bytes()).decode()
                    web+=['<h2>1 &nbsp; Launch diagram</h2><img alt="'+safe(label)+'" src="data:image/png;base64,'+raw+'">']
                    md+=['### 1   Launch diagram','!['+label+'](diagrams/'+key+'.png)']
                    shutil.copyfile(r['fig'],out/'diagrams'/(key+'.png'))
                elif kind=='p':
                    web+=['<p>'+safe(title)+'</p>']
                    md+=[title]
                elif kind=='intro':
                    web+=['<h2>'+safe(title)+'</h2><p>'+safe(content)+'</p><aside><b>3 &nbsp; Common setup · once for '+key+'</b><br>Read the commands below. Use <b>Copy common setup</b> once, paste in Bash and complete browser sign-in. This creates a new profile and sends one prompt to the signed-in service. You can instead paste the setup blocks individually, in order. Never do both. The alternative login is excluded from the combined copy.</aside>']
                    md+=['### '+title,content,'### 3   Common setup · once for '+key]
                elif kind in ('warn','note'):
                    web+=['<aside class="'+kind+'"><strong>'+safe(title)+'</strong><br>'+safe(content)+'</aside>']
                    md+=['**'+title+'**  \n'+content]
                else:
                    if kind=='bash':
                        subprocess.run(['bash','--noprofile','--norc','-n'],input=content+'\n',text=True,check=True)
                        if section=='setup' and not title.startswith('Alternative'):
                            setups.append(content)
                    excluded=' class="alt"' if title.startswith('Alternative') else ''
                    web+=['<header><h3>'+safe(title)+'</h3><button>Copy '+('prompt' if kind=='prompt' else 'block')+'</button></header><pre'+excluded+'>'+safe(content)+'</pre>']
                    md+=['**'+title+'**',fence+('bash' if kind=='bash' else 'text')+'\n'+content+'\n'+fence]
            web+=['</section>']
        web+=['</article>']
        r['all']=guarded('\n'.join(setups))
        subprocess.run(['bash','--noprofile','--norc','-n'],input=r['all']+'\n',text=True,check=True)
    web+=['</main><script>'+behavior+'</script></html>']
    (out/'MQTTMCP-full-bootstrap.html').write_text('\n'.join(web))
    (out/'MQTTMCP-full-bootstrap.md').write_text('\n\n'.join(md)+'\n')
def publish(out,md,doc):
    book='\n\n'.join(md)
    recipes=[route(book,key) for key in order+variants]
    clipboard(out,recipes)
    reference_count=len(doc.pages)
    single=PdfWriter()
    for writer in [single,doc]:
        offset=len(writer.pages)
        links=paper(out,recipes,offset)
        pages=PdfReader(out/'pages.pdf')
        writer.append(pages,import_outline=False)
        index=writer.add_outline_item(title='Full bootstrap · Scenario index',page_number=offset) if offset else None
        if not offset:
            writer.add_outline_item(title='Scenario index',page_number=0)
        groups={'A1':'Agent scenarios · A1–A11','P1':'Ordinary tools · P1–P8','tcp4':'Transport variants'}
        for r in recipes:
            if r['key'] in groups:
                parent=writer.add_outline_item(title=groups[r['key']],page_number=offset+r['first']-1,parent=index,is_open=False)
            item=writer.add_outline_item(title=r['key']+'  /  '+r['heading'],page_number=offset+r['first']-1,parent=parent,is_open=False)
            for i,(tag,_) in enumerate(r['groups']):
                writer.add_outline_item(title=tag.split("/")[-1].strip(),page_number=offset+r['first']-1+i,parent=item)
        for p,rect,target in links:
            writer.add_annotation(p+offset,Link(rect=rect,target_page_index=target+offset))
    single.add_metadata({'/Title':'MQTTMCP  /  Full bootstrap  /  31 recipes'})
    with (out/'MQTTMCP-full-bootstrap.pdf').open('wb') as f:
        single.write(f)
    print('First-start pages',len(pages.pages))
    if os.environ.get('ATLAS_CHECK'):
        (out/'routes.json').write_text(json.dumps(recipes,default=str))
    md.append((out/'MQTTMCP-full-bootstrap.md').read_text())
    return {r['key']:reference_count+r['first'] for r in recipes}
