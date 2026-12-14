"""Narrate and render one shareable vertical short."""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont
from piper import PiperVoice, SynthesisConfig
from story import HERE, HOST, find, story

W, H, FPS, RATE = 1080, 1920, 24, 22050
BG, PANEL, WHITE = '#151b26', '#212c3e', '#f6f8fb'
RED, CORAL, MINT, MUTED = '#df3c41', '#ff988d', '#85e4ce', '#bdcdde'
MODEL = 'en_US-ljspeech-medium.onnx'
CHECKS = {MODEL:'6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22',
          MODEL+'.json':'141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860'}


def voice(folder):
    folder.mkdir(exist_ok=True, parents=True)
    for file, digest in CHECKS.items():
        dest = folder / file
        if not dest.exists():
            url = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/' + file
            subprocess.run(['curl','--retry','3','-fsSL',url,'-o',str(dest)],check=True)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
            raise ValueError('Unexpected voice file: '+file)
    return PiperVoice.load(folder / MODEL)


@lru_cache(maxsize=128)
def font(size, weight=700):
    f = ImageFont.truetype(str(HERE.parent / 'social-cards/fonts/Inter.ttf'), size)
    f.set_variation_by_axes([weight if axis['name']==b'Weight' else axis['default'] for axis in f.get_variation_axes()])
    return f


def fit(text, width, height, size, weight=700):
    for s in range(size, 23, -2):
        f = font(s, weight)
        lines = ['']
        for word in text.split():
            test = (lines[-1]+' '+word).strip()
            if f.getlength(test) > width:
                lines.append(word)
            else:
                lines[-1] = test
        if len(lines)*s*1.23 <= height and all(f.getlength(l) <= width for l in lines):
            return lines, f, round(1.23*s)
    raise ValueError('Cannot fit text: '+text)


def text(d,x,y,s,size,color=WHITE,weight=700):
    d.text((x,y),str(s),fill=color,font=font(size,weight),anchor='lt')


def block(d, x, y, value, width, height, size, color=WHITE, weight=700):
    lines, face, step = fit(value,width,height,size,weight)
    for i, line in enumerate(lines):
        d.text((x,y+i*step),line,font=face,fill=color,anchor='lt')


def spoken(line):
    for k,v in {'VMware':'V M ware','VMs':'V M s','VM':'V M','ROSA':'Rosa','ACM':'A C M',
                'OpenShift':'Open Shift','GPU':'G P U','GiB':'gibibytes','MiB':'mebibytes',
                'AI':'A I','KV':'K V','MCP':'M C P','MTV':'M T V','HTTP':'H T T P'}.items():
        line = re.sub(r'\b'+k+r'\b',v,line)
    return line


def stamp(seconds):
    ms=round(seconds*1000)
    return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'


def narrate(v,scenes,path):
    clips=[]
    cues=[]
    for _,_,line,_ in scenes:
        pcm=b''.join(c.audio_int16_bytes for c in v.synthesize(spoken(line),syn_config=SynthesisConfig(length_scale=1.0)))
        if not pcm:
            raise ValueError('Silent narration')
        clips.append(pcm)
    # Fit narration to a one-minute slot without clipping the ending or changing pitch.
    tempo=max(1.0,sum(len(c) for c in clips)/(2*RATE*(56-.45*len(clips))))
    if tempo > 1.32:
        raise ValueError('Narration too long. Supply a shorter script.')
    frames=[]
    with wave.open(str(path),'wb') as stream:
        stream.setparams((1,2,RATE,0,'NONE','NONE'))
        for idx, (clip,scene) in enumerate(zip(clips,scenes)):
            if tempo>1:
                clip=subprocess.run(['ffmpeg','-loglevel','error','-f','s16le','-ar',str(RATE),'-ac','1','-i','-',
                                     '-af',f'atempo={tempo}','-f','s16le','-'],input=clip,stdout=subprocess.PIPE,check=True).stdout
            start=sum(frames)/FPS
            duration=len(clip)/(2*RATE)
            count=math.ceil((duration+(.85 if idx==len(clips)-1 else .42))*FPS)
            frames.append(count)
            samples=round(sum(frames)*RATE/FPS)-stream.getnframes()
            stream.writeframes(bytes(2*round(.15*RATE))+clip+bytes(2*(samples-round(.15*RATE))-len(clip)))
            words=scene[2].split()
            groups=math.ceil(len(words)/9)
            offset=0
            for g in range(groups):
                part=' '.join(words[round(g*len(words)/groups):round((g+1)*len(words)/groups)])
                end=offset+len(part)+1
                cues.append((start+duration*offset/(len(scene[2])+1),start+duration*end/(len(scene[2])+1)+(.21 if g+1==groups else 0),part))
                offset=end
    return frames,cues


