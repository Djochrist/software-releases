import test from 'node:test';
import assert from 'node:assert/strict';
import {findUpdate} from '../docs/typeerror/update-core.mjs';
const sha="a".repeat(64);
const row=v=>({app:"typeerror-uptodown",version:v,files:[{target:"windows-x64-10",sha256:sha,url:`https://github.com/Djochrist/software-releases/releases/download/typeerror-uptodown-v${v}/typeerror-uptodown-v${v}-windows-x64-10.exe`} ]});
test("old channel ignored",()=>assert.equal((()=>findUpdate([{app:"typeerror",version:"1.0.4"}],"1.0.0").state==="not-published")(),true));
test("first release",()=>assert.equal((()=>findUpdate([row("1.0.0")]).state==="available")(),true));
test("same version",()=>assert.equal((()=>findUpdate([row("1.0.0")],"1.0.0").state==="current")(),true));
test("no downgrade",()=>assert.equal((()=>findUpdate([row("1.0.0")],"1.1.0").state==="current")(),true));
test("numeric ordering",()=>assert.equal((()=>findUpdate([row("1.2.0"),row("1.10.0")],"1.0.0").version==="1.10.0")(),true));
test("other platform",()=>assert.equal((()=>findUpdate([row("1.0.0")],"1.0.0","other").state==="unsupported")(),true));
test("malicious url",()=>assert.equal((()=>{try{const x=row("1.0.0");x.files[0].url="https://example.com/file.exe";findUpdate([x]);return false}catch{return true}})(),true));
test("duplicate",()=>assert.equal((()=>{try{findUpdate([row("1.0.0"),row("1.0.0")]);return false}catch{return true}})(),true));
test("bad hash",()=>assert.equal((()=>{try{const x=row("1.0.0");x.files[0].sha256="bad";findUpdate([x]);return false}catch{return true}})(),true));
test("invalid version",()=>assert.equal((()=>{try{findUpdate([row("1.0.0")],"1.01.0");return false}catch{return true}})(),true));
import {linuxUpdate} from '../docs/typeerror/update-core.mjs';
const linux={app:'typeerror-linux',version:'1.10.0',revision:2,files:{deb:sha,rpm:sha,gz:sha}};
test('Linux formats',()=>{
  for(const [key,suffix] of [['deb','.deb'],['rpm','.rpm'],['gz','.tar.gz']]){
    const result=linuxUpdate(linux,'1.9.0',key);
    assert.equal(result.state,'update');
    assert.ok(result.url.endsWith(suffix));
  }
});
test('Linux absent, same or older',()=>{
  assert.equal(linuxUpdate(null,'1.0.0','deb').state,'not-published');
  for(const v of ['1.10.0','2.0.0']) assert.deepEqual(linuxUpdate(linux,v,'rpm'),{state:'current',version:'1.10.0'});
});
test('Linux channel rejects unrelated or invalid input',()=>{
  for(const change of [{app:'typeerror'},{app:'typeerror-uptodown'},{version:'../x'},{revision:-1},{files:{}}])
    assert.throws(()=>linuxUpdate({...linux,...change},null,'rpm'));
  assert.throws(()=>linuxUpdate(linux,'1.0.0','exe'));
});
