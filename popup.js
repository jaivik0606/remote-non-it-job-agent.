document.getElementById('fill').addEventListener('click', async()=>{
 const s=document.getElementById('status');
 try{
  const tab=(await chrome.tabs.query({active:true,currentWindow:true}))[0];
  const p=await fetch('http://127.0.0.1:8000/api/autofill-profile').then(r=>{if(!r.ok)throw Error('Start the Job Agent on this computer first.');return r.json()});
  await chrome.scripting.executeScript({target:{tabId:tab.id},func:(profile)=>{
   const fields=[...document.querySelectorAll('input:not([type=hidden]),textarea')];let count=0;
   for(const el of fields){if(el.disabled||el.readOnly)continue;const hint=((el.name||'')+' '+(el.id||'')+' '+(el.placeholder||'')+' '+(el.getAttribute('aria-label')||'')+' '+(el.labels?.[0]?.innerText||'')).toLowerCase();let val='';
    if(/e-?mail/.test(hint))val=profile.email;else if(/phone|mobile|tel/.test(hint))val=profile.phone;else if(/full.?name|first.?name|last.?name|applicant.?name/.test(hint))val=profile.name;
    if(val){const setter=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value')?.set;if(setter)setter.call(el,val);else el.value=val;el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));count++;}
   }return count;
  },args:[p]});
  s.textContent='Filled matching fields. Please review every value.';
 }catch(e){s.textContent=e.message+' Check that localhost:8000 is running.';}
});
