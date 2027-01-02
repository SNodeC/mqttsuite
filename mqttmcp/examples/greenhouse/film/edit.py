import collections
import hashlib
import json
import math
import os
import re
import shutil
import subprocess as sp
import wave
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import resample_poly

from art import F, P, hero
from paths import BUILD, CANDIDATE, INPUTS, RECIPE, RECORDING, read_json, voice_path

fps = 24
rate = 48000
seg = BUILD / "segments"
takes = RECORDING / "media/takes"
script = read_json(INPUTS / "speech.json")
approved = read_json(INPUTS / "production/speech.json")
word_cues = read_json(INPUTS / "word-cues.json")
parts = []
speech = []
samples = []
clock = 0


def picture(key, n, source_frame=0):
    global clock
    assert n > 0
    parts.append(
        {
            "index": len(parts),
            "visual": key,
            "voice": "",
            "frame": clock,
            "frames": n,
            "source_frame": source_frame,
        }
    )
    clock += n


def say(key, at):
    take = (
        INPUTS / "media/voice" / (key + ".wav")
        if approved.get(key) == script[key]
        else voice_path(key, script[key])
    )
    with wave.open(str(take)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 24000)
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    rms = float(np.sqrt(np.mean(data[abs(data) > 0.012] ** 2)))
    gain = min(1.75, 0.155 / max(0.001, rms), 0.92 / max(abs(data)))
    sig = resample_poly(data * gain, 2, 1)
    start = round(at * rate)
    length = len(sig) / rate
    if samples:
        assert start >= samples[-1][0] + len(samples[-1][1]), key
    samples.append((start, sig))
    speech.append({"voice": key, "speech_at": start / rate, "speech_duration": length})
    return start / rate + length


def call(key, voice, pre=0.15, post=0.36):
    at = clock / fps + pre
    if speech:
        at = max(at, speech[-1]["speech_at"] + speech[-1]["speech_duration"] + 0.22)
    end = say(voice, at)
    picture(key, math.ceil((end + post) * fps - 1e-7) - clock)
    parts[-1].update(speech[-1])


def live(key, n, cues, source_frame=0):
    origin = clock - source_frame
    picture(key, n, source_frame)
    for name, frame in cues:
        say(name, (origin + frame) / fps)


def clean(s):return re.sub(r"[^a-z0-9]","",s.lower())
def anchor(key,phrase):
    words=word_cues[key]['words']
    normalized='';starts=[]
    for w in words:
        t=clean(w['text']);starts.extend([w['timestamp'][0]]*len(t));normalized+=t
    index=normalized.find(clean(phrase))
    assert index>=0,(key,phrase,normalized)
    return starts[index]
def sequence(key,views,pre=.16,post=.35):
    start=clock/24
    if speech:
        prev=speech[-1];pre=max(pre,prev['speech_at']+prev['speech_duration']+.22-start)
    at=start+pre;end=say(key,at)
    changes=[clock]+[round((at+anchor(key,phrase))*24) for _,phrase in views[1:]]
    stops=changes[1:]+[math.ceil(24*(end+post)-1.e-7)]
    for (visual,_),begin,stop in zip(views,changes,stops):
        assert stop-begin>=24,(key,visual,stop-begin)
        picture(visual,stop-begin)
