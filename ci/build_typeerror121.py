"""Rebuild approved TypeError source, with no signing or publication credentials."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
M=json.loads((ROOT/'ci/typeerror121.json').read_text())
def require(ok):
    if not ok: raise RuntimeError('Validation failed')
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    target=sys.argv[1]
    require(target in M['targets'])
    repo=os.environ.pop('SOURCE_REPO')
    token=os.environ.pop('SOURCE_TOKEN')
    require(repo==M['source'] and token)
    tmp=Path(os.environ['RUNNER_TEMP'])
    run_id=os.environ['GITHUB_RUN_ID']
    run_attempt=os.environ['GITHUB_RUN_ATTEMPT']
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('GITHUB_','ACTIONS_','RUNNER_','GH_','SOURCE_','GIT_'))}
    env.update(GIT_TERMINAL_PROMPT='0',CI='true',APP_VERSION=M['version'])
    auth=base64.b64encode(('x-access-token:'+token).encode()).decode()
    fetch_env=dict(env,GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='http.https://github.com/.extraheader',GIT_CONFIG_VALUE_0='AUTHORIZATION: basic '+auth)
    out=tmp/('typeerror-encrypted-'+target)
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=tmp) as work:
        project=Path(work)
        def run(*args, e=env):
            subprocess.run([str(x) for x in args],cwd=project,env=e,check=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4800)
        print('Fetch approved source',flush=True)
        run('git','init','-q')
        run('git','fetch','--no-tags','--depth=1','https://github.com/'+repo+'.git',M['source_commit'],e=fetch_env)
        del fetch_env,auth,token
        run('git','checkout','--detach','FETCH_HEAD')
        actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=project,env=env).decode().strip()
        require(actual==M['source_commit'] and (project/'VERSION').read_text().strip()==M['version'])
        print('Native build and package validation: '+target,flush=True)
        if target=='windows':
            env['TYPEERROR_PHASE_CODES']='1'
            run(sys.executable,'scripts/build_windows.py')
            receipt=json.loads((project/'dist'/('TypeError-Setup-'+M['version']+'-windows.exe.build.json')).read_text())
            require(receipt['source_commit']==actual and receipt['version']==M['version'])
            folder=project/'dist'
            require(receipt['sha256']==digest(folder/M['targets'][target][0]))
        else:
            run('cmake','-S','.','-B','build','-DCMAKE_BUILD_TYPE=Release')
            run('cmake','--build','build','--parallel','2')
            run('ctest','--test-dir','build','--output-on-failure','--no-tests=error')
            if target=='ubuntu':
                run('cpack','--config','build/CPackConfig.cmake','-B','build/packages','-G','DEB')
                debs=list((project/'build/packages').glob('*.deb'))
                require(len(debs)==1)
                folder=project/'build/distribution'
                run('bash','installers/linux/package.sh',debs[0],folder)
                run('sudo','apt-get','install','-y',folder/M['targets'][target][0])
                run(sys.executable,'tests/test_installer.py','/usr/lib/typeerror/TypeError')
                run('sudo','apt-get','remove','-y','typeerror')
                require(not Path('/usr/lib/typeerror/TypeError').exists())
                print('Verify Jammy packages on Ubuntu 24.04',flush=True)
                run('docker','run','--rm','-v',str(folder)+':/packages:ro','ubuntu:24.04','bash','-ec',
                    'apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y /packages/typeerror_1.2.1-1_amd64.deb; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy HOME=/tmp/typeerror-test; mkdir -p "$HOME"; timeout 30s /usr/lib/typeerror/TypeError --smoke-test; tar -xzf /packages/typeerror-1.2.1-linux-x86_64.tar.gz -C "$HOME"; timeout 30s "$HOME/TypeError/TypeError" --smoke-test; apt-get remove -y typeerror')
            else:
                stage=project/'rpm-stage'
                run('cmake','--install','build','--prefix',stage/'usr','--strip')
                (stage/'usr/lib/typeerror').rename(stage/'TypeError')
                run('find',stage,'-type','d','-exec','chmod','0755','{}','+')
                run('find',stage,'-type','f','-exec','chmod','0644','{}','+')
                (stage/'TypeError/TypeError').chmod(0o755)
                rpmbuild=project/'rpmbuild'
                run('rpmbuild','-bb','--define','stage '+str(stage),'--define','_topdir '+str(rpmbuild),'--define','_binary_payload w3.zstdio','installers/linux/typeerror.spec')
                folder=rpmbuild/'RPMS/x86_64'
                rpm=folder/M['targets'][target][0]
                run('dnf','-y','install',rpm)
                report=subprocess.check_output(['ldd','-r','/usr/lib/typeerror/TypeError'],stderr=subprocess.STDOUT,env=env)
                require(b'not found' not in report and b'undefined symbol' not in report)
                # tempfile creates a 0700 source directory; permit the isolated unprivileged smoke test to traverse it.
                project.chmod(0o755)
                try:
                    run('runuser','-u','nobody','--',sys.executable,'tests/test_installer.py','/usr/lib/typeerror/TypeError')
                finally:
                    project.chmod(0o700)
                run('dnf','-y','remove','typeerror')
                require(not Path('/usr/lib/typeerror/TypeError').exists())
        hashes={}
        for name in M['targets'][target]:
            path=folder/name
            require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<100_000_000)
            hashes[name]=digest(path)
            run('gpg','--batch','--trust-model','always','--recipient-file',ROOT/'docs/release.gpg','--output',out/(name+'.gpg'),'--encrypt',path)
        (out/'receipt.json').write_text(json.dumps(dict(target=target,source=actual,version=M['version'],run=run_id,attempt=run_attempt,files=hashes)))
    print('Validated encrypted package batch: '+target,flush=True)
if __name__=='__main__':
    try: main()
    except subprocess.CalledProcessError as exc:
        sys.exit('Private build step failed (exit '+str(exc.returncode)+')')
    except Exception as exc:
        sys.exit('Private build failed: '+type(exc).__name__)
