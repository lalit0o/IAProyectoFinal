// Navegador aislado, fotografía pública y ambas API reales. No intercepta fetch.
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const photo = path.resolve('Pruebas/fixtures/foto_gingivitis_cc0.jpg');
const output = path.resolve('Informe_Trabajo/evidencias/recorrido-foto-real-'+new Date().toISOString().replace(/[:.]/g,'-'));
fs.mkdirSync(output,{recursive:true});
const profile = fs.mkdtempSync(path.join(os.tmpdir(),'dental-real-'));
const hashes = () => Object.fromEntries(['Front/src/App.tsx','Front/src/components/Chat.tsx','Front/src/services/api.ts',
  'Backend/chat.py','final_docker/ChatbotRAG/chat_terminal.py','final_docker/ChatbotRAG/comparar_generacion.py',
  'Pruebas/fixtures/foto_gingivitis_cc0.jpg'].map(p=>[p,crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')]));
const report = {estado:'en_curso',fecha_utc:new Date().toISOString(),
  alcance:'Foto pública -> clasificación real -> chat -> API/RAG/Ollama reales. Sin respuestas simuladas; no evalúa exactitud clínica del clasificador.',
  foto:JSON.parse(fs.readFileSync('Pruebas/fixtures/foto_gingivitis_cc0.json','utf8')),huellas_inicio:hashes(),
  respuestas:[],pruebas:[],erroresJS:[]};
const save=()=>fs.writeFileSync(path.join(output,'resultado.json'),JSON.stringify(report,null,2));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const browser=spawn('C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'
],{windowsHide:true,stdio:'ignore'});
let ws,ev,shot;
const watchdog=setTimeout(()=>{report.error='Tiempo global de prueba agotado';save();browser.kill();process.exit(1);},600000);
(async()=>{
 let port;
 for(let i=0;i<100;i++){const f=path.join(profile,'DevToolsActivePort');if(fs.existsSync(f)){port=Number(fs.readFileSync(f,'utf8').split('\n')[0]);break;}await wait(100);}
 if(!port)throw Error('No inició Edge aislado');
 const tabs=await(await fetch('http://127.0.0.1:'+port+'/json')).json();
 ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);
 await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
 let serial=0;const pending=new Map(),network=new Map();
 const cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=++serial;
  const timer=setTimeout(()=>reject(Error('CDP sin respuesta: '+method)),method==='Page.captureScreenshot'?30000:12000);
  pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
 ws.onmessage=e=>{const m=JSON.parse(e.data);
  if(m.id){const p=pending.get(m.id);if(!p)return;pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}
  if(m.method==='Runtime.exceptionThrown')report.erroresJS.push(m.params.exceptionDetails.text);
  if(m.method==='Network.responseReceived'&&/\/(predecir|chat)\/$/.test(m.params.response.url))network.set(m.params.requestId,m.params.response);
  if(m.method==='Network.loadingFinished'&&network.has(m.params.requestId)){
   const info=network.get(m.params.requestId);network.delete(m.params.requestId);
   cdp('Network.getResponseBody',{requestId:m.params.requestId}).then(b=>{
    report.respuestas.push({url:info.url,status:info.status,data:JSON.parse(b.base64Encoded?Buffer.from(b.body,'base64').toString('utf8'):b.body)});save();
   }).catch(e=>{report.error_observador=String(e);save();});
  }
 };
 ev=async expression=>{const r=await cdp('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
 const until=async fn=>{const start=Date.now();while(Date.now()-start<180000){if(await fn())return;await wait(100);}throw Error('Condición no alcanzada');};
 const dom=expression=>until(()=>ev('Boolean('+expression+')'));
 const button=t=>`[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(t)})`;
 const click=async expression=>{await ev(`(${expression}).scrollIntoView({block:'center',behavior:'instant'})`);
  const p=await ev(`(()=>{const r=(${expression}).getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2};})()`);
  await cdp('Input.dispatchMouseEvent',{type:'mousePressed',...p,button:'left',clickCount:1});await cdp('Input.dispatchMouseEvent',{type:'mouseReleased',...p,button:'left',clickCount:1});};
 const check=(id,descripcion,aprobado,observado)=>{report.pruebas.push({id,descripcion,aprobado:!!aprobado,observado});save();console.log(id,!!aprobado);};
 shot=async name=>{await cdp('Page.bringToFront');const r=await cdp('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});fs.writeFileSync(path.join(output,name),Buffer.from(r.data,'base64'));};
 await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Network.enable');
 await cdp('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
 await cdp('Page.navigate',{url:'http://127.0.0.1:5173/'});
 await dom("document.querySelector('input[type=file]')");
 const doc=await cdp('DOM.getDocument'),input=await cdp('DOM.querySelector',{nodeId:doc.root.nodeId,selector:'input[type=file]'});
 await cdp('DOM.setFileInputFiles',{nodeId:input.nodeId,files:[photo]});
 await dom(button('Analizar imagen'));await click(button('Analizar imagen'));
 await until(()=>report.respuestas.some(r=>r.url.endsWith('/predecir/')));
 const prediction=report.respuestas.find(r=>r.url.endsWith('/predecir/'));
 check('FOTO-API','Clasificador real devuelve categoría y seis puntuaciones',prediction.status===200&&prediction.data.probabilidades?.length===6,prediction);
 if(prediction.status!==200)throw Error('Fallo del clasificador real');
 report.categoria=prediction.data.diagnostico==='Ulcers'?'Mouth Ulcer':prediction.data.diagnostico;
 await dom(button('Entender el resultado'));await shot('01-prediccion-real.png');await click(button('Entender el resultado'));
 await dom("document.querySelector('#pregunta') && !document.querySelector('.chat').hidden");
 check('FOTO-AVISO','La interfaz advierte que la categoría no es diagnóstico',await ev("document.body.innerText.includes('no un diagnóstico confirmado')"));
 const corpus=new Map(JSON.parse(fs.readFileSync('final_docker/ChatbotRAG/fragmentos/corpus_dental.json','utf8')).map(f=>[f.id,f]));
 const casos=[['¿Qué significa este resultado?',true],['como puedo evitar la gingivitis?',true],['como quitar la caries',true],
  ['¿En qué consiste la hipodoncia?',true],['Que es lo que tengo',false],
  ['Quiero entender por qué el flúor se menciona al hablar de prevenir caries.',true]];
 report.casos_congelados=casos;save();
 for(let i=0;i<casos.length;i++){
  const [pregunta,esperada]=casos[i];await click("document.querySelector('#pregunta')");
  await cdp('Input.insertText',{text:pregunta});await dom("!document.querySelector('button[type=submit]').disabled");await click("document.querySelector('button[type=submit]')");
  await until(()=>report.respuestas.filter(r=>r.url.endsWith('/chat/')).length===i+1);
  const r=report.respuestas.filter(r=>r.url.endsWith('/chat/'))[i];r.pregunta=pregunta;
  check('CHAT-'+(i+1),'API real responde con decisión y categoría correctas',r.status===200&&r.data.informacion_suficiente===esperada&&r.data.categoria_modelo===report.categoria,r);
  const urls=new Set((r.data.fuentes||[]).map(f=>f.url)),es=r.data.evidencias||[];
  check('CITAS-'+(i+1),'Citas literales del corpus y enlaces, o abstención sin citas',esperada?es.length>0&&es.every(e=>corpus.get(e.fragmento_id)?.texto.includes(e.cita)&&urls.has(corpus.get(e.fragmento_id)?.url)):es.length===0&&urls.size===0);
  await dom("!document.querySelector('.chat [role=status]')");
  check('RENDER-'+(i+1),'Respuesta real visible en conversación',await ev(`document.querySelector('[role=log]').innerText.includes(${JSON.stringify(r.data.respuesta||'RESPUESTA_AUSENTE')})`));
  if(i===3)check('CONCEPTO','La definición menciona formación/desarrollo',/form|desarroll/i.test(r.data.respuesta||''));
  if(i===5)check('ALCANCE-FLUOR','La reversión se limita a una fase inicial cuando se afirma',! /revert/i.test(r.data.respuesta||'') || /tempran|inicial|incipient|primeras etapas/i.test(r.data.respuesta||''));
 }
 await click("document.querySelector('details summary')");check('FUENTES','Citas desplegables y enlaces seguros',await ev("document.querySelector('details').open && [...document.querySelectorAll('.chat a')].every(a=>a.rel.includes('noopener'))"));
 await shot('02-chat-real.png');
 const n=await ev("document.querySelectorAll('.mensaje').length");await click(button('Cerrar chat'));await dom(button('Entender el resultado'));await click(button('Entender el resultado'));
 check('HISTORIAL','Cerrar y reabrir conserva la conversación',await ev(`document.querySelectorAll('.mensaje').length===${n}`));
 check('JS','Sin excepciones JavaScript',report.erroresJS.length===0,report.erroresJS);
 report.huellas_fin=hashes();report.linea_base_estable=JSON.stringify(report.huellas_inicio)===JSON.stringify(report.huellas_fin);
 check('VERSION','Sin cambios de código durante el recorrido',report.linea_base_estable);
 report.estado='completa';report.resumen={controles:report.pruebas.length,satisfactorios:report.pruebas.filter(p=>p.aprobado).length,fallidos:report.pruebas.filter(p=>!p.aprobado).map(p=>p.id)};
 save();console.log(JSON.stringify({output,resumen:report.resumen}));process.exitCode=report.resumen.fallidos.length?1:0;
})().catch(async e=>{report.error=String(e.stack||e);try{report.dom=await ev?.('document.body.innerText');await shot?.('fallo.png');}catch{}save();console.error(e);process.exitCode=1;}).finally(()=>{clearTimeout(watchdog);ws?.close();browser.kill();});
