const $=s=>document.querySelector(s), content=$('#content'),panel=$('#panel'),modal=$('dialog')
let state,previous,controller
function add(parent,tag,text,click){
 const el=document.createElement(tag)
 el.textContent=text
 if(click) el.onclick=click
 parent.append(el)
 return el
}
async function api(path,body,signal){
 const response=await fetch('/api/'+path,body===undefined?{}:{signal,method:'POST',headers:{'Content-Type':'application/json','X-Shank':'1'},body:JSON.stringify(body)})
 if(response.status===401&&path!=='login'){
   $('#desk').hidden=true;$('#gate').hidden=false;modal.close();state=null;content.replaceChildren();return null
 }
 if(!response.ok)throw Error(response.status===422?'Check the file format, department and content.':'Request unavailable. Check your permissions or try again.')
 return response.json()
}
window.onunhandledrejection=e=>{
 const n=$('#notice');modal.close();n.hidden=false;n.textContent=e.reason.message;setTimeout(()=>n.hidden=true,4000)
}
function show(title){
 panel.replaceChildren();add(panel,'h2',title);modal.showModal()
}
function reset(){
 previous=null
 controller?.abort()
 $('aside').classList.remove('open')
 content.replaceChildren()
 add(content,'small','WELCOME, '+state.user.name.split(' ')[0].toUpperCase())
 add(content,'h1','How can I help you today?')
 for(const q of ['How many annual leave days do I get?','What is my hotel limit?','Total of my approved claims','P1 acknowledgement in 2025']){
 add(content,'button',q+'　↗',()=>{$('#question').value=q;$('#composer').requestSubmit()})
 }
}
function result(item){
 previous=item.rowid
 $('aside').classList.remove('open')
 content.replaceChildren()
 add(content,'small','YOUR QUESTION')
 add(content,'h2',item.q)
 add(content,'p',item.answer)
 if(item.route)add(content,'small',item.route+' · '+item.ms+' ms')
 add(content,'br','')
 item.sources.forEach((name,i)=>add(content,'button',name+' ↗',async()=>{
 const src=await api('source/'+item.rowid+'/'+i)
 if(!src)return
 show(src.title)
 add(panel,'small',[src.start,src.loc].filter(Boolean).join(' · '))
 add(panel,'p',src.line)
 if(src.route)add(panel,'p',src.route)
 add(panel,'p',src.doc?'Local BGE retrieval · exact source passage':'Local SQLite · scoped calculation')
 }))
 add(content,'button','Copy',async e=>{await navigator.clipboard.writeText(item.answer);e.target.textContent='Copied'})
}
async function load(){
 state=await api('home')
 if(!state)return
 $('#gate').hidden=true;$('#desk').hidden=false
 const u=state.user
 $('#profile').textContent=[u.name,u.dept,u.grade,u.role].join(' · ')
 $('#stats').hidden=u.role!=='auditor';$('#admin').hidden=u.role!=='admin'
 $('nav').replaceChildren()
 for(const h of state.history)add($('nav'),'button',h.q,async()=>{await load();const fresh=state?.history.find(x=>x.rowid===h.rowid);if(fresh)result(fresh);else if(state)reset()})
}
$('#login').onsubmit=async e=>{
 e.preventDefault()
 try{await api('login',Object.fromEntries(new FormData(e.target)));e.target.reset();await load();reset()}
 catch{$('#error').textContent='Sign-in failed. Check your details or try again later.'}
}
$('#logout').onclick=async()=>{await api('logout',{});location.reload()}
$('#new').onclick=reset
$('#menu').onclick=()=>$('aside').classList.toggle('open')
$('main').onclick=e=>{if(e.target!==$('#menu'))$('aside').classList.remove('open')}
$('#composer').onsubmit=async e=>{
 e.preventDefault()
 const q=$('#question').value.trim()
 if(!q)return
 $('aside').classList.remove('open')
 content.textContent='Checking accessible records…'
 const send=$('#composer button');send.disabled=true
 try{
 controller=new AbortController()
 const brief=$('#brief').checked
 if(brief)content.textContent='Checking records and requesting a local summary…'
 const job=crypto.randomUUID()
 controller.signal.addEventListener('abort',()=>api('stop/'+job,{}).catch(()=>{}),{once:true})
 add(content,'button','Stop',()=>controller.abort())
 const r=await api('ask',{q,brief,previous,job},controller.signal)
 if(r){$('#question').value='';await load();if(state)result({...r,q})}
 }catch(e){content.textContent=e.name==='AbortError'?'Stopped waiting. The request may still finish in history.':'The service is unavailable. Try again.'}
 finally{send.disabled=false;controller=null}
}
$('#library').onclick=async()=>{
 await load();if(!state)return
 show('Documents')
 add(panel,'p','Upload a plain text file (.txt, up to 12 KB). Shared notes require department review.')
 const file=add(panel,'input','');file.type='file';file.accept='.txt'
 for(const mode of ['Add privately','Submit for review','Joint review'])add(panel,'button',mode,async()=>{
 const f=file.files[0]
 if(!f||f.size>12000)throw Error('Choose a text file up to 12 KB.')
 await api('upload',{title:f.name,content:new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()),private:mode==='Add privately',joint:mode==='Joint review'})
 $('#library').click()
 })
 const u=state.user
 for(const d of state.docs){
 const row=add(panel,'div','')
 const review=['reviewer','head'].includes(u.role)&&(d.pending?d.pending.includes(u.dept):u.dept===d.dept)
 if(d.pending)add(row,'p','Awaiting approval from '+d.pending.join(', '))
 add(row,'small',d.dept+' · '+d.label+' · '+d.status)
 add(row,'br','')
 const path='document/'+d.id
 if(d.status==='published'||(review&&d.status==='draft'))add(row,'button',d.title+' · '+d.start,async()=>{
 const parts=await api(path);show(d.title)
 for(const p of parts)add(panel,'p',p.loc+' — '+p.line)
 })
 else add(row,'p',d.title)
 if(review&&d.label==='internal'&&d.status==='published')add(row,'button','Restrict',async()=>{
 const uid=prompt('Keep access only for this employee in your department. You will lose access. Enter their ID.')
 if(uid){await api('narrow/'+d.id+'/'+encodeURIComponent(uid.toUpperCase()),{});reset();$('#library').click()}
 })
 if(d.status==='draft'&&state.docs.some(x=>x.status==='published'&&x.kind==='note'&&x.dept===d.dept&&x.label==='internal'&&x.title.toLowerCase()===d.title.toLowerCase()))add(row,'p','Approval replaces the published note with this name.')
 const actions=d.status==='draft'?(review&&d.author!==u.id?['approve','reject']:[]):(d.status==='published'&&((review&&d.label==='internal')||d.label==='private')?['retire']:[])
 for(const a of actions)add(row,'button',a,async()=>{if(confirm(a+' '+d.title+'?')){await api(path+'/'+a,{});reset();$('#library').click()}})
 }
}
$('#stats').onclick=async()=>{
 const s=await api('stats');show('Operations')
 add(panel,'p',s.requests+' requests · p50 / p95 / max (ms) '+s.timings.join(' / '))
 for(const r of s.routes)add(panel,'div',r.detail+' · '+r.count+' requests')
 add(panel,'h3','Recent events')
 for(const r of s.events)add(panel,'div',[r.action,r.detail,r.ms+' ms'].join(' · '))
}
$('#admin').onclick=()=>{
 show('Account access')
 const id=add(panel,'input','');id.placeholder='Employee ID'
 for(const action of ['Revoke sessions','Disable','Enable'])add(panel,'button',action,async()=>{
 const uid=id.value.trim().toUpperCase()
 if(!/^E\d{3}$/.test(uid)||!confirm(action+' for '+uid+'?'))return
 await api(action==='Revoke sessions'?'revoke/'+uid:'account/'+uid+'/'+action.toLowerCase(),{})
 modal.close()
 })
}
load().then(()=>{if(state)reset()})
