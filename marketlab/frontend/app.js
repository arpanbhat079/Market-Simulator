const form = document.querySelector('#config-form');
const runButton = document.querySelector('#run');
const statusBadge = document.querySelector('#status');
const canvas = document.querySelector('#chart');
const ctx = canvas.getContext('2d');
let points = [];

function setStatus(text, kind='idle') { statusBadge.textContent=text; statusBadge.className=`status ${kind}`; }
function draw() {
  const ratio=window.devicePixelRatio||1, rect=canvas.getBoundingClientRect();
  canvas.width=rect.width*ratio; canvas.height=rect.height*ratio; ctx.setTransform(ratio,0,0,ratio,0,0);
  const w=rect.width,h=rect.height,p={l:45,r:20,t:15,b:25}; ctx.clearRect(0,0,w,h);
  ctx.strokeStyle='#e3e4dd'; ctx.lineWidth=1; ctx.fillStyle='#7b857e'; ctx.font='10px system-ui';
  for(let i=0;i<5;i++){const y=p.t+(h-p.t-p.b)*i/4;ctx.beginPath();ctx.moveTo(p.l,y);ctx.lineTo(w-p.r,y);ctx.stroke();}
  if(!points.length)return;
  const prices=points.map(x=>x.price), spreads=points.map(x=>x.spread).filter(x=>x!==null);
  let min=Math.min(...prices),max=Math.max(...prices); if(max===min){max+=1;min-=1} const pad=(max-min)*.12;min-=pad;max+=pad;
  const x=i=>p.l+(w-p.l-p.r)*(i/Math.max(1,points.length-1)), y=v=>p.t+(max-v)/(max-min)*(h-p.t-p.b);
  ctx.fillText(max.toFixed(2),2,p.t+4);ctx.fillText(min.toFixed(2),2,h-p.b+4);
  ctx.strokeStyle='#176b4d';ctx.lineWidth=2;ctx.beginPath();points.forEach((d,i)=>i?ctx.lineTo(x(i),y(d.price)):ctx.moveTo(x(i),y(d.price)));ctx.stroke();
  if(spreads.length){const smax=Math.max(...spreads,0.01);ctx.strokeStyle='#e77844';ctx.setLineDash([4,4]);ctx.lineWidth=1.5;ctx.beginPath();let started=false;points.forEach((d,i)=>{if(d.spread===null)return;const sy=h-p.b-(d.spread/smax)*(h-p.t-p.b)*.35;started?ctx.lineTo(x(i),sy):ctx.moveTo(x(i),sy);started=true});ctx.stroke();ctx.setLineDash([]);}
}
window.addEventListener('resize',draw);

function showResults(result){
  const values=[['Final price',result.final_price.toFixed(2)],['Realized volatility',(result.realized_volatility*100).toFixed(3)+'%'],['Trades',result.total_trades],['Total volume',result.total_volume]];
  document.querySelector('#summary').innerHTML=values.map(([k,v])=>`<div><span>${k}</span><strong>${v}</strong></div>`).join('');
  document.querySelector('#pnl').innerHTML=result.agent_pnl.map(a=>`<tr><td>${a.agent_id}</td><td>${a.position}</td><td>${a.pnl.toFixed(2)}</td></tr>`).join('')||'<tr><td colspan="3">No agents traded.</td></tr>';
  document.querySelector('#results').classList.remove('hidden');
}

form.addEventListener('submit',async(event)=>{
  event.preventDefault();runButton.disabled=true;points=[];draw();document.querySelector('#empty').hidden=true;document.querySelector('#results').classList.add('hidden');setStatus('Starting…','running');
  const data=Object.fromEntries(new FormData(form));
  const payload={agent_count:+data.agent_count,tick_count:+data.tick_count,volatility:+data.volatility,seed:+data.seed,mix:{market_maker:+data.market_maker,momentum:+data.momentum,noise:+data.noise}};
  try{
    const response=await fetch('/api/simulations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    if(!response.ok)throw new Error((await response.text())||'Could not start simulation');
    const sim=await response.json(), scheme=location.protocol==='https:'?'wss':'ws';
    const socket=new WebSocket(`${scheme}://${location.host}/ws/simulations/${sim.id}`);
    socket.onmessage=({data})=>{const message=JSON.parse(data);if(message.type==='status')setStatus('Running','running');if(message.type==='tick'){points.push(message);draw();document.querySelector('#last-price').textContent=message.price.toFixed(2);document.querySelector('#spread').textContent=message.spread===null?'—':message.spread.toFixed(3);document.querySelector('#volume').textContent=message.cumulative_volume;}if(message.type==='complete'){setStatus('Complete');showResults(message.result);runButton.disabled=false;}if(message.type==='error')throw new Error(message.message)};
    socket.onerror=()=>{setStatus('Connection error','failed');runButton.disabled=false};
  }catch(error){setStatus('Failed','failed');runButton.disabled=false;alert(error.message);}
});
draw();