def base(scene,idx,count):
    label,headline,line,mode=scene
    im=Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,14),fill=RED)
    d.polygon([(80,170),(151,170),(151,187),(124,187),(124,249),(106,249),(106,187),(80,187)],fill=WHITE)
    d.rectangle((177,170,194,249),fill=WHITE)
    d.rectangle((130,202,176,218),fill=RED)
    text(d,226,174,'Thomas Hall',38)
    text(d,226,224,'OPENSHIFT FIELD GUIDES',24,MUTED,600)
    text(d,816,196,f'{idx+1:02} / {count:02}',30,MUTED)
    block(d,80,346,label.upper(),860,80,34,CORAL)
    block(d,78,431,headline,870,352,105 if mode=='clock' else 84)
    d.rounded_rectangle((78,817,954,1258),34,fill=PANEL)
    d.line((80,1645,953,1645),fill='#3c485c',width=2)
    text(d,80,1681,urlsplit(HOST).netloc,34,MUTED,550)
    return im


def graphic(d,scene,t,idx):
    _,title,line,kind=scene
    p=min(1,t*1.55)
    ease=1-(1-p)**3
    if kind=='clock':
        for x,minutes,c,tag in [(308,8,MINT,'COPY'),(720,40,CORAL,'CUTOVER')]:
            box=(x-131,875,x+131,1137)
            d.ellipse(box,outline='#39475a',width=21)
            d.arc(box,-90,-90+360*minutes/60*ease,fill=c,width=21)
            d.text((x,995),str(minutes),font=font(100),anchor='mm',fill=WHITE)
            d.text((x,1081),'MIN',font=font(23),anchor='mm',fill=MUTED)
            d.text((x,1190),tag,font=font(29),anchor='mm',fill=c)
    elif kind in ('blocks','wave'):
        text(d,130,878,'SOURCE',28,MUTED)
        text(d,720,878,'TARGET',28,MUTED)
        for i in range(3):
            y=956+83*i
            active=i==0 or kind=='wave'
            for x in (130,720):
                d.rounded_rectangle((x,y,x+178,y+58),11,fill='#405167')
                text(d,x+20,y+15,f'VM 0{i+1}',26,WHITE)
            d.line((315,y+29,715,y+29),fill='#53667c',width=3)
            if active:
                for j in range(4):
                    x=322+int(((t*2.5+j/4+i*.13)%1)*352)
                    d.rounded_rectangle((x,y+15,x+29,y+43),5,fill=MINT if kind=='wave' else CORAL)
        text(d,130,1200,'Concurrent transfers' if kind=='wave' else 'Changed blocks',27,MINT)
    elif kind=='transfer':
        text(d,127,893,'30 × 1,024 MiB',55)
        text(d,127,979,'÷ 64 MiB/s',55,MUTED)
        d.rounded_rectangle((128,1080,900,1101),10,fill='#45566c')
        d.rounded_rectangle((128,1080,129+int(770*ease),1101),10,fill=MINT)
        text(d,127,1141,'480 seconds = 8 min',54,MINT)
    elif kind in ('budget','total'):
        for i,(name,value) in enumerate([('Final copy',8),('Shutdown',4),('Convert + boot',12),('Checks',6),('Reserve',10)]):
            if i==4 and kind=='budget':
                break
            y=876+i*72
            color=CORAL if i==4 else MINT
            text(d,122,y,name,33)
            w=int(25*value*min(1,max(0,t*3-i*.28)))
            d.rounded_rectangle((431,y,432+w,y+31),7,fill=color)
            text(d,775,y,str(value)+' min',32,color)
    elif kind=='end':
        text(d,128,896,'THOMAS HALL',32,CORAL)
        block(d,128,972,urlsplit(HOST).netloc,780,110,65)
        text(d,128,1146,'Article link in the description',40,MINT,550)
    else:
        # A kinetic pull quote keeps automatic scenes grounded in the article.
        words=line.split()
        part=' '.join(words[:min(11,len(words))])+('…' if len(words)>11 else '')
        if kind=='intro':
            part='Practical OpenShift Architecture'
        text(d,128,872,'FIELD GUIDES' if kind=='intro' else 'FROM THE ARTICLE',27,MINT)
        d.rectangle((128,935,130+int(178*ease),943),fill=RED)
        block(d,128,982,part,762,234,56)


