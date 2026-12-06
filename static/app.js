const $ = (selector) => document.querySelector(selector);
let data = null;
let language = "ca";
let currentUserId = null;
let selectedTypeId = null;
let theme = "system";

const translations = {
  ca: {
    today:"Avui", analytics:"Analítica", settings:"Configuració", worked:"Temps treballat",
    assigned:"Temps imputat", startDay:"Iniciar Jornada", pause:"Pausa", resume:"Reprendre",
    finishDay:"Finalitzar Jornada", startTask:"Iniciar Tasca", manualTask:"Afegir tasca manual",
    description:"Descripció", tasks:"Tasques", personalDistribution:"Percentatges individuals del dia",
    period:"Període", week:"Aquesta setmana", month:"Aquest mes", lastMonth:"Mes passat",
    custom:"Rang personalitzat", team:"Tot l'equip", pdf:"Informe PDF", csv:"Exportar CSV",
    summary:"Resum", taskType:"Tipus de tasca", hours:"Hores", percentage:"% sobre el total",
    environment:"Entorn", dataFile:"Fitxer de dades", theme:"Tema", light:"Clar", dark:"Fosc",
    system:"Sistema", changeLocation:"Canviar ubicació del fitxer .json",
    openFolder:"Obrir carpeta", import:"Fusionar / Importar .json d'un company"
  },
  es: {
    today:"Hoy", analytics:"Analítica", settings:"Configuración", worked:"Tiempo trabajado",
    assigned:"Tiempo imputado", startDay:"Iniciar Jornada", pause:"Pausa", resume:"Reanudar",
    finishDay:"Finalizar Jornada", startTask:"Iniciar Tarea", manualTask:"Añadir tarea manual",
    description:"Descripción", tasks:"Tareas", personalDistribution:"Porcentajes individuales del día",
    period:"Período", week:"Esta semana", month:"Este mes", lastMonth:"Mes pasado",
    custom:"Rango personalizado", team:"Todo el equipo", pdf:"Informe PDF", csv:"Exportar CSV",
    summary:"Resumen", taskType:"Tipo de tarea", hours:"Horas", percentage:"% sobre el total",
    environment:"Entorno", dataFile:"Archivo de datos", theme:"Tema", light:"Claro", dark:"Oscuro",
    system:"Sistema", changeLocation:"Cambiar ubicación del archivo .json",
    openFolder:"Abrir carpeta", import:"Fusionar / Importar .json de un compañero"
  }
};

const pad = (n) => String(n).padStart(2,"0");
const today = () => new Date().toISOString().slice(0,10);
const nowTime = () => { const d = new Date(); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };
const duration = (start, end) => {
  if (!start) return 0;
  const [sh,sm] = start.split(":").map(Number);
  const [eh,em] = (end || nowTime()).split(":").map(Number);
  return Math.max(0, eh*60+em-(sh*60+sm));
};
const displayDuration = (minutes) => `${Math.floor(minutes/60)}h ${pad(minutes%60)}m`;
const nameForType = (type) => language === "ca" ? type.nomCa : type.nomEs;
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;" }[c]));

function tr(key) { return translations[language][key] || key; }
function applyTranslations() {
  document.querySelectorAll("[data-t]").forEach(el => el.textContent = tr(el.dataset.t));
  $("#language").textContent = language.toUpperCase();
  document.documentElement.lang = language;
}

async function load() {
  data = await fetch("/api/data").then(r => r.json());
  currentUserId = data.usuaris.find(u => u.actiu)?.id;
  selectedTypeId = data.tipusTasques.find(t => t.actiu)?.id;
  renderAll();
  const info = await fetch("/api/info").then(r => r.json());
  $("#environmentName").textContent = `${info.environment} · ${info.mode}`;
  $("#dataPath").textContent = info.path;
  $("#dataPathCard").textContent = info.path;
}

