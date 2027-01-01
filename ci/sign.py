"""Exécuter uniquement sur un poste de signature éphémère."""
import base64
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import release as r


def stage(label):
    # Seuls les libellés fixes passent dans le journal public.
    if os.environ.get('SIGN_PROGRESS') == '1':
        os.write(3, (label+'\n').encode())


def secret(name):
    value = os.environ.pop(name, '')
    r.check(value and '\n' not in value and '\r' not in value, name)
    return value


def gpg(*args):
    return subprocess.check_output(
        ['gpg','--batch','--pinentry-mode','loopback','--passphrase-fd','0',*args],
        input=os.environ['CI_GPG_PASSWORD'].encode()+b'\n')


def prepare(work, app):
    stage('Lecture des secrets GPG')
    os.environ['CI_GPG_PASSWORD'] = secret('GPG_PASSWORD')
    keyfile = work/'private.asc'
    keyfile.write_bytes(base64.b64decode(secret('GPG_B64'), validate=True))
    stage('Import GPG')
    gpg('--import',keyfile)
    keyfile.unlink()
    stage('Correspondance de la clé publique')
    key = r.production_key()
    if app in ('uptone','sansfiltre'):
        stage('Lecture des secrets Android')
        directory = r.android_dir(app)
        directory.mkdir(parents=True)
        os.environ['CI_JKS_PASSWORD'] = secret('JKS_PASSWORD')
        os.environ['CI_KEY_PASSWORD'] = (os.environ.pop('JKS_KEY_PASSWORD', '') or
                                         os.environ['CI_JKS_PASSWORD'])
        store = directory/'signing.jks'
        store.write_bytes(base64.b64decode(secret('JKS_B64'),validate=True))
        cert = directory/'certificate.pem'
        cert.write_bytes(base64.b64decode(secret('CERT_B64'),validate=True))
        args = ['-keystore',store,'-storetype','JKS','-alias',app,'-storepass:env','CI_JKS_PASSWORD']
        stage('Ouverture du magasin JKS et lecture de l’alias')
        der = work/'android.der'
        r.run('keytool','-exportcert',*args,'-file',der)
        stage('Lecture du certificat PEM')
        expected = r.run('openssl','x509','-in',cert,'-outform','DER')
        stage('Comparaison des certificats Android')
        r.check(der.read_bytes()==expected, 'Certificat incorrect')
        stage('Signature de contrôle Android')
        r.run('keytool','-certreq',*args,'-keypass:env','CI_KEY_PASSWORD')
    # Contrôler la signature et le déchiffrement sur un message aléatoire local.
    probe = work/'probe'
    probe.write_bytes(os.urandom(32))
    stage('Signature de contrôle GPG')
    r.sign(probe,work/'probe.sig',key)
    stage('Vérification GPG')
    r.run('gpgv','--keyring',r.docs/'release.gpg',work/'probe.sig',probe)
    stage('Chiffrement GPG')
    r.run('gpg','--batch','--trust-model','always','--recipient-file',
          r.docs/'release.gpg','-o',work/'probe.gpg','--encrypt',probe)
    stage('Déchiffrement GPG')
    r.check(gpg('--decrypt',work/'probe.gpg')==probe.read_bytes(),'Déchiffrement')


# Empreintes des applicationId de production vérifiés dans les projets privés.
PACKAGE_IDS = {
    'uptone': 'e957941b7074c72436ac9f4ba5df0b8d3133f3080f96a0a72cd3270a29f6aaa2',
    'sansfiltre': '1a7233e2fc1047d53ed7fa998632d9658eafd4757b368fee3bc025b51db52b63',
}


def matches_package(app, value):
    configured = os.environ.get('ANDROID_PACKAGE')
    if configured:
        return value == configured
    return hashlib.sha256(value.encode()).hexdigest() == PACKAGE_IDS[app]