def still(key,seconds):picture(key,round(24*seconds))
def cut():
    call('intro','hello',1.05,.26);call('intro','product',.13,.53);call('intro','virtual',.05,.48)
    call('meters','imagine');call('meters','openingQuestion',.35,.95)
    call('dark-selected-view','unsent');call('three-panes','observer');call('three-panes','send',.10,.10)
    live('live-dark',469,[('darkReport',42),('darkLamps',230),('darkExplanation',362)])
    call('dark-receipt','dayResult');call('sunset-client','sunset')
    live('live-sunset',312,[('nightIndicator',36),('nightLamps',168)])
    sequence('traceZero',[('sunset-receipt',None),('zero-route-existing','follow that message')])
    sequence('brokerCopy',[('zero-route-existing',None),('zero-route-mqtt','joins them')])
    call('route-turn','mcp');call('route-bridge','bridge');call('route-return','path')
    sequence('chooseModel',[('providers',None),('zero-route-mqtt','whichever model')])
    sequence('fileTable',[('files',None),('enter-base','the others connect')],post=.70)
    call('base-role','baseJob');call('base-role','baseAck')
    call('developer-origin','devOrigin');call('agents-site','agentsBeds');call('agents-site','agentsDay')
    call('skill-format','skillInput')
    sequence('skillValidate',[('skill-fields',None),('skill-valid','a bad field')])
    call('skill-air','skillVent');call('skill-night','skillLights');call('skill-water','skillPot')
    sequence('skillTargets',[('skill-complete',None),('skill-dest','here are the destinations')])
    sequence('firstReady',[('first-message',None),('first-message-ready','all we ask')],post=.85)
    sequence('commissionInputs',[('agent-subscriptions',None),('agent-combined','the combined topic'),('agent-climate','an individual sensor')])
    sequence('sunsetCommission',[('agent-soil',None),('agent-daylight','and here'),('agent-turn','the turn policy')])
    call('deployment-roles','deployBridge')
    sequence('brokerAddress',[('deployment-broker',None),('deployment-existing','you can point')])
    sequence('lampPermissions',[('deployment-grants',None),('deployment-session','the greenhouse instructions')])
    sequence('deploySetup',[('deployment-setup',None),('recall-conf','there’s one more')])
    call('listener','socketConf')
    sequence('traceTable',[('return-agent.json',None),('return-AGENTS.md','the greenhouse description'),('return-SKILL.md','the skill calls'),('return-deployment.json','and the deployment'),('files','we can give')])
    sequence('readyJoin',[('verified-ready',None),('night-meters','now i')])
    live('live-why',214,[('whyTyped',56)])
    call('why-detail','beforeRepeat',.92,.36)
    still('recall-developer',3.3);still('recall-grants',3.3)
    live('live-republish',125,[('republishTyped',33)])
    call('republish-detail','privateReply',1.25,.4)
    call('archive-path','archiveJoined')
    live('db-query',180,[('dbLookup',23)])
    call('archive-rows','archiveRows',.2,.36)
    live('db-detail',190,[('dbExpand',181)],180)
    call('archive-sentence','archiveConversation',.4,.48)
    live('db-histories',265,[('deviceHistories',36)])
    sequence('sunToShade',[('afternoon-before-view',None),('recall-shade','the west bed')])
    live('live-afternoon',503,[('tempHumid',38),('shadesLive',192)])
    sequence('ventToWinter',[('afternoon-vent',None),('recall-winter','now imagine'),('winter-before-view','inside')],post=.55)
    live('live-winter',392,[('winterWatch',38),('winterLive',172)])
    sequence('weatherToPot',[('winter-heater',None),('pot-close','for the little pot'),('recall-pot','exactly the same')])
    call('pair','wateringSetup')
    sequence('wateringThresholds',[('water-rule',None),('same-report','send both the same report')],post=1.8)
    call('water-receipts','water',1.2,.56);call('water-values','explicitZero')
    sequence('requestedWater',[('water-binary',None),('flow','those are requests')])
    call('timing','timings');call('timing','supervisory');call('local-controller','controllerJoin')
    sequence('suiteRoles',[('zero-one-more-store',None),('zero-one-more-agent','of all the applications')])
    call('site-before','pumpBefore');call('site-joined','pumpJoins');call('site-assessment','pumpReport')
    call('transfer-files','sameProgram')
    call('site-assessment','controlOwner')
    sequence('pumpHome',[('site-assessment',None),('night-meters','back in the greenhouse'),('sunset-wide','both meters')])
    call('sunset-wide','yourSystem',.3,.7)
    call('memory','lastquestion',.6,2.1);call('end','bye',.68,6.1)
    assert [s['voice'] for s in speech]==list(script)
    assert clock<=1200*24


def enc():
    return [
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "4",
        "-crf",
        "17",
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-g",
        "48",
        "-video_track_timescale",
        "24000",
    ]


def base():
    return [
        "ffmpeg",
        "-hide_banner",
        "-v",
        "error",
        "-y",
        "-filter_threads",
        "2",
        "-filter_complex_threads",
        "2",
    ]


def layers(key):
    return {
        "memory": ("sunset-memory", None, 0),
        "end": ("sunset-memory", "end-title", 0),
        "remember": ("night-meters", "sunset-wide", 0.48),
        "day-night": ("day-rule", "night-rule", 0.65),
        "archive-join": ("route-existing", "route-mqtt", 0.35),
        "one-more": ("one-more-store", "one-more-agent", 0.56),
    }.get(key, (key, None, 0))


