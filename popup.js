const $=id=>document.getElementById(id);
chrome.storage.local.get(['base','key'],x=>{$('base').value=x.base||'';$('key').value=x.key||'';});
$('save').addEventListener('click',()=>{const base=$('base').value.trim().replace(/\/$/,'');const key=$('key').value.trim();if(!/^https:\/\//i.test(base)||!key){$('status').textContent='Enter the HTTPS Pages URL and API key.';return;}chrome.storage.local.set({base,key},()=>$('status').textContent='Connection saved in this browser.');});
$('fill').addEventListener('click',async()=>{
 const s=$('status');try{
  const base=$('base').value.trim().replace(/\/$/,'');const key=$('key').value.trim();if(!base||!key)throw Error('Enter and save your Cloudflare site URL and API key first.');
  const tab=(await chrome.tabs.query({active:true,currentWindow:true}))[0];
  const response=await fetch(base+'/api/autofill-profile',{headers:{'X-App-Key':key}});const p=await response.json();if(!response.ok)throw Error(p.detail||'Could not load resume profile.');
  await chrome.scripting.executeScript({target:{tabId:tab.id},func:(profile)=>{
   const fields=[...document.querySelectorAll('input:not([type=hidden]),textarea')];let count=0;
   for(const el of fields){if(el.disabled||el.readOnly)continue;const hint=((el.name||'')+' '+(el.id||'')+' '+(el.placeholder||'')+' '+(el.getAttribute('aria-label')||'')+' '+(el.labels?.[0]?.innerText||'')).toLowerCase();let val='';
    if(/e-?mail/.test(hint))val=profile.email;else if(/phone|mobile|tel/.test(hint))val=profile.phone;else if(/full.?name|first.?name|last.?name|applicant.?name/.test(hint))val=profile.name;
    if(val){const setter=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value')?.set;if(setter)setter.call(el,val);else el.value=val;el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));count++;}
   }return count;
  },args:[p]});s.textContent='Filled matching fields. Review every value; nothing was submitted.';
 }catch(e){s.textContent=e.message;}
});
