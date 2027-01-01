"""Sign only a hash-pinned batch on an isolated production runner."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sign
import linux_repo


def main():
    os.umask(0o077)
    root = Path(os.environ['RUNNER_TEMP'])
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        os.environ['HOME'] = tmp
        home = work / 'gnupg'
        home.mkdir()
        os.environ['GNUPGHOME'] = str(home)
        (home / 'gpg-agent.conf').write_text('allow-preset-passphrase\n')
        try:
            sign.prepare(work, 'typeerror')
            key = sign.r.production_key()
            os.environ['RELEASE_KEY'] = key
            src = work / 'input'
            src.mkdir()
            sign.stage('Contrôle du lot Linux')
            for line in (linux_repo.ROOT / 'ci/linux110.sha256').read_text().splitlines():
                digest, name = line.split()
                if Path(name).name != name or name in ('.','..'):
                    raise ValueError('Invalid filename')
                out = src / name
                sign.gpg('--max-output','100000000','-o',out,'--decrypt',root/'incoming'/(name+'.gpg'))
                linux_repo.require(linux_repo.digest(out) == digest, 'Hash mismatch')
            # RPM starts its own GPG client. Use only this ephemeral agent.
            grip = next(row.split(':')[9] for row in linux_repo.run(
                'gpg','--with-keygrip','--with-colons','--list-secret-keys',key
            ).splitlines() if row.startswith('grp:'))
            helper = Path(linux_repo.run('gpgconf','--list-dirs','libexecdir'))/'gpg-preset-passphrase'
            subprocess.run([helper,'--preset',grip],check=True,
                           input=os.environ.pop('CI_GPG_PASSWORD').encode()+b'\n')
            sign.stage('Signature des dépôts, du RPM et du catalogue')
            os.umask(0o022)
            linux_repo.build(src,root/'linux','1.1.0',1)
        finally:
            subprocess.run(['gpgconf','--kill','gpg-agent'],check=False)


if __name__ == '__main__':
    main()
