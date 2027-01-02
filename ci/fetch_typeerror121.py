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
class CandidateError(Exception):
    pass

def check(ok, label='Candidate provenance or digest mismatch'):
    if not ok:
        raise CandidateError(label)
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def api(path, label):
    # Report status only; never print response bodies, credentials or redirect URLs.
    result=subprocess.run(['gh','api','--include',path],capture_output=True)
    import re
    statuses=re.findall(rb'^HTTP/[^ ]+ (\d{3})',result.stdout,re.M)
    status=statuses[-1].decode() if statuses else 'unavailable'
    check(result.returncode==0, f'{label}: GitHub API HTTP {status}')
    try:
        return json.loads(result.stdout.split(b'\r\n\r\n',1)[-1] if b'\r\n\r\n' in result.stdout else result.stdout.split(b'\n\n',1)[-1])
    except (ValueError,IndexError):
        raise CandidateError(f'{label}: invalid API response') from None
def main():
    check(os.environ.get('SOURCE_REPO') == MANIFEST['source'], 'SOURCE_REPO does not match the approved repository')
    repo = MANIFEST['source']
    token = os.environ.get('GH_TOKEN','')
    check(bool(token), 'SOURCE_TOKEN is missing')
    dest = Path(os.environ['RUNNER_TEMP']) / 'typeerror-approved'
    dest.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        for item in MANIFEST['artifacts']:
            route = f'repos/{repo}/actions/artifacts/{item["id"]}'
            print(f'Checking artifact {item["id"]}',flush=True)
            a = api(route, 'Artifact metadata')
            run = api(f'repos/{repo}/actions/runs/{item["run"]}', 'Workflow metadata')
            check(a['id']==item['id'] and a['name']==item['name'] and not a['expired']
                  and a['digest']=='sha256:'+item['digest']
                  and a['workflow_run']['id']==item['run']
                  and a['workflow_run']['head_sha']==item['commit']
                  and run['head_sha']==item['commit'] and run['conclusion']=='success'
                  and run['head_branch']=='release/typeerror-1.2.0', 'Artifact identity, run, branch or digest mismatch')
            archive = Path(tmp) / (str(item['id'])+'.zip')
            result=subprocess.run(['curl','--silent','--fail','--location',
                '--proto','=https','--proto-redir','=https','--max-time','180',
                '--header','Authorization: Bearer '+token,'--output',str(archive),
                '--write-out','%{http_code}', 'https://api.github.com/'+route+'/zip'],capture_output=True)
            check(result.returncode==0, 'Artifact ZIP download failed (HTTP '+result.stdout.decode(errors='replace')[:3]+')')
            check(sha(archive)==item['digest'], 'Downloaded ZIP digest mismatch')
            with zipfile.ZipFile(archive) as z:
                for name,digest in item['files'].items():
                    check(Path(name).name==name and z.namelist().count(name)==1, 'Expected binary missing or duplicated in ZIP')
                    info=z.getinfo(name)
                    check(0<info.file_size<100_000_000, 'Invalid binary size')
                    path=dest/name
                    path.write_bytes(z.read(info))
                    check(sha(path)==digest, 'Binary SHA-256 mismatch')
    print('Approved candidate archives and four binary hashes verified')
if __name__=='__main__':
    try:
        main()
    except CandidateError as exc:
        raise SystemExit(str(exc) + '. No signing performed.') from None
    except Exception as exc:
        raise SystemExit('Candidate retrieval failed: '+type(exc).__name__+'. No signing performed.') from None