def render(post,out,folder):
    scenes=story(post)
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        audio=Path(tmp)/'voice.wav'
        counts,cues=narrate(voice(folder),scenes,audio)
        total=sum(counts)
        if total>60*FPS:
            raise ValueError('Short exceeds 60 seconds')
        (out/'captions.srt').write_text(''.join(f'{n}\n{stamp(a)} --> {stamp(b)}\n{c}\n\n' for n,(a,b,c) in enumerate(cues,1)))
        (out/'script.json').write_text(json.dumps(scenes,indent=2,ensure_ascii=False)+'\n')
        (out/'description.txt').write_text(post['data']['title']+'\n\nRead the full article → '+post['url']+'\n\nThomas Hall · Personal field notes · Synthetic narration\n')
        cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
             '-i',str(audio),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',
             '-af','loudnorm=I=-16:TP=-1.5:LRA=9','-c:a','aac','-ar','48000','-b:a','128k','-movflags','+faststart',str(out/'short.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            frame=0
            for i,(scene,n) in enumerate(zip(scenes,counts)):
                canvas=base(scene,i,len(scenes))
                print(i+1,scene[1],round(n/FPS,1),flush=True)
                for j in range(n):
                    im=canvas.copy()
                    d=ImageDraw.Draw(im)
                    graphic(d,scene,j/n,i)
                    d.rounded_rectangle((80,288,954,296),4,fill='#384456')
                    d.rounded_rectangle((80,288,81+int(873*(frame+1)/total),296),4,fill=CORAL)
                    if i==0 and j==int(n*.67):
                        im.save(out/'cover.png')
                    caption=next((c for a,b,c in cues if a<=frame/FPS<b),'')
                    block(d,80,1345,caption,865,253,55,WHITE,600)
                    proc.stdin.write(im.tobytes())
                    frame+=1
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError('Video encoding failed')
    result=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out/'short.mp4')]))
    video,audio=result['streams']
    if (video['width'],video['height'],video['codec_name'],audio['codec_name'])!=(W,H,'h264','aac') or abs(float(video['duration'])-float(audio['duration']))>.15:
        raise ValueError('Stream validation failed')
    print('Verified',out,round(total/FPS,2),'seconds')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('slug')
    parser.add_argument('--output',type=Path,default=HERE/'out')
    parser.add_argument('--voices',type=Path,default=Path.home()/'.cache/th-shorts')
    args=parser.parse_args()
    post=find(args.slug)
    if post is None:
        parser.error('No eligible post for that slug')
    render(post,args.output/args.slug,args.voices)
