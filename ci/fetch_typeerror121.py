"""Fetch the explicitly approved binaries, never source files or build logs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'ci/typeerror121.json').read_text())
def check(ok):
    if not ok:
        raise RuntimeError('Candidate provenance or digest mismatch')
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def api(path):
    return json.loads(subprocess.check_output(['gh','api',path],stderr=subprocess.DEVNULL))
def main():
    check(os.environ['SOURCE_REPO'] == MANIFEST['source'])
    repo = MANIFEST['source']
    token = os.environ['GH_TOKEN']
    dest = Path(os.environ['RUNNER_TEMP']) / 'typeerror-approved'
    dest.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        for item in MANIFEST['artifacts']:
            route = f'repos/{repo}/actions/artifacts/{item["id"]}'
            a = api(route)
            run = api(f'repos/{repo}/actions/runs/{item["run"]}')
            check(a['id']==item['id'] and a['name']==item['name'] and not a['expired']
                  and a['digest']=='sha256:'+item['digest']
                  and a['workflow_run']['id']==item['run']
                  and a['workflow_run']['head_sha']==item['commit']
                  and run['head_sha']==item['commit'] and run['conclusion']=='success'
                  and run['head_branch']=='release/typeerror-1.2.0')
            archive = Path(tmp) / (str(item['id'])+'.zip')
            subprocess.run(['curl','--silent','--show-error','--fail','--location',
                '--proto','=https','--proto-redir','=https','--max-time','180',
                '--header','Authorization: Bearer '+token,'--output',str(archive),
                'https://api.github.com/'+route+'/zip'],check=True,stderr=subprocess.DEVNULL)
            check(sha(archive)==item['digest'])
            with zipfile.ZipFile(archive) as z:
                for name,digest in item['files'].items():
                    check(Path(name).name==name and z.namelist().count(name)==1)
                    info=z.getinfo(name)
                    check(0<info.file_size<100_000_000)
                    path=dest/name
                    path.write_bytes(z.read(info))
                    check(sha(path)==digest)
    print('Approved candidate archives and four binary hashes verified')
if __name__=='__main__':
    try:
        main()
    except Exception:
        raise SystemExit('Candidate retrieval failed. Check SOURCE_TOKEN (TypeError Actions: read), artifact expiry and pinned provenance. No signing performed.') from None
