"""Read-only gate for a staged or deployed Linux edition. No publication."""
import hashlib
import json
from pathlib import Path
import re
import sys

from linux_repo import PUBLIC, ROOT, require, run


def check(folder):
    folder = folder.resolve()
    catalog = folder / 'catalog.json'
    hint = (folder / 'latest.txt').read_text().strip()
    if catalog.read_bytes().strip() == b'null':
        require(hint == 'none', 'Invalid empty Linux channel')
        print('No published Linux edition')
        return
    key = ROOT / 'docs/release.gpg'
    keys = run('gpg', '--show-keys', '--with-colons', key).splitlines()
    require(next(line.split(':')[9] for line in keys if line.startswith('fpr:')) == PUBLIC
            and sum(line.startswith('pub:') for line in keys) == 1, 'Unexpected key')
    for published in (folder / "release.gpg", folder / "release.asc"):
        listed = run("gpg", "--show-keys", "--with-colons", published).splitlines()
        require(sum(x.startswith("pub:") for x in listed) == 1 and
                next(x.split(":")[9] for x in listed if x.startswith("fpr:")) == PUBLIC, "Wrong repository key")
    run('gpgv', '--keyring', key, folder/'catalog.json.sig', catalog)
    row = json.loads(catalog.read_bytes())
    v, r = row['version'], row['revision']
    require(row['app'] == 'typeerror-linux' and hint == v and
            re.fullmatch(r'(0|[1-9][0-9]{0,8})(\.(0|[1-9][0-9]{0,8})){2}', v)
            and type(r) is int and 0 < r < 1000000, 'Invalid release')
    run('gpgv', '--keyring', key, folder/'apt/dists/stable/InRelease')
    meta = folder/'rpm/repodata/repomd.xml'
    run('gpgv', '--keyring', key, meta.with_suffix('.xml.asc'), meta)
    files = {'deb':folder/f'apt/pool/typeerror_{v}-{r}_amd64.deb',
             'rpm':folder/f'rpm/typeerror-{v}-{r}.x86_64.rpm',
             'gz':folder/f'typeerror-{v}-linux-x86_64.tar.gz'}
    tag = 'typeerror-linux-v'+v
    info = json.loads(run('gh','api','repos/Djochrist/software-releases/releases/tags/'+tag))
    require(info['tag_name']==tag and not info['draft'] and not info['prerelease'], 'Not public')
    for ext, path in files.items():
        sha = row['files'][ext]
        require(re.fullmatch('[a-f0-9]{64}',sha), 'Invalid hash')
        if ext != 'gz' or path.exists():
            require(hashlib.sha256(path.read_bytes()).hexdigest()==sha, 'Local package mismatch')
        matches = [a for a in info['assets'] if a['name']==path.name and a['state']=='uploaded']
        require(len(matches)==1 and matches[0].get('digest')=='sha256:'+sha,
                'Missing or mismatched release asset: '+path.name)
    print('Verified Linux release', v)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
