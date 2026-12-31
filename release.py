"""Publication depuis un clone propre et dédié sous Ubuntu."""
import email.utils, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
from update_hint import latest_typeerror

repo = 'Djochrist/software-releases'
root = Path(__file__).resolve().parent
docs = root/'docs'

def run(*args, cwd=root):
    return subprocess.check_output(args, cwd=cwd)

def check(ok, message):
    if not ok:
        raise SystemExit(message)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def sign(path, out, key, mode='--detach-sign'):
    cmd = ['gpg','--batch','--yes','-u',key,'-o',out,mode,path]
    if os.environ.get('CI_GPG_PASSWORD'):
        subprocess.run(cmd[:1]+['--pinentry-mode','loopback','--passphrase-fd','0']+cmd[1:],
                       input=os.environ['CI_GPG_PASSWORD'].encode()+b'\n',check=True)
    else:
        run(*cmd)

def apt(debs, key, series):
    base = docs/'apt'/series
    pool = base/'pool'
    pool.mkdir(parents=True,exist_ok=True)
    for src,name,arch,version in debs:
        check(src.stat().st_size < 100_000_000,'DEB trop grand pour Git')
        for field,value in [('Architecture',arch),('Version',version)]:
            check(run('dpkg-deb','-f',src,field).decode().strip()==value,field)
        shutil.copyfile(src,pool/(Path(name).stem+'_'+arch+'.deb'))
    arches = sorted({run('dpkg-deb','-f',p,'Architecture').decode().strip()
                     for p in pool.glob('*.deb')})
    dist = base/'dists/stable'
    lines = ['Suite: stable','Codename: stable','Components: main',
             'Architectures: '+' '.join(arches),'Date: '+email.utils.formatdate(usegmt=True),'SHA256:']
    for arch in arches:
        index = dist/f'main/binary-{arch}/Packages'
        index.parent.mkdir(parents=True,exist_ok=True)
        index.write_bytes(run('dpkg-scanpackages','--multiversion','-a',arch,'pool',cwd=base))
        check(index.stat().st_size,'Index vide')
        lines.append(f' {digest(index)} {index.stat().st_size} {index.relative_to(dist)}')
    release = dist/'Release'
    release.write_text('\n'.join(lines)+'\n')
    sign(release,dist/'InRelease',key,'--clearsign')

def android_dir(app):
    check(re.fullmatch('[a-z][a-z0-9-]{0,39}',app), 'Identifiant Android invalide')
    folder = {'uptone':'Uptone', 'sansfiltre':'SansFiltre'}.get(app,app)
    return Path.home()/'Djochrist-Keys'/'Android'/folder

def verify_android(app, apk):
    cert = android_dir(app)/'certificate.pem'
    expected = hashlib.sha256(run('openssl','x509','-in',cert,'-outform','DER')).hexdigest()
    report = run('apksigner','verify','--print-certs',apk).decode()
    fingerprints = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]+)$',report,re.M)
    check([v.lower() for v in fingerprints]==[expected], 'Certificat APK inattendu')

def sign_android(app, source, output):
    import tempfile
    src, dest = Path(source).absolute(), Path(output).absolute()
    check(src.is_file() and not src.is_symlink() and src.suffix=='.apk','Entrée APK requise')
    check(dest.suffix=='.apk' and not dest.resolve().is_relative_to(root)
          and not dest.exists() and not dest.is_symlink(), 'Sortie externe inédite requise')
    directory = android_dir(app)
    check((directory/'certificate.pem').is_file() and (directory/'signing.jks').is_file(),
          'Clé ou certificat Android absent')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        aligned, signed = Path(tmp)/'aligned.apk', Path(tmp)/'signed.apk'
        run('zipalign','-P','16','4',src,aligned)
        subprocess.run(['apksigner','sign','--ks',directory/'signing.jks',
                        '--ks-key-alias',app,
                        *(['--ks-pass','env:CI_JKS_PASSWORD','--key-pass',
                           'env:CI_KEY_PASSWORD' if os.environ.get('CI_KEY_PASSWORD') else 'env:CI_JKS_PASSWORD']
                          if os.environ.get('CI_JKS_PASSWORD') else []),'--out',signed,aligned],check=True)
        verify_android(app,signed)
        os.link(signed,dest)
    print(dest, digest(dest))

def production_key():
    os.environ.setdefault('GNUPGHOME',str(Path.home()/'Djochrist-Keys/GPG/production'))
    key = os.environ.get('RELEASE_KEY','25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060')
    check(re.fullmatch('[a-fA-F0-9]{40}',key),'Empreinte GPG requise')
    check(subprocess.run(['gpg','--list-secret-keys',key],stdout=subprocess.DEVNULL).returncode == 0,
          'Clé secrète absente du trousseau de production')
    check(run('gpg','--export',key)==(docs/'release.gpg').read_bytes(),'Clé différente')
    return key