def deliver(work,app):
    r.check(app != "typeerror-linux", "Le lot Linux doit rester indivisible")
    target, version = os.environ['TARGET'], os.environ['APP_VERSION']
    r.check(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version),'Version')
    r.check(re.fullmatch('[a-zA-Z0-9_.-]+',target),'Cible')
    if app == 'typeerror-uptodown':
        r.check(target == 'windows-x64-10', 'Cible Uptodown')
    src = work/'input.apk'
    gpg('--max-output','2000000000','-o',src,'--decrypt',
        Path(os.environ['RUNNER_TEMP'])/'incoming/delivery.gpg')
    if "EXPECTED_SETUP_SHA256" in os.environ:
        r.check(r.digest(src) == os.environ["EXPECTED_SETUP_SHA256"], "Empreinte du setup incorrecte")
    with src.open('rb') as stream:
        header = stream.read(8)
    if app in ('uptone','sansfiltre'):
        r.check(target.startswith('android-'),'Android')
        info = r.run('aapt','dump','badging',src).decode()
        pkg = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",info)
        r.check(pkg and matches_package(app,pkg[1]) and pkg[3]==version,'Identité APK')
        sdk = re.search(r"^sdkVersion:'(\d+)'",info,re.M)
        r.check(sdk and target.endswith('-api'+sdk[1]) and 'application-debuggable' not in info,'APK')
        out = work/(target+'.apk')
        r.sign_android(app,src,out)
    else:
        allowed = {'windows': [(b'MZ','.exe'),(bytes.fromhex('d0cf11e0a1b11ae1'),'.msi')],
                   'ubuntu': [(b'!<arch>\n','.deb')]}
        suffix = next(ext for magic,ext in allowed[target.split('-')[0]] if header.startswith(magic))
        if app == 'typeerror-uptodown':
            r.check(suffix == '.exe', 'Installateur EXE Uptodown requis')
        out = src.rename(work/(target+suffix))
    os.environ['GH_TOKEN'] = secret('PUBLISH_TOKEN')
    r.run('gh','auth','setup-git','--hostname','github.com')
    r.run('git','config','user.name','Djochrist')
    r.run('git','config','user.email','162450948+Djochrist@users.noreply.github.com')
    r.publish(app,version,out)


def export_typeerror():
    # No publication token, no execution of the installer, no source checkout.
    directory = Path(os.environ['RUNNER_TEMP'])/'typeerror-export'
    directory.mkdir(mode=0o700)
    version = os.environ.get('APP_VERSION', '1.0.0')
    r.check(re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}', version), 'Version export')
    r.check(os.environ.get('TARGET', 'windows-x64-10') == 'windows-x64-10', 'Cible export')
    out = directory/f'TypeError-Setup-{version}-windows.exe'
    gpg('--max-output','200000000','-o',out,'--decrypt',
        Path(os.environ['RUNNER_TEMP'])/'incoming/delivery.gpg')
    with out.open('rb') as stream:
        r.check(stream.read(2)==b'MZ','Installateur Windows attendu')
    digest=hashlib.sha256(out.read_bytes()).hexdigest()
    (directory/(out.name+'.sha256')).write_text(digest+'  '+out.name+'\n',encoding='ascii')
    stage('Installateur récupéré et SHA-256 calculé')


def main():
    app = os.environ['APP']
    r.check(app in ('uptone','sansfiltre','typeerror','typeerror-uptodown'),'Application')
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        os.environ['HOME'] = tmp
        os.environ['GNUPGHOME'] = str(work/'gnupg')
        Path(os.environ['GNUPGHOME']).mkdir()
        try:
            prepare(work,app)
            if os.environ['MODE']=='publish':
                stage('Publication')
                deliver(work,app)
            elif os.environ['MODE']=='export-typeerror':
                r.check(app=='typeerror-uptodown','Canal export')
                stage('Déchiffrement de l’installateur existant')
                export_typeerror()

        finally:
            subprocess.run(['gpgconf','--kill','gpg-agent'],check=False)


if __name__=='__main__':
    main()
