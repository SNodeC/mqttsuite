"""Verify the assembled film against the camera evidence, source pages and speech order."""
from paths import BUILD, INPUTS, REVIEW, read_json as load
from pathlib import Path
import cv2,hashlib,json,math,subprocess as sp,sys
import numpy as np
from PIL import Image,ImageDraw
from provisioning_pages import FILES, sources, verify

def stamp(frame):
    s=frame/24
    return f'{int(s//60):02}:{s%60:06.3f}'

def check():
    import master_check,receipt_check,timeline_check,recording_check
    recording_check.main()
    receipt_check.main()
    timeline_check.main()
    master_check.main()
    inspect_pages()

def inspect_pages():
    pictures=load(BUILD/'cues.json'); speech=load(BUILD/'speech-cues.json')
    pages=load(REVIEW/'provisioning-sources.json')['pages'];srcs=verify()
    cap=cv2.VideoCapture(str(BUILD/'candidate.mp4'))
    proof=[];mins={};seen=set();coverage={n:[] for n,_ in FILES}
    special={'first-message-ready':'first-message','water-rule':'SKILL.md','water-binary':'SKILL.md'}
    for idx,c in enumerate(pictures):
        k=c['visual']
        source=pages.get(special.get(k,k))
        table=k in ('files','enter-base') or k.startswith('return-')
        drawn=k.startswith(('site-','zero-')) or k in ('transfer-files','verified-ready','water-rule','water-binary')
        if not (source or table or drawn):continue
        n=c['frame']+c['frames']//2;cap.set(1,n);ok,img=cap.read();assert ok
        ref=cv2.imread(str(BUILD/'plates'/(k+'.png')));assert ref is not None
        # Test all glyphs in the frame, including the last wrapped line and the fixed headers.
        # Motion on the drawn diagrams is outside the source views.
        # 125 is the luminance of the amber lettering itself. Separate ink from
        # its light background at 172, outside the encoded edge noise of both.
        expected=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY)<172
        actual=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)<172
        overlap=np.count_nonzero(expected & actual)/max(1,np.count_nonzero(expected | actual))
        assert overlap>(.968 if drawn else .979),(k,overlap)
        if source:
            x_end=1255 if source['existing_broker_note'] or k in ('base-role','agents-site','skill-night','skill-water','recall-pot','recall-winter','recall-shade','deployment-broker') else 1844
            rows=[part for _,ls in source['lines'] for part in ls]
            pitch=(source['last_baseline']-223)//(len(rows)-1) if len(rows)>1 else 42
            for row,part in enumerate(rows):
                if not part.strip():continue
                y=223+row*pitch
                a=expected[y:y+pitch,170:x_end]; b=actual[y:y+pitch,170:x_end]
                assert a.sum()>0 and (a&b).sum()/(a|b).sum()>.94,(k,row,part)
        proof.append((k,n,round(overlap,4)))
        if source and source['walkthrough'] and k not in seen and k!='first-message-ready':
            seen.add(k);name=source['file']
            for row,lines in source['lines']:
                assert ''.join(lines)==sources[name].decode().splitlines()[row-1]
            coverage[name].append({'lines':[source['start'],source['end']],'in':stamp(c['frame']),'out':stamp(c['frame']+c['frames']),'visual':k})
        if source or table:
            mins[k]=min(mins.get(k,999),c['frames']/24)
    assert list(coverage)==[n for n,_ in FILES]
    for name,p in coverage.items():
        assert [i for r in p for i in range(r['lines'][0],r['lines'][1]+1)]==list(range(1,len(sources[name].splitlines())+1))
        assert sources[name].endswith(b'\n')
    assert all(c['frames']>=24*2 for c in pictures if c['visual'] in pages)
    order={n:i for i,(n,_) in enumerate(FILES)}
    shown=[order[pages[c['visual']]['file']] for c in pictures if c['visual'] in pages and pages[c['visual']]['walkthrough']]
    assert shown==sorted(shown)
    for k in ('recall-grants','recall-developer'):
        c=next(x for x in pictures if x['visual']==k);lo=c['frame']/24;hi=lo+c['frames']/24
        assert not any(t['speech_at']<hi and t['speech_at']+t['speech_duration']>lo for t in speech)
    assert [s['voice'] for s in speech]==list(load(INPUTS / "speech.json"))
    assert sum(c['voice']=='winterWatch' for c in speech)==sum(c['voice']=='ventToWinter' for c in speech)==1
    assert len(cap.getBackendName()) and cap.get(cv2.CAP_PROP_FPS)==24
    assert cap.get(cv2.CAP_PROP_FRAME_COUNT)==sum(c['frames'] for c in pictures)<=1200*24
    # In the illustration the monitor, broker, display and alarm route stay pixel-identical.
    before,after=[cv2.imread(str(BUILD/'plates'/('site-'+s+'.png'))) for s in ('before','joined')]
    assert np.array_equal(before[:362],after[:362])
    cap.release()
    result={'sources':srcs,'coverage':coverage,'minimum_seconds':mins,'encoded_glyph_overlap':proof,'controls':'No route from the assessment reader to the pump.'}
    (REVIEW/'coverage.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':check()