async function save() {
  await fetch("/api/save", {method:"POST",headers:{ "Content-Type":"application/json" },body:JSON.stringify(data)});
  renderAll();
}

function renderAll() {
  applyTranslations();
  renderProfile();
  renderTypes();
  renderJourney();
  renderTasks();
  renderPersonalDistribution();
  renderAnalytics();
}

function renderProfile() {
  const profile = $("#profile");
  profile.innerHTML = data.usuaris.filter(u => u.actiu).map(u => `<option value="${u.id}" ${u.id===currentUserId?"selected":""}>${esc(u.nom)}</option>`).join("");
  const user = data.usuaris.find(u => u.id === currentUserId);
  $("#avatar").textContent = (user?.nom || "").split(" ").map(n => n[0]).join("");
  $("#avatar").style.background = user?.colorAvatar || "#64748b";
  const team = $("#teamFilter");
  team.innerHTML = `<option value="all">${esc(tr("team"))}</option>` + data.usuaris.map(u => `<option value="${u.id}">${esc(u.nom)}</option>`).join("");
  $("#adminFilterLabel").hidden = user?.rol !== "admin";
}

function journey() {
  return data.jornades.find(j => j.usuariId === currentUserId && j.data === today());
}

function renderTypes() {
  $("#typePicker").innerHTML = data.tipusTasques.filter(t => t.actiu).map(type =>
    `<button class="${type.id===selectedTypeId?"selected":""}" style="--type:${type.color}" data-type="${type.id}"><span></span><b>${esc(nameForType(type))}</b></button>`
  ).join("");
  document.querySelectorAll("#typePicker button").forEach(button => button.onclick = () => { selectedTypeId = button.dataset.type; renderTypes(); });
  $("#manualType").innerHTML = data.tipusTasques.map(t => `<option value="${t.id}">${esc(nameForType(t))}</option>`).join("");
}

function renderJourney() {
  const day = journey();
  const status = $("#journeyStatus");
  const dot = $("#statusDot");
  dot.className = "status-dot " + (day?.estat || "");
  status.textContent = day?.estat === "en_curs" ? "Jornada activa" : day?.estat === "en_pausa" ? tr("pause") : tr("today");
  $("#journeyTime").textContent = `${day?.horaIniciJornada || "--:--"} — ${day?.horaFiJornada || nowTime()}`;
  $("#startJourney").hidden = !!day;
  $("#pauseJourney").hidden = !day || day.estat === "finalitzada";
  $("#finishJourney").hidden = !day || day.estat === "finalitzada";
  $("#pauseJourney span").textContent = day?.estat === "en_pausa" ? tr("resume") : tr("pause");
  const tasks = todayTasks();
  let worked = 0;
  if (day) {
    worked = duration(day.horaIniciJornada, day.horaFiJornada);
    const paused = day.pauses.reduce((sum,p) => sum + duration(p.inici,p.fi),0);
    worked = Math.max(0, worked-paused);
  }
  let assigned = tasks.reduce((sum, task) => sum + (task.horaFi ? task.duradaMinuts : duration(task.horaInici, task.horaFi)),0);
  $("#worked").textContent = displayDuration(worked);
  $("#assigned").textContent = displayDuration(assigned);
  $("#assignedShort").textContent = assigned >= 60 ? `${(assigned/60).toFixed(1)}h` : `${assigned}m`;
}

function todayTasks() {
  const ids = new Set(data.jornades.filter(j => j.usuariId===currentUserId && j.data===today()).map(j => j.id));
  return data.tasques.filter(t => ids.has(t.jornadaId));
}

function activeTask() { return todayTasks().find(t => !t.horaFi); }

