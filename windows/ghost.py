"""Windows launcher for the local Ghost Editor checkout. Requires Python 3.12."""
from pathlib import Path
import argparse, datetime, hashlib, json, math, os, re, shutil, subprocess, sys, time

HOME = Path.home()
S = HOME / '.claude/skills/ghost-editor'
BIN = S / 'scripts'
PY = Path(sys.executable)
RUNTIME = S / 'windows/runtime/Scripts/python.exe'
if RUNTIME.exists():
    PY = RUNTIME
    os.environ['PATH']=str(PY.parent)+os.pathsep+os.environ['PATH']
CLI = S / 'windows/ghost.py'
BASH = Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Git/bin/bash.exe'
if not BASH.is_file() and shutil.which('git'):
    BASH = Path(shutil.which('git')).parent.parent / 'bin/bash.exe'
MEDIA = HOME / '.venvs/ghost-media/Scripts/python.exe'
os.environ.update(PYTHONUTF8='1', DO_NOT_TRACK='1', HYPERFRAMES_NO_TELEMETRY='1')
if MEDIA.is_file():
    os.environ['MEDIA_PY']=str(MEDIA)
for stream in (sys.stdout,sys.stderr):
    if stream: stream.reconfigure(encoding='utf-8', errors='replace')

def run(*args, capture=False, cwd=None):
    p=subprocess.run([str(a) for a in args],cwd=cwd,check=True,
        stdout=subprocess.PIPE if capture else None,encoding='utf-8',errors='replace')
    return p.stdout

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def script(name,*args,capture=False):
    return run(PY,BIN/name,*args,capture=capture)

def duration(file):
    return float(run('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',file,capture=True))

def stage(s):
    print('\n>> '+s,flush=True)

def prepare(src,args):
    src=src.expanduser().resolve(strict=True)
    if not src.is_file(): raise ValueError('Hãy chọn một tệp video.')
    streams=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',src,capture=True))['streams']
    if not {'video','audio'}.issubset({a['codec_type'] for a in streams}):
        raise ValueError('Quy trình này cần video có cả hình và âm thanh.')
    stem=re.sub('[^A-Za-z0-9_-]+','-',src.stem).strip('-')[:32] or 'Reel'
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    proj=(args.root.expanduser().resolve() / (stamp+'-'+stem))
    if any(ch in str(proj) for ch in '&%|^!<>'):
        raise ValueError('Chọn thư mục dự án đơn giản hơn bằng --root, ví dụ D:/Reels.')
    (proj/'build').mkdir(parents=True,exist_ok=False)
    print(f'Video gốc     {src}\nThư mục dựng  {proj}',flush=True)
    write(proj/'build/input.json',{'source':str(src),'language':args.lang,'model':args.model})
    stage('1/5  Chuẩn hóa hình 9:16 và âm thanh')
    run(BASH,(BIN/'prep.sh').as_posix(),src.as_posix(),proj.as_posix())
    plate=proj/'assets/talk.mp4'
    d=duration(plate)
    stage('2/5  Chép lời và căn thời gian bằng Whisper')
    words=proj/'build/words.whisper.json'
    script('transcribe.py',plate,'--out',words,'--model',args.model,*(['--lang',args.lang] if args.lang!='auto' else []))
    stage('3/5  Theo dõi khuôn mặt và xác định khoảng lặng')
    script('face_track.py',plate,'--out',proj/'build/face.json')
    takes=[dict(a=0,b=math.floor(d*30)/30)]
    if not args.keep_pauses:
        try:
            data=script('autocut.py',plate,'--vad','--min','0.70','--keep','0.16',capture=True)
            proposal=json.loads(data.splitlines()[0])
            write(proj/'build/takes.suggested.json',proposal)
            valid=all(0<=t['a']<t['b']<=d+0.051 for t in proposal)
            if valid and sum(t['b']-t['a'] for t in proposal)>=d*.5:
                takes=proposal
            else: print('Phát hiện quá ít lời nói. Giữ toàn bộ bản gốc trong dự án.')
        except (subprocess.CalledProcessError,ValueError,IndexError):
            print('Không tách được khoảng lặng. Tiếp tục với toàn bộ bản gốc.')
    write(proj/'reel.json',dict(title=src.stem,style='clean',source='assets/talk.mp4',
        words='build/words.whisper.json',platform='all',fps=30,outro=0,takes=takes,
        captions=dict(style='house',size=58,group=4,highlight='#C4FC66'),
        beats=[],music=None))
    for action,cmd in [('DUNG-LAI','--preview'),('XUAT-MP4','--final')]:
        (proj/(action+'.cmd')).write_text('@echo off\nsetlocal DisableDelayedExpansion\nchcp 65001 >nul\n'
            'python -X utf8 "%USERPROFILE%\\.claude\\skills\\ghost-editor\\windows\\ghost.py" '
            +cmd+' "%~dp0."\npause\n',encoding='ascii')
    return proj

