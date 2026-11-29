const form=document.querySelector('#form'), statusNode=document.querySelector('#status');
let timer;
async function api(path, options={}) {
 const r=await fetch(path,{...options,headers:{'Content-Type':'application/json',Authorization:'Bearer '+document.querySelector('#token').value}});
 const data=await r.json(); if(!r.ok) throw Error(data.error.message); return data;
}
form.onsubmit=async e=>{
 e.preventDefault(); clearTimeout(timer); const button=form.querySelector('button');button.disabled=true;
 try {
  const data=await api('/api/messages',{method:'POST',body:JSON.stringify({sender:document.querySelector('#sender').value,content:document.querySelector('#content').value})});
  statusNode.textContent='stored · 已保存，等待设备显示';
  let attempts=0;
  async function poll(){try{const row=await api('/api/messages/'+data.message_id);
   statusNode.textContent=row.status==='displayed'?'displayed · 设备报告已显示':'stored · 等待设备（离线留言会补发）';
   if(row.status!=='displayed' && ++attempts<60) timer=setTimeout(poll,2000);
  }catch(err){statusNode.textContent=err.message;}}
  timer=setTimeout(poll,1000);
 }catch(err){statusNode.textContent=err.message;}finally{button.disabled=false;}
};
document.querySelector('#refresh').onclick=async()=>{try{const data=await api('/api/messages');const ul=document.querySelector('#history');ul.replaceChildren();for(const row of data.messages){const li=document.createElement('li');li.textContent=row.sender+': '+JSON.parse(row.payload_json).content+' ['+row.status+']';ul.append(li);}}catch(err){statusNode.textContent=err.message;}};
