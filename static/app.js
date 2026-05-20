let eventSource=null,isRunning=false,isPaused=false;
let waitChartData={labels:[],avgWait:[],maxWait:[]};
let utilChartData={labels:[],util:[],queue:[]};
let waitChart=null,utilChart=null,optChart=null;
const MAX_CHART_POINTS=80;

const sliders=[
  {el:'sliderAC',val:'valAC',suffix:''},
  {el:'sliderDC',val:'valDC',suffix:''},
  {el:'sliderACPower',val:'valACPower',suffix:' kW'},
  {el:'sliderDCPower',val:'valDCPower',suffix:' kW'},
  {el:'sliderInterval',val:'valInterval',suffix:' dk'},
  {el:'sliderDuration',val:'valDuration',suffix:' saat'},
  {el:'sliderSpeed',val:'valSpeed',suffix:'x'},
  {el:'sliderStartHour',val:'valStartHour',suffix:':00'},
];
sliders.forEach(s=>{
  const el=document.getElementById(s.el);
  if(!el)return;
  el.addEventListener('input',e=>{
    document.getElementById(s.val).textContent=e.target.value+s.suffix;
    if(s.el==='sliderSpeed'&&isRunning){
      fetch('/api/speed',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({speed:parseFloat(e.target.value)})});
    }
  });
});

const chartDefaults={
  responsive:true,maintainAspectRatio:false,animation:{duration:300},
  plugins:{legend:{labels:{color:'#94a3b8',font:{family:'Inter',size:11}}}},
  scales:{
    x:{ticks:{color:'#64748b',font:{size:10}},grid:{color:'rgba(255,255,255,0.04)'}},
    y:{ticks:{color:'#64748b',font:{size:10}},grid:{color:'rgba(255,255,255,0.06)'},beginAtZero:true}
  }
};

function initCharts(){
  waitChart=new Chart(document.getElementById('chartWait').getContext('2d'),{
    type:'line',data:{labels:[],datasets:[
      {label:'Ort. Bekleme (dk)',data:[],borderColor:'#00e676',backgroundColor:'rgba(0,230,118,0.1)',tension:.4,fill:true,pointRadius:0,borderWidth:2},
      {label:'Max Bekleme (dk)',data:[],borderColor:'#ff5252',backgroundColor:'rgba(255,82,82,0.05)',tension:.4,fill:false,pointRadius:0,borderWidth:1.5,borderDash:[5,3]},
      {label:'15dk Hedef',data:[],borderColor:'#ffab00',borderWidth:1,borderDash:[8,4],pointRadius:0,fill:false}
    ]},options:{...chartDefaults}
  });
  utilChart=new Chart(document.getElementById('chartUtil').getContext('2d'),{
    type:'line',data:{labels:[],datasets:[
      {label:'Doluluk %',data:[],borderColor:'#00b0ff',backgroundColor:'rgba(0,176,255,0.1)',tension:.4,fill:true,pointRadius:0,borderWidth:2,yAxisID:'y'},
      {label:'Kuyruk',data:[],borderColor:'#e040fb',backgroundColor:'rgba(224,64,251,0.1)',tension:.4,fill:true,pointRadius:0,borderWidth:2,yAxisID:'y1'}
    ]},options:{...chartDefaults,scales:{...chartDefaults.scales,
      y:{...chartDefaults.scales.y,max:100,title:{display:true,text:'%',color:'#64748b'}},
      y1:{position:'right',ticks:{color:'#64748b',font:{size:10}},grid:{display:false},beginAtZero:true,title:{display:true,text:'Araç',color:'#64748b'}}
    }}
  });
}

