const form=document.querySelector('#form'), statusNode=document.querySelector('#status');
let timer;
async function api(path, options={}) {
 const r=await fetch(path,{...options,headers:{'Content-Type':'application/json',Authorization:'Bearer '+document.querySelector('#token').value}});
 const data=await r.json(); if(!r.ok) throw Error(data.error.message); return data;
}
// Capsule times are entered and shown in Beijing time regardless of the browser's timezone.
const beijing=iso=>new Date(iso).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'});
function track(id){
 let attempts=0;
 async function poll(){try{const row=await api('/api/messages/'+id);
  statusNode.textContent=row.status==='displayed'?'displayed · 设备报告已显示':'stored · 等待设备（离线留言会补发）';
  if(row.status!=='displayed' && ++attempts<60) timer=setTimeout(poll,2000);
 }catch(err){statusNode.textContent=err.message;}}
 timer=setTimeout(poll,1000);
}
form.onsubmit=async e=>{
 e.preventDefault(); clearTimeout(timer); const button=form.querySelector('button');button.disabled=true;
 try {
  const body={sender:document.querySelector('#sender').value,content:document.querySelector('#content').value};
  const deliver=document.querySelector('#deliver').value;
  if(deliver){
   const data=await api('/api/capsules',{method:'POST',body:JSON.stringify({...body,deliver_at:deliver+'+08:00'})});
   statusNode.textContent='时光胶囊已封存，将于 '+beijing(data.scheduled_at)+' 送达';
   return;
  }
  const data=await api('/api/messages',{method:'POST',body:JSON.stringify(body)});
  statusNode.textContent='stored · 已保存，等待设备显示';
  track(data.message_id);
 }catch(err){statusNode.textContent=err.message;}finally{button.disabled=false;}
};
// A heart needs only the sender, so it bypasses the form's required message field.
document.querySelector('#heart').onclick=async()=>{
 clearTimeout(timer); const button=document.querySelector('#heart');button.disabled=true;
 try {
  const data=await api('/api/heart',{method:'POST',body:JSON.stringify({sender:document.querySelector('#sender').value})});
  statusNode.textContent='♥ 爱心已发送，等待设备显示';
  track(data.message_id);
 }catch(err){statusNode.textContent=err.message;}finally{button.disabled=false;}
};
function describe(row){
 if(row.sealed) return row.sender+': 时光胶囊，将于 '+beijing(row.scheduled_at)+' 送达';
 if(row.message_type==='heart') return row.sender+': ♥ 爱心 ['+row.status+']';
 return (row.scheduled_at?'[时光胶囊] ':'')+row.sender+': '+JSON.parse(row.payload_json).content+' ['+row.status+']';
}
document.querySelector('#refresh').onclick=async()=>{try{const data=await api('/api/messages');const ul=document.querySelector('#history');ul.replaceChildren();for(const row of data.messages){const li=document.createElement('li');li.textContent=describe(row);ul.append(li);}}catch(err){statusNode.textContent=err.message;}};
