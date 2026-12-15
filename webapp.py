"""HTML-страница Mini App. Отдаётся по адресу / из main.py."""

from dima_img import DIMA_CHIBI_BODY, DIMA_CHIBI_DEFS, DIMA_FACE, DIMA_HERO, DIMA_MINI

_TEMPLATE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<title>Новогодний Колпак</title>
<meta name="theme-color" content="#07120e">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
:root{
  --bg:#07120e;
  --text:#eef4ef;
  --hint:#8ba199;
  --accent:#f2c14e;
  --accent-text:#20160a;
  --gold:#f2c14e;
  --gold-soft:#ffdf8a;
  --red:#d9433a;
  --pine:#1f8a56;
  --line:rgba(242,193,78,.16);
  --line2:rgba(255,255,255,.10);
  --ok:#41d17e; --bad:#ff6b6b;
}
html,body{margin:0;padding:0}
body{
  background:#07120e;color:var(--text);
  font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  min-height:100vh;
  background-image:
    radial-gradient(900px 520px at 12% -12%,rgba(31,138,86,.34),transparent 62%),
    radial-gradient(720px 440px at 92% 2%,rgba(217,67,58,.20),transparent 64%),
    radial-gradient(820px 620px at 50% 112%,rgba(242,193,78,.13),transparent 62%),
    linear-gradient(180deg,#08150f 0%,#060e0b 100%);
  background-attachment:fixed;
  padding-bottom:calc(26px + env(safe-area-inset-bottom,0px));
  -webkit-font-smoothing:antialiased;
}
/* ── снег ── */
#snow{position:fixed;inset:0;pointer-events:none;z-index:40;overflow:hidden}
#snow i{
  position:absolute;top:-14px;border-radius:50%;background:#fff;
  opacity:.5;animation:fall linear infinite;will-change:transform;
}
@keyframes fall{
  0%{transform:translate3d(0,-20px,0)}
  100%{transform:translate3d(var(--dx,14px),105vh,0)}
}
/* ── шапка ── */
header{
  position:sticky;top:0;z-index:30;
  display:flex;align-items:center;gap:10px;
  padding:10px 12px 13px;
  background:linear-gradient(180deg,rgba(7,18,14,.97),rgba(7,18,14,.86));
  backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
  border-bottom:1px solid rgba(242,193,78,.20);
}
header .ava{
  width:39px;height:39px;border-radius:50%;object-fit:cover;flex:0 0 auto;
  border:2px solid rgba(242,193,78,.8);
  box-shadow:0 0 0 3px rgba(242,193,78,.13),0 5px 14px rgba(0,0,0,.55);
}
header .titles{flex:1;min-width:0}
header h1{
  font-size:15.5px;margin:0;font-weight:800;letter-spacing:.15px;line-height:1.2;
  background:linear-gradient(92deg,#ffffff 6%,var(--gold-soft) 52%,var(--gold) 96%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
}
header .tag{
  font-size:11px;color:#7f968c;margin-top:2px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
}
header .who{
  color:#9db3a9;font-size:11.5px;text-align:right;line-height:1.25;
  flex:0 0 auto;max-width:78px;overflow:hidden;text-overflow:ellipsis;
}
header .refresh{
  background:rgba(255,255,255,.07);border:1px solid var(--line2);color:var(--gold);
  border-radius:11px;padding:7px 10px;font-size:14px;cursor:pointer;flex:0 0 auto;
}
header .refresh:active{transform:scale(.94)}
/* ── гирлянда ── */
.garland{position:absolute;left:0;right:0;bottom:0;height:6px;overflow:hidden}
.garland i{
  position:absolute;top:0;width:5px;height:5px;border-radius:50%;
  background:#ffe7a3;animation:tw 2.6s ease-in-out infinite;
}
@keyframes tw{
  0%,100%{box-shadow:0 0 6px 2px rgba(255,231,163,.45);opacity:.55}
  50%{box-shadow:0 0 11px 4px rgba(255,214,106,.95);opacity:1}
}
/* ── вкладки ── */
nav{
  position:sticky;top:62px;z-index:29;
  display:flex;gap:7px;overflow-x:auto;padding:9px 12px 10px;
  background:rgba(7,18,14,.94);
  backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
  border-bottom:1px solid rgba(255,255,255,.055);
  scrollbar-width:none;
}
nav::-webkit-scrollbar{display:none}
nav button{
  flex:0 0 auto;background:rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.09);color:#b9c9c1;
  border-radius:999px;padding:8px 14px;font-size:13px;font-weight:600;
  cursor:pointer;white-space:nowrap;transition:background .15s,color .15s;
}
nav button.on{
  background:linear-gradient(135deg,var(--gold-soft),var(--gold));
  border-color:transparent;color:#20160a;font-weight:800;
  box-shadow:0 4px 16px rgba(242,193,78,.30);
}
main{padding:12px 12px 6px;max-width:640px;margin:0 auto;position:relative;z-index:10}
/* ── карточки ── */
.card{
  background:linear-gradient(180deg,rgba(255,255,255,.065),rgba(255,255,255,.030));
  border:1px solid rgba(255,255,255,.085);border-radius:18px;
  padding:13px 14px;margin-bottom:11px;
  box-shadow:0 10px 26px -20px #000,inset 0 1px 0 rgba(255,255,255,.055);
}
.card h2{
  font-size:11.5px;margin:0 0 10px;text-transform:uppercase;
  letter-spacing:1.1px;color:var(--gold);font-weight:800;
}
.row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid rgba(255,255,255,.06)}
.row:last-child{border-bottom:none;padding-bottom:2px}
.row .grow{flex:1;min-width:0}
.row .name{font-weight:600;word-break:break-word;line-height:1.3}
.row .sub{color:var(--hint);font-size:12.5px;margin-top:3px;word-break:break-word}
/* ── герой с Димончиком ── */
.hero{
  position:relative;border-radius:20px;overflow:hidden;margin-bottom:12px;
  border:1px solid rgba(242,193,78,.24);
  box-shadow:0 16px 38px -22px #000,0 0 0 1px rgba(0,0,0,.4);
}
.hero img{display:block;width:100%;height:auto}
.hero .cap{
  position:absolute;left:0;right:0;bottom:0;
  padding:34px 14px 12px;display:flex;align-items:flex-end;gap:9px;
  background:linear-gradient(180deg,transparent,rgba(4,11,8,.93) 60%);
}
.hero .cap .t{font-size:13.5px;font-weight:800;line-height:1.25}
.hero .cap .s{font-size:11.5px;color:#a4bbb1;margin-top:3px;line-height:1.35}
.hero .badge{
  margin-left:auto;flex:0 0 auto;background:var(--gold);color:#20160a;
  font-size:10px;font-weight:900;padding:4px 9px;border-radius:999px;
  text-transform:uppercase;letter-spacing:.6px;
}
/* ── голосование ── */
.vote{display:flex;gap:7px;flex:0 0 auto}
.vote button{
  background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.10);
  color:var(--text);border-radius:12px;padding:8px 11px;font-size:13.5px;
  cursor:pointer;font-variant-numeric:tabular-nums;min-width:54px;
  transition:transform .1s,background .15s;
}
.vote button:active{transform:scale(.94)}
.vote button.on{
  background:linear-gradient(135deg,var(--gold-soft),var(--gold));
  border-color:transparent;color:#20160a;font-weight:800;
  box-shadow:0 3px 13px rgba(242,193,78,.32);
}
.vote button.on[data-dir="down"]{
  background:linear-gradient(135deg,#ff9b9b,var(--red));color:#fff;
  box-shadow:0 3px 13px rgba(217,67,58,.36);
}
.votes-ro{display:flex;gap:6px;flex:0 0 auto;align-items:center}
.vbadge{
  display:inline-flex;align-items:center;gap:3px;
  background:rgba(255,255,255,.07);border:1px solid var(--line2);
  border-radius:999px;padding:5px 11px;font-size:12.5px;
  font-variant-numeric:tabular-nums;white-space:nowrap;
}
.vbadge.bad{color:var(--hint)}
/* ── прочее ── */
.chip{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:11px 13px;border-radius:13px;border:1px solid rgba(255,255,255,.09);
  background:rgba(255,255,255,.03);margin-bottom:7px;cursor:pointer;
  transition:transform .08s ease;
}
.chip:active{transform:scale(.985)}
.chip.on{
  border-color:rgba(242,193,78,.55);
  background:linear-gradient(135deg,rgba(255,223,138,.22),rgba(242,193,78,.13));
}
.chip .lbl{font-weight:600}
.chip .cnt{font-size:12px;color:var(--hint);font-variant-numeric:tabular-nums}
.chip.on .cnt{color:var(--gold-soft)}
.mini{font-size:12.5px;color:var(--hint);margin-top:8px;word-break:break-word}
.big{font-size:26px;font-weight:800;letter-spacing:-.5px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.tile{
  background:rgba(255,255,255,.035);border-radius:13px;padding:11px 13px;
  border:1px solid rgba(255,255,255,.08);
}
.tile .k{font-size:11px;color:var(--hint);text-transform:uppercase;letter-spacing:.7px}
.tile .v{font-size:19px;font-weight:750;margin-top:4px;font-variant-numeric:tabular-nums;color:var(--gold-soft)}
button.btn{
  width:100%;padding:13px;border-radius:14px;border:none;
  background:linear-gradient(135deg,var(--gold-soft),var(--gold));
  color:#20160a;font-size:15px;font-weight:800;cursor:pointer;margin-top:10px;
  box-shadow:0 8px 22px -12px rgba(242,193,78,.75);
}
button.btn:active{opacity:.86}
button.btn.ghost{
  background:rgba(255,255,255,.05);border:1px solid var(--line2);
  color:var(--text);box-shadow:none;
}
button.icon{
  background:transparent;border:none;color:var(--hint);font-size:16px;
  padding:0;cursor:pointer;line-height:1;flex:0 0 auto;
  min-width:34px;min-height:34px;display:inline-flex;
  align-items:center;justify-content:center;border-radius:10px;
}
button.icon:active{opacity:.6;background:rgba(255,255,255,.06)}
.editrow{
  border:1px solid rgba(242,193,78,.55);border-radius:14px;padding:11px;
  margin:9px 0;background:rgba(242,193,78,.08);
}
.editrow input{margin-bottom:7px}
.rolerow{
  display:flex;align-items:flex-start;gap:10px;
  padding:12px 0;border-bottom:1px solid rgba(255,255,255,.06);
}
.rolerow:last-child{border-bottom:none}
.rolerow .grow{flex:1;min-width:0}
.people{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px}
.person{
  display:inline-flex;align-items:center;gap:5px;
  background:rgba(255,255,255,.07);border:1px solid var(--line2);
  border-radius:999px;padding:3px 5px 3px 11px;font-size:12.5px;min-height:30px;
}
.person.me{
  background:linear-gradient(135deg,rgba(255,223,138,.28),rgba(242,193,78,.18));
  border-color:rgba(242,193,78,.55);color:var(--gold-soft);font-weight:600;
}
.xg{
  background:none;border:none;color:var(--hint);font-size:15px;line-height:1;
  padding:0;cursor:pointer;min-width:28px;min-height:28px;
  display:inline-flex;align-items:center;justify-content:center;
}
button.btn.small{padding:9px;font-size:13.5px;margin-top:0}
button.btn.inline{
  width:auto;min-width:104px;margin:0;padding:8px 13px;font-size:13px;
  flex:0 0 auto;box-shadow:none;
}
button.btn.tight{min-width:0;padding:8px 10px;font-size:12.5px;white-space:nowrap}
.rowacts{display:flex;gap:6px;flex-wrap:wrap;margin-top:7px}
.rowacts button.btn{flex:0 0 auto;margin:0}
.ava{
  width:34px;height:34px;border-radius:50%;flex:0 0 auto;position:relative;
  display:flex;align-items:center;justify-content:center;overflow:hidden;
  background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.12);
  font-size:13.5px;font-weight:800;color:var(--gold-soft);
}
.ava span{line-height:1}
.ava img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
button.btn[disabled]{opacity:.45}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11.5px;font-weight:800;margin-left:6px}
.pill.ok{background:rgba(65,209,126,.18);color:var(--ok)}
.pill.bad{background:rgba(255,107,107,.18);color:var(--bad)}
input{
  width:100%;padding:11px 13px;border-radius:13px;
  border:1px solid rgba(255,255,255,.11);background:rgba(0,0,0,.35);
  color:var(--text);font-size:15px;margin-bottom:8px;font-family:inherit;
}
input::placeholder{color:#6f857c}
input:focus{outline:none;border-color:rgba(242,193,78,.55)}
.empty{
  color:var(--hint);text-align:center;padding:30px 14px;font-size:14px;line-height:1.65;
}
.empty-ava{
  width:78px;height:78px;border-radius:50%;object-fit:cover;
  border:2px solid rgba(242,193,78,.55);margin-bottom:12px;
  box-shadow:0 0 0 4px rgba(242,193,78,.10),0 8px 20px -10px #000;
}
.err{
  background:rgba(255,107,107,.14);border:1px solid rgba(255,107,107,.42);
  color:#ffb3ba;border-radius:13px;padding:11px 13px;font-size:13.5px;margin-bottom:10px;
}
.skel{height:15px;border-radius:6px;background:rgba(255,255,255,.07);margin-bottom:9px}
.admin-note{font-size:11.5px;color:var(--hint);margin-top:6px}
/* ── чибик ── */
.sprite{position:absolute;width:0;height:0;overflow:hidden}
.chibi{display:block;overflow:visible}
.hero-wrap{position:relative;margin-top:30px}
.chibi-perch{
  position:absolute;right:6px;top:-31px;width:56px;height:auto;
  z-index:3;cursor:pointer;
  filter:drop-shadow(0 7px 12px rgba(0,0,0,.55));
  transform-origin:50% 100%;
  animation:perch 4.2s ease-in-out infinite;
}
@keyframes perch{
  0%,100%{transform:rotate(5deg) translateY(0)}
  50%{transform:rotate(5deg) translateY(-2.5px)}
}
.chibi-perch.tap{animation:perchTap .55s ease-out}
@keyframes perchTap{
  0%{transform:rotate(5deg) scale(1)}
  35%{transform:rotate(-3deg) scale(1.14) translateY(-8px)}
  100%{transform:rotate(5deg) scale(1)}
}
.chibi-mini{width:38px;height:auto;flex:0 0 auto;opacity:.9}
.chibi-empty{width:76px;height:auto;margin:0 auto 8px;display:block;opacity:.95}

/* ── подпись внизу ── */
.joke{
  display:flex;align-items:center;justify-content:center;gap:9px;
  color:#7d938a;font-size:11.5px;line-height:1.5;
  padding:18px 22px 6px;position:relative;z-index:10;
}
.joke .jt{max-width:252px;text-align:left}
.joke b{color:var(--gold);font-weight:700}
.joke .star{color:rgba(242,193,78,.5);letter-spacing:4px;display:block;margin-bottom:6px;font-size:10px}
</style>
</head>
<body>
<div id="snow" aria-hidden="true"></div>
<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">__CHIBI_DEFS__</svg>
<header>
  <img class="ava" src="__FACE__" alt="Димончик">
  <div class="titles">
    <h1>Новогодний Колпак</h1>
    <div class="tag">мухомор тоже считается</div>
  </div>
  <div class="who" id="who"></div>
  <button class="refresh" id="refresh">↻</button>
  <div class="garland" aria-hidden="true"></div>
</header>
<nav id="tabs"></nav>
<main id="view"></main>
<div id="joke"></div>
<script>
var tg = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;
var INIT = "";
if (tg) {
  try { tg.ready(); tg.expand(); INIT = tg.initData || ""; } catch(e) {}
  try { tg.setHeaderColor("#07120e"); } catch(e) {}
  try { tg.setBackgroundColor("#07120e"); } catch(e) {}
}

var S = null, TAB = "menu", BUSY = false, ERR = "", EDIT = null;

var JOKES = [
  "Мухомор — тоже колпак, если не придираться",
  "Дед Мороз на связь не выходил. Дежурит <b>Димончик</b>",
  "Оливье без горошка — это картошка с майонезом",
  "Главное не кто принёс, а кто доел",
  "Список закупок читается как завещание",
  "Холодец застывает быстрее, чем решения в чате",
  "Салат без майонеза — просто нарезка с амбициями",
  "Мангал — это не роль, это судьба"
];

function heroCard(){
  var fin = !!(S && S.finalized);
  return '<div class="hero-wrap"><div class="hero">' +
    '<img src="__HERO__" alt="Димончик в мухоморе">' +
    '<div class="cap"><div>' +
      '<div class="t">' + (fin ? "Меню закрыто, колпак надет" : "Димончик в мухоморе") + '</div>' +
      '<div class="s">' + (fin ? "мухомор оказался единственным головным убором" : "формально не Дед Мороз, но уже в шапке") + '</div>' +
    '</div>' +
    '<span class="badge">' + (fin ? "финал" : "штаб") + '</span>' +
    '</div></div>' +
    '<svg class="chibi chibi-perch" data-act="chibi" viewBox="0 0 100 132">__CHIBI_BODY__</svg>' +
    '</div>';
}

function chibiTap(el){
  if (!el) return;
  el.classList.remove("tap");
  void el.getBoundingClientRect();
  el.classList.add("tap");
  setTimeout(function(){ el.classList.remove("tap"); }, 600);

  var raw = JOKES[Math.floor(Math.random() * JOKES.length)].replace(/<[^>]+>/g, "");
  if (tg && tg.showAlert) {
    try { tg.showAlert("Мухомор говорит: " + raw); } catch(e) {}
  } else if (window.console) {
    console.log("Мухомор говорит:", raw);
  }
}

function jokeLine(){
  var i = (new Date().getDate() || 1) % JOKES.length;
  return '<div class="joke">' +
    '<svg class="chibi chibi-mini" data-act="chibi" viewBox="0 0 100 132">__CHIBI_BODY__</svg>' +
    '<div class="jt">' + JOKES[i] + '</div></div>';
}

function initSnow(){
  var box = document.getElementById("snow");
  if (!box) return;
  var n = 24, h = "";
  for (var i=0;i<n;i++){
    var sz = 1.6 + Math.random()*2.6;
    h += '<i style="left:' + (Math.random()*100).toFixed(1) + '%;' +
         'width:' + sz.toFixed(1) + 'px;height:' + sz.toFixed(1) + 'px;' +
         '--dx:' + (Math.random()*60-30).toFixed(0) + 'px;' +
         'animation-duration:' + (7 + Math.random()*9).toFixed(1) + 's;' +
         'animation-delay:-' + (Math.random()*12).toFixed(1) + 's;' +
         'opacity:' + (0.28 + Math.random()*0.45).toFixed(2) + '"></i>';
  }
  box.innerHTML = h;
}

function initGarland(){
  var g = document.querySelector(".garland");
  if (!g) return;
  var h = "", cols = ["#ffe7a3","#ffb3a7","#a7ffcf","#ffe7a3","#c9b8ff"];
  for (var i=0;i<16;i++){
    h += '<i style="left:' + (i*6.4+2).toFixed(1) + '%;' +
         'animation-delay:-' + (i*0.23).toFixed(2) + 's;background:' + cols[i%cols.length] + '"></i>';
  }
  g.innerHTML = h;
}

var TABS = [
  ["menu",   "🍽 Меню"],
  ["cats",   "🍖 Разделы"],
  ["money",  "💰 Деньги"],
  ["shop",   "🛒 Закупки"],
  ["roles",  "🧹 Роли"]
];

function esc(v){
  return String(v==null?"":v).replace(/[&<>"']/g, function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];
  });
}

function api(path, body){
  return fetch(path, {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify(Object.assign({initData: INIT}, body || {}))
  }).then(function(r){
    return r.json().catch(function(){
      return {ok:false, error:"Сервер ответил пусто (HTTP " + r.status + ")"};
    });
  }).catch(function(){
    return {ok:false, error:"Нет связи с сервером"};
  });
}

function load(){
  paint();
  api("/api/state", {}).then(function(res){
    if (res.ok && res.state) { S = res.state; ERR = ""; }
    else { ERR = res.error || "Не удалось загрузить"; }
    paint();
  }).catch(function(){
    ERR = "Нет связи с сервером";
    paint();
  });
}

function act(action, payload){
  if (BUSY) return;
  BUSY = true;
  api("/api/action", {action:action, payload:payload||{}}).then(function(res){
    if (res.state) S = res.state;
    if (!res.ok && res.error) { ERR = res.error; } else { ERR = ""; }
    BUSY = false;
    paint();
    if (ERR && tg && tg.showAlert) tg.showAlert(ERR);
  }).catch(function(){
    BUSY = false;
    ERR = "Нет связи с сервером";
    paint();
  });
}

/* ─────────── отрисовка ─────────── */

function paintTabs(){
  var h = "";
  for (var i=0;i<TABS.length;i++){
    h += '<button data-tab="'+TABS[i][0]+'" class="'+(TAB===TABS[i][0]?"on":"")+'">'+TABS[i][1]+'</button>';
  }
  document.getElementById("tabs").innerHTML = h;
}

function paintWho(){
  var el = document.getElementById("who");
  if (!S) { el.textContent = ""; return; }
  var nm = S.me.name || "";
  el.innerHTML = esc(nm) + (S.me.admin ? '<br>админ' : "");
}

function viewMenu(){
  if (!S) return '<div class="card"><div class="skel"></div><div class="skel"></div></div>';

  var approved = [], pending = [];
  for (var i=0;i<S.dishes.length;i++){
    if (S.dishes[i].approved) approved.push(S.dishes[i]);
    else pending.push(S.dishes[i]);
  }

  var h = heroCard();

  // ── утверждённые ──
  if (approved.length) {
    h += '<div class="card"><h2>' +
         (S.finalized ? "🏁 Финальное меню" : "✅ Утверждено (" + approved.length + ")") +
         '</h2>';
    for (var a=0;a<approved.length;a++){
      var ad = approved[a];
      h += '<div class="row">' +
           '<div class="grow"><div class="name">✅ ' + esc(ad.name) + '</div>' +
           '<div class="sub">предложил: ' + esc(ad.author || "—") + '</div></div>' +
           '<div class="vote">' +
           (S.finalized
             ? '<span class="vbadge">👍 ' + ad.up + '</span>' +
               (ad.down ? '<span class="vbadge bad">👎 ' + ad.down + '</span>' : '')
             : '<button class="' + (ad.my_up?"on":"") + '" data-act="vote" data-id="' + ad.id +
               '" data-dir="up">👍 ' + ad.up + '</button>' +
               '<button class="' + (ad.my_down?"on":"") + '" data-act="vote" data-id="' + ad.id +
               '" data-dir="down">👎 ' + ad.down + '</button>') +
           '</div>' +
           (S.me.admin && !S.finalized
             ? '<button class="icon" title="Убрать из меню" data-act="approve" data-id="' +
               ad.id + '" data-yes="0">✕</button>'
             : '') +
           '</div>';
    }
    h += '</div>';
  }

  // ── предложения (только неутверждённые) ──
  if (!S.dishes.length) {
    h += '<div class="empty">' +
         '<svg class="chibi chibi-empty" data-act="chibi" viewBox="0 0 100 132">__CHIBI_BODY__</svg>' +
         'Предложений пока нет.<br>В чате: <b>/suggest Оливье</b></div>';
  } else if (pending.length) {
    h += '<div class="card"><h2>Предложения (' + pending.length + ')</h2>';
    for (var j=0;j<pending.length;j++){
      var d = pending[j];
      h += '<div class="row">' +
           '<div class="grow"><div class="name">🔲 ' + esc(d.name) + '</div>' +
           '<div class="sub">предложил: ' + esc(d.author || "—") + '</div></div>' +
           '<div class="vote">' +
           '<button class="' + (d.my_up?"on":"") + '" data-act="vote" data-id="' + d.id +
           '" data-dir="up">👍 ' + d.up + '</button>' +
           '<button class="' + (d.my_down?"on":"") + '" data-act="vote" data-id="' + d.id +
           '" data-dir="down">👎 ' + d.down + '</button>' +
           '</div></div>';
    }
    h += '</div>';
  } else {
    h += '<div class="card"><h2>Предложения</h2>' +
         '<div class="mini" style="margin:0">Все предложения разобраны 🎉 ' +
         'Новые появятся здесь.</div></div>';
  }

  // ── панель админа: только неутверждённые ──
  if (S.me.admin && !S.finalized) {
    if (pending.length) {
      h += '<div class="card"><h2>Ждут решения (' + pending.length + ')</h2>';
      for (var q=0;q<pending.length;q++){
        var e = pending[q];
        h += '<div class="row"><div class="grow"><div class="name">🔲 ' + esc(e.name) + '</div>' +
             '<div class="sub">👍 ' + e.up + ' · 👎 ' + e.down + '</div></div>' +
             '<div class="vote">' +
             '<button data-act="approve" data-id="' + e.id + '" data-yes="1">✅</button>' +
             '<button data-act="approve" data-id="' + e.id + '" data-yes="0">❌</button>' +
             '</div></div>';
      }
      h += '</div>';
    } else {
      h += '<div class="card"><h2>Ждут решения</h2>' +
           '<div class="mini" style="margin:0">Все блюда разобраны 🎉 ' +
           'Новые появятся здесь.</div></div>';
    }
  }

  if (S.me.admin) {
    h += '<button class="btn ghost" data-act="finalize">' +
         (S.finalized ? "Открыть меню заново" : "🏁 Закрыть меню") + '</button>';
  }
  return h;
}

function viewCats(){
  if (!S) return '<div class="card"><div class="skel"></div><div class="skel"></div></div>';
  if (!S.cats.length) {
    return '<div class="empty">Разделов нет.<br><br>В чате:<br><b>/cat Мясо | Курица | Свинина</b><br>' +
           '<b>/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью</b></div>';
  }

  var h = "";
  for (var i=0;i<S.cats.length;i++){
    var c = S.cats[i];
    h += '<div class="card"><h2>' + esc(c.name) + '</h2>';
    for (var j=0;j<c.items.length;j++){
      var it = c.items[j];
      h += '<div class="chip ' + (it.mine?"on":"") + '" data-act="pref" data-cat="' + c.id + '" data-idx="' + j + '">' +
           '<span class="lbl">' + (it.mine?"✅ ":"") + esc(it.name) + '</span>' +
           '<span class="cnt">' + it.count + '</span></div>';
      if (it.users.length) {
        h += '<div class="mini" style="margin:-3px 0 8px 3px">' + esc(it.users.join(", ")) + '</div>';
      }
    }
    h += '</div>';
  }
  h += '<div class="mini" style="text-align:center;padding:4px 0 10px">Всё равно всё будет на столе — это просто чтобы знать, сколько готовить.</div>';
  return h;
}

function pn(x){ return (x && x.name) ? x.name : x; }

/* Аватарка: если Telegram отдал фото — показываем его,
   иначе остаётся первая буква имени. Картинка грузится поверх буквы,
   так что при ошибке загрузки буква просто остаётся видна. */
function av(x){
  var nm = (x && typeof x === "object" && x.name) ? String(x.name) : "";
  var ini = ((nm.replace(/^@/, "") || "?")[0] || "?").toUpperCase();
  var ph  = (x && typeof x === "object" && x.photo) ? String(x.photo) : "";
  return '<div class="ava"><span>' + esc(ini) + '</span>' +
         (ph ? '<img src="' + esc(ph) + '" alt="" loading="lazy"' +
               ' referrerpolicy="no-referrer" onerror="this.remove()">' : '') +
         '</div>';
}

function ps(x){
  var sum = (x && typeof x === "object") ? x.sum : x;
  if (!sum) return "";
  return '<div class="vbadge">' + sum + ' ₽</div>';
}

/* Строка человека: аватарка, имя, сумма рядом — никаких значков запрета */
function prow(mark, x){
  var nd = (x && typeof x === "object") ? !!x.nd : false;
  var sub = nd ? '<div class="sub">не пьёт — платит только за стол</div>' : "";
  return '<div class="row">' + av(x) +
         '<div class="grow"><div class="name">' + mark + ' ' + esc(pn(x)) + '</div>' + sub + '</div>' +
         ps(x) + '</div>';
}

/* Строка оплаты. kind: paid | unpaid | liar — от него зависят кнопки админа.
   Статус задаёт только админ, а человек видит, куда его записали. */
function moneyRow(mark, x, kind){
  var admin = !!(S && S.me && S.me.admin);
  var id = (x && x.id) ? x.id : 0;
  var pills = "";
  if (kind === "liar") pills += '<span class="pill bad">наебал</span>';
  if (admin && x && x.self) pills += '<span class="pill ok">сам отметил</span>';
  var sub = (x && x.nd) ? '<div class="sub">не пьёт — платит только за стол</div>' : "";

  var acts = "";
  if (admin && id) {
    var paidBtn = '<button class="btn inline tight" data-act="paid_set" data-uid="' + id +
                  '" data-state="paid">✅ Скинул</button>';
    var liarBtn = '<button class="btn inline tight" data-act="paid_set" data-uid="' + id +
                  '" data-state="liar" data-name="' + esc(pn(x)) + '">🤥 Не скинул</button>';
    var backBtn = '<button class="btn inline tight" data-act="paid_set" data-uid="' + id +
                  '" data-state="no">↩️ В должники</button>';
    acts = '<div class="rowacts">';
    if (kind === "unpaid")  acts += paidBtn + liarBtn;
    if (kind === "paid")    acts += liarBtn +
      '<button class="btn inline tight" data-act="paid_set" data-uid="' + id +
      '" data-state="no">↩️ Снять</button>';
    if (kind === "liar")    acts += paidBtn + backBtn;
    acts += '</div>';
  }

  return '<div class="row">' + av(x) +
         '<div class="grow"><div class="name">' + mark + ' ' + esc(pn(x)) + pills + '</div>' +
         sub + acts + '</div>' + ps(x) + '</div>';
}

function ndbtn(id, nd){
  return '<button class="btn inline tight' + (nd ? ' ghost' : '') +
         '" data-act="nondrink" data-uid="' + id + '">' +
         (nd ? '↩️ Снять' : '🚫 Не пьёт') + '</button>';
}

/* Строка в списке «кто не пьёт»: статус словом, сумма пересчитывается сразу */
function mrow(mb, isMe){
  var pill = mb.nondrink ? '<span class="pill bad">не пьёт</span>'
                         : '<span class="pill ok">пьёт</span>';
  var kick = (!isMe && S && S.me && S.me.admin)
    ? '<button class="xg" style="margin-left:6px;opacity:.7" data-act="member_hide"' +
      ' data-uid="' + mb.id + '" data-name="' + esc(mb.name) +
      '" title="Скрыть из списка">×</button>'
    : '';
  return '<div class="row">' + av(mb) +
         '<div class="grow"><div class="name">' + esc(mb.name) +
           (isMe ? ' <span class="mini" style="display:inline;margin:0">(ты)</span>' : '') +
           pill + kick + '</div>' +
         '<div class="sub">' + mb.sum + ' ₽</div></div>' +
         ndbtn(mb.id, mb.nondrink) + '</div>';
}

function viewMoney(){
  if (!S) return '<div class="card"><div class="skel"></div><div class="skel"></div></div>';
  var m = S.money;
  var h = "";

  if (!m.total) {
    h += '<div class="empty">Сумма ещё не задана.' +
         (S.me.admin ? '<br><br>Заполни форму ниже 👇' : '<br><br>Ждём, пока админ посчитает.') +
         '</div>';
  } else {
    h += '<div class="card"><h2>Скидываемся</h2>' +
         '<div class="grid2">' +
         '<div class="tile"><div class="k">Всего</div><div class="v">' + m.total + ' ₽</div></div>' +
         '<div class="tile"><div class="k">Человек</div><div class="v">' + m.people + '</div></div>' +
         (m.split
           ? '<div class="tile"><div class="k">Пьющие · ' + m.drinkers + '</div><div class="v">' + m.per_drink + ' ₽</div></div>' +
             '<div class="tile"><div class="k">Не пьют · ' + m.nondrinkers + '</div><div class="v">' + m.per_nodrink + ' ₽</div></div>'
           : '<div class="tile"><div class="k">С каждого</div><div class="v">' + m.per + ' ₽</div></div>' +
             '<div class="tile"><div class="k">Не пьют</div><div class="v" style="font-size:15px">пока никто</div></div>') +
         '<div class="tile"><div class="k">Сдали</div><div class="v">' + m.paid.length + '/' + m.people + '</div></div>' +
         '<div class="tile"><div class="k">Твоя ставка</div><div class="v">' + m.my_sum + ' ₽</div></div>' +
         '</div>' +
         (m.split ? '<div class="mini">Стол ' + m.food + ' ₽ — на всех · алкоголь ' + m.booze +
                    ' ₽ (' + m.booze_pct + '%) — на ' + m.drinkers + ' чел.' +
                    (m.per_drink > m.per ? '<br>Пьющим +' + (m.per_drink - m.per) +
                     ' ₽ к равной ставке ' + m.per + ' ₽' : '') + '</div>' : '') +
         (m.deadline_note ? '<div class="mini">' + esc(m.deadline_note) + '</div>' : '') +
         '</div>';

    h += '<div class="card"><h2>Кто сдал</h2>';
    if (m.paid.length) {
      for (var i=0;i<m.paid.length;i++) h += moneyRow("✅", m.paid[i], "paid");
    } else {
      h += '<div class="mini" style="margin:0">Пока никто</div>';
    }
    h += '</div>';

    if (m.unpaid.length) {
      h += '<div class="card"><h2>Ещё не сдали (' + m.unpaid.length + ')</h2>';
      for (var j=0;j<m.unpaid.length;j++) h += moneyRow("❌", m.unpaid[j], "unpaid");
      h += '</div>';
    } else {
      h += '<div class="card"><h2>Ещё не сдали</h2><div class="mini" style="margin:0">Все сдали 🎉</div></div>';
    }

    if (m.liars.length) {
      h += '<div class="card"><h2>🤥 Пиздоболы (' + m.liars.length + ')</h2>' +
           '<div class="mini" style="margin-top:0">Сказали, что скинули, а денег нет. ' +
           'Вернуть в сдавшие может админ — когда деньги дойдут.</div>';
      for (var l=0;l<m.liars.length;l++) h += moneyRow("🤥", m.liars[l], "liar");
      h += '</div>';
    }

    if (m.i_liar) {
      h += '<div class="card" style="margin-top:14px"><h2>🤥 Тебя записали в пиздоболы</h2>' +
           '<div class="mini" style="margin-top:0">Админ отметил, что ты сказал «скинул», ' +
           'а деньги не пришли. Если это ошибка — напиши ему: вернуть в сдавшие может только он.</div></div>';
    } else {
      h += '<button class="btn" data-act="paid">' + (m.i_paid
        ? "↩️ Снять отметку"
        : "✅ Я скинул · " + m.my_sum + " ₽") + '</button>';
    }

    h += '<div class="card" style="margin-top:14px"><h2>Кто не пьёт</h2>' +
         '<div class="mini" style="margin-top:0">Стол и бытовуха — на всех поровну, алкоголь — только на пьющих. ' +
         'Отметил себя — ставка сразу пересчиталась. Долю алкоголя (' + m.booze_pct +
         '% бюджета) меняет админ в форме ниже.</div>' +
         mrow({id: S.me.id, name: S.me.name, photo: m.my_photo,
               sum: m.my_sum, nondrink: m.i_nondrink}, true);
    if (S.me.admin) {
      var others = [];
      for (var k=0;k<m.member_list.length;k++)
        if (m.member_list[k].id !== S.me.id) others.push(m.member_list[k]);
      if (others.length) {
        h += '<div class="mini">Отметь остальных — сумма пересчитается сразу:</div>';
        for (var o=0;o<others.length;o++) h += mrow(others[o], false);
      } else {
        h += '<div class="mini">Кроме тебя в панель пока никто не заходил — отмечать некого.</div>';
      }
    }
    h += '</div>';
  }

  if (S.me.admin && S.hidden && S.hidden.length) {
    h += '<div class="card" style="margin-top:14px"><h2>🙈 Скрытые (' + S.hidden.length + ')</h2>' +
         '<div class="mini" style="margin-top:0">Видны только тебе. Данные целы — ' +
         'оплата, роли и голоса. Это не удаление.</div>';
    for (var hi=0; hi<S.hidden.length; hi++) {
      var hb = S.hidden[hi];
      var hp = [];
      if (hb.paid) hp.push('<span class="pill ok">сдал</span>');
      if (hb.nondrink) hp.push('<span class="pill bad">не пьёт</span>');
      h += '<div class="row">' + av(hb) +
           '<div class="grow"><div class="name">' + esc(hb.name) + hp.join('') + '</div></div>' +
           '<button class="btn inline tight" data-act="member_unhide" data-uid="' + hb.id +
             '" data-name="' + esc(hb.name) + '">↩️ Вернуть</button></div>';
    }
    h += '</div>';
  }

  if (S.me.admin) {
    h += '<div class="card" style="margin-top:14px"><h2>Посчитать заново (админ)</h2>' +
         '<input id="m-total" type="number" inputmode="numeric" placeholder="Всего, ₽" value="' + (m.total||"") + '">' +
         '<input id="m-people" type="number" inputmode="numeric" placeholder="Человек" value="' + (m.people||"") + '">' +
         '<input id="m-date" type="text" inputmode="numeric" placeholder="До какого числа, напр. 25.12" value="' + esc(m.deadline||"") + '">' +
         '<input id="m-booze" type="number" inputmode="numeric" placeholder="На алкоголь, % (обычно 50)" value="' + (m.booze_pct||50) + '">' +
         '<button class="btn small" id="m-save">Пересчитать</button>' +
         '<div class="admin-note">При пересчёте отметки об оплате сбросятся. Отметки «не пьёт» сохранятся.</div>' +
         (S && S.ghosts ? '<div class="admin-note">👻 Ещё ' + S.ghosts +
            ' просто запускали бота — в списке их нет. Убрать совсем: /ghosts</div>' : '') +
         '</div>';
  }
  return h;
}

function viewShop(){
  if (!S) return '<div class="card"><div class="skel"></div><div class="skel"></div></div>';

  var h = "";

  if (!S.shop.length) {
    h += '<div class="empty">Список пуст.<br>' + (S.me.admin
      ? '<br>Утверди блюда во вкладке «Меню» — продукты подтянутся сами.'
      : '<br>Админ добавит список.') + '</div>';
  } else {
    var done = 0;
    for (var c=0;c<S.shop.length;c++) if (S.shop[c].taken) done++;

    h += '<div class="card"><h2>Закупки — ' + done + ' из ' + S.shop.length +
         '</h2>';

    for (var i=0;i<S.shop.length;i++){
      var s = S.shop[i];

      if (S.me.admin && EDIT === s.id) {
        h += '<div class="editrow">' +
             '<input id="e-name" type="text" value="' + esc(s.name) + '" placeholder="Наименование">' +
             '<input id="e-qty" type="text" value="' + esc(s.qty||"") + '" placeholder="Кол-во, напр. 2,4 кг">' +
             '<div style="display:flex;gap:8px">' +
             '<button class="btn small" data-act="shop_edit_save" data-id="' + s.id + '">Сохранить</button>' +
             '<button class="btn small ghost" data-act="shop_edit_cancel">Отмена</button>' +
             '</div></div>';
        continue;
      }

      h += '<div class="row">' +
           '<div class="grow"><div class="name">' + (s.taken ? "✅ " : "⬜ ") + esc(s.name) + '</div>' +
           '<div class="sub">' + (s.qty ? esc(s.qty) : '') +
           (s.by ? ' · взял: ' + esc(s.by) : '') +
           (s.auto && s.src ? ' · <span style="opacity:.7">из: ' + esc(s.src) + '</span>' : '') +
           '</div></div>' +
           '<button class="btn small ghost" style="width:auto;padding:8px 11px" data-act="shop" data-id="' + s.id + '">' +
           (s.taken ? "Снять" : "Взял") + '</button>' +
           (S.me.admin
             ? '<button class="icon" data-act="shop_edit_open" data-id="' + s.id + '">✏️</button>' +
               '<button class="icon" data-act="shop_rm" data-id="' + s.id + '">🗑</button>'
             : '') +
           '</div>';
    }
    h += '</div>';
  }

  if (S.unmatched && S.unmatched.length) {
    h += '<div class="card" style="border-color:rgba(255,190,80,.45)">' +
         '<h2>Без рецепта</h2>' +
         '<div class="mini" style="margin:0">Для этих блюд ингредиенты не добавлены:<br>' +
         esc(S.unmatched.join(", ")) + '</div>' +
         (S.me.admin ? '<div class="admin-note">Задай в чате: /recipe Блюдо | Картофель:200:г | Масло:10:г</div>' : '') +
         '</div>';
  }

  if (S.me.admin && S.shop_hidden > 0) {
    h += '<div class="card"><h2>Скрыто из списка: ' + S.shop_hidden + '</h2>' +
         '<div class="mini" style="margin:0 0 8px">Эти позиции ты удалил вручную, ' +
         'пересчёт их не возвращает.</div>' +
         '<button class="btn small ghost" data-act="shop_unhide">↩️ Вернуть всё</button></div>';
  }

  if (S.me.admin) {
    h += '<div class="card"><h2>Добавить вручную</h2>' +
         '<input id="s-name" type="text" placeholder="Мангал, Уголь, Мясо">' +
         '<input id="s-qty" type="text" placeholder="Кол-во (необязательно), напр. 5 кг">' +
         '<button class="btn small" id="s-add">Добавить</button></div>';
  }

  return h;
}

function viewRoles(){
  if (!S) return '<div class="card"><div class="skel"></div><div class="skel"></div></div>';
  if (!S.roles.length) {
    return '<div class="empty">' +
           '<svg class="chibi chibi-empty" data-act="chibi" viewBox="0 0 100 132">__CHIBI_BODY__</svg>' +
           'Ролей нет.<br><br>В чате:<br><b>/roles Уборка у Казаха | Закупка еды | Готовка | Мангал</b></div>';
  }

  var h = '<div class="card"><h2>Обязанности</h2>';

  for (var i=0;i<S.roles.length;i++){
    var r = S.roles[i];
    var cnt = r.count || 0;
    var icon = cnt ? "🔒" : "🔓";

    h += '<div class="rolerow">' +
         '<div class="grow">' +
         '<div class="name">' + icon + ' ' + esc(r.name) +
         (cnt ? '<span class="pill ok">' + cnt + '</span>' : '') + '</div>';

    if (cnt) {
      h += '<div class="people">';
      for (var u=0; u<r.users.length; u++){
        var p = r.users[u];
        h += '<span class="person' + (p.id === S.me.id ? ' me' : '') + '">' + esc(p.name) +
             (S.me.admin
               ? '<button class="xg" data-act="role_kick" data-id="' + r.id + '" data-uid="' + p.id + '">×</button>'
               : '') +
             '</span>';
      }
      h += '</div>';
    } else {
      h += '<div class="sub">свободно — записывайся первым</div>';
    }

    h += '</div>' +
         (r.mine
           ? '<button class="btn small ghost" style="width:auto;padding:8px 12px" data-act="role_leave" data-id="' + r.id + '">Выйти</button>'
           : '<button class="btn small" style="width:auto;padding:8px 12px;margin:0" data-act="role_join" data-id="' + r.id + '">Записаться</button>') +
         '</div>';
  }

  h += '</div>';
  h += '<div class="mini" style="text-align:center;padding:2px 0 14px">' +
       'В одну роль можно записаться несколькими — например, на мангал вдвоём.</div>';
  return h;
}

function paint(){
  paintTabs();
  paintWho();
  var v = document.getElementById("view");
  var body = TAB==="menu" ? viewMenu()
           : TAB==="cats" ? viewCats()
           : TAB==="money" ? viewMoney()
           : TAB==="shop" ? viewShop()
           : viewRoles();
  v.innerHTML = (ERR ? '<div class="err">' + esc(ERR) + '</div>' : '') + body;
  document.getElementById("joke").innerHTML = jokeLine();
  bind();
}

function bind(){
  var v = document.getElementById("view");

  var t = document.getElementById("m-save");
  if (t) t.onclick = function(){
    act("money", {
      total: document.getElementById("m-total").value,
      people: document.getElementById("m-people").value,
      deadline: document.getElementById("m-date").value,
      booze_pct: document.getElementById("m-booze").value
    });
  };

  var a = document.getElementById("s-add");
  if (a) a.onclick = function(){
    var inp = document.getElementById("s-name");
    var q = document.getElementById("s-qty");
    if (!inp.value.trim()) return;
    var nm = inp.value.trim();
    if (q && q.value.trim()) nm += " — " + q.value.trim();
    act("shop_add", {name: nm});
  };

}

document.getElementById("tabs").addEventListener("click", function(e){
  var b = e.target.closest("button[data-tab]");
  if (!b) return;
  TAB = b.getAttribute("data-tab");
  paint();
});

document.getElementById("refresh").addEventListener("click", load);

document.getElementById("joke").addEventListener("click", function(e){
  var el = e.target.closest ? e.target.closest("[data-act]") : null;
  if (el && el.getAttribute("data-act") === "chibi") chibiTap(el);
});

document.getElementById("view").addEventListener("click", function(e){
  var el = e.target.closest("[data-act]");
  if (!el) return;
  var a = el.getAttribute("data-act");

  if (a === "chibi") {
    chibiTap(el);
  } else if (a === "vote") {
    act("vote", {dish_id: +el.getAttribute("data-id"), dir: el.getAttribute("data-dir")});
  } else if (a === "approve") {
    act("approve", {dish_id: +el.getAttribute("data-id"), approve: el.getAttribute("data-yes") === "1"});
  } else if (a === "pref") {
    act("pref", {cat_id: +el.getAttribute("data-cat"), idx: +el.getAttribute("data-idx")});
  } else if (a === "paid") {
    act("paid", {});
  } else if (a === "paid_set") {
    var puid = +el.getAttribute("data-uid");
    var pstate = el.getAttribute("data-state");
    if (pstate === "liar") {
      var pnm = el.getAttribute("data-name") || "этого человека";
      var doLiar = function(){ act("paid_set", {user_id: puid, state: "liar"}); };
      if (tg && tg.showConfirm) {
        tg.showConfirm("Записать " + pnm + " в пиздоболы? Он сказал, что скинул, " +
                       "а денег нет. Этот список видят все.", function(ok){
          if (ok) doLiar();
        });
      } else if (confirm("Записать " + pnm + " в пиздоболы?")) {
        doLiar();
      }
    } else {
      act("paid_set", {user_id: puid, state: pstate});
    }
  } else if (a === "nondrink") {
    act("nondrink", {user_id: +el.getAttribute("data-uid")});
  } else if (a === "shop") {
    act("shop_toggle", {id: +el.getAttribute("data-id")});
  } else if (a === "role_join") {
    act("role", {id: +el.getAttribute("data-id")});
  } else if (a === "role_leave") {
    act("role", {id: +el.getAttribute("data-id")});
  } else if (a === "role_kick") {
    act("role_kick", {id: +el.getAttribute("data-id"), user_id: +el.getAttribute("data-uid")});
  } else if (a === "shop_edit_open") {
    EDIT = +el.getAttribute("data-id");
    paint();
  } else if (a === "shop_edit_cancel") {
    EDIT = null;
    paint();
  } else if (a === "shop_edit_save") {
    var id = +el.getAttribute("data-id");
    var nm = document.getElementById("e-name").value;
    var qy = document.getElementById("e-qty").value;
    EDIT = null;
    act("shop_edit", {id: id, name: nm, qty: qy});
  } else if (a === "shop_unhide") {
    act("shop_unhide", {});
  } else if (a === "shop_rm") {
    var rid = +el.getAttribute("data-id");
    if (tg && tg.showConfirm) {
      tg.showConfirm("Удалить позицию из списка?", function(ok){
        if (ok) act("shop_remove", {id: rid});
      });
    } else if (confirm("Удалить позицию?")) {
      act("shop_remove", {id: rid});
    }
  } else if (a === "member_hide") {
    var mid = +el.getAttribute("data-uid");
    var mnm = el.getAttribute("data-name") || "этого человека";
    var doHide = function(){
      act("member_hide", {user_id: mid});
    };
    if (tg && tg.showConfirm) {
      tg.showConfirm("Скрыть " + mnm + " из общего списка? Данные сохранятся — " +
                     "вернуть можно в разделе «Скрытые».", function(ok){
        if (ok) doHide();
      });
    } else if (confirm("Скрыть " + mnm + " из списка?")) {
      doHide();
    }
  } else if (a === "member_unhide") {
    act("member_unhide", {user_id: +el.getAttribute("data-uid")});
  } else if (a === "finalize") {
    act(S && S.finalized ? "unfinalize" : "finalize", {});
  }
});

initSnow();
initGarland();
load();
</script>
</body>
</html>
"""

HTML_PAGE = (_TEMPLATE.replace("__FACE__", DIMA_FACE)
             .replace("__HERO__", DIMA_HERO)
             .replace("__MINI__", DIMA_MINI)
             .replace("__CHIBI_DEFS__", DIMA_CHIBI_DEFS)
             .replace("__CHIBI_BODY__", DIMA_CHIBI_BODY))
