"""HTML-страница Mini App. Отдаётся по адресу / из main.py."""

HTML_PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<title>Новогодний Колпак</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
:root{
  --bg:var(--tg-theme-bg-color,#0f1115);
  --bg2:var(--tg-theme-secondary-bg-color,#1a1d24);
  --text:var(--tg-theme-text-color,#e9ebef);
  --hint:var(--tg-theme-hint-color,#8b93a1);
  --accent:var(--tg-theme-button-color,#4c8dff);
  --accent-text:var(--tg-theme-button-text-color,#ffffff);
  --line:rgba(140,150,165,.22);
  --ok:#3ddc84; --bad:#ff5c6c;
}
html,body{margin:0;padding:0}
body{
  background:var(--bg);color:var(--text);
  font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  padding-bottom:calc(8px + env(safe-area-inset-bottom,0px));
  -webkit-font-smoothing:antialiased;
}
header{
  position:sticky;top:0;z-index:20;background:var(--bg);
  padding:10px 14px 8px;border-bottom:1px solid var(--line);
  display:flex;align-items:center;gap:8px;
}
header h1{font-size:16px;margin:0;font-weight:650;letter-spacing:.2px}
header .who{margin-left:auto;color:var(--hint);font-size:12px;text-align:right;line-height:1.2}
header .refresh{
  background:var(--bg2);border:1px solid var(--line);color:var(--text);
  border-radius:10px;padding:6px 9px;font-size:13px;cursor:pointer;
}
nav{
  position:sticky;top:53px;z-index:19;background:var(--bg);
  display:flex;gap:6px;overflow-x:auto;padding:8px 12px;
  border-bottom:1px solid var(--line);scrollbar-width:none;
}
nav::-webkit-scrollbar{display:none}
nav button{
  flex:0 0 auto;background:var(--bg2);border:1px solid var(--line);
  color:var(--hint);border-radius:999px;padding:7px 13px;
  font-size:13px;font-weight:500;cursor:pointer;white-space:nowrap;
}
nav button.on{background:var(--accent);border-color:var(--accent);color:var(--accent-text);font-weight:600}
main{padding:12px 12px 40px;max-width:640px;margin:0 auto}
.card{
  background:var(--bg2);border:1px solid var(--line);border-radius:14px;
  padding:12px 13px;margin-bottom:10px;
}
.card h2{font-size:13px;margin:0 0 9px;text-transform:uppercase;letter-spacing:.7px;color:var(--hint);font-weight:600}
.row{display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid var(--line)}
.row:last-child{border-bottom:none}
.row .grow{flex:1;min-width:0}
.row .name{font-weight:550;word-break:break-word}
.row .sub{color:var(--hint);font-size:12.5px;margin-top:2px;word-break:break-word}
.chip{
  display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:10px 12px;border-radius:11px;border:1px solid var(--line);
  background:rgba(255,255,255,.02);margin-bottom:7px;cursor:pointer;
  transition:transform .08s ease;
}
.chip:active{transform:scale(.985)}
.chip.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 18%,transparent)}
.chip .lbl{font-weight:550}
.chip .cnt{font-size:12px;color:var(--hint);font-variant-numeric:tabular-nums}
.chip.on .cnt{color:var(--text)}
.mini{font-size:12.5px;color:var(--hint);margin-top:8px;word-break:break-word}
.big{font-size:26px;font-weight:700;letter-spacing:-.5px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.tile{background:rgba(255,255,255,.03);border-radius:11px;padding:10px 12px;border:1px solid var(--line)}
.tile .k{font-size:11.5px;color:var(--hint);text-transform:uppercase;letter-spacing:.6px}
.tile .v{font-size:19px;font-weight:650;margin-top:3px;font-variant-numeric:tabular-nums}
button.btn{
  width:100%;padding:13px;border-radius:12px;border:none;
  background:var(--accent);color:var(--accent-text);
  font-size:15px;font-weight:600;cursor:pointer;margin-top:10px;
}
button.btn:active{opacity:.85}
button.btn.ghost{background:transparent;border:1px solid var(--line);color:var(--text)}
button.icon{
  background:transparent;border:none;color:var(--hint);font-size:16px;
  padding:6px 4px;cursor:pointer;line-height:1;flex:0 0 auto;
}
button.icon:active{opacity:.6}
.editrow{
  border:1px solid var(--accent);border-radius:12px;padding:10px;
  margin:9px 0;background:color-mix(in srgb,var(--accent) 8%,transparent);
}
.editrow input{margin-bottom:7px}
.votes-ro{display:flex;gap:6px;flex:0 0 auto;align-items:center}
.vbadge{
  display:inline-flex;align-items:center;gap:3px;
  background:rgba(255,255,255,.06);border:1px solid var(--line);
  border-radius:999px;padding:4px 10px;font-size:12.5px;
  font-variant-numeric:tabular-nums;white-space:nowrap;
}
.vbadge.bad{color:var(--hint)}
.rolerow{
  display:flex;align-items:flex-start;gap:10px;
  padding:11px 0;border-bottom:1px solid var(--line);
}
.rolerow:last-child{border-bottom:none}
.rolerow .grow{flex:1;min-width:0}
.people{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}
.person{
  display:inline-flex;align-items:center;gap:4px;
  background:rgba(255,255,255,.07);border:1px solid var(--line);
  border-radius:999px;padding:3px 9px;font-size:12.5px;
}
.person.me{background:color-mix(in srgb,var(--accent) 25%,transparent);border-color:var(--accent)}
.xg{
  background:none;border:none;color:var(--hint);font-size:14px;
  line-height:1;padding:0 0 0 1px;cursor:pointer;
}
button.btn.small{padding:9px;font-size:13.5px;margin-top:0}
button.btn[disabled]{opacity:.45}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11.5px;font-weight:600;margin-left:6px}
.pill.ok{background:rgba(61,220,132,.16);color:var(--ok)}
.pill.bad{background:rgba(255,92,108,.16);color:var(--bad)}
.vote{display:flex;gap:7px;flex:0 0 auto}
.vote button{
  background:rgba(255,255,255,.05);border:1px solid var(--line);color:var(--text);
  border-radius:10px;padding:7px 10px;font-size:13.5px;cursor:pointer;
  font-variant-numeric:tabular-nums;min-width:52px;
}
.vote button.on{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 22%,transparent)}
input{
  width:100%;padding:11px 12px;border-radius:11px;border:1px solid var(--line);
  background:var(--bg);color:var(--text);font-size:15px;margin-bottom:8px;font-family:inherit;
}
input::placeholder{color:var(--hint)}
.empty{color:var(--hint);text-align:center;padding:26px 10px;font-size:14px;line-height:1.6}
.err{
  background:rgba(255,92,108,.14);border:1px solid rgba(255,92,108,.4);
  color:#ffb3ba;border-radius:11px;padding:10px 12px;font-size:13.5px;margin-bottom:10px;
}
.skel{height:15px;border-radius:6px;background:rgba(255,255,255,.07);margin-bottom:9px}
.admin-note{font-size:11.5px;color:var(--hint);margin-top:6px}
</style>
</head>
<body>
<header>
  <h1>🎄 Колпак</h1>
  <div class="who" id="who"></div>
  <button class="refresh" id="refresh">↻</button>
</header>
<nav id="tabs"></nav>
<main id="view"></main>
<script>
var tg = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : null;
var INIT = "";
if (tg) {
  try { tg.ready(); tg.expand(); INIT = tg.initData || ""; } catch(e) {}
  try { tg.setHeaderColor("secondary_bg_color"); } catch(e) {}
}

var S = null, TAB = "menu", BUSY = false, ERR = "", EDIT = null;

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
    return r.json().catch(function(){ return {ok:false, error:"Сервер ответил пусто"}; });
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

  var h = "";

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
    h += '<div class="empty">Предложений пока нет.<br>В чате: <b>/suggest Оливье</b></div>';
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
         '<div class="tile"><div class="k">С каждого</div><div class="v">' + m.per + ' ₽</div></div>' +
         '<div class="tile"><div class="k">Человек</div><div class="v">' + m.people + '</div></div>' +
         '<div class="tile"><div class="k">Сдали</div><div class="v">' + m.paid.length + '/' + m.people + '</div></div>' +
         '</div>' +
         (m.deadline_note ? '<div class="mini">' + esc(m.deadline_note) + '</div>' : '') +
         '</div>';

    h += '<div class="card"><h2>Кто сдал</h2>';
    if (m.paid.length) {
      for (var i=0;i<m.paid.length;i++) h += '<div class="row"><div class="grow"><div class="name">✅ ' + esc(m.paid[i]) + '</div></div></div>';
    } else {
      h += '<div class="mini" style="margin:0">Пока никто</div>';
    }
    h += '</div>';

    if (m.unpaid.length) {
      h += '<div class="card"><h2>Ещё не сдали (' + m.unpaid.length + ')</h2>';
      for (var j=0;j<m.unpaid.length;j++) h += '<div class="row"><div class="grow"><div class="name">❌ ' + esc(m.unpaid[j]) + '</div></div></div>';
      h += '</div>';
    } else {
      h += '<div class="card"><h2>Ещё не сдали</h2><div class="mini" style="margin:0">Все сдали 🎉</div></div>';
    }

    h += '<button class="btn" data-act="paid">' + (m.i_paid ? "↩️ Снять отметку" : "✅ Я скинул") + '</button>';
  }

  if (S.me.admin) {
    h += '<div class="card" style="margin-top:14px"><h2>Посчитать заново (админ)</h2>' +
         '<input id="m-total" type="number" inputmode="numeric" placeholder="Всего, ₽" value="' + (m.total||"") + '">' +
         '<input id="m-people" type="number" inputmode="numeric" placeholder="Человек" value="' + (m.people||"") + '">' +
         '<input id="m-date" type="text" inputmode="numeric" placeholder="До какого числа, напр. 25.12" value="' + esc(m.deadline||"") + '">' +
         '<button class="btn small" id="m-save">Пересчитать</button>' +
         '<div class="admin-note">При пересчёте отметки об оплате сбросятся.</div></div>';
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
         ' · на ' + S.people + ' чел.</h2>';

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
           '<div class="sub">' + (s.qty ? esc(s.qty) : "кол-во не задано") +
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
    h += '<div class="card"><h2>На сколько человек считаем</h2>' +
         '<div style="display:flex;gap:8px;align-items:center">' +
         '<input id="p-people" type="number" inputmode="numeric" value="' + S.people + '" style="margin:0">' +
         '<button class="btn small" id="p-save" style="width:auto;white-space:nowrap;padding:11px 14px">Пересчитать</button>' +
         '</div>' +
         '<div class="admin-note">Граммовки пересчитаются из утверждённых блюд. ' +
         'Ручные позиции и правки останутся как есть.</div></div>';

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
    return '<div class="empty">Ролей нет.<br><br>В чате:<br><b>/roles Уборка у Казаха | Закупка еды | Готовка | Мангал</b></div>';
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
  bind();
}

function bind(){
  var v = document.getElementById("view");

  var t = document.getElementById("m-save");
  if (t) t.onclick = function(){
    act("money", {
      total: document.getElementById("m-total").value,
      people: document.getElementById("m-people").value,
      deadline: document.getElementById("m-date").value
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

  var pp = document.getElementById("p-save");
  if (pp) pp.onclick = function(){
    var v = document.getElementById("p-people").value;
    if (!v) return;
    act("people", {value: v});
  };
}

document.getElementById("tabs").addEventListener("click", function(e){
  var b = e.target.closest("button[data-tab]");
  if (!b) return;
  TAB = b.getAttribute("data-tab");
  paint();
});

document.getElementById("refresh").addEventListener("click", load);

document.getElementById("view").addEventListener("click", function(e){
  var el = e.target.closest("[data-act]");
  if (!el) return;
  var a = el.getAttribute("data-act");

  if (a === "vote") {
    act("vote", {dish_id: +el.getAttribute("data-id"), dir: el.getAttribute("data-dir")});
  } else if (a === "approve") {
    act("approve", {dish_id: +el.getAttribute("data-id"), approve: el.getAttribute("data-yes") === "1"});
  } else if (a === "pref") {
    act("pref", {cat_id: +el.getAttribute("data-cat"), idx: +el.getAttribute("data-idx")});
  } else if (a === "paid") {
    act("paid", {});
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
  } else if (a === "finalize") {
    act(S && S.finalized ? "unfinalize" : "finalize", {});
  }
});

load();
</script>
</body>
</html>
"""
