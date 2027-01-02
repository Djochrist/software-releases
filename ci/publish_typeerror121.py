"""Publish only the already signed output. Keep existing release history unchanged."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import linux_repo
import check_linux

ROOT=linux_repo.ROOT
M=json.loads((ROOT/'ci/typeerror121.json').read_text())
run=linux_repo.run
require=linux_repo.require
def main():
    root=Path(os.environ['RUNNER_TEMP'])
    win,lin=root/'windows',root/'linux'
    v,r=M['version'],M['revision']
    wtag,ltag='typeerror-uptodown-v'+v,'typeerror-linux-v'+v
    remote=run('git','ls-remote','origin','refs/heads/main').split()[0]
    require(remote==run('git','rev-parse','HEAD')==os.environ['GITHUB_SHA'],'Main changed')
    require(not run('git','status','--porcelain'),'Dirty clone')
    for catalog in (win/'catalog.json',lin/'catalog.json'):
        run('gpgv','--keyring',ROOT/'docs/release.gpg',catalog.with_suffix('.json.sig'),catalog)
    wfiles=[win/(wtag+'-windows-x64-10.exe')]
    lfiles=[lin/f'apt/pool/typeerror_{v}-{r}_amd64.deb',
            lin/f'rpm/typeerror-{v}-{r}.x86_64.rpm',
            lin/f'typeerror-{v}-linux-x86_64.tar.gz']
    batches=[(wtag,wfiles),(ltag,lfiles)]
    repo=os.environ['GITHUB_REPOSITORY']
    # Abort on pre-existing releases rather than overwrite a draft or public asset.
    existing=json.loads(run('gh','api',f'repos/{repo}/releases?per_page=100'))
    require(not any(x['tag_name'] in (wtag,ltag) for x in existing),'Release already exists; inspect it before retry')
    for tag,files in batches:
        notes='\n'.join(linux_repo.digest(p)+'  '+p.name for p in files)
        run('gh','release','create',tag,'--draft','--target',remote,'--title',tag,'--notes',notes)
        run('gh','release','upload',tag,*files)
        info=json.loads(run('gh','release','view',tag,'--json','isDraft,assets'))
        require(info['isDraft'],'Unexpected public release')
        # GitHub REST asset digests are the authoritative uploaded bytes.
        releases=json.loads(run('gh','api',f'repos/{repo}/releases?per_page=100'))
        draft=next(x for x in releases if x['tag_name']==tag)
        require(draft['draft'] and len(draft['assets'])==len(files),'Unexpected asset count')
        require({a['name']:a['digest'] for a in draft['assets'] if a['state']=='uploaded'}
                =={p.name:'sha256:'+linux_repo.digest(p) for p in files},'Uploaded hash mismatch')
    require(run('git','ls-remote','origin','refs/heads/main').split()[0]==remote,'Main changed before publication')
    for tag,_ in batches:
        run('gh','release','edit',tag,'--draft=false','--latest=false')
    check_linux.check(lin)
    info=json.loads(run('gh','api',f'repos/{repo}/releases/tags/{wtag}'))
    require(not info['draft'] and not info['prerelease'] and len(info['assets'])==1
            and info['assets'][0]['name']==wfiles[0].name
            and info['assets'][0]['digest']=='sha256:'+linux_repo.digest(wfiles[0]),'Windows publication mismatch')
    require(run('git','ls-remote','origin','refs/heads/main').split()[0]==remote,'Main changed after release; do not overwrite')
    docs=ROOT/'docs'
    for f in ('catalog.json','catalog.json.sig'):
        shutil.copyfile(win/f,docs/f)
    shutil.copyfile(win/'latest.txt',docs/'typeerror/latest.txt')
    # Archive is available in Releases, not Pages. Replace repository indexes together.
    lfiles[-1].unlink()
    shutil.rmtree(docs/'linux')
    shutil.copytree(lin,docs/'linux')
    run('git','config','user.name','Djochrist')
    run('git','config','user.email','162450948+Djochrist@users.noreply.github.com')
    run('git','add','--','docs/catalog.json','docs/catalog.json.sig','docs/typeerror/latest.txt','docs/linux')
    run('git','commit','-m','Publish TypeError 1.2.1 signed Windows and Linux catalogs')
    run('gh','auth','setup-git','--hostname','github.com')
    run('git','push','origin','HEAD:main')
    print('Signed catalogs and four verified release assets published')
if __name__=='__main__':
    main()
