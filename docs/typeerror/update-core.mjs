export function parseVersion(v){if(typeof v!=="string"||!/^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})$/.test(v))throw new Error("Invalid stable version");return v.split(".").map(Number)}

export function compareVersion(a,b){const x=parseVersion(a),y=parseVersion(b);for(let i=0;i<3;i++)if(x[i]!==y[i])return x[i]<y[i]?-1:1;return 0}

export function findUpdate(rows,installed=null,platform="windows-x64-10"){if(installed!==null)parseVersion(installed);if(!Array.isArray(rows))throw new Error("Invalid catalog");if(platform!=="windows-x64-10")return {state:"unsupported"};const channel="typeerror-uptodown";let latest=null;const seen=new Set();for(const row of rows){if(!row||typeof row!=="object"||Array.isArray(row)||typeof row.app!=="string")throw new Error("Invalid catalog row");if(row.app!==channel)continue;parseVersion(row.version);if(seen.has(row.version)||!Array.isArray(row.files)||row.files.length!==1)throw new Error("Invalid channel entry");seen.add(row.version);const f=row.files[0];const tag=channel+"-v"+row.version;const expected="https://github.com/Djochrist/software-releases/releases/download/"+tag+"/"+tag+"-windows-x64-10.exe";if(!f||f.target!==platform||typeof f.sha256!=="string"||!/^[a-f0-9]{64}$/.test(f.sha256)||f.url!==expected)throw new Error("Invalid release asset");if(!latest||compareVersion(row.version,latest.version)>0)latest={version:row.version,url:expected,sha256:f.sha256};}if(!latest)return {state:"not-published"};if(installed!==null&&compareVersion(latest.version,installed)<=0)return {state:"current",version:latest.version};return {state:installed===null?"available":"update",...latest}}

export function linuxUpdate(row, installed, format) {
  if(installed !== null) parseVersion(installed);
  if(row === null) return {state:'not-published'};
  const {app, version, revision, files} = row;
  parseVersion(version);
  if(app !== 'typeerror-linux' || !Number.isInteger(revision) || revision < 1 || revision >= 1000000)
    throw Error('Invalid Linux edition');
  const paths = new Map([
    ['deb', 'apt/pool/typeerror_'+version+'-'+revision+'_amd64.deb'],
    ['rpm', 'rpm/typeerror-'+version+'-'+revision+'.x86_64.rpm'],
    ['gz', 'typeerror-'+version+'-linux-x86_64.tar.gz']
  ]);
  if(!paths.has(format)) throw Error('Invalid package format');
  for(const key of paths.keys())
    if(typeof files[key] !== 'string' || !/^[0-9a-f]{64}$/.test(files[key])) throw Error('Invalid digest');
  if(installed !== null && compareVersion(version, installed) <= 0)
    return {state:'current', version};
  return {state:installed === null ? 'available' : 'update', version,
    url:'https://github.com/Djochrist/software-releases/releases/download/typeerror-linux-v'+version+'/'+paths.get(format).split('/').pop(), sha256:files[format]};
}
