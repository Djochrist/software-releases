"""Client de référence pour postes équipés de gpgv."""
import json, subprocess, sys, tempfile, urllib.request
from pathlib import Path

def latest(app, installed, target, keyring):
    base = 'https://raw.githubusercontent.com/Djochrist/software-releases/main/docs/catalog.json'
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)/'catalog.json'
        for suffix in ('','.sig'):
            with urllib.request.urlopen(base+suffix, timeout=15) as response:
                Path(str(data)+suffix).write_bytes(response.read())
        subprocess.run(['gpgv','--keyring',str(Path(keyring).resolve()),str(data)+'.sig',data],check=True)
        number = lambda v: tuple(map(int,v.split('.')))
        for row in json.loads(data.read_bytes()):
            if row['app']==app and number(row['version'])>number(installed):
                for file in row['files']:
                    if file['target']==target:
                        return dict(version=row['version'],**file)
    return None

if __name__=='__main__':
    print(json.dumps(latest(*sys.argv[1:])))
