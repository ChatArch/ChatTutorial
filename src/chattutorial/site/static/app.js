// ChatTutorial site: #/ home (topics and their lessons), #/topic/<id>, #/catalog (every lesson in one table),
// #/lesson/<id> (video, chapters, sentence list with feedback, text, comments, previous / next).
const app = document.getElementById('app'), toc = document.getElementById('toc'), nav = document.getElementById('nav');

const h = (tag, props = {}, ...kids) => {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'html') el.innerHTML = v;            // only for HTML rendered by the server from Markdown
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
};
const api = async (url, method, body) => {
  const init = method ? {method, headers: {'Content-Type': 'application/json', 'X-ChatTutorial-Request': '1'}, body: JSON.stringify(body || {})} : undefined;
  const r = await fetch(url, init);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
};
const clock = t => { t = Math.max(0, Math.floor(t || 0)); const hh = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), s = String(t % 60).padStart(2, '0'); return hh ? `${hh}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`; };
const when = iso => (iso ? new Date(iso).toLocaleString(S.lang === 'en' ? 'en' : 'zh-CN', {month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit'}) : '');
const typing = () => ['TEXTAREA', 'INPUT', 'SELECT'].includes(document.activeElement?.tagName);

const WORDS = {
  zh: {home: '首页', catalog: '片单', start: '从这里看起', lessons: '课', topic: '专题', lesson: '课', status: '状态', length: '时长', date: '日期',
    chapters: '时间点', transcript: '逐句', feedback: '意见', links: '相关页面', prev: '上一课', next: '下一课', none: '没有。',
    noVideo: '这一课还没有视频。', follow: '跟随播放', extra: '显示副行', add: '在这一句上提意见', addHere: '在这里提意见（M）',
    placeholder: '这一句哪里不清楚、怎么改……', save: '保存（⌘↵）', cancel: '取消（Esc）', reply: '回复', edit: '编辑', remove: '删除',
    done: '标为已处理', reopen: '重新打开', open: '未处理', closed: '已处理', all: '全部', oldMedia: '旧版视频上写的', moved: '原句已改，按原来的时间放', edited: '写意见时的原句',
    quote: '原句', confirmDelete: '删除这条意见？', readOnly: '登录后可以提意见。', login: '登录', logout: '退出登录', name: '账号', password: '密码', loginFailed: '账号或密码不对。', noAccounts: '还没有账号：在服务器上运行 chattutorial user add <名字>。', loggedIn: n => `已登录：${n}`, viewOnly: '只读，登录后可编辑', keys: '空格 播放/暂停　← → 跳 5 秒　M 在当前位置提意见',
    comments: '留言', commentsNote: '每一课一个讨论串，留言公开。', localNote: '留言存在本机；登录后可以留言。', post: '发表', commentPh: '写一条留言…',
    verdict: '看片结论', verdicts: {pass: '通过', change: '要改'}, verdictNote: '一句话（可不写）', record: '记下', undo: '撤销', noVerdict: '还没有结论。', verdictBy: (w, t) => `${w} · ${t}`, loginToEdit: '登录后可以记结论。', text: '这一课的文字', feedbackCount: '意见', commentCount: '留言', commentsFail: '留言暂时无法加载，不影响看课。', retry: '重试',
    who: {user: '你', author: '作者', claude: 'Claude'}, count: n => `${n} 课`, withVideo: n => `有视频的 ${n} 课`, noText: '（这里没有字幕）',
    played: '正在播放', of: '共', filmed: '已出片', toWatch: '待校对的片子', groupBy: '分组', byDate: '按日期', clear: '清除筛选', untagged: '未标注', shown: (n, t) => `显示 ${n} 课，共 ${t} 课。`},
  en: {home: 'Home', catalog: 'Catalog', start: 'Start here', lessons: 'Lessons', topic: 'Topic', lesson: 'Lesson', status: 'Status', length: 'Length', date: 'Date',
    chapters: 'Chapters', transcript: 'Transcript', feedback: 'Feedback', links: 'Related pages', prev: 'Previous', next: 'Next', none: 'None.',
    noVideo: 'This lesson has no video yet.', follow: 'Follow playback', extra: 'Second line', add: 'Comment on this line', addHere: 'Comment here (M)',
    placeholder: 'What is unclear here, what to change…', save: 'Save (⌘↵)', cancel: 'Cancel (Esc)', reply: 'Reply', edit: 'Edit', remove: 'Delete',
    done: 'Mark done', reopen: 'Reopen', open: 'Open', closed: 'Done', all: 'All', oldMedia: 'Written on an earlier video', moved: 'Line rewritten; placed at the old time', edited: 'The line when this was written',
    quote: 'Line', confirmDelete: 'Delete this comment?', readOnly: 'Log in to comment.', login: 'Log in', logout: 'Log out', name: 'Name', password: 'Password', loginFailed: 'Wrong name or password.', noAccounts: 'No accounts yet: run chattutorial user add <name> on the server.', loggedIn: n => `Logged in as ${n}`, viewOnly: 'Read-only; log in to edit', keys: 'Space play/pause · ← → 5 s · M comment here',
    comments: 'Comments', commentsNote: 'One public discussion per lesson.', localNote: 'Comments are stored on this server; log in to comment.', post: 'Post', commentPh: 'Write a comment…',
    verdict: 'Review verdict', verdicts: {pass: 'Pass', change: 'Needs changes'}, verdictNote: 'One line (optional)', record: 'Record', undo: 'Undo', noVerdict: 'No verdict yet.', verdictBy: (w, t) => `${w} · ${t}`, loginToEdit: 'Log in to record a verdict.', text: 'Text', feedbackCount: 'Feedback', commentCount: 'Comments', commentsFail: 'Comments could not be loaded; the lesson still works.', retry: 'Retry',
    who: {user: 'You', author: 'Author', claude: 'Claude'}, count: n => `${n} lessons`, withVideo: n => `${n} with video`, noText: '(no subtitles here)',
    played: 'Playing', of: 'of', filmed: 'With video', toWatch: 'To watch', groupBy: 'Group by', byDate: 'Date', clear: 'Clear filters', untagged: 'Untagged', shown: (n, t) => `${n} of ${t} lessons.`},
};
let S = null, W = WORDS.zh;
let stop = () => {};

const status = id => h('span', {class: `status s-${id}`}, S.statuses[id] || id);
const lessonLink = (id, label) => (S.lessons[id]?.video ? h('a', {href: `#/lesson/${id}`}, label) : h('span', {class: 'dim'}, label));

async function boot() {
  S = await api('/api/site');
  W = WORDS[S.lang] || WORDS.zh;
  document.documentElement.lang = S.lang === 'en' ? 'en' : 'zh';
  document.getElementById('site-title').textContent = S.title;
  document.getElementById('site-subtitle').textContent = S.subtitle;
  nav.replaceChildren(h('a', {href: '#/', 'data-r': 'home'}, W.home), h('a', {href: '#/catalog', 'data-r': 'catalog'}, W.catalog));
  document.getElementById('theme').addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('chattutorial-theme', document.documentElement.dataset.theme); } catch {}
  });
  window.addEventListener('hashchange', route);
  route();
}