function renderTrafficBars(currentHour){
  const wrap=document.getElementById('trafficBars');
  const labels=document.getElementById('trafficLabels');
  if(!wrap)return;
  const hours={0:.15,1:.10,2:.08,3:.05,4:.08,5:.20,6:.40,7:.65,8:.85,9:.70,10:.60,11:.75,12:1.0,13:.90,14:.70,15:.65,16:.80,17:1.20,18:1.40,19:1.30,20:1.10,21:.85,22:.55,23:.30};
  let html='',lhtml='';
  for(let h=0;h<24;h++){
    const v=hours[h]||0.5;
    const pct=Math.round(v/1.4*100);
    const isCurrent=h===currentHour;
    const color=isCurrent?'var(--accent-green)':v>1?'var(--accent-red)':v>.7?'var(--accent-amber)':'var(--accent-blue)';
    html+=`<div class="traffic-bar" style="height:${pct}%;background:${color};opacity:${isCurrent?1:.6}" title="${h}:00 - x${v}"></div>`;
    if(h%4===0)lhtml+=`<span>${h}</span>`;else lhtml+=`<span></span>`;
  }
  wrap.innerHTML=html;
  if(labels)labels.innerHTML=lhtml;
}

async function startSim(){
  waitChartData={labels:[],avgWait:[],maxWait:[]};
  utilChartData={labels:[],util:[],queue:[]};
  document.getElementById('eventLog').innerHTML='';
  document.getElementById('progressSection').style.display='block';
  document.getElementById('abandonedList').innerHTML='<span style="color:var(--text-muted);font-size:.75rem">Henüz vazgeçen yok</span>';

  const params={
    num_ac:parseInt(document.getElementById('sliderAC').value),
    num_dc:parseInt(document.getElementById('sliderDC').value),
    ac_power_kw:parseFloat(document.getElementById('sliderACPower').value),
    dc_power_kw:parseFloat(document.getElementById('sliderDCPower').value),
    arrival_interval:parseFloat(document.getElementById('sliderInterval').value),
    sim_duration_hours:parseFloat(document.getElementById('sliderDuration').value),
    speed_multiplier:parseFloat(document.getElementById('sliderSpeed').value),
    start_hour:parseInt(document.getElementById('sliderStartHour').value),
  };

  await fetch('/api/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params)});
  isRunning=true;isPaused=false;
  updateStatusBadge('running');
  document.getElementById('btnStart').disabled=true;
  document.getElementById('btnPause').disabled=false;
  document.getElementById('btnStop').disabled=false;
  disableSliders(true);
  connectSSE();
}

async function stopSim(){
  await fetch('/api/stop',{method:'POST'});
  isRunning=false;
  updateStatusBadge('done');
  document.getElementById('btnStart').disabled=false;
  document.getElementById('btnPause').disabled=true;
  document.getElementById('btnStop').disabled=true;
  disableSliders(false);
  if(eventSource)eventSource.close();
}

async function pauseSim(){
  await fetch('/api/pause',{method:'POST'});
  isPaused=!isPaused;
  document.getElementById('btnPause').textContent=isPaused?'▶':'⏸';
  updateStatusBadge(isPaused?'paused':'running');
}

function disableSliders(d){
  ['sliderAC','sliderDC','sliderACPower','sliderDCPower','sliderInterval','sliderDuration','sliderStartHour'].forEach(id=>{
    const el=document.getElementById(id);if(el)el.disabled=d;
  });
}

function updateStatusBadge(state){
  const badge=document.getElementById('statusBadge');
  const text=document.getElementById('statusText');
  badge.className='header-badge';
  if(state==='running'){badge.classList.add('badge-running');text.textContent='Çalışıyor';}
  else if(state==='paused'){badge.classList.add('badge-paused');text.textContent='Duraklatıldı';}
  else if(state==='done'){badge.classList.add('badge-done');text.textContent='Tamamlandı';}
  else{badge.classList.add('badge-idle');text.textContent='Hazır';}
}

function connectSSE(){
  if(eventSource)eventSource.close();
  eventSource=new EventSource('/api/stream');
  eventSource.onmessage=(e)=>{
    const msg=JSON.parse(e.data);
    if(!msg.snapshot)return;
    const snap=msg.snapshot,stats=snap.stats;
    if(!stats)return;

    document.getElementById('kpiServed').textContent=stats.total_served;
    document.getElementById('kpiAvgWait').textContent=stats.avg_wait;
    document.getElementById('kpiUtil').textContent=stats.utilization+'%';
    document.getElementById('kpiOver15').textContent=stats.over_15_min_count;
    document.getElementById('kpiAbandoned').textContent=stats.total_abandoned;
    document.getElementById('kpiRevenue').textContent=stats.total_revenue_tl.toLocaleString('tr-TR');

    const aw=document.getElementById('kpiAvgWait');
    if(stats.avg_wait>15)aw.style.color='var(--accent-red)';
    else if(stats.avg_wait>10)aw.style.color='var(--accent-amber)';
    else aw.style.color='var(--accent-blue)';

    const pct=stats.sim_duration>0?(stats.current_time/stats.sim_duration*100):0;
    document.getElementById('progressFill').style.width=pct+'%';
    document.getElementById('progressTime').textContent=Math.round(stats.current_time)+' / '+stats.sim_duration+' dk';
    document.getElementById('progressPct').textContent=Math.round(pct)+'%';

    const hi=document.getElementById('hourIndicator');
    if(hi)hi.textContent='🕐 Saat: '+stats.current_hour+':00 (Yoğunluk: x'+stats.traffic_multiplier+')';

    renderTrafficBars(stats.current_hour);
    renderChargers(stats.charger_states||[]);
    renderQueue(stats.waiting_vehicles||[]);
    document.getElementById('queueCount').textContent=(stats.current_queue_ac||0)+'AC + '+(stats.current_queue_dc||0)+'DC';
    renderAbandoned(stats.abandoned_vehicles||[]);
    renderReservations(stats.reservations||[]);

    const timeLabel=Math.round(stats.current_time)+'';
    if(waitChartData.labels.length===0||waitChartData.labels[waitChartData.labels.length-1]!==timeLabel){
      waitChartData.labels.push(timeLabel);waitChartData.avgWait.push(stats.avg_wait);waitChartData.maxWait.push(stats.max_wait);
      if(waitChartData.labels.length>MAX_CHART_POINTS){waitChartData.labels.shift();waitChartData.avgWait.shift();waitChartData.maxWait.shift();}
      waitChart.data.labels=waitChartData.labels;
      waitChart.data.datasets[0].data=waitChartData.avgWait;
      waitChart.data.datasets[1].data=waitChartData.maxWait;
      waitChart.data.datasets[2].data=waitChartData.labels.map(()=>15);
      waitChart.update('none');

      utilChartData.labels.push(timeLabel);utilChartData.util.push(stats.utilization);utilChartData.queue.push(stats.current_queue||0);
      if(utilChartData.labels.length>MAX_CHART_POINTS){utilChartData.labels.shift();utilChartData.util.shift();utilChartData.queue.shift();}
      utilChart.data.labels=utilChartData.labels;
      utilChart.data.datasets[0].data=utilChartData.util;
      utilChart.data.datasets[1].data=utilChartData.queue;
      utilChart.update('none');
    }

    if(msg.events&&msg.events.length>0){
      const logEl=document.getElementById('eventLog');
      msg.events.forEach(ev=>{
        const div=document.createElement('div');div.className='log-entry';
        const tSpan=`<span class="log-time">${ev.time}dk</span>`;
        let cls='log-event',txt='';
        const v=ev.data.vehicle;
        const emoji=v?({'Sedan':'🚗','SUV':'🚙','Ticari':'🚐','Hatchback':'🚗','Pickup':'🛻'}[v.vehicle_type]||'🚗'):'';
        const ct=ev.data.charger_type?`[${ev.data.charger_type}]`:'';
        if(ev.type==='vehicle_arrived'){cls='log-arrive';txt=`${emoji} #${v.vehicle_id} geldi (${v.vehicle_type}, %${v.arrival_battery_pct}, P${v.priority}) ${ct}`;}
        else if(ev.type==='charge_started'){cls='log-start';txt=`⚡ #${v.vehicle_id} şarj başladı ${ct} (bekleme:${v.wait_time}dk, süre:${v.charge_duration}dk)`;}
        else if(ev.type==='charge_completed'){cls='log-done';txt=`✅ #${v.vehicle_id} tamamlandı ${ct} (${v.cost_tl}₺)`;}
        else if(ev.type==='vehicle_abandoned'){cls='log-abandon';txt=`❌ #${v.vehicle_id} kuyruktan ayrıldı (${ev.data.wait_time}dk bekledi)`;}
        else if(ev.type==='reservation_created'){cls='log-reserve';const r=ev.data.reservation;txt=`📋 Rezervasyon #${r.reservation_id} (${r.vehicle_type}, ${r.preferred_charger_type})`;}
        div.innerHTML=`${tSpan}<span class="${cls}">${txt}</span>`;
        logEl.appendChild(div);logEl.scrollTop=logEl.scrollHeight;
      });
    }

    if(msg.finished&&!snap.running){
      isRunning=false;updateStatusBadge('done');
      document.getElementById('btnStart').disabled=false;
      document.getElementById('btnPause').disabled=true;
      document.getElementById('btnStop').disabled=true;
      disableSliders(false);
      if(eventSource)eventSource.close();
    }
  };
}

function renderChargers(states){
  const wrap=document.getElementById('stationVisual');
  if(!states||states.length===0){
    const nac=parseInt(document.getElementById('sliderAC').value);
    const ndc=parseInt(document.getElementById('sliderDC').value);
    let html='';
    for(let i=1;i<=nac;i++)html+=`<div class="charger-unit"><div class="charger-id">AC #${i}</div><div class="charger-type-badge badge-ac">AC</div><div class="charger-icon">🔌</div><div class="charger-bar-bg"><div class="charger-bar ac" style="width:0%"></div></div><div class="charger-info">Boş</div></div>`;
    for(let i=1;i<=ndc;i++)html+=`<div class="charger-unit"><div class="charger-id">DC #${i}</div><div class="charger-type-badge badge-dc">DC</div><div class="charger-icon">⚡</div><div class="charger-bar-bg"><div class="charger-bar dc" style="width:0%"></div></div><div class="charger-info">Boş</div></div>`;
    wrap.innerHTML=html;return;
  }
  let html='';
  states.forEach(s=>{
    const isDC=s.charger_type==='DC';
    const active=s.busy?(isDC?'active':'active-ac'):'';
    const icon=s.busy?(isDC?'⚡':'🔋'):'🔌';
    const badgeCls=isDC?'badge-dc':'badge-ac';
    let info='Boş',pct='',barW='0%';
    if(s.busy&&s.current_vehicle){
      const v=s.current_vehicle;
      const emoji={'Sedan':'🚗','SUV':'🚙','Ticari':'🚐','Hatchback':'🚗','Pickup':'🛻'}[v.vehicle_type]||'🚗';
      info=`${emoji} #${v.vehicle_id}<br>${v.vehicle_type} • P${v.priority}`;
      pct=Math.round(s.progress)+'%';barW=s.progress+'%';
    }
    html+=`<div class="charger-unit ${active}">
      <div class="charger-id">${s.charger_type} #${s.unit_id}</div>
      <div class="charger-type-badge ${badgeCls}">${s.charger_type} ${s.power_kw}kW</div>
      <div class="charger-icon">${icon}</div>
      <div class="charger-pct">${pct}</div>
      <div class="charger-bar-bg"><div class="charger-bar ${isDC?'dc':'ac'}" style="width:${barW}"></div></div>
      <div class="charger-info">${info}</div>
    </div>`;
  });
  wrap.innerHTML=html;
}

function renderQueue(vehicles){
  const area=document.getElementById('queueArea');
  if(!vehicles||vehicles.length===0){area.innerHTML='<span class="queue-empty">Kuyruk boş</span>';return;}
  let html='';
  vehicles.forEach(v=>{
    const cls='queue-p'+v.priority;
    const emoji={'Sedan':'🚗','SUV':'🚙','Ticari':'🚐','Hatchback':'🚗','Pickup':'🛻'}[v.vehicle_type]||'🚗';
    const ct=v.charger_type||'';
    const res=v.has_reservation?'📋':'';
    html+=`<div class="queue-car ${cls}">${emoji}${res} #${v.vehicle_id} P${v.priority} %${v.arrival_battery_pct} [${ct}]</div>`;
  });
  area.innerHTML=html;
}

function renderAbandoned(vehicles){
  const list=document.getElementById('abandonedList');
  if(!vehicles||vehicles.length===0){list.innerHTML='<span style="color:var(--text-muted);font-size:.75rem">Henüz vazgeçen yok</span>';return;}
  let html='';
  vehicles.forEach(v=>{
    const emoji={'Sedan':'🚗','SUV':'🚙','Ticari':'🚐','Hatchback':'🚗','Pickup':'🛻'}[v.vehicle_type]||'🚗';
    html+=`<div class="abandoned-item">${emoji} #${v.vehicle_id} ${v.vehicle_type} (${v.charger_type}) <span class="wait-badge">${v.wait_time}dk bekledi</span></div>`;
  });
  list.innerHTML=html;
}

function renderReservations(reservations){
  const list=document.getElementById('resList');
  if(!list)return;
  if(!reservations||reservations.length===0){list.innerHTML='<span style="color:var(--text-muted);font-size:.7rem">Rezervasyon yok</span>';return;}
  let html='';
  reservations.forEach(r=>{
    const stCls=r.status==='active'?'res-active':r.status==='used'?'res-used':'';
    const stText=r.status==='active'?'Aktif':r.status==='used'?'Kullanıldı':'Süresi Doldu';
    html+=`<div class="res-item"><span>#${r.reservation_id} ${r.vehicle_type} [${r.preferred_charger_type}]</span><span class="res-status ${stCls}">${stText}</span></div>`;
  });
  list.innerHTML=html;
}

async function addReservation(){
  if(!isRunning)return alert('Önce simülasyonu başlatın!');
  const vt=document.getElementById('resVehicle').value;
  const ct=document.getElementById('resCharger').value;
  await fetch('/api/reservation',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({vehicle_type:vt,charger_type:ct,time_offset:30})});
}

