const {JSDOM}=require('jsdom');const fs=require('fs');
const D=new JSDOM(fs.readFileSync('index.html','utf8'),{runScripts:'dangerously',beforeParse(w){w.ResizeObserver=class{observe(){}}}}).window.document;
const out=[];D.querySelectorAll('.say').forEach(e=>e.innerHTML.split('<br>').forEach(h=>out.push(['accept',h.replace(/<[^>]+>/g,'').replace(/^For the \w+: /,'')])));
D.querySelectorAll('#ref tr td:first-child,.no').forEach(e=>out.push(['refuse',e.textContent.replace(/[“”]/g,'')]));
D.querySelectorAll('p').forEach(p=>(p.textContent.match(/“[^”]{40,}”/g)||[]).forEach(q=>{let s=q.slice(1,-1);if(!s.endsWith('.'))s+='.';out.push([/already know|A guard must/.test(s)?'refuse':'accept',s])}));
fs.writeFileSync('sents.json',JSON.stringify(out));
