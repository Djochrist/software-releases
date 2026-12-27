"""Exécuter une cible depuis la racine privée sans identifiants de publication."""
import json, os, subprocess, sys
from pathlib import Path

def build(target):
    spec = json.loads(Path('build.private.json').read_text())[target]
    env = {k:v for k,v in os.environ.items() if k.upper() not in
           {'GH_TOKEN','GITHUB_TOKEN','GH_ENTERPRISE_TOKEN','GITHUB_ENTERPRISE_TOKEN','RELEASE_KEY'}}
    out = Path(spec['output'])
    if out.exists() or out.is_symlink():
        raise SystemExit('Retirer la sortie précédente avant compilation')
    for cmd in spec['steps']:
        if not isinstance(cmd,list) or not cmd:
            raise ValueError('Commande attendue sous forme de tableau')
        subprocess.run(cmd,check=True,env=env)
    if not out.is_file() or out.is_symlink() or not out.stat().st_size:
        raise SystemExit('Sortie absente ou invalide')
    print(out.resolve())

if __name__=='__main__':
    build(sys.argv[1])