function renderTasks() {
  const tasks = todayTasks().sort((a,b) => a.horaInici.localeCompare(b.horaInici));
  $("#taskList").innerHTML = tasks.length ? tasks.map(task => {
    const type = data.tipusTasques.find(t => t.id===task.tipusTascaId);
    const mins = task.horaFi ? task.duradaMinuts : duration(task.horaInici, null);
    return `<article class="task-row"><span class="task-color" style="background:${type?.color}"></span><div class="task-time"><b>${task.horaInici}</b><span>${task.horaFi || nowTime()}</span></div><div class="task-copy"><span style="color:${type?.color}">${esc(nameForType(type))}</span><b>${esc(task.descripcio)}</b></div><div class="task-duration">${displayDuration(mins)}</div><div class="task-actions"><button class="resume-task" data-id="${task.id}" title="Reprendre">▶</button><button class="delete-task" data-id="${task.id}" title="Eliminar">×</button></div></article>`;
  }).join("") : `<div class="empty">No hi ha tasques avui</div>`;
  document.querySelectorAll(".delete-task").forEach(button => button.onclick = () => { data.tasques = data.tasques.filter(t => t.id!==button.dataset.id); save(); });
  document.querySelectorAll(".resume-task").forEach(button => button.onclick = () => resumeTask(button.dataset.id));
  const seen = new Set();
  const recent = [...tasks].reverse().filter(task => {
    const key = `${task.tipusTascaId}-${task.descripcio}`;
    if (seen.has(key)) return false;
    seen.add(key); return true;
  }).slice(0,3);
  $("#recent").innerHTML = recent.length ? `<span>Recent</span>` + recent.map(task => `<button class="recent-task" data-id="${task.id}">${esc(task.descripcio)} ＋</button>`).join("") : "";
  document.querySelectorAll(".recent-task").forEach(button => button.onclick = () => resumeTask(button.dataset.id));
  $("#startTask").innerHTML = activeTask() ? `✓ <span>${esc(tr("finishDay"))}</span>` : `▶ <span>${esc(tr("startTask"))}</span>`;
  $("#startTask").disabled = !journey() || journey().estat==="finalitzada";
}

function renderPersonalDistribution() {
  const tasks = todayTasks();
  const total = tasks.reduce((sum,t) => sum+(t.horaFi?t.duradaMinuts:duration(t.horaInici,null)),0);
  const items = data.tipusTasques.map(type => {
    const mins = tasks.filter(t=>t.tipusTascaId===type.id).reduce((sum,t)=>sum+(t.horaFi?t.duradaMinuts:duration(t.horaInici,null)),0);
    return {type,mins,percent:total?Math.round(mins/total*100):0};
  }).filter(x=>x.mins);
  let cursor = 0;
  const stops = items.map(item => { const start=cursor; cursor += total?item.mins/total*100:0; return `${item.type.color} ${start}% ${cursor}%`; });
  $("#personalDonut").style.background = stops.length ? `conic-gradient(${stops.join(",")})` : "conic-gradient(#e8ebf1 0 100%)";
  $("#personalLegend").innerHTML = items.map(item => `<div><span style="background:${item.type.color}"></span><b>${esc(nameForType(item.type))}</b><strong>${item.percent}%</strong></div>`).join("");
}

