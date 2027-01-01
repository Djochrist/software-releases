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
        try:
            subprocess.run(cmd,check=True,env=env)
        except subprocess.CalledProcessError as failure:
            if env.get("TYPEERROR_PHASE_CODES") == "1" and 40 <= failure.returncode <= 51:
                raise SystemExit(failure.returncode) from None
            raise
    if not out.is_file() or out.is_symlink() or not out.stat().st_size:
        raise SystemExit('Sortie absente ou invalide')
    print(out.resolve())

if __name__=='__main__':
    build(sys.argv[1])
