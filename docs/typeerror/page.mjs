import {findUpdate,linuxUpdate} from './update-core.mjs';
const el=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
const installed=params.has('installed')?params.get('installed'):null;
const platform=params.get('platform')??'windows-x64-10';
el('installed').textContent=installed??'Non renseignée';
const linux=platform==='linux-x86_64';
if(linux){
  el('formats').hidden=false;
  el('edition').textContent='Choisis ton format Linux. Si tu as déjà configuré le dépôt signé, utilise le gestionnaire de mises à jour du système.';
  el('format').addEventListener('change',check);
  el('verification').hidden=true;
}
async function check(){
  el('format').disabled=true;
  el('retry').disabled=true;el('download').hidden=true;el('asset').removeAttribute('href');el('hash').textContent='';
  el('status').textContent='Vérification en cours…';el('detail').textContent='';
  const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),12000);
  try{
    const response=await fetch(linux?'../linux/catalog.json':'../catalog.json',{cache:'no-store',signal:controller.signal,redirect:'error'});
    if(!response.ok)throw Error('Catalog unavailable');
    const data=await response.json();
    const result=linux?linuxUpdate(data,installed,el('format').value):findUpdate(data,installed,platform);
    if(linux && data){
      const links=el('verification');
      links.hidden=false;
      for(const link of links.querySelectorAll('a')){
        const name=link.getAttribute('href').split('/').pop();
        if(['catalog.json','catalog.json.sig','release.gpg'].includes(name)) link.href='../linux/'+name;
      }
    }
    const messages={'not-published':'Aucune édition officielle publiée pour le moment.',unsupported:'Aucune mise à jour pour cette plateforme.',current:'Aucune version plus récente disponible.',available:'Version officielle disponible : '+result.version,update:'Nouvelle version disponible : '+result.version};
    el('status').textContent=messages[result.state];
    if(result.state==='current')el('detail').textContent='Dernière version du canal : '+result.version+'. Aucune rétrogradation proposée.';
    if(result.state==='available'||result.state==='update'){el('asset').href=result.url;el('hash').textContent=result.sha256;el('download').hidden=false;}
  }catch{el('status').textContent='Vérification impossible';el('detail').textContent='Catalogue inaccessible ou invalide. Réessaie plus tard. Aucun fichier n’a été téléchargé.'}
  finally{clearTimeout(timeout);el('format').disabled=false;el('retry').disabled=false}
}
el('retry').addEventListener('click',check);check();
