(async()=>{
 // Issue #13: open the first Git lesson while App's page runtime effect is still pending (the native
 // test holds it back, as a busy startup does). The student terminal must still show its prompt.
 const wait=async(fn,label)=>{const end=Date.now()+45000;while(Date.now()<end){if(fn())return;await new Promise(r=>setTimeout(r,40));}throw Error(`Timed out: ${label}`)};
 const button=text=>[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===text);
 const click=async text=>{await wait(()=>button(text)&&!button(text).disabled,text);button(text).click()};
 try{
  await wait(()=>document.querySelector('.lesson-card')?.textContent.includes('pilot-a'),'catalog');
  await click('버전 k');await wait(()=>document.querySelector('.lesson-card')?.textContent.includes('git-first-'),'first Git lesson');
  await click('학습 시작');
  await wait(()=>{const root=document.querySelector('.repository-task'),host=document.getElementById('git-student-terminal');return root?.dataset.gitReady==='true'&&host&&window.mq3GitTerminal?.text(host.dataset.terminalSession).split('\n').some(line=>line.trimEnd().endsWith('$'));},'current student terminal owner and prompt');
  // The other page runtimes were still held back while the terminal became ready.
  const held=typeof window.molipAgent==='undefined';
  if(!held)throw Error('The page runtime effect ran before the terminal was ready; the hold did not reproduce a late effect');
  dioxus.send({passed:true,checked:['The first Git terminal shows its prompt while the page runtime effect is still pending']});
 }catch(error){dioxus.send({passed:false,error:String(error),terminal:window.mq3GitTerminal?.text(),bridge:typeof window.mq3GitTerminal,terminalHistory:window.mq3GitTerminal?.history?.(),screen:document.body.innerText.slice(-1500)});}
})();
