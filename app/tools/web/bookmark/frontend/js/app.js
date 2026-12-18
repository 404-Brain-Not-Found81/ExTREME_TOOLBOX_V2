import {$,status} from './dom.js';
import {state,copy,cleanTree} from './model.js';
import {getInfo,importFiles,downloadTree} from './api.js';
import {setupEditor,edit,closeContext} from './editor.js';
import {renderSources,renderTarget} from './render.js';
const embedded = new URLSearchParams(location.search).get('embedded') === '1';
if(embedded) {document.body.classList.add('embedded');window.letzExportStatus=status;}
function changed(message,error=false){renderTarget(changed);if(message)status(message,error);}
setupEditor(changed);renderSources(changed);renderTarget(changed);
$('upload').disabled=true;getInfo().then(info=>{state.workers=info.workers;$('upload').disabled=false;$('runtime').textContent=((window.letzT?.("● Lokal · ") ?? "● Lokal · ") + String(info.workers) + "/" + String(info.threads) + " Threads");}).catch(error=>status(error.message,true));
$('upload').addEventListener('click',()=>$('files').click());
async function loadFiles(files){if(!files.length||$('upload').disabled)return;$('upload').disabled=true;status(((window.letzT?.("Importiere ") ?? "Importiere ") + String(files.length) + (window.letzT?.(" Datei(en) …") ?? " Datei(en) …")));try{const results=await importFiles(files,state.workers,(done,total)=>status(`Import ${done}/${total} …`));const good=results.filter(item=>!item.error),bad=results.filter(item=>item.error);state.sources.push(...good);renderSources(changed);status(("" + String(good.length) + (window.letzT?.(" Datei(en) importiert.") ?? " Datei(en) importiert.") + String(bad.length?' Fehler: '+bad.map(item=>`${item.name}: ${item.error}`).join(' | '):'') + ""),!!bad.length);}catch(error){status(error.message,true);}finally{$('upload').disabled=false;}}
$('files').addEventListener('change',()=>{const files=Array.from($('files').files);$('files').value='';loadFiles(files);});
const externalFiles=e=>Array.from(e.dataTransfer?.types||[]).includes('Files');
document.addEventListener('dragover',e=>{if(externalFiles(e)){e.preventDefault();e.dataTransfer.dropEffect='copy';}});
document.addEventListener('drop',e=>{if(!externalFiles(e))return;e.preventDefault();e.stopPropagation();loadFiles(Array.from(e.dataTransfer.files).filter(f=>/\.html?$/i.test(f.name)));},true);
$('copy-all').addEventListener('click',()=>{for(const source of state.sources)copy(source.tree,null);changed((window.letzT?.("Alle Quelldateien in die Hauptebene übernommen.") ?? "Alle Quelldateien in die Hauptebene übernommen."));});
$('new-folder').addEventListener('click',()=>edit('new',state.folder));
$('export').addEventListener('click',async()=>{$('export').disabled=true;try{if(embedded)status((window.letzT?.("Export wird vorbereitet …") ?? "Export wird vorbereitet …"));await downloadTree(cleanTree(state.target));if(!embedded)status((window.letzT?.("Bookmark-HTML exportiert.") ?? "Bookmark-HTML exportiert."));}catch(error){status(error.message,true);}finally{$('export').disabled=!state.target.length;}});
document.addEventListener('click',event=>{if(!$('context').contains(event.target))closeContext();});
document.addEventListener('keydown',event=>{if(event.key==='Escape')closeContext();if(event.ctrlKey&&!event.altKey&&!event.shiftKey&&event.key.toLowerCase()==='y'&&!$('editor').open&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&state.selected?.type==='folder'){event.preventDefault();closeContext();edit('rename',state.selected);}});