def publish(app,version,*paths):
    check(app != "typeerror-linux", "Linux exige les trois formats et le contrôle ci/check_linux.py")
    check(re.fullmatch('[a-z][a-z0-9-]{0,39}',app) and paths,'Application ou fichiers manquants')
    check(re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}',version),'Version X.Y.Z')
    check(not run('git','status','--porcelain'),'Clone sale')
    check(run('git','branch','--show-current').strip()==b'main','Branche main requise')
    check(run('git','remote','get-url','origin').decode().strip() in
          [prefix+repo+suffix for prefix in ('https://github.com/','git@github.com:') for suffix in ('','.git')],'Origine incorrecte')
    run('git','fetch','origin','main')
    check(run('git','rev-parse','HEAD')==run('git','rev-parse','origin/main'),'Commits locaux')
    key = production_key()
    catalog = docs/'catalog.json'
    if app == 'typeerror-uptodown':
        check(len(paths) == 1 and Path(paths[0]).name == 'windows-x64-10.exe',
              'Uptodown : un seul installateur Windows x64 EXE requis')
        run('gpgv','--keyring',docs/'release.gpg',docs/'catalog.json.sig',catalog)
    rows = json.loads(catalog.read_text())
    number = lambda v: tuple(map(int,v.split('.')))
    check(all(number(r['version'])<number(version) for r in rows if r['app']==app),'Version déjà publiée ou ancienne')
    tag = f'{app}-v{version}'
    files, assets, debs = [], {}, []
    for arg in paths:
        src = Path(arg).absolute()
        check(src.is_file() and not src.is_symlink() and not src.resolve().is_relative_to(root),'Fichier externe requis')
        check(re.fullmatch(r'android-(arm64-v8a|armeabi-v7a|x86_64|universal)-api[0-9]+\.apk|windows-(x64|x86|arm64)-[0-9.]+\.(exe|msi)|ubuntu-(amd64|arm64|armhf|i386)-[0-9]+\.[0-9]+\.deb',src.name),src.name)
        name = tag+'-'+src.name
        check(name not in assets,'Doublon')
        assets[name] = src
        if src.suffix=='.apk':
            verify_android(app,src)
        if src.suffix=='.deb':
            debs.append((src,name,src.name.split('-')[1],version))
        files.append(dict(target=src.stem,sha256=digest(src),url=f'https://github.com/{repo}/releases/download/{tag}/{name}'))
    for series in {d[0].stem.split('-')[-1] for d in debs}:
        apt([d for d in debs if d[0].stem.endswith('-'+series)],key,series)
    rows.insert(0,dict(app=app,version=version,files=files))
    catalog.write_text(json.dumps(rows,indent=2)+'\n')
    if app == 'typeerror-uptodown':
        (docs/'typeerror/latest.txt').write_text(latest_typeerror(rows), encoding='ascii')
    sign(catalog,docs/'catalog.json.sig',key)
    run('gpgv','--keyring',docs/'release.gpg',docs/'catalog.json.sig',catalog)
    run('git','add','--','docs')
    run('git','commit','-m',tag)
    gh = ['gh','release']
    run(*gh,'create',tag,'-R',repo,'--draft','--title',tag,'--notes','\n'.join(f["sha256"]+'  '+n for f,n in zip(files,assets)))
    # gh conserve le nom du fichier local. Publier uniquement des fichiers nommés explicitement.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for f,(name,src) in zip(files,assets.items()):
            dest = Path(d)/name
            shutil.copyfile(src,dest)
            check(digest(dest)==f['sha256'],'Fichier modifié')
            run(*gh,'upload',tag,dest,'-R',repo)
    run(*gh,'edit',tag,'--draft=false','--latest=false','-R',repo)
    run('git','push','origin','HEAD:main')

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sign-apk', nargs=3, metavar=('APP','ENTREE','SORTIE'))
    parser.add_argument('--check-key', action='store_true')
    parser.add_argument('release', nargs='*', metavar='APP VERSION FICHIERS')
    args = parser.parse_args()
    if sum(map(bool,(args.sign_apk,args.check_key,args.release))) != 1:
        parser.error('Choisir une seule opération')
    if args.check_key:
        print(production_key())
    elif args.sign_apk:
        sign_android(*args.sign_apk)
    elif len(args.release)>=3:
        publish(*args.release)
    else:
        parser.error('Application, version et fichiers requis')