function renderAnalytics() {
  const period = $("#period").value;
  const [start,end] = dateRange(period);
  const teamUser = $("#teamFilter").value || "all";
  const journeys = data.jornades.filter(j=>j.data>=start && j.data<=end && (teamUser==="all"||j.usuariId===teamUser));
  const ids = new Set(journeys.map(j=>j.id));
  const tasks = data.tasques.filter(t=>ids.has(t.jornadaId));
  const byType = data.tipusTasques.map(type=>{
    const entries = tasks.filter(t=>t.tipusTascaId===type.id);
    const mins = entries.reduce((sum,t)=>sum+(t.horaFi?t.duradaMinuts:duration(t.horaInici,null)),0);
    return {type, count:entries.length, mins};
  }).filter(x=>x.mins);
  const total = byType.reduce((sum,x)=>sum+x.mins,0);
  let cursor=0;
  const stops=byType.map(x=>{const start=cursor;cursor+=total?x.mins/total*100:0;return `${x.type.color} ${start}% ${cursor}%`;});
  $("#analyticsDonut").style.background=stops.length?`conic-gradient(${stops.join(",")})`:"conic-gradient(#e8ebf1 0 100%)";
  $("#analyticsTotal").textContent=`${(total/60).toFixed(1)}h`;
  const groups=new Map();
  journeys.forEach(j=>{const mins=tasks.filter(t=>t.jornadaId===j.id).reduce((sum,t)=>sum+(t.horaFi?t.duradaMinuts:duration(t.horaInici,null)),0);groups.set(j.data,(groups.get(j.data)||0)+mins/60);});
  const max=Math.max(1,...groups.values());
  $("#dailyBars").innerHTML=[...groups.entries()].map(([day,hours])=>`<div class="bar-column"><i style="height:${Math.max(4,hours/max*170)}px"></i><span>${esc(day.slice(5))}</span></div>`).join("");
  $("#summaryBody").innerHTML=byType.map(x=>`<tr><td><span style="background:${x.type.color}"></span>${esc(nameForType(x.type))}</td><td>${x.count}</td><td>${(x.mins/60).toFixed(2)} h</td><td><div class="percent-bar"><i style="width:${total?x.mins/total*100:0}%;background:${x.type.color}"></i></div>${total?Math.round(x.mins/total*100):0}%</td></tr>`).join("") || `<tr><td colspan="4">No hi ha dades</td></tr>`;
}

function dateRange(period) {
  const end=new Date();
  const start=new Date();
  if(period==="today") return [today(),today()];
  if(period==="week") {start.setDate(start.getDate()-6);return [start.toISOString().slice(0,10),today()];}
  if(period==="month") {start.setDate(1);return [start.toISOString().slice(0,10),today()];}
  if(period==="lastMonth") {start.setMonth(start.getMonth()-1,1);end.setDate(0);return [start.toISOString().slice(0,10),end.toISOString().slice(0,10)];}
  return [$("#customStart").value||today(),$("#customEnd").value||today()];
}

function startJourney() {
  if(journey()) return;
  data.jornades.push({id:`jd-${currentUserId}-${Date.now()}`,usuariId:currentUserId,data:today(),horaIniciJornada:nowTime(),horaFiJornada:null,pauses:[],estat:"en_curs"});
  save();
}

function togglePause() {
  const day=journey(); if(!day)return;
  if(day.estat==="en_pausa") {
    const pause=[...day.pauses].reverse().find(p=>!p.fi); if(pause)pause.fi=nowTime();
    day.estat="en_curs";
  } else {day.pauses.push({inici:nowTime(),fi:null});day.estat="en_pausa";}
  save();
}

function finishJourney() {
  const day=journey(); if(!day)return;
  day.horaFiJornada=nowTime();day.estat="finalitzada";
  day.pauses.forEach(p=>{if(!p.fi)p.fi=nowTime();});
  todayTasks().forEach(task=>{if(!task.horaFi){task.horaFi=nowTime();task.duradaMinuts=duration(task.horaInici,task.horaFi);}});
  save();
}

function startTask() {
  const day=journey(); if(!day||day.estat==="finalitzada")return;
  const active=activeTask();
  if(active) {active.horaFi=nowTime();active.duradaMinuts=duration(active.horaInici,active.horaFi);save();return;}
  data.tasques.push({id:`task-${Date.now()}`,usuariId:currentUserId,jornadaId:day.id,tipusTascaId:selectedTypeId,horaInici:nowTime(),horaFi:null,duradaMinuts:0,descripcio:$("#taskDescription").value.trim()||nameForType(data.tipusTasques.find(t=>t.id===selectedTypeId))});
  $("#taskDescription").value="";
  save();
}

function resumeTask(id) {
  const original=data.tasques.find(t=>t.id===id); if(!original)return;
  selectedTypeId=original.tipusTascaId;
  $("#taskDescription").value=original.descripcio;
  startTask();
}

