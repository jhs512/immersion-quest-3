// Run the learner's page in a separate browser process, outside the player origin.
// capability: web-api-origins (tools/library_sets/support.py looks for this line in a release)
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const assert = require('node:assert/strict');
const { prepareBrowser, launchBrowser } = require('./web-browser.cjs');
const request = JSON.parse(fs.readFileSync('request.json', 'utf8'));

// Two-origin mode (`api` names the learner's request handler file): the page is served from one
// loopback origin and the same handler also answers on a second origin with another port. The
// browser enforces CORS between them for real; every request the handler receives is logged.
const TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8'};
function listen(server){return new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',()=>resolve(`http://127.0.0.1:${server.address().port}`));});}
async function startOrigins(file,html){
  const log=[],origins={};
  let handler=null,inflight=0;
  const label=value=>value===origins.page?'페이지 출처':value===origins.api?'API 출처':value||'없음';
  const answer=(name,request,response)=>{
    // One line per request once the response is sent, with the status the server answered.
    const line=`[${name} 서버] ${request.method} ${request.url} · Origin: ${label(request.headers.origin)}`;
    inflight++;
    response.on('finish',()=>log.push(`${line} → ${response.statusCode}`));
    response.on('close',()=>inflight--);
    try{handler(request,response);}catch(error){
      log.push(`[${name} 서버] 처리 중 오류: ${error.message}`);
      if(!response.headersSent){response.statusCode=500;}
      response.end();
    }
  };
  const page=http.createServer((request,response)=>{
    const url=new URL(request.url,'http://page');
    if(url.pathname.startsWith('/api/'))return answer('페이지 출처',request,response);
    if(url.pathname==='/favicon.ico'){response.statusCode=204;return response.end();}
    const name=url.pathname==='/'?'index.html':decodeURIComponent(url.pathname.slice(1));
    if(name==='index.html'){response.setHeader('Content-Type',TYPES['.html']);return response.end(html);}
    const target=path.resolve(name);
    if(!target.startsWith(process.cwd()+path.sep)||!fs.existsSync(target)||!fs.statSync(target).isFile()||name===file){response.statusCode=404;return response.end();}
    response.setHeader('Content-Type',TYPES[path.extname(name)]||'application/octet-stream');
    response.end(fs.readFileSync(target));
  });
  const api=http.createServer((request,response)=>answer('API 출처',request,response));
  origins.page=await listen(page);
  origins.api=await listen(api);
  // The handler can name the page's origin (for Access-Control-Allow-Origin) without knowing the port.
  process.env.PAGE_ORIGIN=origins.page;
  process.env.API_ORIGIN=origins.api;
  handler=require(path.resolve(file));
  if(typeof handler!=='function')throw new Error(`${file}는 module.exports = (request, response) => { ... } 형태여야 해요.`);
  // The page reads the other origin from API_ORIGIN, never from a fixed port.
  const script=`<script>window.API_ORIGIN=${JSON.stringify(origins.api)};</script>`;
  const served=/<head[^>]*>/i.test(html)?html.replace(/<head[^>]*>/i,match=>match+script):script+html;
  html=served;
  const relabel=text=>text.replaceAll(origins.page,'(페이지 출처)').replaceAll(origins.api,'(API 출처)');
  return {origins,log,relabel,inflight:()=>inflight,close:()=>{page.closeAllConnections?.();api.closeAllConnections?.();page.close();api.close();}};
}

(async () => {
  const modules=path.dirname(process.env.MQ3_PLAYWRIGHT);
  let html=fs.readFileSync('index.html','utf8');
  if (request.entry.endsWith('.jsx')) {
    const esbuild=require(path.join(modules,'esbuild'));
    const result=esbuild.buildSync({entryPoints:[request.entry],bundle:true,write:false,jsx:'automatic',format:'iife',minify:true,nodePaths:[modules],define:{'process.env.NODE_ENV':'"production"'}});
    const script=result.outputFiles[0].text;
    fs.writeFileSync('app.js',script);
    html=html.replace(/<script src="app.js"><\/script>/,()=>`<script>${script.replaceAll('</script','<\\/script')}</script>`);
  }
  if (html.includes('<!-- tailwind -->')) {
    const tailwind=fs.readFileSync(path.join(modules,'@tailwindcss/browser/dist/index.global.js'),'utf8');
    html=html.replace('<!-- tailwind -->',()=>`<script>${tailwind.replaceAll('</script','<\\/script')}</script>`);
  }
  fs.writeFileSync('preview.html',html);
  const servers=request.api?await startOrigins(request.api,html):null;
  const relabel=servers?servers.relabel:text=>text;
  let printed=0;
  // With servers, browser console lines wait until the server lines received so far are printed, so a
  // run prints the same order every time: what the servers answered, then what the browser said about it.
  const consoleLines=[];
  let consoleCount=0;
  // After an action, wait until no request is open and nothing new was logged or said for 300 ms.
  const settle=async()=>{
    if(!servers)return;
    let last='',quietSince=Date.now();
    for(const deadline=Date.now()+5000;Date.now()<deadline;){
      const state=`${servers.log.length}/${consoleCount}/${servers.inflight()}`;
      if(state!==last){last=state;quietSince=Date.now();}
      else if(servers.inflight()===0&&Date.now()-quietSince>=300)break;
      await new Promise(resolve=>setTimeout(resolve,25));
    }
  };
  const flushLog=()=>{if(!servers)return;for(;printed<servers.log.length;printed++)console.log(servers.log[printed]);while(consoleLines.length)console.log(consoleLines.shift());};
  const options=fs.existsSync('.mq3-browser.json')?JSON.parse(fs.readFileSync('.mq3-browser.json','utf8')):await prepareBrowser();
  const browser = await launchBrowser(options);
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    page.setDefaultNavigationTimeout(10000);
    const errors=[];
    page.on('console', message=>{const line=`[${message.type()}] ${relabel(message.text())}`;consoleCount++;if(servers)consoleLines.push(line);else console.log(line);});
    page.on('pageerror', error=>errors.push(error.message));
    if (servers) {
      await page.goto(servers.origins.page+'/');
      await page.waitForLoadState('networkidle');
      await settle();
      flushLog();
    } else {
      await page.goto('file:///' + path.resolve('preview.html').replaceAll('\\','/'));
    }
    for (const [index, check] of request.checks.entries()) {
      const target=page.locator(check.selector || 'body');
      switch (check.kind) {
        case 'text': {
          // Keep patterns in Node; serializing quoted regexes into locator selectors is fragile.
          await target.waitFor();
          const matcher=new RegExp(check.pattern,'s'),deadline=Date.now()+5000;
          let actual;
          do {
            actual=await target.innerText();
            if(matcher.test(actual))break;
            await new Promise(resolve=>setTimeout(resolve,25));
          } while(Date.now()<deadline);
          assert.match(actual,matcher);
          break;
        }
        case 'count': assert.equal(await target.count(), check.value); break;
        case 'fill': await target.fill(check.value); break;
        case 'click': await target.click(); await settle(); break;
        case 'press': await target.press(check.key); await settle(); break;
        case 'css': await page.waitForFunction(c=>{const n=document.querySelector(c.selector);return n && getComputedStyle(n)[c.property]===c.value},check); break;
        case 'attribute': assert.equal(await target.getAttribute(check.name),check.value); break;
        case 'reload': await page.reload(); break;
        case 'viewport': await page.setViewportSize({width:check.width,height:check.height}); break;
        case 'focused': assert.equal(await target.evaluate(node=>node===document.activeElement),true); break;
        case 'log': {
          // What the servers received, in order (method, path, Origin), as the learner sees it.
          if(!servers)throw new Error('log 검사는 API 서버가 있는 문제에만 써요.');
          const matcher=new RegExp(check.pattern,'s'),deadline=Date.now()+5000;
          while(!matcher.test(servers.log.join('\n'))&&Date.now()<deadline)await new Promise(resolve=>setTimeout(resolve,25));
          assert.match(servers.log.join('\n'),matcher);
          break;
        }
        case 'direct': {
          // A request from outside any browser: no CORS applies, the response is whatever the server sends.
          if(!servers)throw new Error('direct 검사는 API 서버가 있는 문제에만 써요.');
          // {{PAGE_ORIGIN}} in a header value stands for the page's origin: any client outside a browser can send it.
          const headers=Object.fromEntries(Object.entries(check.headers||{}).map(([name,value])=>[name,String(value).replaceAll('{{PAGE_ORIGIN}}',servers.origins.page)]));
          const before=servers.log.length;
          const response=await fetch(servers.origins[check.origin||'api']+check.path,{method:check.method||'GET',headers});
          const body=await response.text();
          // Print the server's line for this request first, as for the browser's requests.
          for(const deadline=Date.now()+1000;servers.log.length===before&&Date.now()<deadline;)await new Promise(resolve=>setTimeout(resolve,10));
          flushLog();
          const shown=Object.keys(headers).length?` (${Object.entries(check.headers).map(([name,value])=>`${name}: ${String(value).replaceAll('{{PAGE_ORIGIN}}','(페이지 출처)')}`).join(', ')})`:'';
          console.log(`[브라우저 밖 요청] ${check.method||'GET'} ${check.path}${shown} → ${response.status} ${body}`);
          if(!request.grade)break;
          if(check.status!==undefined)assert.equal(response.status,check.status);
          if(check.pattern!==undefined)assert.match(body,new RegExp(check.pattern,'s'));
          break;
        }
        default: throw new Error('Unknown browser check: ' + check.kind);
      }
      flushLog();
      if(request.grade!==false)console.log(`브라우저 검사 ${index+1} 통과`);
    }
    if (servers) {
      await settle();
      flushLog();
      console.log(`[화면] ${(await page.locator('body').innerText()).replace(/\s+/g,' ').trim()}`);
    }
    assert.deepEqual(errors,[], '브라우저 실행 오류');
  } finally { flushLog(); await browser.close(); servers?.close(); }
})().catch(error=>{console.error(error.message);process.exitCode=1;});
