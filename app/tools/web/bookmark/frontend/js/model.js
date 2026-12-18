// The two trees are the only bookmark data; no cache, database or search index.
export const state = {sources: [], target: [], selected: null, folder: null, workers: 1};
export function* walk(nodes) {
  const stack = [nodes[Symbol.iterator]()];
  while (stack.length) {
    const next = stack.at(-1).next();
    if (next.done) {stack.pop(); continue;}
    yield next.value;
    if (next.value.type === 'folder') stack.push(next.value.children[Symbol.iterator]());
  }
}
export function count(nodes) {let total=0; for(const node of walk(nodes)) if(node.type==='bookmark') total++; return total;}
export function cloneNodes(nodes) {return structuredClone(nodes);}
export function contains(node, item) {if(!item)return false; if(node===item)return true; if(node.type==='folder') for(const child of walk(node.children)) if(child===item)return true; return false;}
export function parentList(nodes, item) {
  if(nodes.includes(item))return nodes;
  for(const node of walk(nodes))if(node.type==='folder'&&node.children.includes(item))return node.children;
  return null;
}
export function destination(folder) {return folder ? folder.children : state.target;}
export function choose(node) {state.selected=node;state.folder=null;if(!node)return;if(node.type==='folder'){state.folder=node;return;}if(state.target.includes(node))return;for(const folder of walk(state.target))if(folder.type==='folder'&&folder.children.includes(node)){state.folder=folder;break;}}
export function copy(nodes, folder=state.folder, position=null) {const list=destination(folder); const copies=cloneNodes(nodes); if(position===null){for(const node of copies)list.push(node);}else{for(let i=0;i<copies.length;i++)list.splice(position+i,0,copies[i]);} if(folder)folder.open=true; return copies;}
export function move(node, folder, position=null) {
  if(contains(node,folder))return false;
  const old=parentList(state.target,node); if(!old)return false;
  const next=destination(folder); const oldPosition=old.indexOf(node);
  let at=position===null?next.length:position;
  if(old===next&&oldPosition<at)at--;
  old.splice(oldPosition,1); next.splice(at,0,node); if(folder)folder.open=true; choose(node); return true;
}
export function remove(node) {const list=parentList(state.target,node); if(!list)return false; if(contains(node,state.selected))choose(null); list.splice(list.indexOf(node),1); return true;}
export function createFolder(title, parent=state.folder) {const node={type:'folder',title,attrs:{},children:[],open:true}; destination(parent).push(node); if(parent)parent.open=true; choose(node); return node;}
export function duplicates(nodes) {
  // Sort a transient list of actual bookmark references and compare adjacent URLs.
  // No persistent flags, hash table, URL index or cached calculation.
  const links=[]; for(const node of walk(nodes))if(node.type==='bookmark')links.push(node);
  links.sort((a,b)=>a.url<b.url?-1:a.url>b.url?1:0);
  const result=[]; let i=0;
  while(i<links.length){let end=i+1;while(end<links.length&&links[end].url===links[i].url)end++;if(end-i>1)for(let k=i;k<end;k++)result.push(links[k]);i=end;}
  return result;
}
export function cleanTree(nodes) {return nodes.map(({open, ...node})=>node.type==='folder'?{...node,children:cleanTree(node.children)}:node);}
