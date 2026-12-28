const API_URL = "https://tboo.ru/gpn/data.json";
const STATIONS = {41:"Фронтовых Бригад, 14А",6:"Космонавтов, 102",16:"Кислородная, 7/1",131:"Коммунистическая, 139",20:"Двуреченск, Заводская, 2",132:"Дублёр Сибирского тракта, 3-й км",136:"Дублёр Сибирского тракта, 5-й км",143:"Высоцкого, 1А"};
const HINTS = {41:"Фронтовых Бригад",6:"Космонавтов",16:"Кислородная",131:"Коммунистическая",20:"Заводская",132:"Дублер Сибирского тракта",136:"Дублер Сибирского тракта",143:"Высоцкого"};
const FUELS = {"92":"АИ-92","95":"АИ-95"};
const LIMITS = {41:"Бензин: до 60 л за одну заправку",6:"Бензин: до 60 л за одну заправку",16:"Бензин: до 60 л за одну заправку",131:"Бензин: до 60 л за одну заправку",132:"Бензин: до 60 л за одну заправку",136:"Бензин: до 60 л за одну заправку",143:"Бензин: до 60 л за одну заправку"};
const MAIN_KB={keyboard:[["⛽ Бензин: наличие и цены"],["🚗 Автоуслуги"],["⚙️ Управление"]],resize_keyboard:true};
const AUTO_KB={keyboard:[["🚿 Мойки самообслуживания"],["🧽 Ручные автомойки"],["🤖 Автоматические мойки"],["✨ Детейлинг и уход"],["🚗 Автомагазины"],["↩️ Назад"]],resize_keyboard:true};
const MGMT_KB={keyboard:[["📍 Список АЗС"],["⚙️ Настройки"],["🔔 Включить уведомления"],["🔕 Отключить уведомления"],["📊 Статистика"],["↩️ Назад"]],resize_keyboard:true};
const SERVICE_TEXT={
"🚿 Мойки самообслуживания":"🚿 МОЙКИ САМООБСЛУЖИВАНИЯ — УРАЛМАШ И ЭЛЬМАШ\n• Мой Сам! — ул. Бабушкина, 2А\n• AVM — ул. Фронтовых Бригад, 2Б\n• 100cars — пр. Космонавтов, 21А\n• Мойка самообслуживания — ул. Культуры, 44\n• Star Wash — ул. Старых Большевиков, 1А, корп. 4\nПеред поездкой уточняйте режим работы и тарифы.",
"🧽 Ручные автомойки":"🧽 РУЧНЫЕ АВТОМОЙКИ — УРАЛМАШ И ЭЛЬМАШ\n• AQUAservice — ул. Бакинских Комиссаров, 2Б\n• G-studio — ул. Ильича, 47\n• DV Wash — ул. Ильича, 31А\n• Формула X — ул. Восстания, 32Б\n• DeLorean и R66 — пр. Космонавтов, 64\n• Oasis — ул. Старых Большевиков, 2АИ\n• Канистра — ул. Донбасская, 43\nГрафик и цены уточняйте перед поездкой.",
"🤖 Автоматические мойки":"🤖 АВТОМАТИЧЕСКИЕ И БЕСКОНТАКТНЫЕ МОЙКИ\n• Aquagizer — ул. Таганская, 66\n• Гейзер — ул. Восстания, 114А\n• Автомойка — пр. Космонавтов, 107Б\n• Автомойка — ул. Учителей, 38АД\n• Автомойка — ул. Фронтовых Бригад, 18, корп. 2\nДанные справочные, тип оборудования и график уточняйте.",
"✨ Детейлинг и уход":"✨ ДЕТЕЙЛИНГ И УХОД\n• MSV Detailing&Wash — ул. Фронтовых Бригад, 15, корп. 36\n• Rox Глазурит — ул. Фронтовых Бригад, 27А\n• AutoSpa — ул. Восстания, 25А\n• Тон24 — пр. Космонавтов, 64\n• Detailing House Ekb — ул. Артинская, 16/1\nСтоимость и запись уточняйте у исполнителей.",
"🚗 Автомагазины":"🚗 АВТОМАГАЗИНЫ И ЗАПЧАСТИ\n• Азия — Донбасская, 4\n• Сегун — Кировградская, 39\n• Автотрон — Победы, 35\n• Автодом Илва — Бакинских Комиссаров, 68\n• Корей Парк — Победы, 45\n• ФордУрал — Ломоносова, 20Б\n• Маслёнка — Машиностроителей, 31А\nПеред поездкой уточняйте адрес, наличие и режим работы."
};
function freshState(){return {chats:[],snapshot:null,stats:{users:{},starts:0,commands:{},days:{},notifications:{}}};}
async function loadState(env){
 try{const raw=await env.STATE.get("bot-state");if(!raw)return freshState();const s=JSON.parse(raw),d=freshState();return {...d,...s,chats:Array.isArray(s.chats)?s.chats:[],stats:{...d.stats,...(s.stats||{}),users:s.stats?.users||{},commands:s.stats?.commands||{},days:s.stats?.days||{},notifications:s.stats?.notifications||{}}};}
 catch(e){console.error("loadState failed",e);return freshState();}
}
async function saveState(env,s){await env.STATE.put("bot-state",JSON.stringify(s));}
async function tg(env,method,payload){
 const r=await fetch("https://api.telegram.org/bot"+env.BOT_TOKEN+"/"+method,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(payload)});
 const j=await r.json();if(!j.ok)throw new Error("Telegram "+method+": "+(j.description||"unknown error"));return j.result;
}
async function send(env,chat_id,text,reply_markup){const p={chat_id,text,disable_web_page_preview:true};if(reply_markup)p.reply_markup=reply_markup;return tg(env,"sendMessage",p);}
function localDay(){return new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Yekaterinburg",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());}
function activity(s,user,command){
 if(!user)return;const now=new Date().toISOString(),key=String(user.id),st=s.stats,u=st.users[key]||{first_seen:now,last_seen:now};
 Object.assign(u,{last_seen:now,first_name:user.first_name||"",last_name:user.last_name||"",username:user.username||""});st.users[key]=u;st.commands[command]=(st.commands[command]||0)+1;if(command==="start")st.starts++;
 const day=st.days[localDay()]||(st.days[localDay()]={users:[],events:{}});if(!day.users.includes(key))day.users.push(key);day.events[command]=(day.events[command]||0)+1;
 const cutoff=new Date(Date.now()-90*86400000).toISOString().slice(0,10);for(const k of Object.keys(st.days))if(k<cutoff)delete st.days[k];
}
function notificationStat(s,kind,ok){
 const st=s.stats.notifications,b=st[kind]||(st[kind]={sent:0,failed:0});b[ok?"sent":"failed"]++;
 const d=st.days?.[localDay()]||s.stats.days[localDay()]||(s.stats.days[localDay()]={users:[],events:{}});d.notifications=d.notifications||{};const db=d.notifications[kind]||(d.notifications[kind]={sent:0,failed:0});db[ok?"sent":"failed"]++;
}
function fuelText(v){return v===true?"🟢 ЕСТЬ":v===false?"🔴 НЕТ":"⚪ НЕТ ДАННЫХ";}
function priceText(v){if(v===null||v===undefined||v==="")return null;const m=String(v).match(/\d+(?:[.,]\d+)?/);if(!m)return null;const n=Number(m[0].replace(",", "."));return n>0?n.toFixed(2).replace(".",",")+" ₽":null;}
function priceNumber(v){if(v===null||v===undefined||v==="")return null;const m=String(v).match(/\d+(?:[.,]\d+)?/);if(!m)return null;const n=Number(m[0].replace(",", "."));return n>0?Math.round(n*100)/100:null;}
async function fetchSnapshot(){
 let last;
 for(let attempt=1;attempt<=3;attempt++)try{
  const r=await fetch(API_URL,{headers:{"User-Agent":"Mozilla/5.0 (compatible; UralmashFuelBot/1.0)","Accept":"application/json, text/plain, */*","Referer":"https://tboo.ru/gpn/"}});
  if(!r.ok)throw new Error("Fuel API HTTP "+r.status);const data=await r.json();if(!data||!Array.isArray(data.stations))throw new Error("Unexpected fuel API format");
  const found={};
  for(const station of data.stations){
   if(!station||String(station.b||"").toUpperCase()!=="GPN")continue;
   const addr=String(station.a||""),city=String(station.c||""),m=String(station.n||"").match(/№\s*0*(\d+)/);let id=m?Number(m[1]):null;
   if(id!==20&&(addr+" "+city).toLowerCase().includes("двуреченск")&&addr.toLowerCase().includes("заводская"))id=20;
   if(!Object.hasOwn(STATIONS,id)||!(addr+" "+city).toLowerCase().includes(HINTS[id].toLowerCase()))continue;
   const flags={},prices={};for(const item of(Array.isArray(station.f)?station.f:[])){
    if(!Array.isArray(item)||item.length<3)continue;const code=String(item[0]),raw=item[2];if(!Object.hasOwn(FUELS,code))continue;
    if([0,1,false,true].includes(raw))flags[code]=Boolean(raw);else if(["0","1"].includes(String(raw).trim()))flags[code]=String(raw).trim()==="1";
    if(item[1]!==null&&item[1]!==undefined&&item[1]!=="")prices[code]=item[1];
   }
   found[String(id)]={"92":flags["92"]??null,"95":flags["95"]??null,_prices:prices};
  }
  if(!Object.keys(found).length)throw new Error("No tracked stations found in API response");return found;
 }catch(e){last=e;if(attempt<3)await new Promise(r=>setTimeout(r,attempt*1000));}
 throw last||new Error("Fuel API unavailable");
}
function statusText(snapshot){
 const lines=["Текущая ситуация на АЗС:\n"];
 for(const[id,address]of Object.entries(STATIONS)){const v=snapshot[id]||{};lines.push("📍 "+address);lines.push("⛽ "+(LIMITS[id]||"Лимит: нет подтверждённых данных"));
  for(const[code,name]of Object.entries(FUELS)){let line=name+": "+fuelText(v[code]);const p=priceText(v._prices?.[code]);if(p)line+=" — "+p;lines.push(line);}lines.push("");
 }return lines.join("\n");
}
function statsText(s){
 const users=Object.values(s.stats.users),now=Date.now(),active=n=>users.filter(u=>Date.parse(u.last_seen)>=now-n*86400000).length,fresh=n=>users.filter(u=>Date.parse(u.first_seen)>=now-n*86400000).length,total=(k,f)=>s.stats.notifications[k]?.[f]||0;
 const labels={status:"Проверка бензина",self_washes:"Мойки самообслуживания",hand_washes:"Ручные автомойки",automatic_washes:"Автоматические мойки",detailing:"Детейлинг",autoshops:"Автомагазины",gasstations:"Список АЗС",settings:"Настройки"};
 const popular=Object.entries(labels).map(([k,v])=>[s.stats.commands[k]||0,v]).filter(x=>x[0]).sort((a,b)=>b[0]-a[0]).slice(0,5).map(x=>"• "+x[1]+": "+x[0]).join("\n")||"Пока нет данных";
 const today=new Date(new Date().toLocaleString("en-US",{timeZone:"Asia/Yekaterinburg"})),days=[];
 for(let i=6;i>=0;i--){const d=new Date(today);d.setDate(d.getDate()-i);const key=[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-"),day=s.stats.days[key]||{};days.push(key.slice(5)+": "+(day.users||[]).length+" чел. / "+Object.values(day.events||{}).reduce((a,b)=>a+b,0)+" действий");}
 return "📊 АНАЛИТИКА «БЕНЗИН УРАЛМАШ»\n\n👥 АУДИТОРИЯ\nВсего пользователей: "+users.length+"\nАктивны сегодня: "+active(1)+"\nАктивны за 7 дней: "+active(7)+"\nАктивны за 30 дней: "+active(30)+"\nНовых за 7 дней: "+fresh(7)+"\nНовых за 30 дней: "+fresh(30)+"\nПодписаны на уведомления: "+s.chats.length+"\n\n🔔 УВЕДОМЛЕНИЯ\nПоявление/исчезновение топлива: "+total("availability","sent")+" отправлено, "+total("availability","failed")+" ошибок\nСнижение цены: "+total("price_drop","sent")+" отправлено, "+total("price_drop","failed")+" ошибок\n\n🔥 ПОПУЛЯРНЫЕ РАЗДЕЛЫ\n"+popular+"\n\n📅 АКТИВНОСТЬ (7 дней)\n"+days.join("\n")+"\n\n🚀 Всего запусков /start: "+s.stats.starts;
}
async function trackSend(env,s,chat,text,kind){try{await send(env,chat,text);notificationStat(s,kind,true);}catch(e){console.error("notification failed",chat,e);notificationStat(s,kind,false);}}
async function monitor(env){
 const s=await loadState(env);
 try{
  const current=await fetchSnapshot(),previous=s.snapshot;
  if(previous)for(const[id,address]of Object.entries(STATIONS)){const old=previous[id]||{},cur=current[id]||{};
   for(const[code,name]of Object.entries(FUELS)){
    const op=priceNumber(old._prices?.[code]),np=priceNumber(cur._prices?.[code]);
    if(op!==null&&np!==null&&np<op){const msg="📉 БЕНЗИН ПОДЕШЕВЕЛ!\n\nАЗС: "+address+"\nТопливо: "+name+"\nБыло: "+op.toFixed(2)+" ₽\nСтало: "+np.toFixed(2)+" ₽\nСнижение: −"+(op-np).toFixed(2)+" ₽ за литр";for(const chat of [...s.chats])await trackSend(env,s,chat,msg,"price_drop");}
    if(old[code]===null||old[code]===undefined||cur[code]===null||cur[code]===undefined||old[code]===cur[code])continue;
    const msg=(cur[code]?"🟢 ПОЯВИЛОСЬ ТОПЛИВО!":"🔴 ТОПЛИВО ЗАКОНЧИЛОСЬ!")+"\n\nАЗС: "+address+"\nТопливо: "+name;for(const chat of [...s.chats])await trackSend(env,s,chat,msg,"availability");
   }
  }
  s.snapshot=current;s.last_check=new Date().toISOString();await saveState(env,s);console.log("Fuel monitor ok",s.last_check,Object.keys(current).length);
 }catch(e){s.last_error=String(e);await saveState(env,s);console.error("monitor failed",e);}
}
async function handleUpdate(update,env){
 const msg=update.message;if(!msg||!msg.chat||!msg.from)return;const chat=msg.chat.id,user=msg.from,text=String(msg.text||"").trim();if(!text)return;
 const s=await loadState(env),command=text.split(/\s+/)[0].split("@")[0].toLowerCase(),isOwner=env.OWNER_ID&&String(user.id)===String(env.OWNER_ID);
 if(command==="/start"||text==="🔔 Включить уведомления"){activity(s,user,"start");if(!s.chats.includes(chat))s.chats.push(chat);await saveState(env,s);await send(env,chat,"Привет! Я бот «Бензин Уралмаш».\n\nПодписка на уведомления включена.\nОтслеживаю "+Object.keys(STATIONS).length+" АЗС Газпромнефть.\nПроверка каждые 5 минут.\nУведомляю о появлении/исчезновении топлива и снижении цены.\n\nКоманды:\n/status — наличие топлива\n/gasstations — список АЗС\n/settings — настройки\n/stop — отключить уведомления",MAIN_KB);return;}
 if(command==="/stop"||text==="🔕 Отключить уведомления"){activity(s,user,"stop");s.chats=s.chats.filter(x=>x!==chat);await saveState(env,s);await send(env,chat,"Уведомления отключены. Для повторной подписки отправь /start.",MAIN_KB);return;}
 if(command==="/myid"){await send(env,chat,"Твой Telegram ID: "+user.id,MAIN_KB);return;}
 if(command==="/stats"||text==="📊 Статистика"){if(!isOwner){await send(env,chat,"Эта команда доступна только владельцу бота.");return;}activity(s,user,"stats");await saveState(env,s);await send(env,chat,statsText(s),MGMT_KB);return;}
 if(command==="/users"){if(!isOwner){await send(env,chat,"Эта команда доступна только владельцу бота.");return;}activity(s,user,"users");await saveState(env,s);const entries=Object.entries(s.stats.users).sort((a,b)=>(b[1].last_seen||"").localeCompare(a[1].last_seen||""));if(!entries.length){await send(env,chat,"Пока пользователей нет.");return;}let part="👥 Пользователи бота:\n\n";for(const[id,u]of entries){const name=[u.first_name,u.last_name].filter(Boolean).join(" ")||"Имя не указано",line="• "+name+(u.username?" (@"+u.username+")":"")+"\n  ID: "+id+"\n  Первый визит: "+String(u.first_seen||"").slice(0,10)+"\n  Последний визит: "+String(u.last_seen||"").slice(0,10)+"\n\n";if(part.length+line.length>3800){await send(env,chat,part);part="";}part+=line;}if(part)await send(env,chat,part);return;}
 if(command==="/status"||text==="⛽ Бензин: наличие и цены"){activity(s,user,"status");await saveState(env,s);await send(env,chat,"Проверяю данные карты...");try{await send(env,chat,statusText(await fetchSnapshot()),MAIN_KB);}catch(e){console.error("manual status failed",e);await send(env,chat,"Не удалось получить данные карты. Попробуй позже.");}return;}
 if(command==="/gasstations"||text==="📍 Список АЗС"){activity(s,user,"gasstations");await saveState(env,s);await send(env,chat,"Отслеживаемые АЗС:\n\n"+Object.entries(STATIONS).map(([id,a])=>"ID "+id+" — "+a).join("\n"),MGMT_KB);return;}
 if(command==="/settings"||text==="⚙️ Настройки"){activity(s,user,"settings");await saveState(env,s);await send(env,chat,"Настройки мониторинга:\n\nПериод проверки: 5 минут\nТопливо: АИ-92 и АИ-95\nАЗС: "+Object.keys(STATIONS).length+"\nЛимиты: Екатеринбург — до 60 л бензина за заправку; Двуреченск — нет подтверждённых данных\nУведомления: появление/исчезновение топлива и снижение цены",MGMT_KB);return;}
 if(text==="🚗 Автоуслуги"){activity(s,user,"autoservices");await saveState(env,s);await send(env,chat,"🚗 Раздел автоуслуг. Выбери нужный пункт:",AUTO_KB);return;}
 if(text==="⚙️ Управление"){activity(s,user,"management");await saveState(env,s);await send(env,chat,"⚙️ Управление ботом. Выбери нужный пункт:",MGMT_KB);return;}
 if(text==="↩️ Назад"){activity(s,user,"main_menu");await saveState(env,s);await send(env,chat,"Главное меню:",MAIN_KB);return;}
 if(SERVICE_TEXT[text]){const key={"🚿 Мойки самообслуживания":"self_washes","🧽 Ручные автомойки":"hand_washes","🤖 Автоматические мойки":"automatic_washes","✨ Детейлинг и уход":"detailing","🚗 Автомагазины":"autoshops"}[text];activity(s,user,key);await saveState(env,s);await send(env,chat,SERVICE_TEXT[text],MAIN_KB);}
}
export default {
 async fetch(request,env){
  const url=new URL(request.url);
  if(url.pathname==="/health")return Response.json({ok:true,service:"Бензин Уралмаш",time:new Date().toISOString()});
  if(url.pathname==="/admin/import-state"&&request.method==="POST"){if(!env.SETUP_SECRET||url.searchParams.get("key")!==env.SETUP_SECRET)return new Response("Unauthorized",{status:401});const incoming=await request.json();if(!incoming||!Array.isArray(incoming.chats))return new Response("Invalid state JSON",{status:400});const d=freshState(),merged={...d,...incoming,stats:{...d.stats,...(incoming.stats||{})}};await saveState(env,merged);return Response.json({ok:true,subscribers:merged.chats.length,users:Object.keys(merged.stats.users||{}).length});}
  if(url.pathname==="/admin/set-webhook"&&request.method==="POST"){if(!env.SETUP_SECRET||url.searchParams.get("key")!==env.SETUP_SECRET)return new Response("Unauthorized",{status:401});const webhook=url.origin+"/telegram";await tg(env,"setWebhook",{url:webhook,secret_token:env.WEBHOOK_SECRET,allowed_updates:["message"],drop_pending_updates:false});return Response.json({ok:true,webhook});}
  if(url.pathname==="/telegram"&&request.method==="POST"){if(env.WEBHOOK_SECRET&&request.headers.get("X-Telegram-Bot-Api-Secret-Token")!==env.WEBHOOK_SECRET)return new Response("Forbidden",{status:403});await handleUpdate(await request.json(),env);return new Response("ok");}
  return new Response("Not found",{status:404});
 },
 async scheduled(controller,env,ctx){ctx.waitUntil(monitor(env));}
};