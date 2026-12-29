"""Restore the packaged Ghost Editor snapshot to a clean Windows user profile."""
import argparse, json, os, shutil, subprocess, sys, hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parent
HOME=Path.home()
SOURCE=ROOT/'ghost-editor'
DEST=HOME/'.claude/skills/ghost-editor'
TARGETS={HOME/'.codex/skills/ghost-editor':DEST,HOME/'.agents/skills/zernio-publish':DEST/'skills/zernio',
         HOME/'.claude/skills/zernio-publish':DEST/'skills/zernio'}

def run(*parts, cwd=None):
    subprocess.run([str(part) for part in parts],cwd=cwd,check=True)

def verify():
    records=json.loads((ROOT/'SHA256.json').read_text(encoding='utf-8'))
    for path,value in records.items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=value:
            raise SystemExit(f'Tệp sai mã kiểm tra • {path}')
    print(f'Đã kiểm tra {len(records)} tệp trong bộ cài.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='Chỉ kiểm tra gói và môi trường.')
    parser.add_argument('--media',action='store_true',help='Tải hiệu ứng âm thanh và emoji.')
    args=parser.parse_args()
    verify()
    if os.name!='nt' or sys.version_info[:2]!=(3,12):
        raise SystemExit('Dùng Windows và Python 3.12 để chạy bộ cài này.')
    missing=[p for p in ['node','npx.cmd','ffmpeg','ffprobe','git','uv'] if not shutil.which(p)]
    if missing: raise SystemExit('Thiếu: '+', '.join(missing))
    gitbash=Path(shutil.which('git')).parent.parent/'bin/bash.exe'
    if not gitbash.exists(): raise SystemExit('Cần Git Bash trong bộ Git for Windows.')
    version=subprocess.check_output(['node','-p','process.versions.node.split(".")[0]'],text=True)
    if int(version)<22: raise SystemExit('Dùng Node.js 22 trở lên.')
    if args.check:
        print('Đủ công cụ hệ thống. Chế độ kiểm tra không thay đổi bản cài.')
        return
    for link,dest in TARGETS.items():
        if os.path.lexists(link) and link.resolve()!=dest.resolve():
            raise SystemExit(f'Giữ nguyên liên kết đã có • {link}')
    if DEST.exists():
        if not (DEST/'windows/package-id.txt').is_file() or (DEST/'windows/package-id.txt').read_bytes()!=(SOURCE/'windows/package-id.txt').read_bytes():
            raise SystemExit(f'Đã có Ghost Editor tại {DEST}. Không ghi đè bản cài.')
    else:
        DEST.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(SOURCE,DEST)
    os.environ.update(PYTHONUTF8='1',DO_NOT_TRACK='1')
    v=DEST/'windows/runtime'
    py=v/'Scripts/python.exe'
    if not py.exists():
        run('uv','venv','--python',sys.executable,v)
    run('uv','pip','install','--python',py,'openai-whisper==20250625','numpy','opencv-python','pillow','google-genai','scipy')
    os.environ['PATH']=str(py.parent)+os.pathsep+os.environ['PATH']
    for link,dest in TARGETS.items():
        if not os.path.lexists(link):
            link.parent.mkdir(parents=True,exist_ok=True)
            env=os.environ.copy()
            env.update(GHOST_LINK=str(link),GHOST_SRC=str(dest))
            subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
                "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path $env:GHOST_LINK -Target $env:GHOST_SRC | Out-Null"],env=env,check=True)
    run(gitbash,'scripts/hf.sh','--version',cwd=DEST)
    if args.media:
        run(py,'scripts/library_restore.py','--sfx-only','--licensed-only',cwd=DEST)
        run(py,'-X','utf8','-I','scripts/emoji_fetch.py',cwd=DEST)
    print('Đã cài phần dựng cơ bản. Mở Ghost-Editor.cmd. Whisper tải mô hình khi dùng lần đầu.')

if __name__=='__main__':
    main()