// ---------------------------------------------------------------- login (top right): read-only until logged in
const ICON = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
function drawAccount() {
  const box = document.getElementById('account');
  const lg = S.login;
  if (!lg) return box.replaceChildren();
  if (S.user) {
    const out = lg.kind === 'header'
      ? (lg.logout_url ? h('a', {class: 'link', href: lg.logout_url}, W.logout) : null)
      : h('button', {class: 'link', type: 'button', onclick: async () => { await api('/api/logout', 'POST'); route(); }}, W.logout);
    return box.replaceChildren(h('span', {class: 'account on'}, h('span', {class: 'icon-button', title: W.loggedIn(S.user), html: ICON}), h('span', {class: 'who'}, S.user), out));
  }
  if (lg.kind === 'header') return box.replaceChildren(h('a', {class: 'icon-button', href: lg.url || '#', title: `${W.login}（${W.viewOnly}）`, html: ICON}));
  box.replaceChildren(h('button', {class: 'icon-button', type: 'button', title: `${W.login}（${W.viewOnly}）`, html: ICON, onclick: loginForm}));
}
function loginForm() {
  if (document.querySelector('.login-panel')) return document.querySelector('.login-panel').remove();
  const msg = h('p', {class: 'dim'}, S.login.ready ? W.viewOnly : W.noAccounts);
  const name = h('input', {name: 'name', autocomplete: 'username', placeholder: W.name});
  const pass = h('input', {name: 'password', type: 'password', autocomplete: 'current-password', placeholder: W.password});
  const form = h('form', {class: 'login-panel', onsubmit: async e => {
    e.preventDefault();
    try { await api('/api/login', 'POST', {name: name.value.trim(), password: pass.value}); form.remove(); route(); }
    catch { msg.textContent = W.loginFailed; pass.value = ''; pass.focus(); }
  }}, h('strong', {}, W.login), msg, name, pass, h('button', {class: 'primary', type: 'submit'}, W.login));
  document.body.append(form);
  name.focus();
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelector('.login-panel')?.remove(); });

function drawToc(current) {
  toc.replaceChildren(h('ol', {class: 'toc-list'},
    S.topics.map((t, n) => h('li', {class: 'toc-topic'},
      h('a', {class: 'toc-topic-title', href: `#/topic/${t.id}`}, h('span', {class: 'num'}, `${n + 1}`), t.title),
      h('ol', {}, t.lessons.map(id => {
        const L = S.lessons[id];
        return h('li', {class: `${current === id ? 'current' : ''} ${L.video ? '' : 'stub'}`},
          L.video ? h('a', {href: `#/lesson/${id}`}, L.title) : h('span', {title: S.statuses[L.status]}, L.title));
      }))))));
  toc.querySelector('.current')?.scrollIntoView({block: 'nearest'});
}