@cache
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def clip(c):
    key = c["visual"]
    is_camera = key == "intro" or key.startswith(("live-", "db-"))
    if is_camera and (RECORDING == INPUTS or key == "db-histories"):
        start = c["frame"] if key == "intro" else c["source_frame"]
        source = INPUTS / "shots" / f"{key}-{start}-{c['frames']}.mp4"
        destination = seg / f"{c['index']:02}.mp4"
        destination.with_suffix(".sha256").unlink(missing_ok=True)
        shutil.copyfile(source, destination)
        result = "camera excerpt"
    else:
        result = render_clip(c)
    return result


def render_clip(c):
    key = c["visual"]
    inputs = [Path(__file__), F / "Hack-Regular.ttf"]
    settings = [key, c["frames"], c["source_frame"], encoder_version]
    if key == "intro":
        inputs.extend(sorted((RECORDING / "media/opening-frames").glob("*.jpg")))
        inputs.extend([RECIPE / "art.py", F / "Inter-Bold.otf"])
        settings.extend([c["frame"], parts[1]["frame"]])
    elif key.startswith("live-") or key in ("db-query", "db-detail"):
        inputs.append(takes / ((key[5:] if key.startswith("live-") else "archive-query") + ".mp4"))
    else:
        first, second, _ratio = layers(key)
        for layer in (first, second):
            if layer:
                inputs.append(P / (layer + ".png"))
                settings.append(motion.get(layer, []))
    signature = hashlib.sha256(
        json.dumps([settings, [digest(p) for p in inputs]]).encode()
    ).hexdigest()
    dest = seg / f"{c['index']:02}.mp4"
    stamp = dest.with_suffix(".sha256")
    if dest.exists() and stamp.exists() and stamp.read_text().split() == [signature, digest(dest)]:
        result = "reused"
    else:
        encode_picture(c)
        part = dest.with_suffix(".part.mp4")
        stamp.write_text(signature + " " + digest(part) + "\n")
        part.replace(dest)
        result = "rendered"
    return result


def encode_picture(c):
    key = c["visual"]
    i = c["index"]
    n = c["frames"]
    d = n / fps
    dest = seg / f"{i:02}.part.mp4"
    log = (BUILD / "logs" / f"encode-{i:02}.log").open("wb")
    opts = enc() + ["-frames:v", str(n), str(dest)]
    ttf = str(F / "Hack-Regular.ttf")
    if key == "intro":
        mov = sp.Popen(
            base()
            + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "-"]
            + opts,
            stdin=sp.PIPE,
            stderr=log,
        )
        mem = {}
        title_at = parts[1]["frame"] / fps + 0.48
        for j in range(n):
            t = (c["frame"] + j) / fps
            idx = max(0, min(367, int((t - 0.85) * fps)))
            opacity = min(1, max(0, (t - title_at) / 0.85))
            k = (idx, round(opacity, 3))
            if k not in mem:
                mem = {k: hero(RECORDING / "media/opening-frames" / f"{idx:03}.jpg", opacity)}
            im = mem[k]
            if t < 0.84:
                im = Image.blend(Image.new("RGB", im.size), im, t / 0.84)
            mov.stdin.write(im.tobytes())
        mov.stdin.close()
        assert mov.wait() == 0
        return
    if key in ["db-query", "db-detail"]:
        offset = c["source_frame"] / fps
        sp.run(
            base() + ["-ss", str(offset), "-i", str(takes / "archive-query.mp4")] + opts,
            check=True,
            stderr=log,
        )
        return
    if key.startswith("live-"):
        source = key[5:]
        args = base() + ["-i", str(takes / (source + ".mp4"))]
        if source in ("why", "republish"):
            vf = (
                "[0:v]split=2[a][b];[a]crop=1174:824:1386:0,scale=1180:828,pad=1920:1080:18:130:color=0xf5f5ee[a1];[b]crop=1174:614:1386:826,scale=700:366[b1];[a1][b1]overlay=1200:375,drawtext=fontfile='"
                + ttf
                + "':text='CodexUI':x=28:y=63:fontsize=39:fontcolor=0x143c33,drawtext=fontfile='"
                + ttf
                + "':text='MQTTCLI':x=1205:y=302:fontsize=39:fontcolor=0x143c33"
            )
            args += ["-filter_complex", vf]
        else:
            vf = "scale=1920:1080:flags=lanczos"
            if source == "dark":
                vf += (
                    ",drawtext=fontfile='"
                    + ttf
                    + "':text='Take  %{eif\\:trunc(t)\\:d} s':fontsize=28:fontcolor=white:box=1:boxcolor=0x15382d@0.9:boxborderw=9:x=32:y=h-62"
                )
            args += ["-vf", vf]
        sp.run(args + opts, stdout=sp.DEVNULL, stderr=log, check=True)
        return

    def movefilter(k, offset=0):
        paths = motion.get(k, [])
        filters = []
        interval = 1.28
        for jj, (a, b, A, B) in enumerate(paths):
            prog = f"(max(t-{offset:.4f},0)-{jj * interval:.3f})/{interval}"
            x = f"{a}+({A - a})*({prog})-tw/2"
            y = f"{b}+({B - b})*({prog})-th/2"
            filters.append(
                f"drawtext=fontfile='{ttf}':text='●':fontsize=30:fontcolor=0xc28233:x='{x}':y='{y}':enable='gte(t,{offset:.4f})*between(max(t-{offset:.4f},0),{jj * interval:.3f},{(jj + 1) * interval:.3f})'"
            )
        return ",".join(filters)

    name, other, ratio = layers(key)
    args = base() + ["-loop", "1", "-framerate", "24", "-i", str(P / (name + ".png"))]
    if other:
        args += ["-loop", "1", "-framerate", "24", "-i", str(P / (other + ".png"))]
        fx = movefilter(name) or "null"
        fy = movefilter(other, d * ratio) or "null"
        if key in ("remember", "end"):
            transition = f"xfade=transition=fade:duration=0.8:offset={d * ratio:.4f}"
            if key == "end":
                transition += f",fade=t=out:st={d - 3.02:.3f}:d=2"
            args += ["-filter_complex", transition]
        else:
            args += [
                "-filter_complex",
                f"[0:v]{fx}[one];[1:v]{fy}[two];[one][two]overlay=enable='gte(t,{d * ratio:.4f})'",
            ]
    else:
        vf = movefilter(key)
        if vf:
            args += ["-vf", vf]
    sp.run(args + opts, stdout=sp.DEVNULL, stderr=log, check=True)


