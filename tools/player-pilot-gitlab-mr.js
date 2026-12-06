// The GitLab MR lesson, from its first step to the merged result, through the real player and the
// owned local GitLab. Each step runs its authored commands in the learner terminal, then needs the
// ordinary 제출 button to be enabled and to pass. Issue #19: on Windows the MR step's 제출 stayed
// disabled after the learner finished the work, so the enabled button is asserted, not clicked past.
(async()=>{
 const checked=[],pilot=window.mq3GitlabPilot,started=Date.now();
 const log=line=>dioxus.send({control:'log',t:Date.now()-started,line});
 const wait=async(predicate,label,ms=60000)=>{const until=Date.now()+ms;while(Date.now()<until){if(predicate())return;await new Promise(r=>setTimeout(r,100));}throw Error(`Timed out: ${label}`);};
 const button=text=>[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===text||b.dataset.shortcutAction===text);
 const click=async(text,ms)=>{await wait(()=>button(text)&&!button(text).disabled,`${text} enabled`,ms);button(text).click();await new Promise(r=>setTimeout(r,80));};
 // Screenshots are evidence only: a slow capture is logged, never mistaken for a lesson failure.
 const capture=async name=>{const token=Math.random();dioxus.send({control:'capture',name,token});try{await wait(()=>window.mq3CaptureToken===token,`capture ${name}`,120000);}catch(error){log(String(error));}};
 const task=()=>document.querySelector('.repository-task');
 // The driver reads the real terminal; only the player's owner-scoped readiness read may be delayed.
 let realText;
 const terminal=()=>(realText??=window.mq3GitTerminal?.text.bind(window.mq3GitTerminal))?.()??'';
 const prompt=()=>/\$\s*$/.test(terminal());
 const status=text=>document.querySelector('.execution-status')?.textContent.includes(text);
 try{
  await wait(()=>document.querySelector('.lesson-card')?.textContent.includes('pilot-a'),'initial fixture installed');
  await click(`버전 ${pilot.version}`);await wait(()=>document.querySelector('.lesson-card')?.textContent.includes(pilot.revision),'GitLab MR lesson installed');
  if(document.getElementById('course-display-name')&&button('이름 저장 후 시작')){
   const field=document.getElementById('course-display-name');field.value='깃랩검증';field.dispatchEvent(new Event('input',{bubbles:true}));
   await click('이름 저장 후 시작');
  }
  await click('학습 시작');molipAgent.setVoice(false);
  for(const [index,step] of pilot.tasks.entries()){
   const label=`step ${index+1} ${step.title}`;
   await wait(()=>task()?.dataset.taskId===step.id,`${label} opened`);
   // The first step starts the local GitLab container; later steps reuse it.
   await wait(()=>prompt(),`${label} terminal prompt`,index===0?15*60000:5*60000);
   log(`${label}: prompt after ${Date.now()-started} ms, ready=${task().dataset.gitReady}`);
   for(const command of step.solution.split('\n').filter(line=>line.trim())){
    const before=terminal();window.mq3GitTerminal.command(command);
    await wait(()=>terminal()!==before&&prompt(),`${label}: ${command.slice(0,50)} returns`,5*60000);
   }
   const submit=button('submit');
   log(`${label}: commands done, ready=${task().dataset.gitReady}, submit disabled=${submit?.disabled}`);
   if(index===5)await capture('gitlab-mr-step6-before-submit');
   try{await wait(()=>!button('submit').disabled,`${label} 제출 enabled`,90000);}
   catch(error){await capture(`gitlab-mr-step${index+1}-submit-disabled`);throw Error(`${error.message}; git ready=${task().dataset.gitReady}; terminal tail=${terminal().trimEnd().split('\n').slice(-6).join(' | ')}`);}
   button('submit').click();
   const last=index===pilot.tasks.length-1;
   await wait(()=>status(last?'수업 완료':'통과했어요')||status('다시 풀어보세요'),`${label} graded`,3*60000);
   if(!status(last?'수업 완료':'통과했어요'))throw Error(`${label} rejected: ${document.querySelector('.result-pane')?.textContent.slice(0,800)}`);
   if(index===5)await capture('gitlab-mr-step6-passed');
   checked.push(`${label}: authored commands in the learner terminal, 제출 enabled, passed`);
   log(`${label}: passed`);
   if(!last){
    await new Promise(r=>setTimeout(r,1500));
    // Issue #19: the MR step's prompt reaches the player's readiness check only after its 45-second
    // startup window (a slow shell start or a throttled WebView on the learner's PC). The learner
    // meanwhile types the step's commands in the working terminal, as in the reported screen.
    if(index===4){
     const hideUntil=Date.now()+50000;
     window.mq3GitTerminal.text=owner=>owner!==undefined&&Date.now()<hideUntil?'':realText(owner);
     setTimeout(()=>{window.mq3GitTerminal.text=realText;},51000);
     checked.push('MR step prompt reached the readiness check only after 50 seconds');
    }
    if(task()?.dataset.taskId===step.id)molipShortcuts.move('next');
   }
  }
  dioxus.send({passed:true,checked,userAgent:navigator.userAgent});
 }catch(error){dioxus.send({passed:false,checked,error:String(error),screen:document.body.innerText.slice(0,4000)});}
})();
