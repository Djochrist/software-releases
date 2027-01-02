"""Protected runner only. Sign the pinned Windows/Linux batch without executing binaries."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sign
import linux_repo

ROOT=linux_repo.ROOT
M=json.loads((ROOT/'ci/typeerror121.json').read_text())
def main():
    os.umask(0o077)
    root=Path(os.environ['RUNNER_TEMP'])
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        os.environ['HOME']=tmp
        home=work/'gnupg'
        home.mkdir()
        os.environ['GNUPGHOME']=str(home)
        (home/'gpg-agent.conf').write_text('allow-preset-passphrase\n')
        try:
            sign.prepare(work,'typeerror')
            key=sign.r.production_key()
            os.environ['RELEASE_KEY']=key
            src=work/'input'
            src.mkdir()
            sign.stage('Vérification des quatre binaires approuvés')
            for target,names in M['targets'].items():
                folder=root/'incoming'/('typeerror-121-'+target)
                receipt=json.loads((folder/'receipt.json').read_text())
                linux_repo.require(receipt['target']==target and receipt['source']==M['source_commit']
                    and receipt['version']==M['version'] and receipt['run']==os.environ['GITHUB_RUN_ID']
                    and receipt['attempt']==os.environ['GITHUB_RUN_ATTEMPT']
                    and set(receipt['files'])==set(names),'Build receipt mismatch')
                for name in names:
                    digest=receipt['files'][name]
                    linux_repo.require(Path(name).name==name and len(digest)==64,'Invalid filename or digest')
                    out=src/name
                    sign.gpg('--max-output','100000000','-o',out,'--decrypt',folder/(name+'.gpg'))
                    linux_repo.require(linux_repo.digest(out)==digest,'Hash mismatch')
            version=M['version']
            tag='typeerror-uptodown-v'+version
            old=ROOT/'docs/catalog.json'
            sign.r.run('gpgv','--keyring',ROOT/'docs/release.gpg',old.with_suffix('.json.sig'),old)
            rows=json.loads(old.read_text())
            number=lambda v:tuple(map(int,v.split('.')))
            linux_repo.require(all(number(r['version'])<number(version) for r in rows if r['app']=='typeerror-uptodown'),'Version already published')
            windows=root/'windows'
            windows.mkdir(mode=0o700)
            name=tag+'-windows-x64-10.exe'
            exe=windows/name
            (src/f'TypeError-Setup-{version}-windows.exe').rename(exe)
            with exe.open('rb') as f:
                linux_repo.require(f.read(2)==b'MZ','Invalid Windows installer')
            rows.insert(0,dict(app='typeerror-uptodown',version=version,files=[
                dict(target='windows-x64-10',sha256=linux_repo.digest(exe),
                     url=f'https://github.com/Djochrist/software-releases/releases/download/{tag}/{name}')]))
            catalog=windows/'catalog.json'
            catalog.write_text(json.dumps(rows,indent=2)+'\n')
            sign.r.sign(catalog,windows/'catalog.json.sig',key)
            sign.r.run('gpgv','--keyring',ROOT/'docs/release.gpg',windows/'catalog.json.sig',catalog)
            (windows/'latest.txt').write_text(version+'\n')
            grip=next(row.split(':')[9] for row in linux_repo.run(
                'gpg','--with-keygrip','--with-colons','--list-secret-keys',key
            ).splitlines() if row.startswith('grp:'))
            helper=Path(linux_repo.run('gpgconf','--list-dirs','libexecdir'))/'gpg-preset-passphrase'
            subprocess.run([helper,'--preset',grip],check=True,
                           input=os.environ.pop('CI_GPG_PASSWORD').encode()+b'\n')
            sign.stage('Signature du RPM, des dépôts Linux et du catalogue')
            os.umask(0o022)
            linux_repo.build(src,root/'linux',version,M['revision'])
            sign.stage('Les deux catalogues ont été signés et vérifiés')
        finally:
            subprocess.run(['gpgconf','--kill','gpg-agent'],check=False)

if __name__=='__main__':
    main()