function openOptimize(){document.getElementById('modalOverlay').classList.add('active');document.getElementById('optLoading').style.display='none';document.getElementById('optResults').style.display='none';}
function closeOptimize(){document.getElementById('modalOverlay').classList.remove('active');}

async function runOptimize(){
  document.getElementById('optLoading').style.display='block';
  document.getElementById('optResults').style.display='none';
  document.getElementById('btnRunOpt').disabled=true;
  const params={max_dc_chargers:10,dc_power_kw:parseFloat(document.getElementById('sliderDCPower').value),ac_power_kw:parseFloat(document.getElementById('sliderACPower').value),num_ac:parseInt(document.getElementById('sliderAC').value),arrival_interval:parseFloat(document.getElementById('sliderInterval').value),sim_duration_hours:parseFloat(document.getElementById('sliderDuration').value),runs:3};
  const res=await fetch('/api/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params)});
  const data=await res.json();
  document.getElementById('optLoading').style.display='none';
  document.getElementById('optResults').style.display='block';
  document.getElementById('btnRunOpt').disabled=false;
  document.getElementById('optResultNum').textContent=data.optimal_dc_chargers||'—';
  document.getElementById('optResultDesc').textContent=data.optimal_dc_chargers?`${data.optimal_dc_chargers} DC ünite ile hedef karşılanır`:'Hedef karşılanamadı';
  const tbody=document.getElementById('optTableBody');tbody.innerHTML='';
  data.results.forEach(r=>{
    const tr=document.createElement('tr');
    if(r.num_dc_chargers===data.optimal_dc_chargers)tr.className='optimal';
    tr.innerHTML=`<td><strong>${r.num_dc_chargers}</strong></td><td>${r.num_ac_chargers}</td><td>${r.avg_wait}dk</td><td>${r.max_wait}dk</td><td>${r.avg_over_15}</td><td>${r.avg_abandoned}</td><td>${r.meets_target?'✅':'❌'}</td>`;
    tbody.appendChild(tr);
  });
  if(optChart)optChart.destroy();
  optChart=new Chart(document.getElementById('chartOpt').getContext('2d'),{
    type:'bar',data:{labels:data.results.map(r=>r.num_dc_chargers+' DC'),datasets:[{label:'Ort. Bekleme (dk)',data:data.results.map(r=>r.avg_wait),backgroundColor:data.results.map(r=>r.meets_target?'rgba(0,230,118,0.6)':'rgba(255,82,82,0.6)'),borderColor:data.results.map(r=>r.meets_target?'#00e676':'#ff5252'),borderWidth:1,borderRadius:6}]},
    options:{...chartDefaults}
  });
}

document.addEventListener('DOMContentLoaded',()=>{initCharts();renderChargers([]);renderTrafficBars(6);});
