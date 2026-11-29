const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
(async()=>{
 const base=process.env.APP_URL,out=process.env.UI_ARTIFACTS,checks=[],errors=[];
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--disable-dev-shm-usage']});
 const mark=s=>{checks.push(s);console.log('PASS '+s)};
 try{
 for(const [kind,width,height]of [['desktop',1440,1000],['mobile',390,844]]){
  const c=await browser.newContext({viewport:{width,height},timezoneId:'Europe/Paris',locale:'en-GB'}),p=await c.newPage(),requests=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>requests.push(r.url()));
  // No external asset dependency on entry; planner tiles are outside this check.
  await c.route('**/*',r=>{const url=r.request().url();if(!url.startsWith(base)||url.includes('/tiles/'))return r.abort();return r.continue()});
  const shot=name=>p.screenshot({path:path.join(out,kind+'-'+name+'.png'),fullPage:true});
  const overflow=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  await p.goto(base);await p.waitForFunction(()=>document.body.dataset.entry==='landing');await p.evaluate(()=>document.fonts.ready);
  assert.equal(await p.locator('#entry-landing h1').innerText(),'Different starting points.\nOne place to meet.');
  assert.equal(await p.locator('.entry-photo-sequence').count(),2);assert.equal(await p.locator('.entry-photo-sequence').last().getAttribute('aria-hidden'),'true');assert.notEqual(await p.locator('.entry-photo-sequence').last().getAttribute('inert'),null);
  const photos=await p.locator('.entry-photo-sequence').first().locator('img').evaluateAll(es=>es.map(e=>({src:e.src,loaded:e.complete&&e.naturalWidth>0})));assert.equal(new Set(photos.map(p=>p.src)).size,5);assert.ok(photos.every(p=>p.loaded));
  assert.equal(await p.locator('.entry-photo-track').evaluate(e=>getComputedStyle(e).animationDuration),kind==='desktop'?'45s':'0s');
  if(kind==='desktop'){
   assert.equal(await p.locator('.entry-photo-track').evaluate(e=>getComputedStyle(e).animationTimingFunction),'linear');
   await p.locator('.entry-photos').hover();assert.equal(await p.locator('.entry-photo-track').evaluate(e=>getComputedStyle(e).animationPlayState),'paused');await p.locator('#continue-guest').hover();
   await p.emulateMedia({reducedMotion:'reduce'});assert.equal(await p.locator('.entry-photo-track').evaluate(e=>getComputedStyle(e).animationName),'none');await p.emulateMedia({reducedMotion:'no-preference'});
  }else assert.equal(await p.locator('.entry-photo-sequence').last().isVisible(),false);
  await overflow();await shot('landing');await p.locator('#continue-guest').click();await p.locator('#guest-form').waitFor();
  await p.locator('#guest-back').click();assert.equal(await p.locator('#entry-landing').isVisible(),true);await p.locator('#continue-guest').click();
  assert.equal(await p.locator('.entry-map-image').evaluate(e=>e.complete&&e.naturalWidth>0),true);assert.equal(requests.some(url=>url.includes('/tiles/')),false);assert.ok(requests.every(url=>url.startsWith(base)));
  await overflow();await shot('guest');await p.locator('#guest-start').click();assert.match(await p.locator('#guest-error').innerText(),/Enter your name/);
  await p.locator('#guest-name').fill('Alex');await p.locator('#guest-name').press('Enter');await p.locator('.person').waitFor();await p.waitForFunction(()=>plannerInitialized);
  assert.equal(await p.locator('.person').count(),1);assert.equal(await p.locator('.name').inputValue(),'Alex');assert.equal(await p.locator('.start').inputValue(),'');
  assert.ok(await p.locator('.depart').evaluate(e=>Math.abs(+new Date(e.value)-Date.now())<7*60000));assert.equal(await p.evaluate(()=>session),null);
  const guestId=await p.evaluate(()=>guest.id);assert.ok((await c.cookies()).some(k=>k.name==='campus_guest'&&k.httpOnly));
  await p.locator('.name').fill('Edited Alex');await p.locator('#add').click();await p.locator('.name').nth(1).fill('Second');
  const av=p.locator('.person').nth(1).locator('.availability-editor');await av.locator('[data-availability="from"]').fill('10:17');
  const committed=await p.locator('.depart').nth(1).inputValue();assert.equal(await av.getAttribute('data-dirty'),'true');
  await p.reload();await p.waitForFunction(()=>plannerInitialized);assert.equal(await p.evaluate(()=>guest.id),guestId);
  assert.deepEqual(await p.locator('.name').evaluateAll(es=>es.map(e=>e.value)),['Edited Alex','Second']);assert.equal(await p.locator('.depart').nth(1).inputValue(),committed);
  assert.equal(await p.locator('.person').nth(1).locator('[data-availability="from"]').inputValue(),'10:17');assert.equal(await p.locator('.person').nth(1).locator('.availability-editor').getAttribute('data-dirty'),'true');
  await p.locator('.top .brand').click();await p.locator('#continue-guest').click();assert.equal(await p.locator('.person').count(),2);assert.equal(await p.locator('.name').nth(1).inputValue(),'Second');
  mark(kind+': local landing/guest assets, animation/accessibility, validation/Enter, one named participant, scoped draft refresh/navigation');
  // Create one owned disposable meeting, then exercise the actual Saved/Resume flow.
  const saved=await p.evaluate(async()=>{const departure=Math.ceil(Date.now()/60000)*60+300;return api('/api/meetings',{participants:[{name:'Saved One',start:'c_path',departure,until:departure+3600,modes:['walk']},{name:'Saved Two',start:'c_path',departure,until:departure+3600,modes:['walk']}],candidates:['c_path'],objective:'earliest',duration:600,horizon_hours:1})});
  await p.evaluate(()=>setView('saved'));await p.locator('[data-resume-id="'+saved.id+'"]').waitFor();await p.locator('[data-resume-id="'+saved.id+'"]').click();await p.waitForFunction(id=>session?.id===id,saved.id);
  assert.deepEqual(await p.locator('.name').evaluateAll(es=>es.map(e=>e.value)),['Saved One','Saved Two']);
  await p.reload();await p.waitForFunction(()=>plannerInitialized);assert.deepEqual(await p.locator('.name').evaluateAll(es=>es.map(e=>e.value)),['Saved One','Saved Two']);assert.equal(await p.evaluate(()=>session),null,'Explicit resume required after reload');
  const b=await browser.newContext(),q=await b.newPage();await b.route('**/*',r=>r.request().url().includes('/tiles/')?r.abort():r.continue());await q.goto(base);await q.locator('#continue-guest').click();await q.locator('#guest-name').fill('Alex');await q.locator('#guest-name').press('Enter');await q.waitForFunction(()=>plannerInitialized);assert.notEqual(await q.evaluate(()=>guest.id),guestId);
  assert.deepEqual(await q.evaluate(async()=> (await api('/api/sessions')).meetings),[]);
  for(const [tail,method]of [['','GET'],['/export','GET'],['/tracking','GET'],['/progress','POST'],['','DELETE']]){const status=await q.evaluate(async({id,tail,method})=>(await fetch('/api/sessions/'+id+tail,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':guest.csrf_token},...(method==='POST'?{body:JSON.stringify({participant:0,action:'start'})}:{})})).status,{id:saved.id,tail,method});assert.equal(status,404);}
  await b.close();
  await p.evaluate(()=>freshPlanner());assert.equal(await p.locator('.person').count(),1);assert.equal(await p.locator('.name').inputValue(),'Alex');assert.equal(await p.locator('.start').inputValue(),'');
  // Expiry in the same tab, then another guest: no old map-init error, draft or history.
  await p.evaluate(()=>fetch('/__test_expire'));await p.evaluate(async()=>{try{await api('/api/sessions')}catch{}});await p.locator('#continue-guest').click();await p.locator('#guest-name').fill('<img src=x onerror=alert(1)>');await p.locator('#guest-name').press('Enter');await p.waitForFunction(()=>plannerInitialized&&guest?.display_name.startsWith('<img'));
  assert.equal(await p.locator('.person').count(),1);assert.equal(await p.locator('.name').inputValue(),'<img src=x onerror=alert(1)>');assert.equal(await p.locator('#people img').count(),0);assert.deepEqual(await p.evaluate(async()=> (await api('/api/sessions')).meetings),[]);
  mark(kind+': explicit Resume preserves saved names, fresh plans use guest name, separate same-name guests denied foreign operations, expiry re-entry and safe text');
  await c.close();
 }
 assert.deepEqual(errors,[]);fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify({checks,page_errors:errors},null,2));console.log('PASS all '+checks.length+' desktop/mobile groups; no page errors');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
