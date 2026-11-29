'use strict';
const $=id=>document.getElementById(id),colors=['#176d5d','#3976b4','#a76a3c','#8765aa','#c05667','#56884c','#8d7948','#477b81'];
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format=s=>{s=Math.round(Math.abs(s));return s<60?s+' sec':Math.floor(s/60)+' min'+(s%60?' '+s%60+' sec':'');};
const clock=t=>t===null?'Needs a new plan':new Date(t*1000).toLocaleString([], {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
const local=d=>new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);
const delta=t=>t===null?'Unknown':Math.abs(t)<1?'on time':format(t)+(t>0?' late':' early');
let net,map,markers,peopleLayer,locationLayer,routeLayer,meetingLayer,mapSizeObserver,session=null,selected=null,matrix=null,busy=false,inputVersion=0,locationRequest=0,hasCalculation=false;
let currentView='plan',railExpanded=false,mobileMap=false,savedMeetings=[],viewedSchedule={},meetDetail=null;
let planDirty=false,lastFailure=null,requestError=null;
const node=id=>net.nodes.find(n=>n.id===id);
// Display aliases only: node identities, snapshots and evidence are unchanged.
const shortPlaces={grand_amphi_outside:'Grand amphi — outside',grand_amphi_upper:'Grand amphi — upper level',grand_amphi_ground:'Grand amphi — ground level',amphi_b_inside:'Amphi B — inside',osm_12195451409:'Amphi B — outside',room212:'Building C — Room 212',place_saint_martin:'Place Saint-Martin',pres_la_rose:'Parc du Près-la-Rose'};
const fullPlaceName=n=>n?.public_label||n?.label||'Unknown place';
const placeName=n=>!n?'Unknown place':/^Earlier saved|^Saved location/.test(fullPlaceName(n))?fullPlaceName(n):shortPlaces[n.id]||friendly[n.id]||fullPlaceName(n).replace(' · nearby mapped path',' — outside');
function locationDetailsHtml(n){
 if(!n)return '';
 return `<details class="location-details"><summary>Location details</summary><p><strong>${esc(fullPlaceName(n))}</strong></p>${n.id==='grand_amphi_outside'?'<p>MéMO-side path bend outside building 13.</p>':''}${n.evidence?`<p>${esc(n.evidence)}</p>`:''}${n.source_ref?`<p class="small muted">${esc(n.source_ref)}${n.coord?' · '+n.coord.map(v=>Number(v.toFixed(7))).join(', '):' · Position/distance not mapped'}</p>`:''}</details>`;
}
function gatheringPoint(id){
 const n=routeNode(id);
 if(!n)return 'Saved gathering point; precise location needs review.';
 if(id==='restaurant_path'&&legacyRestaurant(session))return 'Earlier saved road reference; physical identity needs review.';
 const points={grand_amphi_outside:'Outside building 13.',osm_12195451409:'North-east path junction outside Amphi B, building 15.',c_path:'Mapped path outside Building C; the building exit is unconfirmed.',library_path:'Mapped path outside the campus library.',memo_path:'Mapped path outside MéMO.',parking_path:'Mapped campus parking access point.',restaurant_path:'Restaurant footprint reference, approached from the western courtyard; doorway unconfirmed.',mont_station_access:'Public sidewalk access point, not the rail boarding point.',belfort_entrance:'Mapped main station entrance, not a rail platform.',place_saint_martin:'Beside the Georges Cuvier statue.',pres_la_rose:'Path junction by the Fontaine de Galilée.'};
 return points[id]||fullPlaceName(n);
}
const personName=el=>el.querySelector('.name').value.trim();
const timeOnly=t=>new Date(t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
const preciseClock=t=>new Date(t*1000).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
const matrixNumber=v=>Number(v.toFixed(3));
const optInAccess=e=>e.quality==='unverified'||e.requires_estimates===true;
const legacyRestaurant=s=>/^Restaurant · (nearby mapped path|outside)/.test(s?.node_labels?.restaurant_path||'');
const currentLabel=id=>placeName(node(id)||{id,label:id});
const friendly={
 'train:StopPoint:OCETrain TER-87184523':'Montbéliard station','train:StopPoint:OCETrain TER-87184002':'Belfort-Ville station',
 'bus:GDBE':'Belfort bus stop — towards Acropole','bus:GDBE:arrival':'Belfort bus stop — from Acropole',
 acr3_walk_access:'Acropole — Quai 3',acr6_walk_access:'Acropole — Quai 6',mont_station_access:'Montbéliard station — public access',
 belfort_station_access:'Belfort-Ville station',belfort_entrance:'Belfort-Ville station — main entrance',
 campus_cams_access:'Campus bus stop — towards Montbéliard',campus_cams2_access:'Campus bus stop — from Montbéliard',
 campus_road:'Earlier road reference — not a meeting place',restaurant_courtyard:'CROUS restaurant courtyard'};
const label=id=>id==='restaurant_path'&&legacyRestaurant(session)?'Earlier saved location — identity needs review':placeName((session?.node_snapshots?.[id])||node(id)||{id,label:session?.node_labels?.[id]||id});
// Original geometries remain usable. Without a physical snapshot, earlier
// plans do not borrow today's coordinates to draw invented endpoint links.
const routeNode=id=>session?.node_snapshots?.[id]||(session?.earlier_data?null:node(id));
function conciseInstructions(text){return [...new Set(String(text||'').split(/\n+|(?<=[.!?])\s+/).map(s=>s.trim()).filter(Boolean))].join(' ')}
const routeDescription=step=>conciseInstructions(step.description);
function selectMapParticipant(index){
 if(!session||!session.routes[index]||!['meet','track'].includes(currentView))return;
 selected=index;if(currentView==='meet'){lastFailure=null;requestError=null;meetDetail=index;}
 renderResults();drawRoute(index);
 const target=currentView==='track'?$('results').querySelector(`.tracking-card[data-participant="${index}"]`):$('results').querySelector('.meet-scroll');
 target?.scrollIntoView({block:'nearest'});if(currentView==='track')target?.querySelector('[data-track-person]')?.focus({preventScroll:true});
}
function drawPeople(){
 if(!map||!peopleLayer)return;peopleLayer.clearLayers();const groups=new Map(),planned=session&&['meet','track'].includes(currentView);
 const people=planned?session.routes.map((r,i)=>({name:r.name,i,node:routeNode(r.start)})):[...$('people').children].map((el,i)=>({name:personName(el)||'Enter a name',i,node:node(el.querySelector('.start').value)}));
 for(const p of people){const n=p.node;if(!n?.coord)continue;const key=n.coord.join(',');if(!groups.has(key))groups.set(key,{coord:n.coord,items:[]});groups.get(key).items.push({...p,place:placeName(n)});}
 for(const g of groups.values()){
  const html='<div class="people-pin">'+g.items.map(p=>planned?`<button type="button" data-map-person="${p.i}" aria-label="Show ${esc(p.name)}’s ${currentView==='track'?'tracked route':'journey'}" style="background:${colors[p.i]}">${esc(p.name.slice(0,1)||'•')}</button>`:`<span style="background:${colors[p.i]}">${esc(p.name.slice(0,1)||'•')}</span>`).join('')+'</div>';
  const marker=L.marker(g.coord,{icon:L.divIcon({className:'',html,iconSize:[32,32],iconAnchor:[16,16]}),zIndexOffset:1200}).addTo(peopleLayer).bindTooltip(g.items.map(p=>esc(p.name)).join(' · '),{permanent:true,direction:'top',offset:[0,-18],className:'participant-label'});
  if(planned)marker.on('click',e=>{
   const button=e.originalEvent?.target.closest('[data-map-person]');selectMapParticipant(button?Number(button.dataset.mapPerson):g.items[0].i);
   const destination=routeNode(session.destination)?.coord;
   if(destination&&destination.every((v,i)=>Math.abs(v-g.coord[i])<1e-7)){
    const anchor=peopleLayer.getLayers().find(m=>m.getLatLng().lat===g.coord[0]&&m.getLatLng().lng===g.coord[1]);
    anchor?.bindPopup(`<strong>${esc(label(session.destination))}</strong><p>Meeting at ${timeOnly(session.window_start)}</p><p>${esc(g.items.map(p=>p.name).join(', '))} starts here.</p><button type="button" data-popup-track>Open Track</button>`).on('popupopen',event=>{event.popup.getElement().querySelector('[data-popup-track]').onclick=()=>{map.closePopup();setView('track')}}).openPopup();
   }
  });
  else marker.bindPopup(g.items.map(p=>`<strong>${esc(p.name)}</strong><br>Starts at ${esc(p.place)}`).join('<hr>'));
 }
}
function fitStarts(){if(!map)return;const points=[...$('people').children].map(el=>node(el.querySelector('.start').value)?.coord).filter(Boolean);if(points.length)map.fitBounds(points,{padding:[60,60],maxZoom:18,animate:false});$('map-title').textContent='Your group’s starting places';}
function changedPlanNotice(){return '<div class="plan-update" role="status"><p>Plan inputs changed. The saved meeting and progress are unchanged.</p><button type="button" class="btn" data-review-plan>Review plan</button></div>'}
function bindReviewPlan(){for(const b of $('results').querySelectorAll('[data-review-plan]'))b.onclick=()=>{setView('plan');openPerson($('people').querySelector('.person.expanded')||$('people').firstElementChild)};}
function inputsChanged(){
 if(sharedPlan&&!sharedRefreshing){const own=$('people').children[sharedPlan.my_slot];sharedLocalDirty=own?JSON.stringify(personalInput(own))!==JSON.stringify(sharedPlan.members[sharedPlan.my_slot]?.details):false;}
 persistDraft();inputVersion++;[...$('people').children].forEach(updatePersonSummary);updateCandidateCount();
 if(currentView==='plan'){drawPeople();planningMapContext();}
 if(session){planDirty=true;if(currentView==='meet')renderResults();renderNavigation();return;}
 if(hasCalculation){hasCalculation=false;lastFailure=null;requestError=null;$('results').innerHTML='<div class="meet-scroll"><section class="empty-state"><h2>Plan inputs changed</h2><p>Review the plan and calculate again to compare meeting places.</p><button type="button" class="btn primary" data-review-plan>Review plan</button></section></div>';bindReviewPlan();}
 renderNavigation();
}
function explainObjective(){
 const minimax=$('objective').value==='minimax';
 $('objective-help').textContent=minimax?'Chooses the smallest longest individual journey. With different departure times, this may mean gathering later. All travel and meeting-time limits still apply.':"Uses each person's departure time to choose the earliest time everyone can gather. All journeys must meet the travel limits, and everyone must have enough time for the meeting.";
}

function showError(e){$('error').textContent=e.message||String(e);$('error').hidden=false;}
async function api(url,body,method){
 const authId=guest?.id,options={priority:'high',credentials:'same-origin'};
 if(body!==undefined){options.method=method||'POST';options.headers={'Content-Type':'application/json'};options.body=JSON.stringify(body)}else if(method)options.method=method;
 if(options.method&&guest){options.headers={...options.headers,'X-CSRF-Token':guest.csrf_token}}
 if(body!==undefined&&sharedPlan&&/\/api\/sessions\/[^/]+\/progress$/.test(url))options.body=JSON.stringify({...body,version:sharedPlan.version});
 const r=await fetch(url,options),value=await r.json();
 if(!r.ok){if(r.status===401&&guest?.id===authId){persistDraft();guest=null;plannerInitialized=false;showEntry('landing');$('entry-status').textContent='Guest access expired. Continue as guest to start again.'}const error=new Error(value.error||'Request failed');error.status=r.status;throw error}
 return value;
}
function updatePersonSummary(el,i){
 syncAvailability(el);
 const name=personName(el),start=el.querySelector('.start').value;
 el.querySelector('.person-number').textContent=name||'Add person’s name';el.classList.toggle('unnamed',!name);
 const startTime=new Date(el.querySelector('.depart').value),endTime=new Date(el.querySelector('.until').value);
 const when=el.querySelector('.person-window');if(when)when.textContent=Number.isFinite(+startTime)&&Number.isFinite(+endTime)?`${startTime.toLocaleDateString([],{month:'short',day:'numeric'})} · ${timeOnly(+startTime/1000)}–${startTime.toDateString()===endTime.toDateString()?timeOnly(+endTime/1000):clock(+endTime/1000)}`:'';
 const alert=el.querySelector('.field-error');
 el.querySelector('.person-meta').textContent=`${start?placeName(node(start)):''}${alert&&!alert.hidden?' · Needs attention':''}`;
 el.querySelector('.person-dot').style.background=colors[i];
 el.querySelector('.person-dot').textContent=name==='Enter a name'?'':name.slice(0,1).toUpperCase();
 const point=el.querySelector('.point-details');if(point&&point.dataset.placeId!==start){point.dataset.placeId=start;point.innerHTML=locationDetailsHtml(node(start));}
 el.querySelector('.name').setAttribute('aria-label','Participant name '+(i+1));
 el.querySelector('.remove').setAttribute('aria-label','Remove participant '+(i+1));
 el.querySelector('.geo-panel').hidden=i!==0;
}
function setPersonExpanded(el,expanded){
 const editor=el.querySelector('.person-editor'),toggle=el.querySelector('.person-summary');
 editor.hidden=!expanded;el.classList.toggle('expanded',expanded);toggle.setAttribute('aria-expanded',String(expanded));
 toggle.querySelector('.edit-cue').textContent=expanded?'Close':'Edit';persistDraft();
}
function openPerson(el){
 for(const other of $('people').children)setPersonExpanded(other,other===el);
 if(el)el.querySelector('.name').focus();
}
function addPerson(start,expand=true){
 if($('people').children.length>=8)return;
 const i=$('people').children.length,el=document.createElement('article');el.className='person';const uid='p'+Date.now()+Math.random().toString(36).slice(2);
 let d=new Date(Math.ceil(Date.now()/60000)*60000+5*60000);const until=new Date(d.getTime()+3*3600000);
 el.innerHTML=`<div class="person-title"><i class="person-dot" style="background:${colors[i]}"></i><strong class="person-number">Enter a name</strong><button type="button" class="remove" aria-label="Remove participant ${i+1}">×</button></div>
 <label for="${uid}-name">Name</label><input id="${uid}-name" class="name" aria-label="Participant name ${i+1}" placeholder="Enter a name" required maxlength="80" autocomplete="off">
 <div class="geo-panel" ${i===0?'':'hidden'}><button type="button" class="secondary locate">Use my current location</button><p class="hint geo-status" role="status"></p><div class="geo-choices"></div></div>
 <label for="${uid}-start">Starting place</label><select id="${uid}-start" class="start" required><option value="" disabled selected>Select location</option>${net.nodes.filter(n=>n.selectable).map(n=>`<option value="${esc(n.id)}">${esc(placeName(n))}</option>`).join('')}</select><div class="modes"><label><input type="checkbox" checked disabled>Walk</label><label><input class="bus" type="checkbox" checked>Bus</label><label><input class="train" type="checkbox" checked>Train</label></div><div class="two"><div><label for="${uid}-depart">Earliest departure</label><input id="${uid}-depart" class="depart" aria-describedby="${uid}-depart-help" type="datetime-local" value="${local(d)}" required><p id="${uid}-depart-help" class="hint">You may leave then or later.</p></div><div><label for="${uid}-until">Available until</label><input id="${uid}-until" class="until" type="datetime-local" value="${local(until)}" required></div></div><p class="field-error error" role="alert" hidden></p>`;
 const title=el.querySelector('.person-title'),remove=el.querySelector('.remove'),dot=el.querySelector('.person-dot'),personNumber=el.querySelector('.person-number');
 const summary=document.createElement('button');summary.type='button';summary.className='person-summary';summary.setAttribute('aria-expanded','false');
 const copy=document.createElement('span');copy.className='person-copy';copy.append(personNumber);
 const meta=document.createElement('span');meta.className='person-meta';copy.append(meta);
 const when=document.createElement('span');when.className='person-window';copy.append(when);
 const edit=document.createElement('span');edit.className='edit-cue';edit.textContent='Edit';
 summary.append(dot,copy,edit);title.replaceChildren(summary,remove);
 const editor=document.createElement('div');editor.className='person-editor';
 while(el.children.length>1)editor.append(el.children[1]);
 editor.hidden=true;el.append(editor);
 const point=document.createElement('div');point.className='point-details';editor.querySelector('.start').after(point);
 const timeFields=editor.querySelector('.two');timeFields.hidden=true;
 timeFields.before(createAvailability(el,uid));
 el.querySelector('.locate').onclick=()=>locateFirst(el);
 summary.onclick=()=>{const expanded=editor.hidden;setPersonExpanded(el,expanded);if(expanded&&!personName(el))el.querySelector('.name').focus();};
 if(start){if(!node(start)?.selectable){const option=new Option('Saved location — choose a current public place before recalculating',start);el.querySelector('.start').add(option);}el.querySelector('.start').value=start;}
 el.querySelector('.remove').onclick=()=>{if($('people').children.length>1){if(el===$('people').firstElementChild){locationRequest++;locationLayer?.clearLayers();}el.remove();recount();}};
 $('people').append(el);recount();if(expand)openPerson(el);
}
function recount(){
 const people=[...$('people').children];people.forEach(updatePersonSummary);
 $('count').textContent=people.length+' '+(people.length===1?'person':'people');
 $('add').disabled=people.length>=8;$('add').textContent=people.length>=8?'Eight people is the maximum':'+ Add a person';
 people.forEach(el=>{el.querySelector('.remove').disabled=people.length<=1;});
 inputsChanged();updateSharedControls();
}
function updateCandidateCount(){
 const count=$('candidates').querySelectorAll('input:checked').length;
 $('candidate-count').textContent=count+' selected';
}
function syncAvailability(person){
 const editor=person.querySelector('.availability-editor');
 if(editor&&editor.dataset.dirty!=='true'&&editor.dataset.saved!==person.querySelector('.depart').value+'|'+person.querySelector('.until').value)editor.resetDraft();
}
function createAvailability(person,uid){
 const editor=document.createElement('section');editor.className='availability-editor';editor.setAttribute('aria-labelledby',uid+'-availability');
 editor.innerHTML=`<div class="availability-heading"><h3 id="${uid}-availability">Availability</h3><span class="availability-pending" role="status" hidden>Edits not applied</span></div>
 <label class="field" for="${uid}-date">Date<input id="${uid}-date" data-availability="date" type="date" aria-describedby="${uid}-availability-error" required></label>
 <div class="availability-times"><label class="field" for="${uid}-from">Earliest departure<input id="${uid}-from" data-availability="from" type="time" aria-describedby="${uid}-availability-error" required></label><div class="availability-until"><label class="field" for="${uid}-to">Available until<input id="${uid}-to" data-availability="to" type="time" aria-describedby="${uid}-availability-error" required></label>
 <button type="button" class="end-date-action" aria-expanded="false" aria-controls="${uid}-end-date-field"><svg aria-hidden="true" viewBox="0 0 24 24"><rect x="4" y="6" width="16" height="15" rx="2"/><path d="M8 3v6M16 3v6M4 11h16"/></svg><span>Same day</span></button>
 <label id="${uid}-end-date-field" class="field end-date-field" for="${uid}-end-date" hidden>End date<input id="${uid}-end-date" data-availability="endDate" type="date" aria-describedby="${uid}-availability-error"></label></div></div>
 <p id="${uid}-availability-error" class="availability-error err" role="alert"></p>
 <div class="availability-actions"><button type="button" class="btn availability-cancel">Cancel</button><button type="button" class="btn primary availability-apply">Apply</button></div>`;
 const field=name=>editor.querySelector(`[data-availability="${name}"]`),endWrap=editor.querySelector('.end-date-field'),dateAction=editor.querySelector('.end-date-action'),error=editor.querySelector('.availability-error');let previousDate='';
 function updateDateLabel(){
  const end=field('endDate').value,start=field('date').value,different=Boolean(end&&end!==start);
  dateAction.querySelector('span').textContent=!end?'Choose end date':different?'Ends '+new Date(end+'T12:00:00').toLocaleDateString([],{month:'short',day:'numeric'}):'Same day';
  dateAction.title=end?'Availability end date: '+end:'Choose availability end date';dateAction.setAttribute('aria-expanded',String(!endWrap.hidden));
 }
 function updatePending(){
  const departure=field('date').value+'T'+field('from').value,until=field('endDate').value+'T'+field('to').value;
  const dirty=departure!==person.querySelector('.depart').value||until!==person.querySelector('.until').value;
  editor.dataset.dirty=String(dirty);editor.querySelector('.availability-pending').hidden=!dirty;updateDateLabel();
 }
 function reset(){
  const depart=person.querySelector('.depart').value,until=person.querySelector('.until').value,[date,from]=depart.split('T'),[endDate,to]=until.split('T');
  field('date').value=date;field('from').value=from;field('to').value=to;field('endDate').value=endDate;previousDate=date;endWrap.hidden=endDate===date;
  editor.dataset.saved=depart+'|'+until;error.textContent='';updatePending();
 }
 editor.resetDraft=reset;
 dateAction.onclick=()=>{endWrap.hidden=!endWrap.hidden;updateDateLabel();if(!endWrap.hidden)field('endDate').focus({preventScroll:true});persistDraft();};
 field('date').addEventListener('change',()=>{if(field('endDate').value===previousDate)field('endDate').value=field('date').value;previousDate=field('date').value;updatePending();});
 editor.refreshDraft=updatePending;editor.addEventListener('input',()=>{updatePending();persistDraft()});editor.addEventListener('change',()=>{updatePending();persistDraft()});
 editor.querySelector('.availability-cancel').onclick=()=>{reset();persistDraft();field('date').focus({preventScroll:true});};
 editor.querySelector('.availability-apply').onclick=async()=>{
  if(editor.dataset.saving==='true')return;
  const startDate=field('date').value,startTime=field('from').value,finishDate=field('endDate').value,finishTime=field('to').value;
  const nameInput=person.querySelector('.name'),startInput=person.querySelector('.start'),feedback=person.querySelector('.field-error');
  for(const input of [nameInput,startInput,...editor.querySelectorAll('[data-availability]')])input.removeAttribute('aria-invalid');feedback.hidden=true;
  const participantMessage=!nameInput.value.trim()?'Enter a name.':!node(startInput.value)?.selectable?'Choose a current public starting place.':'';
  if(participantMessage){const input=!nameInput.value.trim()?nameInput:startInput;feedback.id=uid+'-participant-error';feedback.textContent=participantMessage;feedback.hidden=false;input.after(feedback);input.setAttribute('aria-invalid','true');input.setAttribute('aria-describedby',feedback.id);setPersonExpanded(person,true);input.focus();return;}
  let message='';
  if(!startDate)message='Enter a date.';
  else if(!startTime)message='Enter the earliest departure.';
  else if(!finishTime)message='Enter when availability ends.';
  else if(!finishDate)message='Enter the end date.';
  else if(`${finishDate}T${finishTime}`<`${startDate}T${startTime}`)message='Available until must be on or after earliest departure. For overnight availability, choose the end date.';
  error.textContent=message;if(message){const input=!startDate?field('date'):!startTime?field('from'):!finishTime?field('to'):!finishDate?field('endDate'):field('to');input.setAttribute('aria-invalid','true');setPersonExpanded(person,true);input.focus();return;}
  nameInput.value=nameInput.value.trim();
  person.querySelector('.depart').value=`${startDate}T${startTime}`;person.querySelector('.until').value=`${finishDate}T${finishTime}`;
  reset();updatePersonSummary(person,[...$('people').children].indexOf(person));inputsChanged();if(sharedPlan){const button=editor.querySelector('.availability-apply');editor.dataset.saving='true';button.disabled=true;button.textContent='Saving…';try{await saveSharedPersonal()}catch(e){sharedError(e);return;}finally{editor.dataset.saving='false';button.textContent='Apply';updateSharedControls();}}setPersonExpanded(person,false);person.querySelector('.person-summary').focus({preventScroll:true});person.scrollIntoView({block:'nearest'});
 };
 editor.addEventListener('keydown',event=>{if(event.key==='Enter'&&event.target.matches('input')){event.preventDefault();event.stopPropagation();editor.querySelector('.availability-apply').click();}});
 reset();return editor;
}
function renderNavigation(){
 const live=Boolean(session),hasMeet=live||hasCalculation;
 document.body.dataset.view=currentView;
 for(const button of $('bar').querySelectorAll('[data-view]')){
  const view=button.dataset.view,unavailable=view==='meet'?!hasMeet:view==='track'?!live:false;button.disabled=false;button.setAttribute('aria-disabled',String(unavailable));button.title=unavailable?(view==='track'?'Calculate or resume a valid meeting to track journeys.':'Calculate a meeting to view results.'):'Open '+view;
  if(currentView===view)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 }
 for(const button of $('rail').querySelectorAll('[data-nav]')){
  if(button.dataset.nav===currentView)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 }
 $('shell').classList.toggle('expanded',railExpanded);
 const navigationExpanded=matchMedia('(max-width:760px)').matches?$('shell').classList.contains('drawer'):railExpanded;
 $('rail-toggle').setAttribute('aria-expanded',String(navigationExpanded));
 $('rail-toggle').setAttribute('aria-label',navigationExpanded?'Collapse navigation':'Expand navigation');
 $('rail-toggle').setAttribute('title',navigationExpanded?'Collapse navigation':'Expand navigation');
 $('rail-toggle').querySelector('.label').textContent=navigationExpanded?'Collapse navigation':'Expand navigation';
 $('menuBtn').setAttribute('aria-expanded',String($('shell').classList.contains('drawer')));
 $('menuBtn').setAttribute('aria-label',$('shell').classList.contains('drawer')?'Close navigation':'Open navigation');
 $('menuBtn').setAttribute('title',$('shell').classList.contains('drawer')?'Close navigation':'Open navigation');
 $('work').classList.toggle('show-map',mobileMap);
 $('swList').setAttribute('aria-pressed',String(!mobileMap));$('swMap').setAttribute('aria-pressed',String(mobileMap));
}
function planningMapContext(){
 $('map-title').textContent='Your group’s starting places';$('map-note').textContent='Planning · choose your group’s starting places';
}
function setView(view){
 if((view==='track'&&!session)||(view==='meet'&&!session&&!hasCalculation)){$('navigation-note').textContent=view==='track'?'Calculate or resume a valid meeting before tracking.':'Calculate a meeting before viewing results.';$('navigation-note').hidden=false;return;}
 $('navigation-note').hidden=true;const previousView=currentView;currentView=view;mobileMap=false;$('shell').classList.remove('drawer');renderNavigation();
 if(view==='meet'||(view==='track'&&session))renderResults();
 const feature=['help','sources','matrix'].includes(view);
 $('saved-panel').hidden=view!=='saved';$('feature-page').hidden=!feature;
 $('help-panel').hidden=view!=='help';$('evidence').hidden=view!=='sources';
 $('matrix-inspector').hidden=view!=='matrix';
 if(view==='sources')$('evidence').open=true;
 if(view==='matrix')$('matrix-inspector').open=true;
 
 if(view==='plan')planningMapContext();
 if(view==='saved')refreshSavedMeetings().catch(showError);
 if((view==='meet'||view==='track')&&session)requestAnimationFrame(()=>{map.invalidateSize({pan:false});drawRoute(selected??0)});
 if(view==='plan')drawPeople();
 if(view==='matrix'||view==='sources')$('feature-page').scrollTop=0;
 if(map)requestAnimationFrame(()=>map.invalidateSize());
}
function metresBetween(a,b){const rad=v=>v*Math.PI/180;const lat=rad(b[0]-a[0]),lon=rad(b[1]-a[1]);const h=Math.sin(lat/2)**2+Math.cos(rad(a[0]))*Math.cos(rad(b[0]))*Math.sin(lon/2)**2;return 6371000*2*Math.atan2(Math.sqrt(h),Math.sqrt(Math.max(0,1-h)));}
function nearbyStarts(coord,accuracy){
 if(!Number.isFinite(accuracy)||accuracy<0||accuracy>100)return [];
 return net.nodes.filter(n=>n.selectable&&n.coord&&n.kind!=='room'&&!(n.floor>0)).map(n=>({node:n,metres:metresBetween(coord,n.coord)})).filter(n=>n.metres<=200).sort((a,b)=>a.metres-b.metres).slice(0,3);
}
function locateFirst(el){
 if(el!==$('people').firstElementChild)return;
 const status=el.querySelector('.geo-status'),choices=el.querySelector('.geo-choices'),button=el.querySelector('.locate'),token=++locationRequest;
 choices.replaceChildren();locationLayer?.clearLayers();
 if(!window.isSecureContext||!navigator.geolocation){status.textContent='Location is unavailable here. Use HTTPS or localhost, or choose your starting place manually.';return;}
 button.disabled=true;status.textContent='Waiting for location permission…';
 navigator.geolocation.getCurrentPosition(position=>{
  if(token!==locationRequest||el!==$('people').firstElementChild)return;button.disabled=false;
  const {latitude,longitude,accuracy}=position.coords;
  if(!Number.isFinite(latitude)||!Number.isFinite(longitude)||Math.abs(latitude)>90||Math.abs(longitude)>180||!Number.isFinite(accuracy)||accuracy<0){status.textContent='The browser returned an invalid position. Choose a starting place manually.';return;}
  const coord=[latitude,longitude];L.circleMarker(coord,{radius:7,color:'#287eb0',fillOpacity:1}).bindTooltip('Detected browser position; not a route origin').addTo(locationLayer);L.circle(coord,{radius:accuracy,color:'#287eb0',weight:1,fillOpacity:.08}).addTo(locationLayer);map.setView(coord,17,{animate:false});$('map-title').textContent='Confirm your starting place';
  const nearby=nearbyStarts(coord,accuracy);
  if(!nearby.length){status.textContent=accuracy>100?`Position accuracy is about ${Math.round(accuracy)} m, too uncertain for a nearby-start suggestion. Choose your start manually.`:'No supported outdoor start within 200 m. Choose a known starting place manually; no route is created from this GPS position.';return;}
  status.textContent=`Accuracy about ${Math.round(accuracy)} m. Confirm a listed outdoor start below. Distances are straight-line; travel from GPS to the point is not included.`;
  for(const item of nearby){const b=document.createElement('button');b.type='button';b.className='secondary confirm-start';b.textContent=`Use ${placeName(item.node)} (about ${Math.round(item.metres)} m away)`;b.onclick=()=>{if(token!==locationRequest||el!==$('people').firstElementChild)return;el.querySelector('.start').value=item.node.id;inputsChanged();fitStarts();status.textContent='Start confirmed: '+placeName(item.node)+'. Travel begins at that listed point.';choices.replaceChildren();};choices.append(b);}
 },error=>{if(token!==locationRequest||el!==$('people').firstElementChild)return;button.disabled=false;status.textContent=error.code===1?'Location permission was denied. Choose your starting place manually.':error.code===3?'Location request timed out. Try again or choose your starting place manually.':'Your position could not be detected. Choose your starting place manually.';},{enableHighAccuracy:true,timeout:12000,maximumAge:0});
}
function campus(){map.setView([47.49535,6.80395],17,{animate:false});$('map-title').textContent='Montbéliard campus';}
function region(){map.fitBounds(net.nodes.filter(n=>n.selectable&&n.coord).map(n=>n.coord),{padding:[40,40],animate:false});$('map-title').textContent='Montbéliard ↔ Belfort';}
function initMap(){
 map=L.map('map',{scrollWheelZoom:true}).setView([47.49535,6.80395],17);
 mapSizeObserver=new ResizeObserver(()=>map.invalidateSize({pan:false}));
 mapSizeObserver.observe($('map'));
 map.createPane('context');map.getPane('context').style.zIndex=150;map.createPane('journeys');map.getPane('journeys').style.zIndex=450;
 fetch('/assets/context.geojson').then(r=>r.json()).then(g=>L.geoJSON(g,{pane:'context',style:f=>{const p=f.properties;return p.highway?{color:['primary','secondary','tertiary'].includes(p.highway)?'#d9cba6':'#ffffff',weight:['primary','secondary','tertiary'].includes(p.highway)?5:3,opacity:.85}:p.railway?{color:'#a6aaa4',weight:2,dashArray:'4 4'}:{color:'#d5dfcb',weight:1,fillColor:p.natural==='water'?'#cfdfdf':'#dce6d3',fillOpacity:.45};},onEachFeature:(f,l)=>{if(f.properties.name)l.bindTooltip(esc(f.properties.name));}}).addTo(map)).catch(()=>{});
 let tileError=false;
 L.tileLayer('/tiles/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'}).on('tileerror',()=>{if(!tileError){tileError=true;$('tile-status').textContent+=' Basemap tiles could not load; local markers and route overlays remain available.';}}).addTo(map);
 L.control.scale({imperial:false}).addTo(map);
 markers=L.layerGroup().addTo(map);peopleLayer=L.layerGroup().addTo(map);locationLayer=L.layerGroup().addTo(map);routeLayer=L.layerGroup().addTo(map);meetingLayer=L.layerGroup().addTo(map);
 fetch('/assets/buildings.geojson').then(r=>r.json()).then(g=>L.geoJSON(g,{style:{color:'#769281',weight:1,fillColor:'#b8cbb5',fillOpacity:.22},onEachFeature:(f,l)=>{if(f.properties.name)l.bindTooltip(esc(f.properties.name));}}).addTo(map)).catch(()=>{});
 for(const e of net.edges){if(e.source==='osm'&&e.geometry)L.polyline(e.geometry,{color:'#2e7866',weight:3,opacity:.45}).addTo(map);}
 for(const n of net.nodes.filter(n=>n.selectable&&n.coord)){
  const symbol=n.kind==='station'?'T':n.kind==='bus_stop'?'B':n.kind==='room'?'2':'•';
  const marker=L.marker(n.coord,{icon:L.divIcon({className:'',html:`<div class="place-pin ${esc(n.kind)}">${symbol}</div>`,iconSize:[32,32],iconAnchor:[16,16]}),title:placeName(n)}).addTo(markers);
  marker.bindTooltip(esc(placeName(n)),{direction:'top',offset:[0,-14],className:'pin-label'});
  marker.on('click',()=>{
   if(currentView!=='plan'||sharedPlan?.locked){const div=document.createElement('div');div.innerHTML=`<strong>${esc(placeName(n))}</strong>${locationDetailsHtml(n)}`;if(session&&n.id===session.destination){const info=document.createElement('p');info.textContent='Meeting at '+timeOnly(session.window_start);div.append(info);const track=document.createElement('button');track.type='button';track.textContent='Open Track';track.onclick=()=>{map.closePopup();setView('track')};div.append(track);}marker.bindPopup(div).openPopup();return;}
   const div=document.createElement('div');div.innerHTML=`<strong>${esc(placeName(n))}</strong>${locationDetailsHtml(n)}<label>Use as the start for</label><select aria-label="Assign map place">${[...$('people').children].map((p,i)=>!sharedPlan||i===sharedPlan.my_slot?`<option value="${i}">${esc(personName(p,i))}</option>`:'').join('')}</select><button type="button">Choose this start</button>`;
   const editing=[...$('people').children].findIndex(p=>!p.querySelector('.person-editor').hidden);if(sharedPlan)div.querySelector('select').value=sharedPlan.my_slot;else if(editing>=0)div.querySelector('select').value=editing;
   div.querySelector('button').onclick=()=>{if(currentView!=='plan')return;const slot=Number(div.querySelector('select').value);if(sharedPlan&&(sharedPlan.locked||slot!==sharedPlan.my_slot))return;const person=$('people').children[slot];person.querySelector('.start').value=n.id;inputsChanged();map.closePopup();$('map-note').textContent=placeName(n)+' selected as a participant’s start.';};
   if(n.meeting_allowed&&(!sharedPlan||sharedPlan.role==='organiser')&&!sharedPlan?.locked){
    const add=document.createElement('button');add.type='button';add.textContent=n.id==='room212'?'I confirm Room 212 is free — add it':'Add as a meeting place';
    add.onclick=()=>{if(currentView!=='plan'||sharedPlan&&(sharedPlan.locked||sharedPlan.role!=='organiser'))return;const input=[...$('candidates').querySelectorAll('input')].find(candidate=>candidate.value===n.id);if(input&&!input.checked){input.checked=true;inputsChanged();}map.closePopup();};
    div.append(add);
   }
   marker.bindPopup(div).openPopup();
  });
 }
}
function drawRoute(index,fit=true){
 selected=index;routeLayer.clearLayers();meetingLayer.clearLayers();if(!session)return;
 const dest=routeNode(session.destination),r=currentView==='track'?trackingJourney(index):viewedJourney(index),color=colors[index];const points=[];
 for(const s of r.steps){
  if(s.mode==='wait')continue;
  let geo=s.geometry,schematic=false;
  if(!geo&&routeNode(s.origin)?.coord&&routeNode(s.destination)?.coord){geo=[routeNode(s.origin).coord,routeNode(s.destination).coord];schematic=true;}
  if(!geo)continue;
  const modeColor=s.mode==='bus'?'#3976b4':s.mode==='train'?'#8366ad':optInAccess(s)?'#dc7c43':color;
   L.polyline(geo,{pane:'journeys',color:modeColor,weight:5,opacity:.95,dashArray:schematic||optInAccess(s)?'8 9':undefined}).bindTooltip(esc((schematic?'Schematic connection · ':'')+shortInstruction(s))).addTo(routeLayer);points.push(...geo);
 }
 drawPeople();const start=routeNode(r.start);if(start?.coord)points.push(start.coord);
 if(dest?.coord){const historical=session.destination==='restaurant_path'&&legacyRestaurant(session);L.marker(dest.coord,{icon:L.divIcon({className:'',html:'<div class="place-pin meeting">★</div>',iconSize:[44,44],iconAnchor:[22,22]}),title:(historical?'Saved reference: ':'Meeting: ')+label(session.destination),zIndexOffset:1100}).addTo(meetingLayer).bindTooltip((historical?'Saved reference: ':'Meet here: ')+esc(label(session.destination)),{direction:'top',offset:[0,-20]}).bindPopup(`<strong>${esc(label(session.destination))}</strong><p>Meeting at ${timeOnly(session.window_start)}</p><button type="button" data-popup-track>Open Track</button>`).on('popupopen',e=>{e.popup.getElement().querySelector('[data-popup-track]').onclick=()=>{map.closePopup();setView('track')}});points.push(dest.coord);}
 if(fit&&points.length)map.fitBounds(points,{padding:[50,50],maxZoom:18,animate:false});
 const scheduleName=r.scheduleKey==='suggested'?'Leave later':'Original';
 $('map-title').textContent=r.name+'’s journey';$('map-note').textContent=`${scheduleName} · ${r.name} · ${timeOnly(r.departure)}–${timeOnly(r.arrival)}`;
}
function viewedJourney(index,key=viewedSchedule[index]||'original'){
 const route=session?.routes[index];if(!route)return null;
 const suggestion=route.departure_suggestion;
 if(key!=='suggested'||!suggestion)return {...route,scheduleKey:'original'};
 const steps=suggestion.kind==='transit'?suggestion.steps:route.steps.map(step=>({
  ...step,
  planned_start:step.planned_start+(suggestion.departure-route.departure),
  planned_end:step.planned_end+(suggestion.departure-route.departure)
 }));
 return {...route,...suggestion,steps,time:suggestion.time??route.time,distance:suggestion.distance??route.distance,
  known_distance:suggestion.known_distance??route.known_distance,unknown_distance_steps:suggestion.unknown_distance_steps??route.unknown_distance_steps,
  departure_suggestion:suggestion,scheduleKey:'suggested'};
}
function distance(r){
 if(r.distance!==null)return r.distance===0?'0 m · no travel distance':`${Math.round(r.distance)} m`;
 return r.known_distance>0?`${Math.round(r.known_distance)} m recorded · full distance unavailable`:'Distance unavailable · travel time is available';
}
function failureText(m){return {
 available:'Can arrive at '+clock(m.arrival)+'.',
 time_window:'Arrives at '+clock(m.arrival)+', leaving too little shared time for this meeting.',
 disabled_access:'Required access is disabled. A possible connection exists only through unverified estimates; enabling them does not guarantee a scheduled journey.',
 network_gap:'No connection is stored for the selected modes, even including access estimates. This is a dataset gap, not proof that real-world travel is impossible.',
 schedule_or_time:'Connections are stored, but no usable journey was found for these dates, departure times, availability, boarding allowances and search limit.'
 }[m.code]||'No usable journey found.';}
function renderFailure(result){
 const f=result.failure,code=f?.code,blocked=f?.destinations?.some(d=>d.participants.some(p=>p.code==='disabled_access'));
 const heading=code==='no_candidates'?'Choose a meeting place':code==='time_window'?'No shared meeting time':'No feasible meeting';
 const message=code==='time_window'?'Your current availability does not leave enough time for everyone to meet.':code==='no_candidates'?'Choose at least one possible meeting place, then calculate again.':result.reason||'No usable meeting was found for the current places, times and travel settings.';
 $('results').innerHTML=`<div class="meet-scroll"><section class="empty-state"><p class="eyebrow">NO FEASIBLE MEETING</p><h2>${heading}</h2><p>${esc(message)}</p><button type="button" class="btn primary" data-review-plan>Review inputs</button></section>${f?.destinations?.length?`<details class="failure-diagnostics"><summary>Reasons by meeting place</summary><div class="failure-places">${f.destinations.map(d=>`<details class="failure-place"><summary>${esc(label(d.destination))}</summary><ul>${d.participants.map(p=>`<li><strong>${esc(p.name)}</strong> from ${esc(label(p.start))}: ${esc(failureText(p))}</li>`).join('')}</ul></details>`).join('')}</div>${blocked?'<p>Some required access is disabled. Estimates do not verify entrances or guarantee a scheduled service.</p><button type="button" class="btn" data-allow-access>Allow modelled access and recalculate</button>':''}</details>`:''}${session?'<p class="small muted">Your previous saved meeting is unchanged and remains available in Track or Saved meetings.</p>':''}</div>`;
 bindReviewPlan();const allow=$('results').querySelector('[data-allow-access]');if(allow)allow.onclick=()=>{$('estimates').checked=true;calculate()};
}
function renderRequestError(error){
 $('results').innerHTML=`<div class="meet-scroll"><section class="empty-state"><h2>Could not calculate meeting</h2><p>The request failed. Your inputs are kept; you can try again.</p><button type="button" class="btn primary" data-retry>Try again</button><button type="button" class="btn" data-review-plan>Review inputs</button></section><details class="failure-diagnostics"><summary>Error details</summary><p>${esc(error.message||String(error))}</p></details></div>`;
 $('results').querySelector('[data-retry]').onclick=calculate;bindReviewPlan();
}
function routeGroups(steps){
 const groups=[];
 for(const [stepIndex,step] of steps.entries()){
  const previous=groups[groups.length-1];
  const access=step.mode==='walk'&&step.quality!=='derived';
  if(previous&&previous.mode==='walk'&&step.mode==='walk'){
   previous.destination=step.destination;previous.seconds+=step.seconds;previous.planned_end=step.planned_end;previous.last=step.step;previous.lastIndex=stepIndex;previous.estimated||=optInAccess(step);previous.stairs||=/stairs/i.test(step.description||'');
  }else groups.push({...step,access,first:step.step,last:step.step,firstIndex:stepIndex,lastIndex:stepIndex,estimated:optInAccess(step),stairs:/stairs/i.test(step.description||'')});
 }
 groups.forEach((g,i)=>g.nextMode=groups[i+1]?.mode);
 return groups;
}
function timeBreakdown(route){
 const sums={walk:0,access:0,wait:0,boarding:0,bus:0,train:0};
 for(const [i,step] of route.steps.entries()){
  if(step.mode==='walk'&&step.quality!=='derived'){sums.access+=step.seconds;continue;}
  if(step.mode==='wait'){
   const mode=route.steps[i+1]?.mode,margin=Math.min(step.seconds,step.boarding_seconds??session?.boarding?.[mode]??0);
   sums.boarding+=margin;sums.wait+=step.seconds-margin;continue;
  }
  sums[step.mode]=(sums[step.mode]||0)+step.seconds;
 }
 return sums;
}
function shortInstruction(step){
 if(step.mode==='walk')return (step.origin==='room212'?'Leave Room 212 and walk to ':'Walk to ')+label(step.destination);
 if(step.mode==='wait')return 'Wait for the scheduled '+(['bus','train'].includes(step.nextMode)?step.nextMode:'departure')+' at '+label(step.origin)+' until '+timeOnly(step.planned_end);
 return 'Take '+step.mode+' '+(step.line||'')+' from '+label(step.origin)+' to '+label(step.destination);
}
function comparisonHtml(s){
 const rows=s.comparison||s.options?.map(o=>({...o,feasible:true,participants:[]}))||[];
 return `<details class="why-place" data-view="why"><summary>Why this meeting place?</summary><p>${s.objective==='minimax'?'The chosen place has the shortest longest participant journey among the feasible checked destinations. The number of people already nearby does not decide the result.':'The chosen place has the earliest time when everyone can gather among the feasible checked destinations. Different departure times are included.'}</p><div class="comparison-scroll"><table class="comparison-table"><thead><tr><th>Possible destination</th>${s.routes.map((r,i)=>`<th>${esc(r.name)}</th>`).join('')}<th>Longest journey</th><th>Everyone there</th><th>Result</th></tr></thead><tbody>${rows.map(o=>`<tr class="${o.destination===s.destination?'chosen':''}"><th>${esc(label(o.destination))}</th>${s.routes.map((r,i)=>`<td>${o.participants?.[i]?.time==null?'Unavailable':format(o.participants[i].time)}</td>`).join('')}<td>${o.max_time==null?'—':format(o.max_time)}</td><td>${o.window_start==null?'—':clock(o.window_start)}</td><td>${o.destination===s.destination?'Selected':o.feasible?(s.ties.includes(o.destination)?'Tied best':'Alternative'):esc(o.reason||'Not feasible')}</td></tr>`).join('')}</tbody></table></div><p class="hint">Comparison applies to the stored network, selected modes, timetable window and enabled estimates. Unavailable means no journey under those conditions, not proof that real-world travel is impossible.${s.ties.length>1?' Equal best scores are resolved by stable location ID.':''}</p>${!s.comparison?'<p class="hint">This saved plan predates full comparisons. Recalculate to include every candidate and each person’s duration.</p>':''}</details>`;
}
function reportText(st){
 const reasons={start_unreported:'The planned start has passed without a start report.',boarding_unreported:'A scheduled departure has passed without a boarding report. A missed vehicle is not confirmed.',connection_uncertain:'The latest report does not establish that the scheduled connection can be caught. A missed vehicle is not confirmed.',stale_report:'The last report is more than five minutes old; current arrival is uncertain.',checkpoint_unreported:'The next projected checkpoint is overdue without a completion report; current arrival is uncertain.'};
 if(st.uncertainty_reason)return reasons[st.uncertainty_reason]+(st.projected_arrival==null?'':` Last projection: ${preciseClock(st.projected_arrival)}.`);
 if(st.forecast_kind==='actual')return `Actual arrival reported at ${preciseClock(st.forecast_arrival)} (${delta(st.arrival_delta)} against tracking timing).`;
 if(st.forecast_kind==='conditional_plan')return `Conditional planned arrival ${preciseClock(st.forecast_arrival)}; no start has been reported.`;
 return `Forecast arrival ${preciseClock(st.forecast_arrival)} (${delta(st.arrival_delta)} against tracking timing).`;
}
function transitSuggestionHtml(suggestion,i,progress){
 const active=Boolean(progress.tracking_journey),done=active?progress.completed:0;
 return `<div class="departure-suggestion transit-suggestion"><p class="hint"><strong>You could leave at ${preciseClock(suggestion.departure)}, arrive at ${preciseClock(suggestion.arrival)}, and wait approximately ${format(suggestion.wait)}.</strong><br>Optional scheduled journey on the same route and lines. The meeting place/time and original plan remain fixed. Timetable services and estimated access do not guarantee real-world arrival.</p><details class="suggested-journey" data-view="suggested-${i}"><summary>Suggested journey: services, steps and times</summary><p class="hint">Travel ${format(suggestion.time)} · ${distance(suggestion)}</p><ol class="route-summary">${routeGroups(suggestion.steps).map(step=>`<li class="${step.last<done?'done':''}">${esc(shortInstruction(step))}<span class="step-meta">${format(step.seconds)} · ${preciseClock(step.planned_start)} → ${preciseClock(step.planned_end)}${step.estimated?' · Estimated access':''}</span></li>`).join('')}</ol><details class="transit-step-details"><summary>Atomic steps and source records</summary><ol>${suggestion.steps.map((step,j)=>`<li class="${j<done?'done':''}">${esc(shortInstruction(step))}<span class="step-meta">${esc(step.origin)} → ${esc(step.destination)} · ${preciseClock(step.planned_start)} → ${preciseClock(step.planned_end)} · ${format(step.seconds)}<br>Source: ${esc(step.source)} · ${esc(step.quality)}${step.service?' · calendar '+esc(step.service):''} · record ${esc(step.id)}${step.event_id?' · event '+esc(step.event_id):''}${step.service?' · calendar '+esc(step.service):''}<br>${esc(step.evidence||step.description)}</span></li>`).join('')}</ol></details></details></div>`;
}
function modeIcon(mode){
 const paths={
  walk:'<circle cx="13" cy="4" r="1.6"/><path d="M10 21l2-6-1-6 4 3 3 1M11 9L8 11l-1 3M12 15l3 3 1 3"/>',
  bus:'<rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 11h14M8 21v-3M16 21v-3M8.5 14.5h.1M15.5 14.5h.1"/>',
  train:'<rect x="6" y="3" width="12" height="14" rx="4"/><path d="M6 10h12M9 21l2-4M15 21l-2-4M9.5 13.5h.1M14.5 13.5h.1"/>',
  wait:'<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>'
 };
 return `<svg class="mode-icon mode-${mode}" aria-hidden="true" viewBox="0 0 24 24">${paths[mode]||paths.walk}</svg>`;
}
function modeChainHtml(route){
 const groups=routeGroups(route.steps).filter(step=>step.mode!=='wait');
 if(!groups.length)return '<span class="mode-chain">Already at destination</span>';
 return `<span class="mode-chain">${groups.map((step,i)=>`${i?'<span class="mode-arrow" aria-hidden="true">›</span>':''}<span class="mode-item">${modeIcon(step.mode)}<span>${step.mode==='walk'?'Walk':step.mode==='bus'?'Bus':'Train'}</span>${step.line?`<span class="mode-line">${esc(step.line)}</span>`:''}</span>`).join('')}</span>`;
}
function meetingIntro(s){
 const n=routeNode(s.destination),objective=s.objective==='minimax'?'Shortest longest journey':'Earliest gathering';
 const warning=(legacyRestaurant(s)?'<p class="warning legacy-reference">This saved plan uses an earlier road reference. Review its identity before recalculating.</p>':'')+
  (s.routes.some(r=>r.warnings?.length)?'<p class="hint">Includes estimated access. Timetables are a downloaded snapshot, not live service.</p>':'');
 return `<div class="meeting-heading"><h1 class="meet-destination">${esc(s.meeting_name||label(s.destination))}</h1>${s.meeting_name?`<p class="meeting-location">${esc(label(s.destination))}</p>`:''}<p class="meeting-point muted">${esc(gatheringPoint(s.destination))}</p></div>
 <div class="gathering-heading"><p>Together at <time title="${esc(preciseClock(s.window_start))}">${timeOnly(s.window_start)}</time></p><p class="meeting-secondary">${s.duration/60}-minute meeting · ${new Date(s.window_start*1000).toLocaleDateString([],{weekday:'long',day:'numeric',month:'long',year:'numeric'})}</p></div>
 <details class="meeting-details" data-view="meeting-details"><summary>Meeting details</summary><table><tbody><tr><th>Longest original journey</th><td>${format(s.max_time)}</td></tr><tr><th>Everyone available until</th><td>${preciseClock(s.window_end)}</td></tr><tr><th>Latest possible start</th><td>${preciseClock(s.latest_start)}</td></tr><tr><th>Chosen by</th><td>${objective}</td></tr></tbody></table>${locationDetailsHtml(n)}${warning}</details>
 ${s.earlier_data?'<div class="saved-notice"><strong>Saved plan using earlier data</strong><p>Original results and progress are preserved. Review changed places before recalculating.</p><button type="button" class="secondary" id="recalculate">Recalculate with current data</button></div>':''}`;
}
function journeyListHtml(s){
 return `<div class="journey-list" aria-label="Participant journeys">${s.routes.map((route,index)=>{
  const viewed=viewedJourney(index);
  return `<button type="button" class="journey-row ${selected===index?'active':''}" data-journey-index="${index}" aria-label="Open ${esc(route.name)}’s ${viewed.scheduleKey==='suggested'?'leave later':'original'} journey">
   <span class="journey-avatar" style="--person:${colors[index]}" aria-hidden="true">${esc((route.name||'?').slice(0,1).toUpperCase())}</span>
   <span class="journey-main"><strong>${esc(route.name)}</strong>${modeChainHtml(viewed)}<span class="journey-origin">From ${esc(label(route.start))}</span></span>
   <span class="journey-metrics"><strong>${format(viewed.time)}</strong><span title="${esc(preciseClock(viewed.arrival))}">Arrives ${timeOnly(viewed.arrival)}</span><span class="schedule-basis">${viewed.scheduleKey==='suggested'?'Leave later':'Original'}</span></span>
  </button>`;
 }).join('')}</div>`;
}
function timeWithSeconds(value){
 return new Date(value*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'});
}
function itineraryStageHtml(route,stage,index,key){
 const mode=stage.mode,from=label(stage.origin),to=label(stage.destination),related=route.steps.slice(stage.firstIndex,stage.lastIndex+1);
 const title=mode==='walk'?`Walk ${format(stage.seconds)}`:mode==='wait'?`Wait ${format(stage.seconds)}`:`${format(stage.seconds)} · ${mode==='bus'?'Bus':'Train'} <span class="line-tag">${esc(stage.line||'')}</span>`;
 const subline=mode==='walk'?(stage.estimated?'Includes estimated access':'Mapped walking path'):mode==='wait'?'Includes remaining boarding preparation':(stage.description||'Scheduled service').split(';')[0].replace(/^Take (bus|train) \S+ /,'');
 const sources=`<details class="stage-sources" data-view="stage-${index}-${key}"><summary>Instructions and sources</summary><ol>${related.map(step=>{
  const source=net.sources.find(item=>item.id===step.source)?.title||step.source;
  const instruction=['bus','train','wait'].includes(step.mode)?shortInstruction(step):routeDescription(step).replaceAll(step.origin,label(step.origin)).replaceAll(step.destination,label(step.destination));
  return `<li><strong>${esc(instruction)}</strong><span class="step-meta">${format(step.seconds)} · ${timeWithSeconds(step.planned_start)}–${timeWithSeconds(step.planned_end)} · ${step.metres==null?'distance unavailable':Math.round(step.metres)+' m'}</span><span class="step-meta">${esc(fullPlaceName(routeNode(step.origin)))} → ${esc(fullPlaceName(routeNode(step.destination)))}</span><span class="step-meta">Source: ${esc(source)} · ${esc(step.quality)}${step.service?' · '+esc(step.service):''}${step.event_id?' · event '+esc(step.event_id):''}${step.id?' · record '+esc(step.id):''}</span>${step.mode==='wait'?`<span class="step-meta">${step.boarding_seconds==null?'Remaining boarding preparation, where applicable, is already included in this wait.':format(step.boarding_seconds)+' boarding preparation is included in this wait, not added again.'}</span>`:''}${step.evidence?`<span class="step-meta">${esc(step.evidence)}</span>`:''}</li>`;
 }).join('')}</ol></details>`;
 if(mode==='wait'){
  const previous=route.steps[stage.firstIndex-1],stop=previous?.destination===stage.origin?'':` · ${esc(from)}`;
  return `<li class="itinerary-stage stage-wait"><div class="between-stage">${modeIcon('wait')}<span>${title} · until ${timeOnly(stage.planned_end)}${stop}</span></div>${sources}</li>`;
 }
 return `<li class="itinerary-stage stage ${mode} stage-${mode}"><div class="trip"><span class="stage-node">${modeIcon(mode)}</span><span class="stage-place">${esc(from)}</span><time class="stage-time" title="${esc(preciseClock(stage.planned_start))}">${timeOnly(stage.planned_start)}</time><div class="stage-mid"><strong>${title}</strong><p class="stage-subline">${esc(subline)}</p></div><span class="stage-dot"></span><span class="stage-place">${esc(to)}</span><time class="stage-time" title="${esc(preciseClock(stage.planned_end))}">${timeOnly(stage.planned_end)}</time></div>${sources}</li>`;
}
function scheduleComparisonHtml(route,index){
 if(!route.departure_suggestion)return '';
 const later=viewedJourney(index,'suggested');
 return `<details class="schedule-comparison" data-view="schedule-comparison-${index}"><summary>Compare schedules</summary><table><thead><tr><th></th><th>Original</th><th>Leave later</th></tr></thead><tbody>${[['Leave',timeWithSeconds(route.departure),timeWithSeconds(later.departure)],['Arrive',timeWithSeconds(route.arrival),timeWithSeconds(later.arrival)],['Travel',format(route.time),format(later.time)],['Wait for group',format(Math.max(0,session.window_start-route.arrival)),format(Math.max(0,session.window_start-later.arrival))]].map(row=>`<tr><th>${row[0]}</th><td>${row[1]}</td><td>${row[2]}</td></tr>`).join('')}</tbody></table></details>`;
}
function scheduleTabs(route,index,key,purpose='view',locked=false){
 const suggestion=route.departure_suggestion;locked=locked||(purpose==='tracking'&&(!canReport(index)||Boolean(sharedPlan&&(sharedPlan.stale||session?.id!==sharedPlan.published_session))));
 if(!suggestion)return `<p class="single-schedule">Original · leave <time title="${esc(preciseClock(route.departure))}">${timeOnly(route.departure)}</time>${locked?' · locked since start':''}</p>`;
 return `<div class="schedule-tabs" role="group" aria-label="${purpose==='view'?'View schedule':'Schedule to track'} for ${esc(route.name)}">${[['original','Original',route.departure],['suggested','Leave later',suggestion.departure]].map(([basis,text,departure])=>`<button type="button" class="schedule-tab ${purpose==='tracking'?'timing-choice':''}" data-index="${index}" ${purpose==='view'?'data-view-schedule':'data-basis'}="${basis}" aria-pressed="${key===basis}" ${locked?'disabled':''}><strong>${text}</strong><span title="${esc(preciseClock(departure))}">Leave ${timeOnly(departure)}</span></button>`).join('')}</div>`;
}
function bindTrackingChoices(s,root=$('results')){
 for(const button of root.querySelectorAll('.timing-choice'))button.onclick=async()=>{
  if(busy||button.disabled)return;busy=true;button.disabled=true;const i=Number(button.dataset.index),basis=button.dataset.basis;
  try{const updated=await api(`/api/sessions/${s.id}/progress`,{participant:i,action:'timing',basis});if(session?.id===s.id){session=updated;if(updated.shared)sharedPlan=updated.shared;renderResults();if(currentView==='track')drawRoute(selected??i,false);$('results').querySelector(`.timing-choice[data-index="${i}"][data-basis="${basis}"]`)?.focus({preventScroll:true});}}
  catch(error){showError(error);button.disabled=false;}finally{busy=false;updateSharedControls();}
 };
}
function trackingChoiceHtml(route,index,key){
 const p=route.progress,st=route.status,basis=st.tracking_basis==='suggested'?'suggested':'original',locked=p.started_at!=null||!canReport(index)||Boolean(sharedPlan&&(sharedPlan.stale||session?.id!==sharedPlan.published_session));
 return `<div class="journey-track-footer"><p class="small">Tracking ${locked?'uses':'will use'} <strong>${basis==='suggested'?'Leave later':'Original'}</strong>, leave ${timeOnly(st.tracking_departure)}.${locked?' Locked since start.':''}</p><div class="footer-actions"><button type="button" class="btn timing-choice" data-index="${index}" data-basis="${key}" ${locked||basis===key?'disabled':''}>${basis===key?'Chosen for tracking':locked?'Tracking locked':'Use schedule for tracking'}</button><button type="button" class="btn primary" data-open-track>Open Track</button></div></div>`;
}
function renderMeetResults(s){
 const open=$('results').dataset.session===s.id?[...$('results').querySelectorAll('details[open][data-view]')].map(item=>item.dataset.view):[];
 $('results').dataset.session=s.id;
 let body;
 if(meetDetail===null){
  const groupProgress=s.forecast_gathering===null?'Gathering estimate is uncertain until the needed manual reports arrive. This does not confirm a missed service.':`Latest estimated gathering: ${clock(s.forecast_gathering)}. ${s.meeting_still_fits?'The meeting still fits the shared window.':'The meeting no longer fits the shared window.'}`;
  body=`${meetingIntro(s)}${journeyListHtml(s)}<details class="group-progress" data-view="group-progress"><summary>Group progress</summary><p>${esc(groupProgress)}</p><p class="hint">The selected meeting time remains ${clock(s.window_start)}; projections do not reschedule it.</p></details>${comparisonHtml(s)}<details class="calculation-details" data-view="calculation"><summary>Calculation details</summary><p class="hint">Route calculation: walking ${s.walking_passes} full passes (${s.walking_updates.join(', ')} updates). ${s.diagnostics.map((item,index)=>`${esc(s.routes[index].name)}: ${item.nodes} event nodes, ${item.rides} rides, ${item.passes} full passes (${item.updates.join(', ')} updates).`).join(' ')} Saved journey ${esc(s.id)}.</p></details>`;
 }else{
  const index=meetDetail,route=s.routes[index],viewed=viewedJourney(index),key=viewed.scheduleKey;
  const suggestion=route.departure_suggestion;
  const scheduleSelect=scheduleTabs(route,index,key);
  const groupWait=Math.max(0,s.window_start-viewed.arrival);
  const routeSummary=`<div class="viewed-schedule" data-schedule="${key}"><p class="schedule-total"><strong>${format(viewed.time)}</strong><span>arrive ${timeOnly(viewed.arrival)}</span></p><p class="schedule-overview">Leave ${timeOnly(viewed.departure)}. ${groupWait?format(groupWait)+' wait for the group.':'No wait for the group.'} Together at ${timeOnly(s.window_start)}.</p></div>`;
  const stages=routeGroups(viewed.steps);
  const itinerary=stages.length?`<ol class="journey-itinerary">${stages.map((stage,stageIndex)=>itineraryStageHtml(viewed,stage,stageIndex,key)).join('')}</ol>`:'<p class="already-there">Already at the meeting place. No movement required.</p>';
  body=`<button type="button" id="journey-back" class="journey-back"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg><span>Back to journeys</span></button><div class="journey-detail-heading"><span class="journey-avatar" style="--person:${colors[index]}" aria-hidden="true">${esc((route.name||'?').slice(0,1).toUpperCase())}</span><div><h1>${esc(route.name)}’s journey</h1><p class="journey-origin">${esc(label(route.start))} <span aria-hidden="true">→</span> ${esc(label(s.destination))}</p></div></div>${scheduleSelect}${routeSummary}<h2 class="journey-section-title">Itinerary</h2>${itinerary}${scheduleComparisonHtml(route,index)}${locationDetailsHtml(routeNode(route.start))}${comparisonHtml(s)}`;
 }
 const savedScroll=$('results').querySelector('.meet-scroll')?.scrollTop||0;
 $('results').innerHTML=`<div class="meet-scroll">${planDirty?changedPlanNotice():''}${body}</div><div class="meet-actions">${meetDetail===null?'<button type="button" class="btn primary" data-open-track>Track this meeting</button>':trackingChoiceHtml(s.routes[meetDetail],meetDetail,viewedJourney(meetDetail).scheduleKey)}</div>`;
 $('results').querySelector('.meet-scroll').scrollTop=savedScroll;
 for(const item of $('results').querySelectorAll('details[data-view]'))item.open=open.includes(item.dataset.view);
 bindReviewPlan();if($('recalculate'))$('recalculate').onclick=()=>setView('plan');
 for(const button of $('results').querySelectorAll('[data-journey-index]'))button.onclick=()=>{
  meetDetail=Number(button.dataset.journeyIndex);selected=meetDetail;renderResults();drawRoute(selected);$('results').querySelector('.meet-scroll').scrollTop=0;$('journey-back')?.focus({preventScroll:true});
 };
 if($('journey-back'))$('journey-back').onclick=()=>{
  meetDetail=null;renderResults();drawRoute(selected??0);$('results').querySelector(`[data-journey-index="${selected??0}"]`)?.focus();
 };
 for(const b of $('results').querySelectorAll('[data-view-schedule]'))b.onclick=()=>{
  const i=Number(b.dataset.index),basis=b.dataset.viewSchedule;viewedSchedule[i]=basis;selected=i;renderResults();drawRoute(i);
  $('results').querySelector(`[data-view-schedule="${basis}"]`)?.focus({preventScroll:true});
 };
 for(const b of $('results').querySelectorAll('[data-open-track]'))b.onclick=()=>setView('track');
 bindTrackingChoices(s);
 renderNavigation();
}
function trackingJourney(index){
 const r=session.routes[index],p=r.progress,st=r.status||{},basis=st.tracking_basis==='suggested'?'suggested':'original';
 if(p.tracking_journey)return {...r,...p.tracking_journey,scheduleKey:basis};
 if(basis==='suggested'&&r.steps.every(step=>step.mode==='walk')){
  const departure=p.tracking_departure??st.tracking_departure??r.departure,shift=departure-r.departure;
  return {...r,departure,arrival:st.tracking_arrival??r.arrival+shift,steps:r.steps.map(step=>({...step,planned_start:step.planned_start+shift,planned_end:step.planned_end+shift})),scheduleKey:basis};
 }
 return {...r,scheduleKey:'original'};
}
function trackingAction(route,tracked){
 const p=route.progress,st=route.status,next=tracked.steps[p.completed],ride=next&&['bus','train'].includes(next.mode);
 if(st.state==='arrived')return null;
 if(p.started_at==null)return {action:'start',label:tracked.steps.length?'Start journey':'Report already at '+label(session.destination),instruction:tracked.steps.length?'Planned to leave '+timeOnly(st.tracking_departure):'No movement required. Confirm you are at the meeting point.'};
 if(!next)return null;
 if(ride&&p.boarded_step!==p.completed)return {action:'board',label:'Confirm boarding '+(next.line||next.mode),instruction:'Board '+next.mode+' '+(next.line||'')+' at '+label(next.origin)+'. Scheduled '+timeOnly(next.planned_start)+'.'};
 if(ride)return {action:'advance',label:'Confirm alighting at '+label(next.destination),instruction:'Alight from '+next.mode+' '+(next.line||'')+' at '+label(next.destination)+'.'};
 if(next.mode==='wait'){
  const following=tracked.steps[p.completed+1],boarding=following&&['bus','train'].includes(following.mode);
  return {action:'advance',label:boarding?'Confirm boarding '+(following.line||following.mode):'Confirm wait completed',instruction:boarding?'Completes this wait at '+label(next.origin)+' and reports boarding '+following.mode+' '+(following.line||'')+'.':'Confirm this scheduled wait at '+label(next.origin)+' is complete.'};
 }
 const dest=routeNode(next.destination),publicPoint=dest?.selectable||friendly[next.destination],instruction=next.quality==='derived'?(next.description.split('\n').filter(Boolean).join(' ')||'Follow this stored walking connection.'):'Confirm this estimated access checkpoint.';
 return {action:'advance',label:publicPoint?'Confirm arrival at '+label(next.destination):'Confirm this walking checkpoint',instruction};
}
function trackingStages(steps){
 const groups=routeGroups(steps),stages=[];let pending=[];
 for(const g of groups){
  if(g.mode==='wait'||(g.mode==='walk'&&g.seconds===0)){pending.push(g);continue;}
  const first=pending[0],waiting=pending.filter(s=>s.mode==='wait').reduce((sum,s)=>sum+s.seconds,0);
  stages.push({...g,firstIndex:first?.firstIndex??g.firstIndex,planned_start:first?.planned_start??g.planned_start,seconds:g.seconds+pending.reduce((sum,s)=>sum+s.seconds,0),waiting});pending=[];
 }
 if(pending.length){const last=stages.at(-1);if(last){last.lastIndex=pending.at(-1).lastIndex;last.planned_end=pending.at(-1).planned_end;last.seconds+=pending.reduce((sum,s)=>sum+s.seconds,0);}else if(pending.some(s=>s.seconds>0)){const first=pending[0],last=pending.at(-1);stages.push({...first,lastIndex:last.lastIndex,seconds:pending.reduce((sum,s)=>sum+s.seconds,0),planned_end:last.planned_end});}}
 return stages;
}
function stageAction(route,tracked,stages){
 if(route.stages&&route.progress.started_at!=null){const next=route.stages.find(s=>!s.completed);return next?{action:'stage',stage_id:next.id,label:'Confirm arrival at '+label(next.destination),main:true}:null;}
 const action=trackingAction(route,tracked);if(!action)return null;
 if(action.action==='start')return {...action,main:true};
 const next=tracked.steps[route.progress.completed],stage=stages.find(s=>route.progress.completed>=s.firstIndex&&route.progress.completed<=s.lastIndex);
 if(!stage)return {...action,main:false};
 if(action.action==='board'||(next.mode==='wait'&&action.label.startsWith('Confirm boarding')))return {...action,main:true};
 if(action.action==='advance'&&route.progress.completed===stage.lastIndex)return {...action,main:true,label:'Confirm arrival at '+label(stage.destination)};
 return {...action,main:false};
}
function trackingStagesHtml(stages,completed,started){
 return `<ol class="tracking-stages">${stages.map((s,i)=>{const done=completed>s.lastIndex,active=started&&completed>=s.firstIndex&&completed<=s.lastIndex,name=s.mode==='walk'?'Walk':s.mode==='wait'?'Wait':(s.mode==='bus'?'Bus':'Train')+' '+(s.line||'');return `<li class="tracking-stage ${done?'reported':active?'current':''}"><div><strong>${esc(name)}</strong><span>${format(s.seconds)}</span></div><p>${esc(label(s.origin))} → ${esc(label(s.destination))}</p><p class="small muted">${done?'Reported complete':active?'In progress':'Planned'}${s.waiting?' · Includes '+format(s.waiting)+' departure waiting':''}${s.estimated?' · Estimated access':''}</p></li>`}).join('')}</ol>`;
}
function reportHistoryHtml(route,tracked){
 const p=route.progress,st=route.status,rows=[];
 if(p.started_at!=null)rows.push(['Journey start reported',p.started_at]);
 if(p.boarded_at!=null)rows.push(['Most recent boarding report',p.boarded_at]);
 if(p.reported_at!=null&&p.reported_at!==p.started_at)rows.push(['Latest progress report',p.reported_at]);
 if(st.forecast_kind==='actual'&&st.forecast_arrival!=null)rows.push(['Arrival reported',st.forecast_arrival]);
 if(route.report_events?.length)return `<section class="report-history"><h3>Report history</h3><ol>${route.report_events.map(event=>`<li>${esc(event.action==='stage'?'Stage endpoint reported':event.action.startsWith('timing:')?'Schedule selected':event.action==='advance'?'Original checkpoint report':event.action==='board'?'Boarding report':'Journey start report')} · ${preciseClock(event.reported_at)}${event.action==='stage'?' · covers the remaining stored stage range':' · original completed-step position '+event.completed}</li>`).join('')}</ol>${(route.stage_reports||[]).map(event=>`<p class="small">Stage ${event.stage_index+1}: stored steps ${event.first_step+1}–${event.last_step+1}, one endpoint report at ${preciseClock(event.reported_at)}.</p>`).join('')}<p class="small muted">These are recorded events. Covered internal steps do not imply separate reports or timestamps.</p></section>`;
 return `<section class="report-history"><h3>Report history</h3>${rows.length?`<dl>${rows.map(([name,time])=>`<div><dt>${name}</dt><dd>${preciseClock(time)}</dd></div>`).join('')}</dl>`:'<p>No reports yet.</p>'}${(route.stage_reports||[]).map(event=>`<p class="small">Stage ${event.stage_index+1} endpoint reported ${preciseClock(event.reported_at)} · covered stored steps ${event.first_step+1}–${event.last_step+1}.</p>`).join('')}<p class="small muted">${route.progress.completed} of ${tracked.steps.length} internal steps covered; coverage is not a count of individual reports. Only the start, latest progress/boarding and arrival timestamps supplied by this saved plan are available here; a full event timeline is not exposed.</p></section>`;
}
function trackingDetailsHtml(route,tracked,index){
 return `<div class="tracking-details"><h3>Underlying reports and sources</h3><p class="small">Planned leave ${preciseClock(route.status.tracking_departure)} · planned arrival ${preciseClock(route.status.tracking_arrival)} · ${distance(tracked)}</p><ol class="tracking-steps">${tracked.steps.map((step,j)=>`<li class="${j<route.progress.completed?'reported':''} ${j===route.progress.completed?'current':''}"><strong>Checkpoint ${j+1}: ${esc(shortInstruction(step))}</strong><p>${esc(conciseInstructions(step.description))}</p><span class="step-meta">${preciseClock(step.planned_start)} → ${preciseClock(step.planned_end)} · ${format(step.seconds)}${optInAccess(step)?' · Estimated access':''}<br>Source: ${esc(step.source)} · ${esc(step.quality)}${step.service?' · calendar '+esc(step.service):''} · record ${esc(step.id)}${step.event_id?' · event '+esc(step.event_id):''}</span>${step.evidence?`<p class="small muted">${esc(step.evidence)}</p>`:''}</li>`).join('')||'<li>No travel checkpoints.</li>'}</ol>${route.status.projected_arrival==null?'':`<p class="small muted">Last dated projection: ${preciseClock(route.status.projected_arrival)}${route.status.estimate_as_of==null?'':' · report basis '+preciseClock(route.status.estimate_as_of)}.</p>`}</div>`;
}
function trackingCardHtml(r,i){
  const p=r.progress,st=r.status,t=trackingJourney(i),stages=r.stages?r.stages.map(g=>({...g,firstIndex:g.first,lastIndex:g.last})):trackingStages(t.steps),done=stages.filter(stage=>p.completed>stage.lastIndex).length,total=stages.length,started=p.started_at!=null,complete=st.state==='arrived',basis=st.tracking_basis==='suggested'?'suggested':'original',action=canReport(i)?stageAction(r,t,stages):null;
  const actual=st.forecast_kind==='actual',estimated=started&&st.forecast_arrival!=null&&!actual&&st.forecast_kind!=='uncertain',arrival=actual?st.forecast_arrival:estimated?st.forecast_arrival:!started?st.tracking_arrival:null,arrivalLabel=actual?'reported arrival':estimated?'estimated arrival':!started?'planned arrival':'arrival uncertain';
  const state=complete?'Arrived':started?'In progress':'Not started',fraction=total?done/total:complete?1:0;
  return `<article class="tracking-card ${selected===i?'selected':''}" data-participant="${i}" style="--person:${colors[i]}"><div class="tracking-card-head"><button class="tracking-person" type="button" data-track-person="${i}" aria-label="Show ${esc(r.name)}’s tracked route"><span class="journey-avatar" style="--person:${colors[i]}">${esc(r.name.slice(0,1).toUpperCase())}</span><span><strong>${esc(r.name)}</strong><span class="tracking-state"><i class="status-dot ${complete?'arrived':started?'started':''}"></i>${state}</span></span></button><div class="tracking-arrival"><strong title="${arrival==null?'Arrival uncertain':esc(preciseClock(arrival))}">${arrival==null?'—':timeOnly(arrival)}</strong><span>${arrivalLabel}</span></div></div>
  ${total?`<div class="report-progress" role="progressbar" aria-label="Journey stages completed for ${esc(r.name)}" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${done}" aria-valuetext="${done} of ${total} stages reported complete"><span style="width:${fraction*100}%"></span></div><p class="checkpoint-count">${done} of ${total} stages complete</p>`:`<p class="checkpoint-count">${complete?'Arrival reported.':'Already at destination; arrival not reported.'}</p>`}

  ${!complete&&st.uncertainty_reason?`<p class="tracking-uncertainty" role="status">${reasons[st.uncertainty_reason]||'Arrival is uncertain from the available reports.'}</p>`:''}
  ${!started?`<p class="tracking-departure">Planned to leave ${timeOnly(st.tracking_departure)}</p><div class="tracking-schedule"><span class="form-group-label">Schedule to track</span>${scheduleTabs(r,i,basis,'tracking')}</div>`:`<p class="small muted">Tracking ${basis==='suggested'?'Leave later':'Original'} · locked since start.</p>`}
  ${trackingStagesHtml(stages,p.completed,started)}
  ${action?.main?`<button type="button" class="btn primary progress" data-index="${i}" data-action="${action.action}" ${sharedPlan&&(sharedPlan.stale||session?.id!==sharedPlan.published_session)?'disabled':''} data-stage-id="${action.stage_id||''}">${esc(action.label)}</button>`:action?`<p class="small muted stage-report-note">This stage needs individual checkpoint reports before it can count as complete.</p><button type="button" class="btn" data-open-reports="${i}">Review required reports</button>`:''}
  <details class="tracking-technical" data-view="technical-${i}"><summary>Technical details</summary><p class="small muted">Stages summarize the itinerary. Internal reports below retain the original checkpoint order. Stage confirmations record one genuine endpoint report covering the stored step range; intermediate timestamps are not invented. Original checkpoint history remains unchanged.</p>
  ${action&&!action.main?`<div class="atomic-report"><strong>Next internal report: ${p.completed+1} of ${t.steps.length}</strong><p>${esc(conciseInstructions(action.instruction))}</p><button type="button" class="btn progress" data-index="${i}" data-action="${action.action}" ${sharedPlan&&(sharedPlan.stale||session?.id!==sharedPlan.published_session)?'disabled':''} data-stage-id="${action.stage_id||''}">${esc(action.label)}</button></div>`:''}
  ${trackingDetailsHtml(r,t,i)}${reportHistoryHtml(r,t)}</details></article>`;

}
function renderTrackResults(s){
 const same=$('results').dataset.session===s.id,open=same?[...$('results').querySelectorAll('details[open][data-view]')].map(d=>d.dataset.view):[],scroll=same?$('results').scrollTop:0;
 $('results').dataset.session=s.id;const arrived=s.routes.filter(r=>r.status.state==='arrived').length;
 const reasons={start_unreported:'Start not reported; current arrival is uncertain.',boarding_unreported:'Boarding not reported. A missed service is not confirmed.',connection_uncertain:'The last report does not confirm this connection.',stale_report:'Report is over five minutes old; current arrival is uncertain.',checkpoint_unreported:'The next checkpoint is overdue; please update the report.'};
 $('results').innerHTML=`<h1>Track</h1><div class="tracking-meeting"><div><strong>${esc(s.meeting_name||label(s.destination))}</strong>${s.meeting_name?`<span>${esc(label(s.destination))}</span>`:''}<span>${new Date(s.window_start*1000).toLocaleDateString([],{weekday:'short',day:'numeric',month:'short'})} · together at ${timeOnly(s.window_start)}</span></div><strong>${arrived} of ${s.routes.length} arrived</strong></div>${s.earlier_data?'<p class="historical-track-note small">Saved plan using earlier data. Original schedules and reports are retained.</p>':''}<div class="tracking-cards">${s.routes.map(trackingCardHtml).join('')}</div><details class="reporting-help" data-view="reporting-help"><summary>About reporting and estimates</summary><p>Progress changes only when someone reports. The bar counts fully reported journey stages, not distance or movement. A stage is complete only after all its underlying checkpoints have been reported. Stage confirmations report the stored stage endpoint once. Legacy partial stages retain their original individual reports; the remaining stage is completed only by an explicit endpoint report. There is no GPS or live vehicle tracking. Completing a wait before a ride also reports boarding through the existing reporting action.</p><p>Times labelled planned come from the chosen schedule. Estimates depend on manual reports; stale or missing reports do not confirm a missed service. A reported actual arrival stays fixed. The meeting place and time stay unchanged.</p></details>`;
 for(const d of $('results').querySelectorAll('details[data-view]')){if(open.includes(d.dataset.view)){d.dataset.restoredOpen='true';d.open=true;}}$('results').scrollTop=scroll;
 bindTrackCards($('results'),s);
 renderNavigation();
}
function bindTrackCards(root,s){
 bindTrackingChoices(s,root);
 for(const details of root.querySelectorAll('.tracking-technical'))details.addEventListener('toggle',async()=>{if(!details.isConnected)return;if(!details.open){delete details.dataset.historyLoaded;return;}if(details.dataset.restoredOpen){delete details.dataset.restoredOpen;return;}if(details.dataset.historyLoaded)return;details.dataset.historyLoaded='true';const i=Number(details.closest('[data-participant]').dataset.participant);try{const updated=await api('/api/sessions/'+s.id);if(session?.id===s.id){session.routes[i].report_events=updated.routes[i].report_events;session.routes[i].stage_reports=updated.routes[i].stage_reports;details.querySelector('.report-history').outerHTML=reportHistoryHtml(session.routes[i],trackingJourney(i));}}catch(e){details.dataset.historyLoaded='';showError(e)}});
 for(const b of root.querySelectorAll('[data-open-reports]'))b.onclick=()=>{const details=$('results').querySelector(`[data-view="technical-${b.dataset.openReports}"]`);details.open=true;details.querySelector('.progress')?.focus();};
 for(const b of root.querySelectorAll('[data-track-person]'))b.onclick=()=>{selected=Number(b.dataset.trackPerson);renderResults();drawRoute(selected);$('results').querySelector(`[data-track-person="${selected}"]`)?.focus({preventScroll:true});};
 for(const b of root.querySelectorAll('.progress'))b.onclick=async()=>{
  if(busy)return;busy=true;b.disabled=true;const i=Number(b.dataset.index);
  try{const updated=await api(`/api/sessions/${s.id}/progress`,{participant:i,action:b.dataset.action,...(b.dataset.stageId?{stage_id:b.dataset.stageId}:{})});if(session?.id===s.id){session=updated;if(updated.shared)sharedPlan=updated.shared;updateSharedControls();renderResults();const next=$('results').querySelector(`.progress[data-index="${i}"]`),details=next?.closest('details');if(next&&(!details||details.open))next.focus({preventScroll:true});else $('results').querySelector(`[data-open-reports="${i}"]`)?.focus();}}
  catch(e){sharedError(e);b.disabled=false;}finally{busy=false;updateSharedControls();}
 };
}
function renderResults(){if(currentView==='meet'&&requestError){renderRequestError(requestError);return;}if(currentView==='meet'&&lastFailure){renderFailure(lastFailure);return;}const s=session;if(!s)return;if(currentView==='meet')renderMeetResults(s);else if(currentView==='track')renderTrackResults(s);}

async function calculate(){
 if(sharedPlan){if(busy)return;busy=true;updateSharedControls();$('working').textContent='Calculating shared meeting…';try{await calculateShared()}catch(e){sharedError(e)}finally{busy=false;$('working').textContent='';updateSharedControls()}return;}
 const pending=$('people').querySelector('.availability-editor[data-dirty="true"]');
 if(pending){setView('plan');openPerson(pending.closest('.person'));pending.querySelector('.availability-error').textContent='Apply or cancel these availability edits before calculating.';pending.querySelector('.availability-apply').focus();return;}
 if(busy)return;let submitted=false;busy=true;$('calculate').disabled=true;$('form').setAttribute('aria-busy','true');$('error').hidden=true;$('working').textContent='Computing walking and timetable event matrices…';
 try{
  const participants=[...$('people').children].map((p,i)=>({name:personName(p,i),start:p.querySelector('.start').value,departure:new Date(p.querySelector('.depart').value).getTime()/1000,until:new Date(p.querySelector('.until').value).getTime()/1000,modes:['walk',...(p.querySelector('.bus').checked?['bus']:[]),...(p.querySelector('.train').checked?['train']:[])]}));
  let invalid=false;
  [...$('people').children].forEach((el,i)=>{const p=participants[i],message=!p.name?'Enter a name.':!node(p.start)?.selectable?'Choose a current public starting place; saved locations are not remapped automatically.':!Number.isFinite(p.departure)||!Number.isFinite(p.until)?'Enter valid dates and times.':p.until<p.departure?'Available until must be on or after departure.':'';const feedback=el.querySelector('.field-error');feedback.textContent=message;feedback.hidden=!message;if(message)invalid=true;updatePersonSummary(el,i);});
  if(invalid){const first=[...$('people').children].find(el=>!el.querySelector('.field-error').hidden);openPerson(first);first.scrollIntoView({block:'nearest'});throw new Error('Check the highlighted participant fields.');}
  const request={meeting_name:$('meeting-name').value.trim(),participants,duration:Number($('duration').value)*60,horizon_hours:Number($('horizon').value),objective:$('objective').value,allow_unverified:$('estimates').checked,boarding:{bus:Number($('bus-buffer').value)*60,train:Number($('train-buffer').value)*60},candidates:[...$('candidates').querySelectorAll('input:checked')].map(el=>el.value)};
  const version=inputVersion;submitted=true;const result=await api('/api/meetings',request);
  if(version!==inputVersion){$('working').textContent='Inputs changed during calculation. Calculate again for the current group.';return;}
  hasCalculation=true;requestError=null;lastFailure=null;viewedSchedule={};
  if(!result.feasible){lastFailure=result;meetDetail=null;if(!session){routeLayer.clearLayers();meetingLayer.clearLayers();drawPeople();}renderFailure(result);}
  else{session=result;planDirty=false;meetDetail=null;selected=Math.max(0,result.routes.findIndex(r=>r.steps.some(s=>s.geometry?.length))); localStorage.setItem(guestStorageKey('session'),result.id);localStorage.setItem(guestStorageKey('form'),JSON.stringify(request));drawRoute(selected);await refreshSavedMeetings();}
  $('working').textContent='';setView('meet');
 }catch(e){if(submitted&&guest){requestError=e;lastFailure=null;hasCalculation=true;setView('meet');$('working').textContent='';}else if(guest){showError(e);$('working').textContent='Please check the highlighted problem.';}}finally{busy=false;$('form').removeAttribute('aria-busy');$('calculate').disabled=false;updateSharedControls();}
}
function setPeople(request){$('meeting-name').value=request.meeting_name||'';locationRequest++;locationLayer?.clearLayers();$('people').replaceChildren();for(const p of request.participants){addPerson(p.start,false);const el=$('people').lastElementChild;el.querySelector('.name').value=p.name;el.querySelector('.depart').value=local(new Date(p.departure*1000));el.querySelector('.until').value=local(new Date(p.until*1000));el.querySelector('.bus').checked=p.modes.includes('bus');el.querySelector('.train').checked=p.modes.includes('train');}$('estimates').checked=request.allow_unverified??true;$('duration').value=request.duration/60;$('objective').value=request.objective??'earliest';explainObjective();$('horizon').value=request.horizon_hours;$('bus-buffer').value=(request.boarding?.bus??60)/60;$('train-buffer').value=(request.boarding?.train??120)/60;for(const el of $('candidates').querySelectorAll('input'))el.checked=request.candidates?request.candidates.includes(el.value):el.value!=='room212';recount();drawPeople();}
function example(){
 const depart=new Date(net.default_date+'T09:00:00+01:00').getTime()/1000;
 setPeople({participants:[['Room 212','room212'],['Belfort','belfort_entrance'],['Campus library','library_path']].map(([name,start])=>({name,start,departure:depart,until:depart+10800,modes:['walk','bus','train']})),allow_unverified:true,duration:600,objective:'earliest',horizon_hours:3});
 $('map-note').textContent='Complete example: 26 October 2026, 09:00 Paris. Access assumptions enabled explicitly for this scenario.';calculate();
}
function renderMatrixDetail(){
 if(!matrix)return;const x=matrix.ids.indexOf($('matrix-origin').value),z=matrix.ids.indexOf($('matrix-destination').value);if(x<0||z<0)return;
 const describe=c=>c.time===null?'Unreachable':`${matrixNumber(c.time)} seconds / ${c.distance===null?'distance unknown':matrixNumber(c.distance)+' metres'}`;
 const selected=matrix[$('matrix-stage').value][x][z],byId=new Map(matrix.direct_edges.map(e=>[e.id,e]));
 let accessCounted=false;const ordered=selected.edges.map((id,i)=>{const e=byId.get(id),seconds=e.shared_access_allowance&&accessCounted?0:e.seconds;if(e.shared_access_allowance)accessCounted=true;return `${i+1}. ${currentLabel(e.origin)} → ${currentLabel(e.destination)} · ${seconds} s${e.shared_access_allowance?' (shared transfer allowance; subsequent interfaces add no extra time)':''} · ${e.quality}\n${e.description}`;}).join('\n');
 $('matrix-detail').textContent=`Walking only · opt-in access ${matrix.allow_unverified?'included':'excluded'}\n${matrix.accounting||'No shared access allowance in this inspection.'}\n${currentLabel(matrix.ids[x])} → ${currentLabel(matrix.ids[z])}\nInitial adjacency: ${describe(matrix.initial[x][z])}\nCompleted route: ${describe(matrix.completed[x][z])}\n\nSelected stage: ${$('matrix-stage').value}\n${selected.time===null?'Unreachable':ordered||'Identity: already here.'}\n\nConcatenated instructions:\n${selected.description||'No movement instructions.'}\nEdges: ${selected.edges.join(', ')}`;
}
function renderMatrix(){
 if(!matrix)return;const cells=matrix[$('matrix-stage').value];$('matrix').innerHTML='<table><thead><tr><th>From / to</th>'+matrix.ids.map(id=>`<th>${esc(currentLabel(id))}</th>`).join('')+'</tr></thead><tbody>'+cells.map((row,x)=>`<tr><th>${esc(currentLabel(matrix.ids[x]))}</th>${row.map((c,z)=>`<td><button type="button" data-x="${x}" data-z="${z}">${c.time===null?'∞':matrixNumber(c.time)+' s / '+(c.distance===null?'unknown m':matrixNumber(c.distance)+' m')}</button></td>`).join('')}</tr>`).join('')+'</tbody></table>';
 for(const b of $('matrix').querySelectorAll('button'))b.onclick=()=>{$('matrix-origin').value=matrix.ids[Number(b.dataset.x)];$('matrix-destination').value=matrix.ids[Number(b.dataset.z)];renderMatrixDetail();};
 renderMatrixDetail();
}
let matrixVersion=0;
async function loadMatrix(){
 const version=++matrixVersion,allow=$('matrix-estimates').checked;
 try{const result=await api('/api/matrix?allow_unverified='+allow);if(version!==matrixVersion)return;matrix=result;
  const from=$('matrix-origin').value,to=$('matrix-destination').value;
  const options=matrix.ids.map(id=>`<option value="${esc(id)}">${esc(currentLabel(id))}</option>`).join('');$('matrix-origin').innerHTML=options;$('matrix-destination').innerHTML=options;
  $('matrix-origin').value=matrix.ids.includes(from)?from:'c_path';$('matrix-destination').value=matrix.ids.includes(to)?to:'library_path';
  $('matrix-info').textContent=`Walking only · opt-in access ${allow?'included':'excluded'} · ${matrix.direct_edges.length} directed connections. ${matrix.passes} complete passes; updates ${matrix.updates.join(', ')}. Final 0 = fixed point. Unknown distance is not zero.`;
  $('matrix-edges').innerHTML='<table><thead><tr><th>From → to</th><th>Time</th><th>Distance</th><th>Evidence</th></tr></thead><tbody>'+matrix.direct_edges.map(e=>`<tr><td>${esc(currentLabel(e.origin))} → ${esc(currentLabel(e.destination))}</td><td>${e.seconds} s</td><td>${e.metres===null?'Unknown':e.metres+' m'}</td><td>${esc(e.quality)} · ${esc(e.source)}</td></tr>`).join('')+'</tbody></table>';
  renderMatrix();
 }catch(e){showError(e);}
}
function freshPlanner(){
 resetShared();session=null;hasCalculation=false;planDirty=false;lastFailure=null;requestError=null;$('meeting-name').value='';viewedSchedule={};meetDetail=null;selected=null;locationRequest++;routeLayer?.clearLayers();meetingLayer?.clearLayers();locationLayer?.clearLayers();
 $('people').replaceChildren();addPerson(undefined,false);if(guest){const first=$('people').firstElementChild;first.querySelector('.name').value=guest.display_name;updatePersonSummary(first,0)}$('objective').value='earliest';$('duration').value=10;$('horizon').value=3;$('estimates').checked=true;$('bus-buffer').value=1;$('train-buffer').value=2;currentView='plan';renderNavigation();
 $('map-note').textContent='Numbered markers show your group’s selected starting places. Other markers are network locations.';
 for(const el of $('candidates').querySelectorAll('input'))el.checked=el.value!=='room212';
 updateCandidateCount();
 $('error').hidden=true;$('results').dataset.session='';$('results').innerHTML='<p class="eyebrow">NEW MEETING</p><h2>Where will you come together?</h2><p>Choose your starting places and current availability, then calculate a new meeting.</p>';
 $('working').textContent='';explainObjective();drawPeople();campus();setView('plan');planningMapContext();openPerson($('people').firstElementChild);persistDraft();
}
async function refreshSavedMeetings(){
 const result=await api('/api/sessions');savedMeetings=result.meetings;const sharedSaved=await api('/api/shared');
 $('saved-empty').hidden=Boolean(result.meetings.length);
 $('saved-list').innerHTML=result.meetings.map(s=>`<article class="saved-card">
  <div><p class="eyebrow">${s.objective==='minimax'?'SHORTEST LONGEST JOURNEY':'EARLIEST GATHERING'}</p><h2>${esc(s.meeting_name||placeName({id:s.destination,label:s.label}))}</h2>${s.meeting_name?`<p>${esc(placeName({id:s.destination,label:s.label}))}</p>`:''}
  <p>Planned ${esc(clock(s.window_start))}</p><p class="small muted">Saved ${esc(clock(new Date(s.created_at.replace(' ','T')+'Z').getTime()/1000))}</p>
  <p class="small muted">Resume to review the original snapshot, schedule suggestions and any recorded progress.</p></div>
  <div class="row"><button type="button" class="btn primary" data-resume-id="${esc(s.id)}">Resume</button>${s.shared_meeting?'<span class="small muted">Shared result snapshot</span>':`<button type="button" class="btn delete" data-delete-id="${esc(s.id)}">Delete</button>`}</div>
 </article>`).join('');
 $('saved-empty').hidden=Boolean(result.meetings.length||sharedSaved.meetings.length);
 $('saved-list').insertAdjacentHTML('afterbegin',sharedSaved.meetings.map(m=>`<article class="saved-card"><h2>${esc(m.meeting_name||'Shared meeting')}</h2><p>${m.role==='organiser'?'Organiser':'Participant'} · ${m.locked?'Tracking active':m.stale?'Recalculation needed':m.published_session?'Published':'Shared draft'}</p><button class="btn primary" type="button" data-open-shared="${m.id}">Open shared meeting</button>${m.role==='organiser'?`<button class="btn" type="button" data-delete-shared="${m.id}" data-version="${m.version}">Delete shared meeting</button>`:''}</article>`).join(''));
}
async function deleteSavedMeeting(selectedId){
 if(busy)return;const id=selectedId;if(!id)return;
 const saved=savedMeetings.find(meeting=>meeting.id===id),label=saved?placeName({id:saved.destination,label:saved.label}):'this saved meeting';
 if(!window.confirm(`Delete ${label}?\nThis permanently removes this saved meeting and its recorded progress. Other saved meetings are unchanged.`))return;
 busy=true;$('saved-list').querySelectorAll('button').forEach(button=>button.disabled=true);$('calculate').disabled=true;
 try{
  const result=await api('/api/sessions/'+encodeURIComponent(id),undefined,'DELETE');
  if(result.deleted!==true||result.id!==id)throw new Error('The server did not confirm deletion of the selected saved meeting.');
  if(localStorage.getItem(guestStorageKey('session'))===id)localStorage.removeItem(guestStorageKey('session'));
  if(session?.id===id){
   session=null;hasCalculation=false;selected=null;routeLayer?.clearLayers();meetingLayer?.clearLayers();$('results').dataset.session='';
   $('results').innerHTML='<p class="eyebrow">SAVED MEETING REMOVED</p><h2>Ready to calculate a new meeting</h2><p>Your planner inputs remain available. Calculate again to create and save a new meeting.</p>';
  }
  await refreshSavedMeetings();renderNavigation();
  $('working').textContent='The selected saved meeting and its recorded progress were deleted. Other saved meetings are unchanged.';
 }catch(e){showError(e);}finally{busy=false;$('saved-list').querySelectorAll('button').forEach(button=>button.disabled=false);$('calculate').disabled=false;updateSharedControls();}
}
async function resumeSavedMeeting(selectedId){
 if(busy)return;const id=selectedId;if(!id)return;
 const version=inputVersion;busy=true;$('saved-list').querySelectorAll('button').forEach(button=>button.disabled=true);$('calculate').disabled=true;
 try{
  const restored=await api('/api/sessions/'+encodeURIComponent(id));
  if(version!==inputVersion)throw new Error('The planner changed while loading. Click Resume again if you want to replace it with this saved meeting.');
  const request=restored.saved_request;if(!request)throw new Error('This saved meeting has no restorable request. Its stored record has not been changed.');
  session=null;resetShared();viewedSchedule={};meetDetail=null;setPeople({...request,candidates:request.candidates??restored.comparison?.map(c=>c.destination),objective:request.objective??restored.objective,duration:request.duration??restored.duration??600,horizon_hours:request.horizon_hours??3,allow_unverified:request.allow_unverified??restored.allow_unverified??false,boarding:request.boarding??restored.boarding});session=restored;if(restored.shared){sharedPlan=restored.shared;updateSharedControls();}planDirty=false;lastFailure=null;requestError=null;hasCalculation=true;selected=Math.max(0,restored.routes.findIndex(r=>r.steps.some(s=>s.geometry?.length))); 
  if(restored.earlier_data){
   const changed=id=>{const old=restored.node_snapshots?.[id],current=node(id);return !old||!current||JSON.stringify(old.coord)!==JSON.stringify(current.coord);};
   [...$('people').children].forEach((el,i)=>{if(changed(request.participants[i].start)){el.querySelector('.start').value='';const feedback=el.querySelector('.field-error');feedback.textContent='Review this saved starting place and select its current public location before recalculating.';feedback.hidden=false;}});
   for(const checkbox of $('candidates').querySelectorAll('input:checked'))if(changed(checkbox.value))checkbox.checked=false;
  }
  if(localStorage.getItem(guestStorageKey('session'))!==id)localStorage.setItem(guestStorageKey('form'),JSON.stringify(request));
  localStorage.setItem(guestStorageKey('session'),id);drawRoute(selected);$('error').hidden=true;$('working').textContent='';setView('meet');
 }catch(e){showError(e);}finally{busy=false;$('saved-list').querySelectorAll('button').forEach(button=>button.disabled=false);$('calculate').disabled=false;updateSharedControls();}
}
async function start(){
 try{
  net=await api('/api/network');
  const zone=Intl.DateTimeFormat().resolvedOptions().timeZone;$('planner-timezone').textContent='Add people, starting places and availability.';$('timezone-note').textContent=`Input times use this device’s timezone (${zone}). Transport timetables use Europe/Paris.`;
  const candidateGroups=['Campus','Montbéliard centre','Belfort'];
  const candidateRegion=n=>n.id==='belfort_entrance'?'Belfort':['mont_station_access','place_saint_martin','pres_la_rose'].includes(n.id)?'Montbéliard centre':'Campus';
  const availableCandidates=net.nodes.filter(n=>n.meeting_allowed&&!n.retired);
  $('candidates').innerHTML=candidateGroups.map(region=>{const places=availableCandidates.filter(n=>candidateRegion(n)===region);return places.length?`<section class="candidate-region" aria-label="${region}"><h3>${region}</h3>${places.map(n=>`<label><input type="checkbox" value="${esc(n.id)}" ${n.id!=='room212'?'checked':''}><span>${esc(placeName(n))}${n.id==='room212'?'<small>I confirm the classroom is free. Not checked automatically.</small>':''}</span></label>`).join('')}</section>`:'';}).join('');
  $('stats').innerHTML=[[net.nodes.filter(n=>n.selectable).length,'starting places'],[net.scheduled_trips,'scheduled corridor trips'],[3,'travel modes']].map(([v,t])=>`<div><strong>${v}</strong><small>${t}</small></div>`).join('');
  $('source-list').innerHTML=net.sources.map(s=>`<div class="source"><strong>${esc(s.title)}</strong><p>${esc(s.supports)}</p>${s.url?`<a href="${esc(s.url)}" target="_blank" rel="noopener">View source ↗</a>`:'User supplied / scenario assumption'} · reviewed ${esc(s.reviewed)}</div>`).join('');$('missing').innerHTML=net.missing.map(s=>`<li>${esc(s)}</li>`).join('');
  if(!map)initMap();updateCandidateCount();freshPlanner();await refreshSavedMeetings();
 }catch(e){showError(e);}
}
$('add').onclick=()=>addPerson();$('campus-view').onclick=campus;$('region-view').onclick=region;$('fresh-plan').onclick=freshPlanner;
$('form').addEventListener('input',e=>{if(!e.target.closest('.availability-editor'))inputsChanged();});$('form').addEventListener('change',e=>{if(e.target.closest('.availability-editor'))return;inputsChanged();if(e.target.classList.contains('start'))fitStarts();});
$('starts-view').onclick=fitStarts;
$('objective').onchange=explainObjective;
$('form').onsubmit=e=>{e.preventDefault();calculate();};
$('matrix-load').onclick=loadMatrix;$('matrix-stage').onchange=renderMatrix;
$('matrix-origin').onchange=renderMatrixDetail;$('matrix-destination').onchange=renderMatrixDetail;
$('matrix-estimates').onchange=()=>{if(matrix)loadMatrix();};
$('bar').addEventListener('click',event=>{const button=event.target.closest('[data-view]');if(button&&!button.disabled)setView(button.dataset.view);});
$('rail').addEventListener('click',event=>{const button=event.target.closest('[data-nav]');if(button)setView(button.dataset.nav);});
$('rail-toggle').onclick=()=>{if(matchMedia('(max-width:760px)').matches){$('shell').classList.remove('drawer');renderNavigation();$('menuBtn').focus();}else{railExpanded=!railExpanded;renderNavigation();}};
$('menuBtn').onclick=()=>{$('shell').classList.toggle('drawer');renderNavigation();};
$('scrim').onclick=()=>{$('shell').classList.remove('drawer');renderNavigation();};
$('swList').onclick=()=>{mobileMap=false;renderNavigation();if(map)requestAnimationFrame(()=>map.invalidateSize());};
$('swMap').onclick=()=>{mobileMap=true;renderNavigation();if(map)requestAnimationFrame(()=>{map.invalidateSize();if(session)drawRoute(selected??0)});};
$('saved-list').addEventListener('click',event=>{
 const shared=event.target.closest('[data-open-shared]'),delShared=event.target.closest('[data-delete-shared]');if(shared){openShared(shared.dataset.openShared).catch(sharedError);return;}if(delShared){if(confirm('Delete this shared meeting and its reports?'))api('/api/shared/'+delShared.dataset.deleteShared+'/delete',{version:Number(delShared.dataset.version)}).then(()=>{if(sharedPlan?.id===delShared.dataset.deleteShared)freshPlanner();return refreshSavedMeetings()}).catch(sharedError);return;}
 const resume=event.target.closest('[data-resume-id]'),remove=event.target.closest('[data-delete-id]');
 if(resume)resumeSavedMeeting(resume.dataset.resumeId);
 if(remove)deleteSavedMeeting(remove.dataset.deleteId);
});
setInterval(collaborationTick,15000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')collaborationTick()});

let guest=null,plannerInitialized=false,restoringDraft=false;
const guestStorageKey=kind=>'campus-meet-'+kind+':'+guest.id;
function persistDraft(){
 if(!guest||!plannerInitialized||restoringDraft)return;
 try{
  const people=[...$('people').children].map(el=>({name:el.querySelector('.name').value,start:el.querySelector('.start').value,departure:el.querySelector('.depart').value,until:el.querySelector('.until').value,bus:el.querySelector('.bus').checked,train:el.querySelector('.train').checked,expanded:!el.querySelector('.person-editor').hidden,availability:Object.fromEntries([...el.querySelectorAll('[data-availability]')].map(e=>[e.dataset.availability,e.value])),endDateOpen:!el.querySelector('.end-date-field').hidden}));
  const settings=Object.fromEntries(['duration','horizon','objective','bus-buffer','train-buffer'].map(id=>[id,$(id).value]));
  localStorage.setItem(guestStorageKey('draft'),JSON.stringify({version:1,meeting_name:$('meeting-name').value,people,settings,shared_id:sharedPlan?.id,shared_personal_dirty:sharedLocalDirty||Boolean($('people').querySelector('.availability-editor[data-dirty="true"]')),shared_options_dirty:sharedOptionsDirty||Boolean(sharedPlan&&$('people').children.length>sharedPlan.members.length),estimates:$('estimates').checked,candidates:[...$('candidates').querySelectorAll('input:checked')].map(e=>e.value)}));
 }catch(e){/* An unavailable browser store must not prevent planning. */}
}
function restoreDraft(){
 let draft;try{draft=JSON.parse(localStorage.getItem(guestStorageKey('draft')))}catch(e){return false}
 if(draft?.version!==1||!Array.isArray(draft.people)||draft.people.length<1||draft.people.length>8)return false;
 restoringDraft=true;
 try{
  $('meeting-name').value=draft.meeting_name||'';$('people').replaceChildren();for(const p of draft.people){addPerson(p.start,false);const el=$('people').lastElementChild;el.querySelector('.name').value=p.name??'';el.querySelector('.depart').value=p.departure??'';el.querySelector('.until').value=p.until??'';el.querySelector('.bus').checked=p.bus;el.querySelector('.train').checked=p.train;syncAvailability(el);for(const [key,value]of Object.entries(p.availability||{})){if(!['date','from','to','endDate'].includes(key))continue;const input=el.querySelector(`[data-availability="${key}"]`);if(input)input.value=value;}el.querySelector('.end-date-field').hidden=!p.endDateOpen;el.querySelector('.availability-editor').refreshDraft();setPersonExpanded(el,Boolean(p.expanded));}
  for(const [id,value]of Object.entries(draft.settings||{}))if(['duration','horizon','objective','bus-buffer','train-buffer'].includes(id))$(id).value=value;
  $('estimates').checked=draft.estimates??true;for(const el of $('candidates').querySelectorAll('input'))el.checked=draft.candidates?.includes(el.value)??el.value!=='room212';
  recount();explainObjective();drawPeople();return true;
 }finally{restoringDraft=false}
}
function showEntry(mode){
 if(mode!=='planner'){persistDraft();const profile=$('guest-profile-popover');if(profile.matches(':popover-open'))profile.hidePopover();}document.body.dataset.entry=mode;
 $('entry-landing').hidden=mode!=='landing';$('entry-guest').hidden=mode!=='guest';$('entry-join').hidden=mode!=='join';
 if(mode==='guest'&&matchMedia('(min-width:761px)').matches)$('guest-name').focus({preventScroll:true});
 if(mode==='planner'&&map)requestAnimationFrame(()=>map.invalidateSize());
}
async function enterPlanner(){
 updateGuestProfile();showEntry('planner');
 if(!plannerInitialized){restoringDraft=true;try{await start();if(!guest)return;plannerInitialized=true;restoreDraft();}finally{restoringDraft=false}persistDraft();}
}
async function bootEntry(){
 try{const state=await api('/api/guest');guest=state.guest;if(invitationToken)await showInvitation();else if(guest){const id=new URLSearchParams(location.hash.slice(1)).get('meeting');let saved;try{saved=JSON.parse(localStorage.getItem(guestStorageKey('draft')))}catch{}await enterPlanner();if(id)await openShared(id,saved?.shared_id===id&&(saved.shared_personal_dirty||saved.shared_options_dirty)?{personal:saved.shared_personal_dirty,options:saved.shared_options_dirty}:false);}else showEntry('landing');}
 catch(e){$('entry-status').textContent='The local server could not be reached. Please reload when it is running.';showEntry('landing');}
 finally{$('continue-guest').disabled=false}
}
function updateGuestProfile(){
 if(!guest)return;const name=guest.display_name;
 $('guest-profile-name').textContent=name;$('guest-profile-avatar').textContent=name.slice(0,1).toUpperCase();$('guest-profile-display').textContent=name;$('guest-profile-button').setAttribute('aria-label','Guest profile: '+name);
}
$('guest-profile-popover').addEventListener('beforetoggle',event=>{
 if(event.newState!=='open')return;const box=$('guest-profile-button').getBoundingClientRect(),popover=$('guest-profile-popover');
 popover.style.left=Math.max(12,Math.min(box.right+8,innerWidth-236))+'px';popover.style.top=Math.max(12,Math.min(box.top,innerHeight-120))+'px';
});
$('continue-guest').onclick=()=>{if(guest)enterPlanner().catch(showError);else showEntry('guest')};
$('guest-back').onclick=()=>showEntry('landing');
document.querySelector('.top .brand').onclick=e=>{e.preventDefault();showEntry('landing')};
$('guest-name').addEventListener('input',()=>{$('guest-error').textContent='';$('guest-name').removeAttribute('aria-invalid')});
$('guest-form').onsubmit=async e=>{
 e.preventDefault();const name=$('guest-name').value.trim(),button=$('guest-start');if(button.disabled)return;
 if(!name||name.length>80){$('guest-error').textContent='Enter your name (1–80 characters).';$('guest-name').setAttribute('aria-invalid','true');$('guest-name').focus();return;}
 button.disabled=true;button.textContent='Starting…';
 try{const state=await api('/api/guest',{name});guest=state.guest;if(invitationToken)await showInvitation();else await enterPlanner();}
 catch(error){$('guest-error').textContent=error.message;}
 finally{button.disabled=false;button.textContent='Start planning'}
};
window.addEventListener('pagehide',persistDraft);

// Collaborative membership extends the existing planner; no account identity from names.
let sharedPlan=null,sharedLocalDirty=false,sharedOptionsDirty=false,sharedRefreshing=false;
let invitationToken=new URLSearchParams(location.hash.slice(1)).get('invite');
function canReport(index){return !sharedPlan||sharedPlan.my_slot===index}
function personalInput(el){return {name:personName(el),start:el.querySelector('.start').value,departure:+new Date(el.querySelector('.depart').value)/1000,until:+new Date(el.querySelector('.until').value)/1000,modes:['walk',...(el.querySelector('.bus').checked?['bus']:[]),...(el.querySelector('.train').checked?['train']:[])]}}
function sharedOptions(){return {meeting_name:$('meeting-name').value.trim(),duration:Number($('duration').value)*60,horizon_hours:Number($('horizon').value),objective:$('objective').value,allow_unverified:$('estimates').checked,boarding:{bus:Number($('bus-buffer').value)*60,train:Number($('train-buffer').value)*60},candidates:[...$('candidates').querySelectorAll('input:checked')].map(e=>e.value)}}
function resetShared(){const invitation=$('invitation-popover');if(invitation.matches(':popover-open'))invitation.hidePopover();$('invitation-link').value='';sharedPlan=null;sharedLocalDirty=false;sharedOptionsDirty=false;if(new URLSearchParams(location.hash.slice(1)).has('meeting'))history.replaceState(null,'',location.pathname);updateSharedControls()}
function sharedError(error){showError(error);if(error.status===409)refreshShared(true).catch(showError)}
function updateSharedControls(){
 const active=Boolean(sharedPlan),org=!active||sharedPlan.role==='organiser',locked=Boolean(sharedPlan?.locked);
 $('shared-notice').hidden=!active;
 $('shared-notice').textContent=!active?'':`${sharedPlan.role==='organiser'?'You organise this meeting.':'You are a participant.'} ${locked?'Tracking started; planning is locked. Use New meeting for different requirements.':sharedPlan.stale?'Personal details or options changed. The organiser must explicitly recalculate.':'Each person saves their own details before calculation.'}`;
 $('save-shared').hidden=active;$('save-shared-options').hidden=!active||!org;$('save-shared-options').disabled=locked;
 $('calculate').hidden=active&&!org;$('calculate').disabled=busy||locked;$('calculate').textContent=active&&sharedPlan.published_session?'Recalculate meeting':'Find meeting place';
 $('meeting-name').disabled=active&&(!org||locked);for(const input of $('form').querySelectorAll('.options input,.options select'))input.disabled=active&&(!org||locked);
 $('add').disabled=locked||!org||$('people').children.length>=8;
 [...$('people').children].forEach((el,i)=>{
  const m=sharedPlan?.members[i],own=!active||sharedPlan.my_slot===i,unclaimed=!m?.joined,mayName=org&&unclaimed;
  for(const input of el.querySelectorAll('.person-editor input,.person-editor select,.availability-apply,.availability-cancel,.end-date-action,.locate')){if(input.matches('.modes input:not(.bus):not(.train)'))continue;input.disabled=active&&(locked||!own);}
  if(active&&mayName&&!locked)el.querySelector('.name').disabled=false;
  el.querySelector('.remove').disabled=active||$('people').children.length<=1;
  let state=el.querySelector('.member-state');if(!state){state=document.createElement('span');state.className='member-state small muted';el.querySelector('.person-copy').append(state)}
  state.textContent=active?`${m?.is_you?'You · ':''}${m?.state||'Details needed'}`:'';
  let invite=el.querySelector('.invite-person');if(!invite){invite=document.createElement('button');invite.type='button';invite.className='btn invite-person';invite.textContent='Invite';invite.onclick=()=>invitePerson(i).catch(sharedError);el.querySelector('.person-title').append(invite)}
  invite.hidden=i===0||locked||!org||active&&Boolean(m?.joined);
 });
}
async function ensureShared(){
 if(!sharedPlan){if(session&&!confirm('Create a separate shared draft? You will occupy the first participant card. The earlier saved result and reports stay unchanged.'))throw new Error('Shared draft creation cancelled.');const people=[...$('people').children].map(personalInput);if(people.some(p=>!p.name))throw new Error('Enter a name for each participant before sharing.');sharedPlan=await api('/api/shared',{...sharedOptions(),participants:people});session=null;hasCalculation=false;routeLayer?.clearLayers();meetingLayer?.clearLayers();history.replaceState(null,'','#meeting='+sharedPlan.id);sharedLocalDirty=!sharedPlan.members[0].details;sharedOptionsDirty=false;setView('plan');updateSharedControls();persistDraft();}
 while(sharedPlan.members.length<$('people').children.length){const p=$('people').children[sharedPlan.members.length],name=personName(p);if(!name)throw new Error('Enter a name for the new participant.');sharedPlan=await api('/api/shared/'+sharedPlan.id+'/members',{name,version:sharedPlan.version});}
 return sharedPlan;
}
async function invitePerson(slot){
 await ensureShared();const value=await api('/api/shared/'+sharedPlan.id+'/invitations',{slot,name:personName($('people').children[slot]),version:sharedPlan.version});sharedPlan=value.shared;updateSharedControls();
 const url=location.origin+location.pathname+'#invite='+value.invitation_token;$('invitation-link').value=url;$('invitation-copy-status').textContent='Expires in 7 days. Issuing a replacement revokes the previous link.';$('invitation-popover').dataset.slot=slot;
 $('invitation-popover').showPopover();
}
$('copy-invitation').onclick=async()=>{try{await navigator.clipboard.writeText($('invitation-link').value);$('invitation-copy-status').textContent='Invitation link copied.'}catch{$('invitation-link').select();$('invitation-copy-status').textContent='Select and copy this invitation link.'}};
$('replace-invitation').onclick=()=>invitePerson(Number($('invitation-popover').dataset.slot)).catch(sharedError);
$('revoke-invitation').onclick=async()=>{try{const value=await api('/api/shared/'+sharedPlan.id+'/invitations',{slot:Number($('invitation-popover').dataset.slot),version:sharedPlan.version,revoke:true});sharedPlan=value.shared;$('invitation-link').value='';$('invitation-copy-status').textContent='Invitation revoked.';updateSharedControls()}catch(e){sharedError(e)}};
$('save-shared').onclick=()=>ensureShared().catch(sharedError);
$('save-shared-options').onclick=()=>saveSharedOptions().catch(sharedError);
async function saveSharedOptions(){if(!sharedPlan||sharedPlan.role!=='organiser')return;await ensureShared();sharedPlan=await api('/api/shared/'+sharedPlan.id+'/options',{version:sharedPlan.version,options:sharedOptions()});sharedOptionsDirty=false;updateSharedControls()}
async function saveSharedPersonal(){const el=$('people').children[sharedPlan.my_slot];sharedPlan=await api('/api/shared/'+sharedPlan.id+'/personal',{version:sharedPlan.version,slot:sharedPlan.my_slot,details:personalInput(el)});sharedLocalDirty=false;$('error').hidden=true;updateSharedControls()}
async function openShared(id,preserve=false){
 const value=await api('/api/shared/'+id);sharedPlan=value;
 if(!preserve){const t=Math.ceil(Date.now()/60000)*60+300;session=null;setPeople({duration:600,horizon_hours:3,objective:'earliest',...value.options,participants:value.members.map(m=>m.details||{name:m.name,start:'',departure:t,until:t+10800,modes:['walk','bus','train']})});sharedLocalDirty=false;sharedOptionsDirty=false;}
 if(preserve){sharedLocalDirty=Boolean(preserve.personal);sharedOptionsDirty=Boolean(preserve.options);}
 history.replaceState(null,'','#meeting='+id);updateSharedControls();
 if(value.published_session){session=await api('/api/sessions/'+value.published_session);sharedPlan=session.shared||value;updateSharedControls();hasCalculation=true;selected=value.my_slot;meetDetail=null;if(!preserve)setView('meet');else if(currentView==='meet'||currentView==='track')renderResults();}
 else if(!preserve){session=null;hasCalculation=false;setView('plan');}
 persistDraft();
}
async function calculateShared(){
 if(sharedPlan.role!=='organiser')return;
 if(sharedLocalDirty)throw new Error('Apply your personal details before calculating.');
 await ensureShared();if(sharedOptionsDirty)await saveSharedOptions();
 const result=await api('/api/shared/'+sharedPlan.id+'/calculate',{version:sharedPlan.version});sharedPlan=result.shared;
 if(result.result){lastFailure=result.result;requestError=null;hasCalculation=true;setView('meet');return;}
 session=await api('/api/sessions/'+result.session_id);sharedPlan=session.shared;lastFailure=null;requestError=null;planDirty=false;hasCalculation=true;meetDetail=null;selected=sharedPlan.my_slot;setView('meet');updateSharedControls();await refreshSavedMeetings();
}
async function showInvitation(){
 showEntry('join');$('join-action').disabled=true;$('join-error').textContent='';
 try{const value=await api('/api/invitations/'+invitationToken);$('join-heading').textContent=`Join ${value.meeting_name} as ${value.participant_name}`;$('join-identity').textContent=guest?`Using guest access for ${guest.display_name}. This does not change your guest identity.`:'Continue as guest to accept this invitation.';$('join-action').textContent=guest?'Accept invitation':'Continue as guest';$('join-action').disabled=false;}
 catch(e){$('join-heading').textContent='Invitation unavailable';$('join-error').textContent=e.message;}
}
$('join-action').onclick=async()=>{
 if(!guest){showEntry('guest');return;}$('join-action').disabled=true;
 try{const value=await api('/api/invitations/'+invitationToken+'/accept',{});invitationToken=null;await enterPlanner();await openShared(value.id);}
 catch(e){$('join-error').textContent=e.message;}finally{$('join-action').disabled=false}
};
$('join-back').onclick=()=>{invitationToken=null;history.replaceState(null,'',location.pathname);showEntry('landing')};
async function refreshShared(conflict=false){
 if(!sharedPlan||sharedRefreshing)return;sharedRefreshing=true;
 try{const before=sharedPlan,value=await api('/api/shared/'+before.id+'/status');
  if(sharedPlan?.id!==before.id)return;
  if(value.version!==before.version){
   const full=await api('/api/shared/'+before.id);sharedPlan=full;
   for(const m of full.members){if(m.slot===full.my_slot&&(sharedLocalDirty||$('people').children[m.slot]?.querySelector('.availability-editor').dataset.dirty==='true'))continue;let el=$('people').children[m.slot];if(!el){addPerson(m.details?.start,false);el=$('people').lastElementChild;}el.querySelector('.name').value=m.name;if(m.details){el.querySelector('.start').value=m.details.start;el.querySelector('.depart').value=local(new Date(m.details.departure*1000));el.querySelector('.until').value=local(new Date(m.details.until*1000));el.querySelector('.bus').checked=m.details.modes.includes('bus');el.querySelector('.train').checked=m.details.modes.includes('train');}updatePersonSummary(el,m.slot);}
   if(!sharedOptionsDirty){const o=full.options;$('meeting-name').value=o.meeting_name||'';$('duration').value=(o.duration??600)/60;$('horizon').value=o.horizon_hours??3;$('objective').value=o.objective??'earliest';$('estimates').checked=o.allow_unverified??true;$('bus-buffer').value=(o.boarding?.bus??60)/60;$('train-buffer').value=(o.boarding?.train??120)/60;for(const c of $('candidates').querySelectorAll('input'))c.checked=o.candidates?o.candidates.includes(c.value):c.value!=='room212';explainObjective();updateCandidateCount();}
   if(value.published_session&&value.published_session!==session?.id){session=await api('/api/sessions/'+value.published_session);selected=full.my_slot;hasCalculation=true;meetDetail=null;lastFailure=null;if(!sharedLocalDirty&&!sharedOptionsDirty)setView('meet');}
   else if(session){session.shared=full;await mergeCompactRoutes(value.routes||[]);}
   updateSharedControls();
  }else{if(value.members.some((m,i)=>m.state!==sharedPlan.members[i]?.state)){sharedPlan.members=sharedPlan.members.map((m,i)=>({...m,...value.members[i]}));updateSharedControls();}if(session)await mergeCompactRoutes(value.routes||[]);}
  if(currentView==='track'&&session)patchSharedTracking();
  if(conflict)$('shared-notice').textContent+=' Your unsaved fields were retained. Review the refreshed version before saving again.';
 }finally{sharedRefreshing=false}
}
function patchSharedTracking(){
 const root=$('results'),active=document.activeElement,scroll=root.scrollTop;
 const focus=active?.closest('[data-index],[data-track-person],[data-open-reports]');
 const focusSelector=focus?.dataset.trackPerson!==undefined?`[data-track-person="${focus.dataset.trackPerson}"]`:focus?.dataset.openReports!==undefined?`[data-open-reports="${focus.dataset.openReports}"]`:focus?.dataset.index!==undefined?`[data-index="${focus.dataset.index}"][data-action="${focus.dataset.action||''}"]`:null;
 session.routes.forEach((r,i)=>{
  const old=root.querySelector(`.tracking-card[data-participant="${i}"]`);if(!old)return;
  const template=document.createElement('template');template.innerHTML=trackingCardHtml(r,i);const card=template.content.firstElementChild;
  for(const d of card.querySelectorAll('details[data-view]')){const previous=old.querySelector(`[data-view="${d.dataset.view}"]`);if(previous){for(const [key,value]of Object.entries(previous.dataset))d.dataset[key]=value;d.open=previous.open;}}
  if(old.isEqualNode(card))return;
  for(const d of card.querySelectorAll('details[open]'))d.dataset.restoredOpen='true';
  old.replaceWith(card);bindTrackCards(card,session);
 });
 const count=root.querySelector('.tracking-meeting>strong');if(count)count.textContent=session.routes.filter(r=>r.status.state==='arrived').length+' of '+session.routes.length+' arrived';
 root.scrollTop=scroll;if(active?.isConnected)active.focus({preventScroll:true});else if(focusSelector)root.querySelector(focusSelector)?.focus({preventScroll:true});
}
async function mergeCompactRoutes(routes){
 if(!session)return;const id=session.id;
 const needsSnapshot=routes.some(u=>u.has_tracking_snapshot&&(session.routes[u.participant].progress.tracking_departure!==u.progress.tracking_departure||!session.routes[u.participant].progress.tracking_journey));
 if(needsSnapshot){const full=await api('/api/sessions/'+id);if(session?.id!==id)return;for(const r of full.routes){const target=session.routes[r.participant];target.progress=r.progress;target.status=r.status;target.stages=r.stages;}if(full.shared){sharedPlan=full.shared;session.shared=full.shared;updateSharedControls();}return;}
 for(const u of routes){const r=session.routes[u.participant],snapshot=r.progress.tracking_journey;r.progress={...u.progress,...(u.has_tracking_snapshot&&snapshot?{tracking_journey:snapshot}:{})};r.status=u.status;r.stages=u.stages;}
}
async function collaborationTick(){
 if(document.visibilityState!=='visible'||document.body.dataset.entry!=='planner'||!['plan','meet','track'].includes(currentView)||busy)return;
 try{if(sharedPlan)await refreshShared();else if(session&&currentView!=='plan'){const id=session.id,updated=await api('/api/sessions/'+id+'/status');if(session?.id===id){await mergeCompactRoutes(updated.routes);if(currentView==='track')patchSharedTracking();}}}catch(e){showError(e)}
}

bootEntry();

$('form').addEventListener('input',e=>{if(sharedPlan&&(e.target.closest('.options')||e.target.id==='meeting-name')){sharedOptionsDirty=true;}});