def fingerprint(p):
    h=hashlib.sha256()
    for file in [p/'reel.json',p/'index.html',p/'build/words.whisper.json',p/'build/face.json']:
        if file.exists(): h.update(file.read_bytes())
    return h.hexdigest()

def build(p,final=False):
    p=p.expanduser().resolve(strict=True)
    if not (p/'reel.json').is_file(): raise ValueError('Thiếu reel.json trong thư mục dựng.')
    manifest=p/'build/windows-batch.json'
    stamp=p/'build/preview.sha256'
    path=p/'finals'
    path.mkdir(exist_ok=True)
    write(manifest,{'reels':[{'project':str(p),'out':str(path),'name':'Reel','workers':1,'no_music':False}]})
    if not final:
        stage('4/5  Dựng phụ đề và xuất bản xem trước')
        run('node',BIN/'build.mjs',p)
        phase='preview'
        result=path/'Reel (preview).mp4'
    else:
        if not stamp.exists() or stamp.read_text(encoding='ascii')!=fingerprint(p):
            raise ValueError('Nội dung đã thay đổi hoặc thiếu bản xem trước. Chạy DUNG-LAI.cmd trước.')
        stage('Xuất bản Full HD đã duyệt')
        phase='render'
        result=path/'Reel.mp4'
    prev=result.stat().st_mtime_ns if result.exists() else None
    if final and result.exists():
        backup=path/('Reel-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.mp4')
        shutil.copy2(result,backup)
    script('finals.py',phase,'--batch',manifest,'--no-nomusic')
    if not result.exists() or result.stat().st_mtime_ns==prev or duration(result)<0.05:
        raise RuntimeError('Chưa tạo được MP4. Xem nhật ký tại '+str(path))
    if not final:
        stage('5/5  Tạo trang duyệt các điểm cắt')
        stamp.write_text(fingerprint(p),encoding='ascii')
        try:
            script('approval_sheet.py',p,'--no-build','--frames','video:finals/Reel (preview).mp4')
        except subprocess.CalledProcessError:
            print('Chưa tạo được trang duyệt. Mở bản MP4 để xem.')
        print('Xem lại tên riêng, dấu tiếng Việt và nhịp cắt. Khi đồng ý, mở XUAT-MP4.cmd trong thư mục dự án.')
    else:
        stage('Kiểm tra chất lượng tệp trên máy')
        try:
            script('render_report.py',p,result,'--no-broll','--out',path/'Reel.qa.json')
        except subprocess.CalledProcessError:
            print('Cần xem lại báo cáo hoặc kiểm tra thủ công tệp vừa xuất.')
    print(f'\nMP4   {result}\nDự án {p}',flush=True)
    return p

def main():
    ap=argparse.ArgumentParser(description='Ghost Editor • dựng video dọc trên Windows')
    ap.add_argument('videos',nargs='*',type=Path)
    ap.add_argument('--lang',default='vi',help='vi, en, auto, ...')
    ap.add_argument('--model',choices=['base','turbo'],default='base')
    ap.add_argument('--keep-pauses',action='store_true')
    ap.add_argument('--root',type=Path,default=HOME/'Videos/Ghost-Editor')
    ap.add_argument('--open',action='store_true',help='Mở thư mục kết quả')
    modes=ap.add_mutually_exclusive_group()
    modes.add_argument('--preview',type=Path)
    modes.add_argument('--final',type=Path)
    modes.add_argument('--doctor',action='store_true')
    args=ap.parse_args()
    if not BIN.is_dir() or not BASH.is_file(): raise RuntimeError('Thiếu Ghost Editor hoặc Git Bash.')
    if args.doctor: return subprocess.call([BASH,'scripts/doctor.sh'],cwd=S)
    if args.preview or args.final:
        last=build(args.preview or args.final,bool(args.final))
        if args.open: os.startfile(last)
        return 0
    if not args.videos:
        from tkinter import Tk,filedialog
        win=Tk()
        win.withdraw()
        args.videos=[Path(s) for s in filedialog.askopenfilenames(title='Ghost Editor • Chọn video có lời nói',
            filetypes=[('Video','*.mp4 *.mov *.mkv *.webm *.m4v *.avi'),('Tất cả','*.*')])]
        win.destroy()
    failed=0
    for src in args.videos:
        try:
            p=build(prepare(src,args))
            if args.open: os.startfile(p)
        except Exception as exc:
            print(f'Lỗi với {src} • {exc}',file=sys.stderr)
            failed+=1
    return int(failed>0)

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print('Lỗi • '+str(e),file=sys.stderr)
        sys.exit(1)