def prepare_voices():
    missing = [
        key
        for key, text in script.items()
        if text != approved.get(key) and not voice_path(key, text).is_file()
    ]
    if missing:
        model = os.environ.get("FILM_TTS_MODEL")
        if not model:
            raise SystemExit(
                "Set FILM_TTS_MODEL to the local Qwen3-TTS Base snapshot to voice: "
                + ", ".join(missing)
            )
        sp.run(
            [
                os.environ.get("FILM_SPEECH_PYTHON", "python3"),
                RECIPE / "voice-track.py",
                "--model",
                model,
                "--device",
                os.environ.get("FILM_TTS_DEVICE", "cpu"),
                *missing,
            ],
            env={**os.environ, "HF_HUB_OFFLINE": "1"},
            check=True,
        )


def main():
    global motion, encoder_version
    prepare_voices()
    motion = read_json(P / "motion.json")
    encoder_version = sp.check_output(["ffmpeg", "-version"], text=True)
    cut()
    if clock > 1200 * fps:
        raise ValueError("The assembled timeline exceeds 20:00")
    seg.mkdir(parents=True, exist_ok=True)
    (BUILD / "speech-cues.json").write_text(json.dumps(speech, indent=2))
    (BUILD / "cues.json").write_text(json.dumps(parts, indent=2))
    audio = BUILD / "master-audio.wav"
    with wave.open(str(audio), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        cursor = 0
        for start, sig in samples:
            w.writeframes(bytes((start - cursor) * 2))
            w.writeframes((np.clip(sig, -1, 1) * 32767).astype("<i2").tobytes())
            cursor = start + len(sig)
        w.writeframes(bytes((clock * (rate // fps) - cursor) * 2))
    print("Duration", clock / fps, "seconds;", len(parts), "clips", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        counts = collections.Counter(ex.map(clip, parts))
    print("Picture segments:", dict(counts), flush=True)
    manifest = BUILD / "sequence.ffconcat"
    manifest.write_text(
        "ffconcat version 1.0\n" + "".join(
            f"file 'segments/{c['index']:02}.mp4'\n"
            f"duration {(round((c['frame'] + c['frames']) * 1_000_000 / fps) - round(c['frame'] * 1_000_000 / fps)) / 1_000_000:.6f}\n"
            for c in parts
        )
    )
    sp.run(
        base()
        + [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(manifest),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-sn",
            "-dn",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(BUILD / "muxed.mp4"),
        ],
        check=True,
    )
    (BUILD / "muxed.mp4").replace(CANDIDATE)


if __name__ == "__main__":
    main()
