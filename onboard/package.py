"""Build a deployable ZIP from committed files. Run after committing code changes."""
from pathlib import Path
import argparse
import hashlib
import io
import subprocess
import zipfile
from start import check_bundle

ROOT=Path(__file__).resolve().parents[1]
EMBED='52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
FILES=['Start Dashboard.cmd','start.py','index.html','setup.css','setup.js','coast.svg']
DEVICE='main.py paperboard.py studio_server.py config_server.py config dashboard device fnt ink_assets icons lib studio'.split()

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)

def build(output,embed=None):
    archive=git('archive','--format=tar.gz','HEAD','--',*DEVICE)
    check_bundle(io.BytesIO(archive))
    commit=git('rev-parse','HEAD').decode().strip()
    if embed and hashlib.sha256(embed.read_bytes()).hexdigest()!=EMBED:
        raise SystemExit('Expected the official CPython 3.14.11 Windows x64 embeddable distribution.')
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as bundle:
        for file in FILES:
            content=git('show','HEAD:onboard/'+file)
            if file.endswith('.cmd'):
                content=content.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            bundle.writestr(file,content)
        bundle.writestr('dashboard.tar.gz',archive)
        bundle.writestr('README.txt',git('show','HEAD:onboard/README.md'))
        bundle.writestr('VERSION.txt',commit+'\n')
        if embed:
            with zipfile.ZipFile(embed) as dist:
                for name in dist.namelist():
                    if name.startswith('/') or '..' in Path(name).parts: raise ValueError('Invalid runtime archive')
                    bundle.writestr('runtime/'+name,dist.read(name))
    print(output.name,hashlib.sha256(output.read_bytes()).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--embed',type=Path,help='python-3.14.11-embed-amd64.zip from python.org')
    args=parser.parse_args()
    build(args.output,args.embed)
