"""Synthetic 2.56 s beats with exact 25 fps / 48 kHz video and audio boundaries."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

SECONDS = 2.56
SAMPLES = 122880
OUT = Path(sys.argv[1])
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def ff(*args):
    sp.run(["ffmpeg", "-v", "error", "-y", *map(str,args)], check=True)


def save(data, suffix):
    h = sha256(data).hexdigest()
    (ASSETS / (h + suffix)).write_bytes(data)
    return {"sha256":h,"bytes":len(data)}


def split(data):
    i=0
    while i < len(data):
        size=int.from_bytes(data[i:i+4],"big")
        if size<8 or i+size>len(data):
            raise ValueError("Malformed box")
        if data[i+4:i+8]==b"moof":
            if b"moov" not in data[:i]:
                raise ValueError("Missing initialization")
            return data[:i], data[i:]
        i+=size
    raise ValueError("Missing media fragment")


def trim_adts(data):
    """Trim the encoder's 1024 priming samples; reject partial AAC frames."""
    i=0
    frames=[]
    while i<len(data):
        a=data[i:i+7]
        if len(a)!=7 or a[0]!=255 or a[1]&240!=240:
            raise ValueError("Invalid ADTS")
        n=((a[3]&3)<<11)|(a[4]<<3)|(a[5]>>5)
        if n<7 or i+n>len(data):
            raise ValueError("Truncated ADTS")
        frames.append(data[i:i+n]); i+=n
    if len(frames)!=121:
        raise ValueError(f"Encoder did not emit 120 exact payload frames + priming: {len(frames)}")
    return b"".join(frames[1:])


def beat(path,n,color,hz):
    video=path/f"{n}-video.mp4"; audio=path/f"{n}-audio.mp4"
    src=path/f"{n}.aac"; clean=path/f"{n}-trimmed.aac"
    flags="+frag_keyframe+empty_moov+default_base_moof+skip_trailer"
    ff("-f","lavfi","-i",f"color=c={color}:s=320x180:r=25:d={SECONDS}",
       "-c:v","libx264","-profile:v","baseline","-level","3.0","-pix_fmt","yuv420p",
       "-threads","1","-bf","0","-g","64","-keyint_min","64","-sc_threshold","0",
       "-frames:v","64","-frag_duration","2560000","-movflags",flags,video)
    ff("-f","lavfi","-i",f"sine=f={hz}:r=48000:d={SECONDS}",
       "-c:a","aac","-b:a","96k","-f","adts",src)
    clean.write_bytes(trim_adts(src.read_bytes()))
    ff("-i",clean,"-c:a","copy","-bsf:a","aac_adtstoasc","-frag_duration","2560000",
       "-movflags",flags.replace("empty_moov","delay_moov"),audio)
    vi,v=split(video.read_bytes());ai,a=split(audio.read_bytes())
    configs=[]
    for track_file,track in [(video,"video"),(audio,"audio")]:
        result=sp.check_output(["ffprobe","-v","error","-show_streams","-show_data","-of","json",str(track_file)])
        stream=json.loads(result)["streams"][0]
        if stream["codec_type"]!=track or abs(float(stream["duration"])-SECONDS)>.00005:
            raise ValueError("Wrong exact track duration")
        configs.append(tuple(stream.get(k) for k in ("codec_name","codec_tag_string","time_base","extradata","width","height","channels","sample_rate")))
    if not all(x[3] for x in configs):
        raise ValueError("Missing decoder configuration")
    return (vi,ai),configs,{"id":n,"samples":SAMPLES,"video":save(v,".m4s"),"audio":save(a,".m4s"),
                    "words":[{"start":24000,"end":72000,"text":n}]}


with tempfile.TemporaryDirectory() as work:
    p=Path(work)
    a,ac,first=beat(p,"original","red",400)
    b,bc,changed=beat(p,"revised","green",450)
    c,cc,shared=beat(p,"unchanged","blue",500)
    for label,inputs in (("v1",[first,shared]),("v2",[changed,shared])):
        # Decoder configuration must be byte-equal; container metadata may vary, so joins need no new init or timestamp discontinuity.
        if not ac==bc==cc:
            raise ValueError("Incompatible track initialization")
        m={"schema":1,"id":label,"timescale":48000,"tracks":{
            "video":{"mime":'video/mp4; codecs="avc1.42c01e"',"init":save(a[0],".mp4")},
            "audio":{"mime":'audio/mp4; codecs="mp4a.40.2"',"init":save(a[1],".mp4")}},"beats":inputs}
        (OUT/(label+".json")).write_text(json.dumps(m,indent=2)+"\n")
        first_id=inputs[0]["id"]
        ff("-i",p/f"{first_id}-video.mp4","-i",p/f"{first_id}-audio.mp4",
           "-i",p/"unchanged-video.mp4","-i",p/"unchanged-audio.mp4",
           "-filter_complex","[0:v][1:a][2:v][3:a]concat=n=2:v=1:a=1[v][a]",
           "-map","[v]","-map","[a]","-c:v","libx264","-pix_fmt","yuv420p",
           "-c:a","aac","-movflags","+faststart",OUT/(label+".mp4"))