async function route() {
  stop(); stop = () => {};
  S = await api('/api/site');
  drawAccount();
  const hash = location.hash || '#/';
  let m;
  for (const a of nav.querySelectorAll('a')) a.classList.toggle('on', (a.dataset.r === 'catalog') === hash.startsWith('#/catalog') && !hash.startsWith('#/lesson'));
  if ((m = hash.match(/^#\/lesson\/([\w-]+)/))) return lesson(m[1]);
  if ((m = hash.match(/^#\/topic\/([\w-]+)/))) return topicPage(m[1]);
  if (hash.startsWith('#/catalog')) return catalog();
  return home();
}

// ---------------------------------------------------------------- home, topic, catalog
function lessonRows(ids) {
  return h('ol', {class: 'lesson-list'}, ids.map(id => {
    const L = S.lessons[id];
    return h('li', {class: L.video ? '' : 'stub'},
      h('div', {class: 'lesson-name'}, lessonLink(id, L.title), L.title_en ? h('small', {lang: 'en'}, L.title_en) : null),
      h('div', {class: 'lesson-meta'}, L.duration ? h('span', {class: 'dim'}, clock(L.duration)) : null, status(L.status)),
      L.summary ? h('p', {class: 'lesson-summary'}, L.summary) : null);
  }));
}

// ---------------------------------------------------------------- home: cards, filters, grouping (state in the address)
const STATUS_ORDER = ['review', 'accepted', 'making', 'planned'];
function query() {
  const q = new URLSearchParams((location.hash.split('?')[1] || ''));
  const f = {};
  for (const key of ['status', ...S.tags.map(g => g.id)]) { const v = q.get(key); if (v) f[key] = v.split(',').filter(Boolean); }
  return {f, group: q.get('group') || 'topic'};
}
function hrefFor(f, group) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v.length) q.set(k, v.join(','));
  if (group && group !== 'topic') q.set('group', group);
  const s = q.toString().replace(/%2C/g, ',');
  return '#/' + (s ? '?' + s : '');
}
const valuesOf = (L, key) => (key === 'status' ? [L.status] : (L.tags[key] || []));
const passes = (L, f) => Object.entries(f).every(([k, vs]) => !vs.length || valuesOf(L, k).some(v => vs.includes(v)));
const tagLabel = (gid, v) => S.tags.find(g => g.id === gid)?.values.find(x => x.id === v)?.label || v;
const readingOrder = () => { const seen = []; for (const t of S.topics) for (const id of t.lessons) if (!seen.includes(id)) seen.push(id); for (const id of Object.keys(S.lessons)) if (!seen.includes(id)) seen.push(id); return seen; };

function card(id) {
  const L = S.lessons[id];
  const tags = S.tags.flatMap(g => (L.tags[g.id] || []).map((v, i) => h('span', {class: `chip t-${g.id}${g.primary && i === 0 ? ' main' : ''}`, title: g.label}, tagLabel(g.id, v))));
  const fb = L.feedback || {total: 0, open: 0};
  const counts = [
    fb.total ? h('span', {title: W.feedback}, `${W.feedback} ${fb.total}`, fb.open ? h('b', {}, `（${W.open} ${fb.open}）`) : null) : null,
    L.comments ? h('span', {}, `${W.comments} ${L.comments}`) : null,
    L.verdict ? h('span', {class: `verdict v-${L.verdict.result}`, title: L.verdict.note || ''}, W.verdicts?.[L.verdict.result] || L.verdict.result) : null].filter(Boolean);
  const body = [
    h('div', {class: 'card-head'}, status(L.status), L.date ? h('span', {class: 'dim'}, L.date) : null),
    h('h3', {}, L.title), L.title_en ? h('div', {class: 'en', lang: 'en'}, L.title_en) : null,
    L.summary ? h('p', {class: 'card-summary'}, L.summary) : null,
    tags.length ? h('div', {class: 'chips'}, tags) : null,
    counts.length ? h('div', {class: 'card-counts'}, counts) : null];
  if (!L.video) return h('div', {class: 'lcard stub'}, body);
  return h('a', {class: 'lcard', href: `#/lesson/${id}`},
    h('div', {class: 'thumb'}, L.cover ? h('img', {src: `/media/${id}/cover?v=${encodeURIComponent(L.cover)}`, alt: '', loading: 'lazy'}) : null,
      L.duration ? h('span', {class: 'dur'}, clock(L.duration)) : null),
    h('div', {class: 'card-body'}, body));
}

function home() {
  drawToc(null);
  document.title = S.title;
  const {f, group} = query();
  const all = readingOrder();
  const shown = all.filter(id => passes(S.lessons[id], f));
  const count = st => Object.values(S.lessons).filter(L => L.status === st).length;
  const filmed = Object.values(S.lessons).filter(L => L.video).length;
  const stat = (label, n, f2) => h('a', {class: 'stat', href: hrefFor(f2, group)}, h('b', {}, n), label);
  const stats = h('div', {class: 'stats'},
    h('span', {class: 'stat'}, h('b', {}, filmed), W.filmed),
    ...STATUS_ORDER.map(st => stat(S.statuses[st], count(st), {status: [st]})),
    h('a', {class: 'todo', href: hrefFor({status: ['review']}, 'date')}, `▶ ${W.toWatch}（${count('review')}）`));

  const toggle = (key, v) => { const cur = f[key] || []; const next = {...f, [key]: cur.includes(v) ? cur.filter(x => x !== v) : [...cur, v]}; return hrefFor(next, group); };
  const filterRow = (key, label, values) => h('div', {class: 'frow'}, h('span', {class: 'flabel'}, label),
    values.map(([v, text, note]) => h('a', {class: `fchip${(f[key] || []).includes(v) ? ' on' : ''}`, href: toggle(key, v), title: note || ''}, text)));
  const filters = h('div', {class: 'filters'},
    filterRow('status', W.status, STATUS_ORDER.map(st => [st, S.statuses[st]])),
    S.tags.map(g => filterRow(g.id, g.label, g.values.map(v => [v.id, v.label, v.note]))),
    h('div', {class: 'frow'}, h('span', {class: 'flabel'}, W.groupBy),
      [['topic', W.topic], ...S.tags.map(g => [g.id, g.label]), ['date', W.byDate]].map(([k, text]) => h('a', {class: `fchip${group === k ? ' on' : ''}`, href: hrefFor(f, k)}, text)),
      Object.values(f).some(v => v.length) ? h('a', {class: 'clear', href: hrefFor({}, group)}, W.clear) : null));

  // groups: [title, note, ids]
  let groups = [];
  if (group === 'date') {
    groups = [[null, null, [...shown].sort((a, b) => (S.lessons[b].date || '').localeCompare(S.lessons[a].date || '') || all.indexOf(a) - all.indexOf(b))]];
  } else if (group === 'topic') {
    groups = S.topics.map((t, n) => [`${n + 1}　${t.title}`, t.title_en, t.lessons.filter(id => shown.includes(id))]);
  } else {
    const g = S.tags.find(x => x.id === group);
    const by = new Map(g.values.map(v => [v.id, []])); const none = [];
    for (const id of shown) { const vs = S.lessons[id].tags[g.id] || []; if (!vs.length) none.push(id); (g.primary ? vs.slice(0, 1) : vs).forEach(v => by.get(v)?.push(id)); }
    groups = g.values.map(v => [v.label, v.note, by.get(v.id)]);
    if (none.length) groups.push([W.untagged, null, none]);
  }
  groups = groups.filter(([, , ids]) => ids.length);
  // the films in this order, for previous / next on a lesson page
  const order = []; for (const [, , ids] of groups) for (const id of ids) if (S.lessons[id].video && !order.includes(id)) order.push(id);
  try { sessionStorage.setItem('chattutorial-order', JSON.stringify({ids: order, back: location.hash || '#/'})); } catch {}

  const withFilm = ids => [...ids.filter(id => S.lessons[id].video), ...ids.filter(id => !S.lessons[id].video)];
  app.replaceChildren(h('article', {class: 'page home wide'},
    h('h1', {}, S.title),
    S.intro ? h('div', {class: 'prose', html: S.intro}) : null,
    stats, filters,
    h('p', {class: 'dim shown'}, W.shown(shown.length, all.length)),
    groups.length ? groups.map(([title, note, ids]) => h('section', {class: 'cgroup'},
      title ? h('h2', {}, title, note ? h('small', {}, note) : null) : null,
      h('div', {class: 'cards'}, withFilm(ids).map(card)))) : h('p', {class: 'dim'}, W.none)));
}

function topicPage(id) {
  const t = S.topics.find(x => x.id === id);
  if (!t) return home();
  drawToc(null);
  document.title = `${t.title} · ${S.title}`;
  app.replaceChildren(h('article', {class: 'page'},
    h('p', {class: 'crumb'}, h('a', {href: '#/'}, W.home), ' / ', W.topic),
    h('h1', {}, t.title, t.title_en ? h('small', {lang: 'en'}, t.title_en) : null),
    t.intro ? h('div', {class: 'prose', html: t.intro}) : null,
    lessonRows(t.lessons)));
  window.scrollTo(0, 0);
}

function catalog() {
  drawToc(null);
  document.title = `${W.catalog} · ${S.title}`;
  const rows = [];
  S.topics.forEach((t, n) => t.lessons.forEach((id, k) => {
    const L = S.lessons[id];
    const fb = L.feedback || {total: 0, open: 0};
    rows.push(h('tr', {class: L.video ? '' : 'stub'},
      h('td', {class: 'dim'}, k ? '' : `${n + 1} ${t.title}`),
      h('td', {}, lessonLink(id, L.title), L.title_en ? h('small', {lang: 'en'}, L.title_en) : null),
      S.tags.map(g => h('td', {class: 'tagcell'}, (L.tags[g.id] || []).map((v, i) => h('a', {class: `chip t-${g.id}${g.primary && i === 0 ? ' main' : ''}`, href: hrefFor({[g.id]: [v]}, 'topic')}, tagLabel(g.id, v))))),
      h('td', {}, status(L.status)), h('td', {class: 'num'}, L.duration ? clock(L.duration) : '—'),
      h('td', {class: 'num'}, fb.total ? [String(fb.total), fb.open ? h('b', {class: 'open-n'}, `（${fb.open}）`) : null] : ''),
      h('td', {class: 'num'}, L.comments || ''),
      h('td', {}, L.verdict ? h('span', {class: `verdict v-${L.verdict.result}`, title: L.verdict.note || ''}, W.verdicts[L.verdict.result]) : ''),
      h('td', {class: 'dim'}, L.date || '')));
  }));
  const counts = Object.entries(S.statuses).map(([k, label]) => `${label} ${Object.values(S.lessons).filter(L => L.status === k).length}`).join(' · ');
  app.replaceChildren(h('article', {class: 'page wide'},
    h('h1', {}, W.catalog), h('p', {class: 'dim'}, counts),
    h('div', {class: 'table-wrap'}, h('table', {class: 'catalog'}, h('thead', {}, h('tr', {}, [W.topic, W.lesson, ...S.tags.map(g => g.label), W.status, W.length, W.feedbackCount, W.commentCount, W.verdict, W.date].map(x => h('th', {}, x)))), h('tbody', {}, rows)))));
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------- one lesson
async function lesson(id) {
  if (!S.lessons[id]) return home();
  drawToc(id);
  const L = await api(`/api/lessons/${id}`);
  // previous / next follow the order of the card page the reader came from (its filters and grouping)
  try {
    const o = JSON.parse(sessionStorage.getItem('chattutorial-order') || 'null');
    const k = o?.ids?.indexOf(id) ?? -1;
    if (k >= 0) { L.prev = o.ids[k - 1] || null; L.next = o.ids[k + 1] || null; }
  } catch {}
  document.title = `${L.title} · ${S.title}`;
  window.scrollTo(0, 0);
  const topic = S.topics.find(t => L.topics.includes(t.id));
  const head = h('header', {class: 'lesson-head'},
    h('p', {class: 'crumb'}, h('a', {href: '#/'}, W.home), ' / ', topic ? h('a', {href: `#/topic/${topic.id}`}, topic.title) : W.lesson),
    h('h1', {}, L.title, L.title_en ? h('small', {lang: 'en'}, L.title_en) : null),
    h('p', {class: 'lesson-meta'}, status(L.status), L.duration ? h('span', {}, clock(L.duration)) : null, L.date ? h('span', {class: 'dim'}, L.date) : null,
      L.verdict ? h('span', {class: `verdict v-${L.verdict.result}`}, `${W.verdict}：${W.verdicts[L.verdict.result]}`) : null),
    tagChips(L),
    L.summary ? h('p', {class: 'summary'}, L.summary) : null);
  const pager = h('nav', {class: 'pager'},
    L.prev ? h('a', {href: `#/lesson/${L.prev}`}, h('small', {}, `← ${W.prev}`), S.lessons[L.prev].title) : h('span'),
    L.next ? h('a', {class: 'next', href: `#/lesson/${L.next}`}, h('small', {}, `${W.next} →`), S.lessons[L.next].title) : h('span'));
  const text = [
    L.body ? h('section', {class: 'lesson-text'}, h('h2', {class: 'section-title'}, W.text), h('div', {class: 'prose', html: L.body})) : null,
    L.links.length ? h('section', {class: 'links'}, h('h2', {class: 'section-title'}, W.links), h('ul', {}, L.links.map(x => h('li', {}, h('a', {href: x.url, target: '_blank', rel: 'noopener'}, x.title))))) : null];
  const discussion = h('section', {class: 'discussion', hidden: true});
  if (!L.video) {
    app.replaceChildren(h('article', {class: 'page lesson'}, head, h('p', {class: 'dim'}, W.noVideo), text, discussion, pager));
    mountComments(discussion, L);
    return;
  }
  playerPage(L, head, [verdictBox(L), ...text], discussion, pager);
  mountComments(discussion, L);
}

function tagChips(L) {
  const chips = S.tags.flatMap(g => (L.tags?.[g.id] || []).map((v, i) => h('a', {class: `chip t-${g.id}${g.primary && i === 0 ? ' main' : ''}`, title: g.label, href: hrefFor({[g.id]: [v]}, 'topic')}, tagLabel(g.id, v))));
  return chips.length ? h('div', {class: 'chips lesson-chips'}, chips) : null;
}

// the review verdict: pass / needs changes, a line, who and when (the lesson's status is still changed by hand)
function verdictBox(L) {
  const box = h('section', {class: 'verdict-box'});
  const draw = () => {
    const v = L.verdict;
    const shown = v ? h('p', {}, h('b', {class: `verdict v-${v.result}`}, W.verdicts[v.result]), v.note ? `　${v.note}` : null,
      h('span', {class: 'dim'}, `　${W.verdictBy(v.who || '', when(v.at))}`)) : h('p', {class: 'dim'}, W.noVerdict);
    if (!S.feedback) return box.replaceChildren(h('h2', {class: 'section-title'}, W.verdict), shown, S.login ? h('p', {class: 'dim'}, W.loginToEdit) : null);
    const note = h('input', {placeholder: W.verdictNote, maxlength: 400});
    const put = async result => { L.verdict = await api(`/api/lessons/${L.id}/verdict`, 'PUT', {result, note: note.value}); draw(); };
    box.replaceChildren(h('h2', {class: 'section-title'}, W.verdict), shown,
      h('div', {class: 'verdict-form'}, note,
        h('button', {class: 'primary', onclick: () => put('pass')}, W.verdicts.pass),
        h('button', {onclick: () => put('change')}, W.verdicts.change),
        v ? h('button', {class: 'link', onclick: async () => { await api(`/api/lessons/${L.id}/verdict`, 'DELETE'); L.verdict = null; draw(); }}, W.undo) : null));
  };
  draw(); return box;
}

function playerPage(L, head, text, discussion, pager) {
  const id = L.id, C = L.cues;
  const st = {tab: 'transcript', filter: 'open', follow: true, extra: false, compose: null, editing: null, cur: -1, flash: null};
  const video = h('video', {controls: true, preload: 'metadata', playsinline: true, src: `/media/${id}?v=${encodeURIComponent(L.media || '')}`,
    poster: L.cover ? `/media/${id}/cover?v=${encodeURIComponent(L.cover)}` : null});
  const bar = h('div', {class: 'bar', title: W.chapters});
  const chapters = h('div', {class: 'chapters'});
  const composerBox = h('div');
  const tabs = h('div', {class: 'tabs'});
  const pane = h('div', {class: 'pane'});
  const total = () => video.duration || L.duration || C.at(-1)?.end || 1;
  const seek = t => { video.currentTime = Math.max(0, Math.min(total() - 0.05, t)); };
  const at = t => { let k = -1; for (let i = 0; i < C.length && C[i].start <= t + 0.05; i++) k = i; return k; };
  const where = c => (c.place?.at ?? c.at);

  const left = h('section', {class: 'stage'}, video, bar, chapters,
    S.feedback ? h('div', {class: 'stage-tools'}, h('button', {class: 'primary', onclick: () => mark()}, W.addHere), h('span', {class: 'dim keys'}, W.keys)) : h('p', {class: 'dim keys'}, W.keys),
    composerBox);
  const right = h('aside', {class: 'side'}, tabs, pane);
  app.replaceChildren(h('article', {class: 'page lesson'}, head, h('div', {class: 'lesson-grid'}, left, right), text, discussion, pager));

  function drawChapters() {
    const T = total();
    const cur = L.chapters.reduce((k, ch, i) => (ch.at <= video.currentTime + 0.05 ? i : k), -1);
    chapters.replaceChildren(...L.chapters.map((ch, i) => h('button', {class: i === cur ? 'on' : '', onclick: () => { seek(ch.at); if (video.paused) video.play().catch(() => {}); }},
      h('span', {class: 'dim'}, clock(ch.at)), ' ', ch.title)));
    bar.replaceChildren(
      ...L.chapters.map((ch, i) => h('div', {class: 'seg', style: `left:${ch.at / T * 100}%;width:${((L.chapters[i + 1]?.at ?? T) - ch.at) / T * 100}%`, title: ch.title})),
      ...L.comments.map(c => h('div', {class: `mk ${c.status}`, style: `left:${where(c) / T * 100}%`, title: c.body,
        onclick: e => { e.stopPropagation(); seek(where(c)); st.flash = c.id; st.tab = 'feedback'; st.filter = c.status; draw(); }})),
      h('div', {class: 'head', style: `left:${video.currentTime / T * 100}%`}));
  }
  bar.addEventListener('click', e => { const r = bar.getBoundingClientRect(); seek((e.clientX - r.left) / r.width * total()); });

  function mark(cue) {
    if (!S.feedback) return;
    video.pause();
    const k = cue ?? at(video.currentTime);
    st.compose = {at: k >= 0 && cue !== undefined ? C[k].start : video.currentTime, cue: k >= 0 ? k : null, text: st.compose?.text || ''};
    drawComposer();
    composerBox.querySelector('textarea')?.focus();
  }

  function drawComposer() {
    const c = st.compose;
    if (!c) return composerBox.replaceChildren();
    const cue = c.cue != null ? C[c.cue] : null;
    const ta = h('textarea', {rows: 3, placeholder: W.placeholder});
    ta.value = c.text;
    ta.addEventListener('input', () => (c.text = ta.value));
    const save = async () => {
      if (!c.text.trim()) return;
      const cm = await api(`/api/lessons/${id}/feedback`, 'POST', {at: c.at, cue: c.cue, body: c.text});
      L.comments.push({...cm, place: {cue: cm.cue, at: cm.cue != null ? C[cm.cue].start : cm.at, found: true, exact: true}, old: false});
      st.compose = null; st.flash = cm.id; drawComposer(); draw();
    };
    ta.addEventListener('keydown', e => {
      if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save(); }
      if (e.key === 'Escape') { st.compose = null; drawComposer(); }
    });
    composerBox.replaceChildren(h('div', {class: 'composer'},
      h('div', {class: 'where'}, h('b', {}, clock(c.at)), '　', cue ? cue.text : h('span', {class: 'dim'}, W.noText)),
      ta, h('div', {class: 'row'}, h('button', {class: 'primary', onclick: save}, W.save), h('button', {onclick: () => { st.compose = null; drawComposer(); }}, W.cancel))));
  }

  const patch = async (c, body) => { Object.assign(c, await api(`/api/lessons/${id}/feedback/${c.id}`, 'PATCH', body)); draw(); };

  function card(c) {
    const cue = c.place?.cue != null ? C[c.place.cue] : null;
    const moved = c.place && !c.place.found;
    const changed = cue && c.quote && c.place.found && !c.place.exact;
    const el = h('div', {class: `card ${c.status}${st.flash === c.id ? ' flash' : ''}`, 'data-id': c.id});
    el.append(h('div', {class: 'meta'},
      h('button', {class: 'link', onclick: () => seek(where(c))}, clock(where(c))),
      h('span', {class: `tag ${c.status}`}, c.status === 'open' ? W.open : W.closed),
      c.old ? h('span', {class: 'tag', title: when(c.media)}, W.oldMedia) : null,
      h('span', {class: 'dim'}, when(c.created))));
    if (st.tab === 'feedback' || moved || changed) el.append(h('div', {class: 'quote'}, moved ? [h('b', {}, `${W.moved}：`), c.quote] : changed ? [h('b', {}, `${W.edited}：`), c.quote] : c.quote));
    if (st.editing === c.id) {
      const ta = h('textarea', {rows: 3}); ta.value = c.body;
      el.append(ta, h('div', {class: 'acts'}, h('button', {class: 'primary', onclick: async () => { st.editing = null; await patch(c, {body: ta.value}); }}, W.save), h('button', {onclick: () => { st.editing = null; draw(); }}, W.cancel)));
      setTimeout(() => ta.focus());
    } else el.append(h('div', {class: 'body'}, c.body));
    for (const r of c.replies || []) el.append(h('div', {class: 'reply'}, h('div', {class: 'who'}, `${W.who[r.who] || r.who} · ${when(r.at)}`), r.body));
    if (!S.feedback) return el;
    if (st.editing === 'r' + c.id) {
      const ta = h('textarea', {rows: 2, placeholder: W.reply});
      el.append(ta, h('div', {class: 'acts'}, h('button', {class: 'primary', onclick: async () => { if (!ta.value.trim()) return; st.editing = null; await patch(c, {reply: ta.value, status: 'open'}); }}, W.reply), h('button', {onclick: () => { st.editing = null; draw(); }}, W.cancel)));
      setTimeout(() => ta.focus());
    } else if (st.editing !== c.id) {
      el.append(h('div', {class: 'acts'},
        h('button', {class: 'link', onclick: () => { st.editing = 'r' + c.id; draw(); }}, W.reply),
        h('button', {class: 'link', onclick: () => { st.editing = c.id; draw(); }}, W.edit),
        h('button', {class: 'link', onclick: () => patch(c, {status: c.status === 'open' ? 'done' : 'open'})}, c.status === 'open' ? W.done : W.reopen),
        h('button', {class: 'link', onclick: async () => { if (!confirm(W.confirmDelete)) return; await api(`/api/lessons/${id}/feedback/${c.id}`, 'DELETE'); L.comments = L.comments.filter(x => x !== c); draw(); }}, W.remove)));
    }
    return el;
  }

  function drawTabs() {
    const open = L.comments.filter(c => c.status === 'open').length;
    const opt = (label, key) => { const cb = h('input', {type: 'checkbox'}); cb.checked = st[key]; cb.addEventListener('change', () => { st[key] = cb.checked; draw(); }); return h('label', {}, cb, ' ', label); };
    tabs.replaceChildren(
      h('button', {class: st.tab === 'transcript' ? 'on' : '', onclick: () => { st.tab = 'transcript'; draw(); }}, W.transcript),
      h('button', {class: st.tab === 'feedback' ? 'on' : '', onclick: () => { st.tab = 'feedback'; draw(); }}, `${W.feedback} ${open}/${L.comments.length}`),
      h('span', {class: 'opts'}, opt(W.follow, 'follow'), C.some(c => c.extra) ? opt(W.extra, 'extra') : null));
  }

  function drawTranscript() {
    const byCue = {};
    for (const c of L.comments) (byCue[c.place?.cue ?? -1] ||= []).push(c);
    const out = [];
    let ch = -1;
    for (const c of C) {
      while (ch + 1 < L.chapters.length && L.chapters[ch + 1].at <= c.start + 0.05) { ch++; out.push(h('div', {class: 'chapter-head'}, h('span', {}, L.chapters[ch].title), h('span', {class: 'dim'}, clock(L.chapters[ch].at)))); }
      const cs = byCue[c.i] || [];
      out.push(h('div', {class: `s${c.i === st.cur ? ' cur' : ''}`, 'data-i': c.i, onclick: () => (st.compose ? (st.compose.cue = c.i, st.compose.at = c.start, drawComposer()) : seek(c.start))},
        h('span', {class: 't'}, clock(c.start)),
        h('span', {class: 'x'}, c.text, st.extra && c.extra ? h('span', {class: 'extra', lang: 'en'}, c.extra) : null),
        h('span', {class: 'side-tools'}, cs.length ? h('span', {class: 'n'}, cs.length) : null,
          S.feedback ? h('button', {class: 'link add', title: W.add, onclick: e => { e.stopPropagation(); seek(c.start); mark(c.i); }}, '＋') : null)));
      out.push(...cs.sort((a, b) => where(a) - where(b)).map(card));
    }
    if (!C.length) out.push(h('p', {class: 'dim'}, W.noText));
    if (byCue[-1]) out.push(...byCue[-1].map(card));
    return out;
  }

  function drawFeedback() {
    const f = st.filter, cs = L.comments.filter(c => f === 'all' || c.status === f).sort((a, b) => where(a) - where(b));
    const fb = (label, key) => h('button', {class: f === key ? 'on' : '', onclick: () => { st.filter = key; draw(); }}, label);
    return [h('div', {class: 'filter'}, fb(W.open, 'open'), fb(W.closed, 'done'), fb(W.all, 'all')),
      S.feedback ? null : h('p', {class: 'dim'}, W.readOnly),
      ...(cs.length ? cs.map(card) : [h('p', {class: 'dim'}, W.none)])];
  }

  function draw() {
    const top = pane.scrollTop;
    drawTabs();
    pane.replaceChildren(...(st.tab === 'transcript' ? drawTranscript() : drawFeedback()));
    pane.scrollTop = top;
    drawChapters();
    if (st.flash) { pane.querySelector(`[data-id="${st.flash}"]`)?.scrollIntoView({block: 'center'}); st.flash = null; }
  }

  function tick() {
    const k = at(video.currentTime);
    bar.querySelector('.head')?.style.setProperty('left', `${video.currentTime / total() * 100}%`);
    if (k !== st.cur) {
      pane.querySelector('.s.cur')?.classList.remove('cur');
      st.cur = k;
      const row = k >= 0 && pane.querySelector(`.s[data-i="${k}"]`);
      if (row) { row.classList.add('cur'); if (st.follow && st.tab === 'transcript' && !video.paused) row.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }
      drawChapters();
    }
  }
  let raf = 0;
  const loop = () => { tick(); raf = requestAnimationFrame(loop); };
  video.addEventListener('play', () => { cancelAnimationFrame(raf); loop(); });
  video.addEventListener('pause', () => { cancelAnimationFrame(raf); tick(); });
  video.addEventListener('seeked', tick);
  video.addEventListener('loadedmetadata', () => { drawChapters(); tick(); });
  const onKey = e => {
    if (typing() || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === ' ') { e.preventDefault(); video.paused ? video.play() : video.pause(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); seek(video.currentTime - 5); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); seek(video.currentTime + 5); }
    else if ((e.key === 'm' || e.key === 'M') && S.feedback) { e.preventDefault(); mark(); }
  };
  document.addEventListener('keydown', onKey);
  stop = () => { cancelAnimationFrame(raf); document.removeEventListener('keydown', onKey); video.pause(); };
  draw();
}

// ---------------------------------------------------------------- comments: ChatComment when configured, else local
async function mountComments(host, L) {
  const id = L.id;
  host.hidden = false;
  if (!S.comments) return localComments(host, L);
  const target = h('div');
  const note = h('p', {class: 'dim'});
  host.replaceChildren(h('h2', {class: 'section-title'}, W.comments), h('p', {class: 'dim'}, W.commentsNote), target, note);
  try {
    const {mount} = await import('/static/vendor/chatcomment/widget.js');
    await mount({target, api: S.comments.api, site: S.comments.site, page: `/lesson/${id}`, locale: S.lang === 'en' ? 'en' : 'zh'});
  } catch (e) {
    note.replaceChildren(W.commentsFail, ' ', h('button', {class: 'link', onclick: () => mountComments(host, L)}, W.retry));
  }
}

function localComments(host, L) {
  const list = L.discussion || (L.discussion = []);
  const items = list.map(c => h('div', {class: 'mcomment'},
    h('div', {class: 'who'}, h('b', {}, c.who), h('span', {class: 'dim'}, `　${when(c.at)}`),
      S.feedback ? h('button', {class: 'link', onclick: async () => { if (!confirm(W.confirmDelete)) return; await api(`/api/lessons/${L.id}/comments/${c.id}`, 'DELETE'); L.discussion = list.filter(x => x !== c); localComments(host, L); }}, W.remove) : null),
    h('div', {class: 'body'}, c.body)));
  let form = null;
  if (S.feedback) {
    const ta = h('textarea', {rows: 3, placeholder: W.commentPh});
    const post = async () => { if (!ta.value.trim()) return; list.push(await api(`/api/lessons/${L.id}/comments`, 'POST', {body: ta.value})); localComments(host, L); };
    ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); post(); } });
    form = h('div', {class: 'composer'}, ta, h('div', {class: 'row'}, h('button', {class: 'primary', onclick: post}, W.post)));
  }
  host.replaceChildren(h('h2', {class: 'section-title'}, `${W.comments}${list.length ? ` ${list.length}` : ''}`),
    items.length ? h('div', {}, items) : h('p', {class: 'dim'}, W.none), form || h('p', {class: 'dim'}, W.localNote));
}

boot().catch(e => { app.replaceChildren(h('p', {class: 'error'}, String(e.message || e))); });
