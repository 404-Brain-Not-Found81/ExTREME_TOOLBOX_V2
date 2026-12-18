export const $=id=>document.getElementById(id);
export function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
export function button(icon,label,action,cls='small'){const b=el('button',cls);b.type='button';const s=el('span','',icon);s.setAttribute('aria-hidden','true');b.append(s,document.createTextNode(label));b.addEventListener('click',event=>{event.stopPropagation();action(event);});return b;}
export function status(message,error=false){$('status').textContent=message;$('status').classList.toggle('error',error);}