function openManual() {$("#manualModal").hidden=false;}
function closeManual() {$("#manualModal").hidden=true;}
function saveManual() {
  const day=journey(); if(!day)return;
  const start=$("#manualStart").value,end=$("#manualEnd").value;
  data.tasques.push({id:`task-${Date.now()}`,usuariId:currentUserId,jornadaId:day.id,tipusTascaId:$("#manualType").value,horaInici:start,horaFi:end,duradaMinuts:duration(start,end),descripcio:$("#manualDescription").value.trim()||nameForType(data.tipusTasques.find(t=>t.id===$("#manualType").value))});
  closeManual();save();
}

$("#profile").onchange=(event)=>{currentUserId=event.target.value;renderAll();};
$("#language").onclick=()=>{language=language==="ca"?"es":"ca";renderAll();};
document.querySelectorAll(".nav").forEach(button=>button.onclick=()=>{document.querySelectorAll(".nav").forEach(b=>b.classList.remove("active"));button.classList.add("active");document.querySelectorAll(".view").forEach(v=>v.classList.remove("active"));$(`#view-${button.dataset.view}`).classList.add("active");});
document.querySelectorAll("[data-theme]").forEach(button=>button.onclick=()=>{theme=button.dataset.theme;document.querySelectorAll("[data-theme]").forEach(b=>b.classList.remove("selected"));button.classList.add("selected");applyTheme();});
function applyTheme(){const dark=theme==="dark"||(theme==="system"&&matchMedia("(prefers-color-scheme: dark)").matches);document.documentElement.classList.toggle("dark",dark);}
$("#startJourney").onclick=startJourney;$("#pauseJourney").onclick=togglePause;$("#finishJourney").onclick=finishJourney;$("#startTask").onclick=startTask;
$("#openManual").onclick=openManual;$("#closeManual").onclick=closeManual;$("#saveManual").onclick=saveManual;
$("#taskDescription").onkeydown=(event)=>{if(event.key==="Enter")startTask();};
$("#period").onchange=()=>{$("#customStart").hidden=$("#customEnd").hidden=$("#period").value!=="custom";renderAnalytics();};
$("#customStart").onchange=renderAnalytics;$("#customEnd").onchange=renderAnalytics;$("#teamFilter").onchange=renderAnalytics;
$("#printReport").onclick=()=>window.print();
$("#exportCsv").onclick=()=>window.location="/api/export/csv";

$("#changeLocation").onclick=async()=>{
  if(window.pywebview) {
    const path=await window.pywebview.api.choose_directory();
    if(path){$("#dataPath").textContent=path;$("#dataPathCard").textContent=path;data=await fetch("/api/data").then(r=>r.json());renderAll();}
  } else alert("La selecció nativa està disponible a l'aplicació d'escriptori.");
};
$("#openFolder").onclick=()=>{
  if(window.pywebview)window.pywebview.api.open_folder($("#dataPath").textContent);
  else alert($("#dataPath").textContent);
};
$("#importJson").onclick=()=>{
  if(window.pywebview)window.pywebview.api.choose_import().then(async result=>{
    if(!result)return;
    data=result;
    renderAll();
  });
  else $("#importFile").click();
};
$("#importFile").onchange=async()=>{
  const file=$("#importFile").files[0];if(!file)return;
  const form=new FormData();form.append("file",file);
  data=await fetch("/api/import",{method:"POST",body:form}).then(r=>r.json());renderAll();
};

setInterval(()=>{$("#clock").textContent=new Date().toLocaleTimeString(language==="ca"? "ca-ES":"es-ES",{hour:"2-digit",minute:"2-digit",second:"2-digit"});$("#dateLabel").textContent=new Date().toLocaleDateString(language==="ca"? "ca-ES":"es-ES",{weekday:"long",day:"numeric",month:"long"});renderJourney();renderTasks();},1000);
applyTheme();
load();
