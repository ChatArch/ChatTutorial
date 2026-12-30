// ChatTutorial site. #/ lists the courses (a site with one course opens that course). Inside a course, #/c/<course>:
// a course of lessons has the course page (what it is about, then the syllabus by unit), /lesson/<id> (video,
// sentences, text, exercises, lab, next lesson), /index (lessons by tag) and /review (logged in only: status, filters,
// open feedback); a book has its contents page and /read/<chapter>. Addresses without a course (the old form
// of a lesson's address, for one) lead to the site's default course.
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
  return request(url, init);
};
async function request(url, init) {
  const r = await fetch(url, init);
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(j.error || r.statusText), {status: r.status});
  return j;
}

// Proxies may cap each request at 64 KiB. Keep small notes on the normal JSON path.
// Larger submissions are published only after all parts reach the same signed-in reviewer.
async function submitFeedback(url, method, body, report) {
  const bytes = new TextEncoder().encode(JSON.stringify(body));
  const step = 60 * 1024;
  if (bytes.length <= step) return api(url, method, body);
  const id = Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, '0')).join('');
  const headers = {'X-ChatTutorial-Request': '1', 'X-Review-Upload': id};
  const count = Math.ceil(bytes.length / step);
  let next = 0, completed = 0;
  report?.(0);
  async function upload() {
    while (next < count) {
      const i = next++;
      const part = {method: 'PUT', headers: {...headers, 'X-Review-Part': String(i)},
        body: bytes.subarray(i * step, (i + 1) * step)};
      try {
        try { await request(url, part); }
        catch (err) {
          if (err.status && err.status < 500) throw err;
          await request(url, part); // Retransmitting the same part is idempotent.
        }
      } catch (err) {
        next = count;
        report = null;
        throw err;
      }
      report?.(Math.floor(100 * ++completed / count));
    }
  }
  await Promise.all(Array.from({length: Math.min(count, 4)}, upload));
  return request(url, {method, headers: {...headers, 'X-Review-Count': String(count)}});
}
const clock = t => { t = Math.max(0, Math.floor(t || 0)); const hh = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), s = String(t % 60).padStart(2, '0'); return hh ? `${hh}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`; };
const when = iso => (iso ? new Date(iso).toLocaleString(LANG === 'en' ? 'en' : 'zh-CN', {month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit'}) : '');
const typing = () => ['TEXTAREA', 'INPUT', 'SELECT'].includes(document.activeElement?.tagName);

const WORDS = {
  zh: {home: '课程', index: '索引', review: '校对', contents: '课程目录', courses: '全部教程', openCourse: '进入教程', openBook: '打开讲义', pickUp: '接着上次', updates: '最近更新', statReading: '份图文教程', reading: '图文', readingNote: '专题讲义与知识库，按章节读', films: '视频', filmsNote: '配套的讲解视频，一课一支', openSite: '打开网站', openPublicSite: '研究站', openPrivate: '研究版 (-p)', statFilms: '支学习视频', statChapters: '章图文正文',
    kinds: {lessons: '影片课', book: '书稿'}, bookFacts: (p, c) => `${p} 部分 · ${c} 章`, onlyIn: {zh: '只有中文', en: '只有英文'},
    startReading: '从头读起', bookContents: '目录', onThisPage: '本章各节', prevChapter: '上一章', nextChapter: '下一章',
    begin: '开始第 1 课', resume: '继续', again: '全部学完了，从头再看', guide: '先看这支', syllabus: '课程大纲', unit: n => `第 ${n} 单元`, later: '以后会补：', sep: '、', advanced: '进阶',
    span: s => { const m = Math.round(s / 60), hh = Math.floor(m / 60); return hh ? `${hh} 小时${m % 60 ? ` ${m % 60} 分` : ''}` : `${m} 分钟`; }, learned: n => `学过 ${n} 课`,
    progressNote: '看到 90% 或点“学完了”就会打勾。进度只存在你自己的浏览器里，换一台设备看不到。', clearProgress: '清除进度', confirmClear: '清除这个浏览器里的学习进度？',
    resources: '配套的网站', needs: '先看过：', exercises: '练习', showAnswer: '看答案', lab: '动手', finish: '学完了', finished: '已学完', unfinish: '撤销',
    nextLesson: '下一课', nextCore: '跳过进阶，接着主线', courseEnd: '这是最后一课。', backHome: '回到课程大纲', indexNote: labels => `按${labels.join('、')}找课。`, openFeedback: '没处理的意见', answerOf: t => `${t} 的答案`, topic: '专题', status: '状态',
    chapters: '时间点', transcript: '逐句', feedback: '意见', links: '接着读笔记', prev: '上一课', none: '没有。',
    noVideo: '这一课还没有视频。', follow: '跟随播放', extra: '显示副行', add: '在这一句上提意见', addHere: '在这里提意见（M）',
    guideLabel: '课程导引片', reviewGuide: '校对导引片', addPicture: '加图片', removePicture: '移除图片', viewPicture: '查看大图', picture: '附图', pasteHint: '可在输入框粘贴截图，最多 4 张',
    uploading: '正在上传', preparing: '正在处理图片…', saving: '正在保存…', maxPictures: '每条最多 4 张图片。', imageError: '无法添加图片，请选择 PNG、JPEG 或 WebP。',
    emptyNote: '写下意见或加一张图片。', saveError: '未保存，请重试。', expired: '请在新标签页重新登录，再回来保存。',
    placeholder: '这一句哪里不清楚、怎么改……', save: '保存（⌘↵）', cancel: '取消（Esc）', reply: '回复', edit: '编辑', remove: '删除',
    done: '标为已处理', reopen: '重新打开', open: '未处理', closed: '已处理', all: '全部', oldMedia: '旧版视频上写的', moved: '原句已改，按原来的时间放', edited: '写意见时的原句',
    confirmDelete: '删除这条意见？', readOnly: '登录后可以提意见。', login: '登录', logout: '退出登录', name: '账号', password: '密码', loginRetry: '登录暂时不可用，请稍后重试。', loginFailed: '账号或密码不对。', noAccounts: '还没有账号：在服务器上运行 chattutorial user add <名字>。', loggedIn: n => `已登录：${n}`, viewOnly: '只读，登录后可编辑', keys: '空格 播放/暂停　← → 跳 5 秒', keysM: '　M 在当前位置提意见',
    comments: '留言', commentsNote: '每一课一个讨论串，留言公开。', post: '发表', commentPh: '写一条留言…',
    verdict: '人工校对验收', verdicts: {pass: '已通过', change: '退回要改'}, verdictActions: {pass: '确认验收通过', change: '退回要改'}, verdictFilter: '人工确认', verdictStates: {none: '未人工确认', pass: '已通过', change: '退回要改', stale: '旧版待复核'}, verdictStale: r => `上次为旧版视频的结论（${r}），视频已更新请重新确认`, verdictFileAccepted: '源文件标记为已验收，尚未记录网页人工复核。', verdictNote: '验收备注（可选，如哪里需要改）', undo: '撤销结论', noVerdict: '尚未进行人工校对确认。', verdictBy: (w, t) => `${w} · ${t}`, loginToEdit: '登录后可以记结论。', commentsFail: '留言暂时无法加载，不影响看课。', retry: '重试',
    who: {user: '你', author: '作者', claude: 'Claude'}, count: n => `${n} 课`, noText: '（这里没有字幕）',
    filmed: '已出片', toWatch: '待校对的片子', groupBy: '分组', byDate: '按日期', clear: '清除筛选', untagged: '未标注', shown: (n, t) => `显示 ${n} 课，共 ${t} 课。`},
  en: {home: 'Course', index: 'Index', review: 'Review', contents: 'Contents', courses: 'All tutorials', openCourse: 'Open tutorial', openBook: 'Open guide', pickUp: 'Pick up where you left off', updates: 'What is new', statReading: 'written guides', reading: 'To read', readingNote: 'Guides and knowledge bases, chapter by chapter', films: 'To watch', filmsNote: 'The learning videos that go with them, one a lesson', openSite: 'Open the site', openPublicSite: 'Site', openPrivate: 'Private (-p)', statFilms: 'videos', statChapters: 'written chapters',
    kinds: {lessons: 'Video course', book: 'Book'}, bookFacts: (p, c) => `${p} parts · ${c} chapters`, onlyIn: {zh: 'in Chinese only', en: 'in English only'},
    startReading: 'Start reading', bookContents: 'Contents', onThisPage: 'In this chapter', prevChapter: 'Previous', nextChapter: 'Next',
    begin: 'Start lesson 1', resume: 'Continue', again: 'All done. Watch again', guide: 'Watch this first', syllabus: 'Syllabus', unit: n => `Unit ${n}`, later: 'Coming later: ', sep: ', ', advanced: 'Advanced',
    span: s => { const m = Math.round(s / 60), hh = Math.floor(m / 60); return hh ? `${hh} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`; }, learned: n => `${n} done`,
    progressNote: 'A lesson is ticked when you have watched 90% of it or press “Mark as done”. Progress is kept in this browser only.', clearProgress: 'Clear progress', confirmClear: 'Clear the progress kept in this browser?',
    resources: 'Companion sites', needs: 'Watch first: ', exercises: 'Exercises', showAnswer: 'Show answer', lab: 'Try it', finish: 'Mark as done', finished: 'Done', unfinish: 'Undo',
    nextLesson: 'Next lesson', nextCore: 'Skip the advanced lessons', courseEnd: 'This is the last lesson.', backHome: 'Back to the syllabus', indexNote: labels => `Find lessons by ${labels.join(', ')}.`, openFeedback: 'Open feedback', answerOf: t => `Answer: ${t}`, topic: 'Topic', status: 'Status',
    chapters: 'Chapters', transcript: 'Transcript', feedback: 'Feedback', links: 'Read on in the notes', prev: 'Previous', none: 'None.',
    noVideo: 'This lesson has no video yet.', follow: 'Follow playback', extra: 'Second line', add: 'Comment on this line', addHere: 'Comment here (M)',
    guideLabel: 'Course introduction', reviewGuide: 'Review introduction', addPicture: 'Add image', removePicture: 'Remove image', viewPicture: 'Open full image', picture: 'Image', pasteHint: 'Paste screenshots in the text box. Up to 4 images.',
    uploading: 'Uploading', preparing: 'Preparing images…', saving: 'Saving…', maxPictures: 'Up to 4 images per entry.', imageError: 'Could not add image. Choose PNG, JPEG or WebP.',
    emptyNote: 'Add text or an image.', saveError: 'Not saved. Please retry.', expired: 'Sign in in a new tab, then retry here.',
    placeholder: 'What is unclear here, what to change…', save: 'Save (⌘↵)', cancel: 'Cancel (Esc)', reply: 'Reply', edit: 'Edit', remove: 'Delete',
    done: 'Mark done', reopen: 'Reopen', open: 'Open', closed: 'Done', all: 'All', oldMedia: 'Written on an earlier video', moved: 'Line rewritten; placed at the old time', edited: 'The line when this was written',
    confirmDelete: 'Delete this comment?', readOnly: 'Log in to comment.', login: 'Log in', logout: 'Log out', name: 'Name', password: 'Password', loginRetry: 'Please try signing in again later.', loginFailed: 'Wrong name or password.', noAccounts: 'No accounts yet: run chattutorial user add <name> on the server.', loggedIn: n => `Logged in as ${n}`, viewOnly: 'Read-only; log in to edit', keys: 'Space play/pause · ← → 5 s', keysM: ' · M comment here',
    comments: 'Comments', commentsNote: 'One public discussion per lesson.', post: 'Post', commentPh: 'Write a comment…',
    verdict: 'Manual acceptance', verdicts: {pass: 'Approved', change: 'Needs changes'}, verdictActions: {pass: 'Confirm approved', change: 'Needs changes'}, verdictFilter: 'Manual check', verdictStates: {none: 'Unchecked', pass: 'Approved', change: 'Needs changes', stale: 'Stale video'}, verdictStale: r => `Recorded on an older video (${r}); video changed, please re-verify`, verdictFileAccepted: 'Marked accepted in source file; no web manual check recorded yet.', verdictNote: 'Review note (optional)', undo: 'Clear', noVerdict: 'Not manually verified yet.', verdictBy: (w, t) => `${w} · ${t}`, loginToEdit: 'Log in to record a verdict.', commentsFail: 'Comments could not be loaded; the lesson still works.', retry: 'Retry',
    who: {user: 'You', author: 'Author', claude: 'Claude'}, count: n => `${n} lessons`, noText: '(no subtitles here)',
    filmed: 'With video', toWatch: 'To watch', groupBy: 'Group by', byDate: 'Date', clear: 'Clear filters', untagged: 'Untagged', shown: (n, t) => `${n} of ${t} lessons.`},
};
let S = null, W = WORDS.zh;
let SH = null;            // the site: title, languages, default course
let CID = null;           // the course being shown
let LANG = null;          // the language of the page's own words; null until the site says which it opens in
try { LANG = localStorage.getItem('chattutorial-lang'); } catch {}
const P = () => `#/c/${CID}`;                 // addresses of the course's pages
const A = () => `/api/courses/${CID}`;        // its data
const M = () => `/c/${CID}`;                  // its films and files
const q = url => (LANG ? `${url}${url.includes('?') ? '&' : '?'}lang=${LANG}` : url);
let stop = () => {};

const status = id => h('span', {class: `status s-${id}`}, S.statuses[id] || id);
const reviewing = () => S.user !== null && S.user !== undefined;
const numbered = id => [S.lessons[id].number ? h('span', {class: 'no'}, S.lessons[id].number) : null, S.lessons[id].title];

// ---------------------------------------------------------------- progress: in this browser only
// The default course keeps the key the site used when it had one course.
const PROGRESS = () => (CID && SH && CID !== SH.default ? `chattutorial-progress:${CID}` : 'chattutorial-progress');
const progress = {
  read() { try { const p = JSON.parse(localStorage.getItem(PROGRESS()) || '{}'); return {done: p.done || {}, last: p.last || null}; } catch { return {done: {}, last: null}; } },
  write(p) { try { localStorage.setItem(PROGRESS(), JSON.stringify(p)); } catch {} },
  has(id) { return !!this.read().done[id]; },
  set(id, on) { const p = this.read(); if (on) p.done[id] = new Date().toISOString(); else delete p.done[id]; this.write(p); },
  visit(id) { const p = this.read(); p.last = id; this.write(p); },
  clear() { try { localStorage.removeItem(PROGRESS()); } catch {} },
};
// The lesson to go on with: the last one opened if it is not done; after a lesson of the main line the next one of the
// main line; then whatever is left. null when everything is done.
function resumeAt() {
  const {done, last} = progress.read(), seq = S.sequence;
  const k = seq.indexOf(last);
  if (k >= 0 && !done[last]) return last;
  const core = id => S.lessons[id].level === 'core';
  const left = [...seq.slice(k + 1), ...seq.slice(0, k + 1)].filter(id => !done[id]);
  return (k >= 0 && !core(last) ? left[0] : left.find(core)) || left[0] || null;
}
const tick = id => h('span', {class: `tick${progress.has(id) ? ' on' : ''}`, 'data-tick': id, title: progress.has(id) ? W.finished : null}, progress.has(id) ? '✓' : '');
function redrawTicks() { for (const el of document.querySelectorAll('[data-tick]')) el.replaceWith(tick(el.dataset.tick)); }

async function boot() {
  document.getElementById('theme').addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme ? document.documentElement.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('chattutorial-theme', document.documentElement.dataset.theme); } catch {}
  });
  document.getElementById('lang').addEventListener('click', () => {
    LANG = LANG === 'en' ? 'zh' : 'en';
    try { localStorage.setItem('chattutorial-lang', LANG); } catch {}
    shownChapter = null;
    route();
  });
  document.getElementById('toc-button').addEventListener('click', () => openToc(!document.body.classList.contains('toc-open')));
  window.addEventListener('hashchange', route);
  route();
}

// The parts of the page that every route shares: words, the site's name, the language switch, the course's styles.
function chrome(page) {
  if (!SH.langs.includes(LANG)) LANG = SH.lang;
  W = WORDS[LANG] || WORDS.zh;
  document.documentElement.lang = LANG === 'en' ? 'en' : 'zh';
  // inside a course the head is the course's own, as on a site of one course; the site's home is one more address
  document.getElementById('site-title').textContent = CID ? S.title : SH.title;
  document.getElementById('site-subtitle').textContent = (CID ? S.subtitle : SH.subtitle) || '';
  document.querySelector('.brand').setAttribute('href', CID ? P() : '#/');
  document.body.classList.toggle('portal', !CID);
  // A book is a site of its own: its own mark and its own top bar, with the way back to the shelf beside the tools.
  const book = !!CID && S.kind === 'book';
  document.body.classList.toggle('book-site', book);
  const mark = document.querySelector('.brand-mark');
  if (book && S.mark) mark.replaceChildren(h('img', {src: S.mark, alt: ''})); else mark.textContent = book ? [...S.title][0] : '▶';
  mark.classList.toggle('image', !!(book && S.mark));
  const back = document.getElementById('back');
  back.hidden = !book || SH.single;
  back.textContent = `← ${W.courses}`;
  document.title = CID ? S.title : SH.title;
  const github = document.getElementById('github');
  github.hidden = !SH.github;
  if (SH.github) github.href = SH.github;
  const lang = document.getElementById('lang');
  lang.hidden = SH.langs.length < 2 || !!(CID && (S.langs || [S.lang]).length < 2);
  lang.textContent = LANG === 'en' ? '中文' : 'EN';
  lang.title = LANG === 'en' ? '切换到中文' : 'Switch to English';
  document.getElementById('toc-button').replaceChildren(CID ? W.contents : W.courses);
  drawAccount();
  const styles = (CID && S.styles) || [];
  for (const el of document.querySelectorAll('link[data-course-style]')) if (!styles.includes(el.getAttribute('href'))) el.remove();
  for (const href of styles) if (!document.querySelector(`link[data-course-style][href="${href}"]`)) document.head.append(h('link', {rel: 'stylesheet', href, 'data-course-style': true}));
  const items = !CID ? [] : [['home', P(), W.home],
    S.kind === 'lessons' && S.tags.length ? ['index', `${P()}/index`, W.index] : null,
    S.kind === 'lessons' && reviewing() ? ['review', `${P()}/review`, W.review] : null,
    SH.single ? null : ['courses', '#/', W.courses]];
  if (book) return drawBookNav(page);
  nav.replaceChildren(...items.filter(Boolean).map(([key, href, label]) => h('a', {href, class: key === page ? 'on' : ''}, label)));
}

// The tabs of a book: its contents, then its own entries. The tab that is on is the one for this chapter, or for the
// part this chapter is in.
function drawBookNav(page) {
  const [, current = null] = location.hash.match(/\/read\/([\w-]+)/) || [];
  const section = new URLSearchParams(location.hash.split('?')[1] || '').get('section');
  const tabs = S.nav || [], partOf = id => S.parts.findIndex(p => p.chapters.some(ch => ch.id === id));
  let on = current ? tabs.findIndex(t => t.chapter === current && (t.section || null) === section) : -1;
  if (on < 0 && current) on = tabs.findIndex(t => t.chapter === current && !t.section);
  if (on < 0 && current) on = tabs.findLastIndex(t => t.chapter && !t.section && partOf(t.chapter) === partOf(current));
  nav.replaceChildren(h('a', {href: P(), class: page === 'home' && !current ? 'on' : ''}, W.bookContents),
    ...tabs.map((t, i) => t.url
      ? h('a', {href: t.url, target: '_blank', rel: 'noopener'}, `${t.title} ↗`)
      : h('a', {href: `${P()}/read/${t.chapter}${t.section ? `?section=${encodeURIComponent(t.section)}` : ''}`, class: i === on ? 'on' : ''}, t.title)));
  // on a narrow screen the tabs scroll sideways; keep the current one in view
  const here = nav.querySelector('.on');
  if (here) nav.scrollLeft = here.offsetLeft - (nav.clientWidth - here.offsetWidth) / 2;
}

// ---------------------------------------------------------------- login (top right): read-only until logged in
const ICON = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
function closeAccountMenu() {
  const wrap = document.querySelector('#account .account.open');
  if (!wrap) return;
  wrap.classList.remove('open');
  wrap.querySelector('button')?.setAttribute('aria-expanded', 'false');
}
function drawAccount() {
  const box = document.getElementById('account');
  const lg = S.login;
  if (!lg) return box.replaceChildren();
  if (S.user) {
    const out = lg.kind === 'header'
      ? (lg.logout_url ? h('a', {class: 'account-action', href: lg.logout_url, role: 'menuitem'}, W.logout) : null)
      : h('button', {class: 'account-action', type: 'button', role: 'menuitem', onclick: async () => { closeAccountMenu(); await api('/api/logout', 'POST'); route(); }}, W.logout);
    const btn = h('button', {
      class: 'icon-button',
      type: 'button',
      title: W.loggedIn(S.user),
      'aria-label': W.loggedIn(S.user),
      'aria-haspopup': 'true',
      'aria-expanded': 'false',
      html: ICON,
    });
    const menu = h('div', {class: 'account-menu', role: 'menu'},
      h('div', {class: 'account-menu-card'},
        h('div', {class: 'account-who', title: S.user}, S.user),
        out));
    const wrap = h('div', {class: 'account on'}, btn, menu);
    btn.addEventListener('click', e => {
      e.stopPropagation();
      const open = !wrap.classList.contains('open');
      wrap.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
    });
    return box.replaceChildren(wrap);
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
    catch (err) { msg.textContent = err.status === 401 ? W.loginFailed : W.loginRetry; pass.value = ''; pass.focus(); }
  }}, h('strong', {}, W.login), msg, name, pass, h('button', {class: 'primary', type: 'submit'}, W.login));
  document.body.append(form);
  name.focus();
}
document.addEventListener('click', e => {
  if (!document.getElementById('account')?.contains(e.target)) closeAccountMenu();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    document.querySelector('.login-panel')?.remove();
    closeAccountMenu();
  }
});

// The units that have films, each with its playable lessons and the titles still to come.
const units = () => S.topics.map(t => ({...t, ids: t.lessons.filter(id => S.lessons[id].video), later: t.lessons.filter(id => !S.lessons[id].video)}))
  .filter(u => u.ids.length).map((u, n) => ({...u, n: n + 1}));
const total = ids => ids.reduce((a, id) => a + (S.lessons[id].duration || 0), 0);

function openToc(on) {
  document.body.classList.toggle('toc-open', on);
  document.getElementById('toc-button').setAttribute('aria-expanded', on);
}
function drawToc(current) {
  openToc(false);
  toc.replaceChildren(h('ol', {class: 'toc-list'}, units().map(u => h('li', {class: 'toc-topic'},
    h('a', {class: 'toc-topic-title', href: `${P()}/topic/${u.id}`}, h('span', {class: 'num'}, u.n), u.title),
    h('ol', {}, u.ids.map(id => h('li', {class: current === id ? 'current' : ''},
      h('a', {href: `${P()}/lesson/${id}`, 'aria-current': current === id ? 'page' : null, onclick: () => openToc(false)},
        h('span', {class: 'no'}, S.lessons[id].number), h('span', {class: 'name'}, S.lessons[id].title), tick(id)))))))));
  if (reviewing() && S.guide) {
    toc.prepend(h('a', {class: 'toc-guide', href: `${P()}/lesson/_guide`, onclick: () => openToc(false),
      'aria-current': current === '_guide' ? 'page' : null}, W.guideLabel));
  }
  toc.querySelector('.current')?.scrollIntoView({block: 'nearest'});
}

async function route() {
  stop(); stop = () => {};
  const hash = location.hash || '#/';
  let m = hash.match(/^#\/c\/([\w-]+)(\/[^?]*)?/);
  if (!m && /^#\/(lesson|topic|index|catalog|review)\b/.test(hash)) {      // an address from before there were courses
    const shelf = SH || await api(q('/api/shelf'));
    return location.replace(`#/c/${shelf.default}${hash.slice(1)}`);
  }
  if (!m) {
    const shelf = await api(q('/api/shelf'));
    if (!shelf.single) return catalogue(shelf);
    m = [null, shelf.default, ''];
  }
  CID = m[1];
  const rest = m[2] || '';
  try { S = await api(q(`${A()}/site`)); }
  catch (err) { if (err.status === 404) return location.replace('#/'); throw err; }
  SH = S.shelf;
  if (S.kind === 'book') {
    chrome(rest.startsWith('/read/') ? '' : 'home');
    return (m = rest.match(/^\/read\/([\w-]+)/)) ? chapter(m[1]) : bookPage();
  }
  const page = rest.startsWith('/review') ? 'review' : /^\/(index|catalog)/.test(rest) ? 'index' : rest.startsWith('/lesson') ? '' : 'home';
  chrome(page);
  if ((m = rest.match(/^\/lesson\/([\w-]+)/))) return lesson(m[1]);
  if (page === 'review' && reviewing()) return review();
  if (page === 'index') return indexPage();
  m = rest.match(/^\/topic\/([\w-]+)/);
  return course(m ? m[1] : null);
}

// ---------------------------------------------------------------- the site's home: its courses
// The site's home: what the site is, a card for each course, where this reader left off, what is new.
// The contents of a course stay on the course's own page.
function catalogue(shelf) {
  S = shelf; SH = shelf; CID = null;
  shownChapter = null;
  chrome('');
  document.title = SH.title;
  const C = shelf.courses;
  const facts = c => (c.kind === 'book' ? W.bookFacts(c.parts, c.chapters) : `${W.count(c.lessons)} · ${W.span(c.seconds)}`);
  // where this reader left a course, from what the browser keeps (see progress and READ)
  const left = c => { try {
    if (c.kind === 'book') return localStorage.getItem(`chattutorial-read:${c.id}`);
    return JSON.parse(localStorage.getItem(c.id === SH.default ? 'chattutorial-progress' : `chattutorial-progress:${c.id}`) || '{}').last || null;
  } catch { return null; } };
  const page = (c, id) => `#/c/${c.id}/${c.kind === 'book' ? 'read' : 'lesson'}/${id}`;
  openToc(false);
  toc.replaceChildren();
  // a card: a course of this site, or another site that belongs beside the courses (it leads out)
  const card = c => {
    const out = c.kind === 'site', href = out ? c.url : `#/c/${c.id}`, far = out ? {target: '_blank', rel: 'noopener'} : {};
    const size = out ? c.size : `${facts(c)}${c.langs.includes(LANG) ? '' : ` · ${W.onlyIn[c.langs[0]]}`}`;
    return h('li', {}, h('article', {class: 'course-card'},
      c.cover ? h('a', {class: 'course-cover', href, ...far, tabindex: -1, 'aria-hidden': true}, h('img', {src: c.cover, alt: '', loading: 'lazy'})) : null,
      h('div', {class: 'course-body'},
        h('span', {class: 'course-label'}, c.label || W.kinds[c.kind]),
        h('h2', {}, h('a', {href, ...far}, c.title)),
        c.summary ? h('p', {class: 'course-sum'}, c.summary) : null,
        size ? h('p', {class: 'course-size dim'}, size) : null,
        h('p', {class: 'course-go'},
          h('a', {class: 'go', href, ...far}, out ? `${W.openSite} ↗` : c.kind === 'book' ? W.openBook : W.openCourse),
          !out && c.site_url ? h('a', {class: 'go-sub', href: c.site_url, target: '_blank', rel: 'noopener'}, `${W.openPublicSite} ↗`) : null,
          c.private_url ? h('a', {class: 'go-sub go-private', href: c.private_url, target: '_blank', rel: 'noopener'}, `${W.openPrivate} ↗`) : null))));
  };
  // two shelves: what is read (books and sites) and what is watched (films)
  const every = [...C, ...shelf.sites];
  const reading = every.filter(c => (c.kind === 'site' ? c.form === 'reading' : c.kind === 'book'));
  const films = every.filter(c => !reading.includes(c));
  const shelfOf = (title, note, list) => (list.length ? h('section', {class: 'shelf-part'},
    h('h2', {class: 'shelf-title'}, title, h('small', {}, note)), h('ol', {class: 'course-cards'}, list.map(card))) : null);
  const resume = h('section', {class: 'resume', hidden: true}, h('h2', {class: 'section-title'}, W.pickUp), h('ul', {}));
  app.replaceChildren(h('article', {class: 'page shelf'},
    h('header', {class: 'hero'}, h('h1', {}, SH.title, SH.subtitle ? h('small', {}, SH.subtitle) : null),
      shelf.intro ? h('div', {class: 'prose lead', html: shelf.intro}) : null,
      h('dl', {class: 'site-stats'}, [[reading.length, W.statReading], [C.reduce((n, c) => n + (c.lessons || 0), 0), W.statFilms], [C.reduce((n, c) => n + (c.chapters || 0), 0), W.statChapters]]
        .filter(([n]) => n).map(([n, label]) => h('div', {}, h('dd', {}, n), h('dt', {}, label))))),
    resume,
    shelfOf(W.reading, W.readingNote, reading),
    shelfOf(W.films, W.filmsNote, films),
    h('div', {class: 'about'},
      shelf.updates.length ? h('section', {}, h('h2', {}, W.updates), h('ul', {class: 'updates'}, shelf.updates.map(u => h('li', {}, h('time', {}, u.date), h('span', {html: u.html}))))) : null,
      shelf.sections.map(x => h('section', {}, h('h2', {}, x.title), h('div', {class: 'prose', html: x.html})))),
    shelf.resources.length ? h('section', {}, h('h2', {class: 'section-title'}, W.resources), linkList(shelf.resources)) : null));
  window.scrollTo(0, 0);
  // the names of the pages this reader left are in each course's own data: fill the strip in when they arrive
  for (const c of C) {
    const id = left(c);
    if (!id) continue;
    api(q(`/api/courses/${c.id}/site`)).then(d => {
      const name = d.kind === 'book' ? d.parts.flatMap(p => p.chapters).find(x => x.id === id)?.title : d.lessons[id]?.title;
      if (!name || SH !== shelf || CID) return;
      resume.hidden = false;
      resume.querySelector('ul').append(h('li', {}, h('a', {href: page(c, id)}, h('span', {class: 'dim'}, c.title), h('strong', {}, name), h('span', {class: 'enter'}, '→'))));
    }).catch(() => {});
  }
}

// ---------------------------------------------------------------- a book: contents page and chapters
const READ = () => `chattutorial-read:${CID}`;
const lastRead = () => { try { return localStorage.getItem(READ()); } catch { return null; } };
const bookChapters = () => S.parts.flatMap(p => p.chapters);
const partTitle = p => (p.label ? `${p.label}　${p.title}` : p.title);
const chapterLink = (ch, cls, ...kids) => (ch.url ? h('a', {class: cls, href: ch.url, target: '_blank', rel: 'noopener'}, ...kids, h('span', {class: 'dim'}, '↗'))
  : h('a', {class: cls, href: `${P()}/read/${ch.id}`, onclick: () => openToc(false)}, ...kids));
let shownChapter = null;      // "<course>/<chapter>/<lang>" of the chapter on the page, to move within it without loading again

function bookToc(current) {
  openToc(false);
  toc.replaceChildren(h('ol', {class: 'toc-list'}, S.parts.map(p => h('li', {class: 'toc-topic'},
    h('span', {class: 'toc-topic-title'}, partTitle(p)),
    h('ol', {}, p.chapters.map(ch => h('li', {class: current === ch.id ? 'current' : ''},
      chapterLink(ch, null, h('span', {class: 'no'}, ch.number), h('span', {class: 'name'}, ch.title)))))))));
  toc.querySelector('.current')?.scrollIntoView({block: 'nearest'});
}

function bookPage() {
  shownChapter = null;
  bookToc(null);
  document.title = SH.single ? S.title : `${S.title} · ${SH.title}`;
  const all = bookChapters().filter(ch => !ch.url), last = all.find(ch => ch.id === lastRead());
  const go = last ? h('a', {class: 'go', href: `${P()}/read/${last.id}`}, `${W.resume}：${last.label || last.number} ${last.title}`)
    : S.start ? h('a', {class: 'go', href: `${P()}/read/${S.start}`}, W.startReading) : null;
  app.replaceChildren(h('article', {class: 'page course book-home'},
    h('header', {class: 'hero'}, h('h1', {}, S.title, S.subtitle ? h('small', {}, S.subtitle) : null),
      S.intro ? h('div', {class: 'prose lead', html: S.intro}) : null,
      h('p', {class: 'dim facts'}, W.bookFacts(S.parts.length, all.length), S.lang !== LANG ? ` · ${W.onlyIn[S.lang]}` : ''), go),
    h('section', {class: 'syllabus'}, h('h2', {class: 'section-title'}, W.bookContents),
      S.parts.map(p => h('section', {class: 'unit'}, h('h3', {}, partTitle(p)),
        p.intro ? h('p', {class: 'unit-sum'}, p.intro) : null,
        h('ol', {class: 'rows'}, p.chapters.map(ch => h('li', {}, chapterLink(ch, 'brow', h('span', {class: 'no'}, ch.number), h('span', {class: 'sname'}, ch.title)))))))),
    S.links.length ? h('section', {}, h('h2', {class: 'section-title'}, W.resources), linkList(S.links)) : null,
    S.source ? h('p', {class: 'dim source-note'}, S.source.url ? h('a', {href: S.source.url, target: '_blank', rel: 'noopener'}, S.source.title || S.source.url) : S.source.title, S.source.note ? `　${S.source.note}` : '') : null));
  window.scrollTo(0, 0);
}

function toSection(id) {
  const el = id && document.getElementById(id);
  if (el) el.scrollIntoView(); else window.scrollTo(0, 0);
}

async function chapter(id) {
  const section = decodeURIComponent(location.hash.match(/[?&]section=([^&]+)/)?.[1] || '');
  const key = `${CID}/${id}/${LANG}`;
  if (shownChapter === key && document.querySelector('.book-chapter')) return toSection(section);
  let C;
  try { C = await api(q(`${A()}/chapters/${id}`)); }
  catch (err) { if (err.status === 404) return location.replace(P()); throw err; }
  bookToc(id);
  try { localStorage.setItem(READ(), id); } catch {}
  const all = bookChapters(), by = x => all.find(ch => ch.id === x);
  document.title = `${C.label || C.number} ${C.title} · ${S.title}`.trim();
  const side = (x, cls, word) => (x ? h('a', {class: `next-card ${cls}`, href: `${P()}/read/${x.id}`}, h('small', {}, `${word}${x.label ? ` · ${x.label}` : ''}`), h('strong', {}, x.title)) : h('span'));
  const text = h('div', {class: 'prose book-prose', html: C.html});
  text.querySelector(':scope > h1:first-child')?.remove();        // the page writes the title itself
  app.replaceChildren(h('article', {class: 'page book-chapter', 'data-course': CID},
    h('div', {class: 'chapter-main'},
      h('header', {class: 'lesson-head'},
        h('p', {class: 'crumb'}, h('a', {href: P()}, S.title), ' › ', partTitle(C.part)),
        h('h1', {}, C.number ? h('span', {class: 'no'}, C.number) : null, C.title),
        C.lang !== LANG ? h('p', {class: 'dim'}, W.onlyIn[C.lang]) : null),
      C.sections.length > 1 ? h('details', {class: 'chapter-sections'}, h('summary', {}, W.onThisPage), sectionList(C)) : null,
      text,
      h('nav', {class: 'next-cards chapter-pager'}, side(by(C.prev), 'prev', W.prevChapter), side(by(C.next), 'next', W.nextChapter))),
    C.sections.length > 1 ? h('aside', {class: 'chapter-side'}, h('h4', {}, W.onThisPage), sectionList(C)) : null));
  shownChapter = key;
  toSection(section);
  if (S.script) import(S.script).then(mod => mod.enhance?.(text, {lang: C.lang, course: CID})).catch(() => {});
}
const sectionList = C => h('ul', {class: 'section-links'}, C.sections.map(x => h('li', {}, h('a', {href: `${P()}/read/${C.id}?section=${encodeURIComponent(x.id)}`}, x.title))));

// ---------------------------------------------------------------- the course page
const advanced = L => (L.level === 'advanced' ? h('span', {class: 'adv'}, W.advanced) : null);

function course(unit) {
  forgetOrder();
  drawToc(null);
  document.title = SH.single ? S.title : `${S.title} · ${SH.title}`;
  const seq = S.sequence, next = resumeAt(), done = seq.filter(id => progress.has(id)).length;
  const started = !!progress.read().last || done > 0;
  const go = !seq.length ? null : !started ? h('a', {class: 'go', href: `${P()}/lesson/${S.start}`}, W.begin)
    : next ? h('a', {class: 'go', href: `${P()}/lesson/${next}`}, `${W.resume}：${S.lessons[next].number} ${S.lessons[next].title}`)
    : h('a', {class: 'go', href: `${P()}/lesson/${S.start}`}, W.again);
  const row = id => {
    const L = S.lessons[id];
    return h('li', {}, h('a', {class: 'srow', href: `${P()}/lesson/${id}`}, tick(id), h('span', {class: 'no'}, L.number),
      h('span', {class: 'sname'}, L.title), advanced(L), h('span', {class: 'dur'}, L.duration ? clock(L.duration) : ''), L.summary ? h('span', {class: 'ssum'}, L.summary) : null));
  };
  app.replaceChildren(h('article', {class: 'page course'},
    h('header', {class: 'hero'}, h('h1', {}, S.title),
      S.intro ? h('div', {class: 'prose lead', html: S.intro}) : null,
      h('p', {class: 'dim facts'}, [W.count(seq.length), W.span(total(seq)), done ? W.learned(done) : null, S.lang !== LANG ? W.onlyIn[S.lang] : null].filter(Boolean).join(' · ')),
      go),
    S.guide ? h('section', {class: 'guide'}, h('h2', {}, S.guide.title || W.guide), h('video', {controls: true, preload: 'metadata', playsinline: true, src: `${M()}/guide?v=${encodeURIComponent(S.guide.media)}`,
      poster: S.guide.cover ? `${M()}/guide/cover?v=${encodeURIComponent(S.guide.cover)}` : null}),
      reviewing() ? h('button', {class: 'link', onclick: () => {
        location.hash = `${P()}/lesson/_guide?t=` + document.querySelector('.guide video').currentTime;
      }}, W.reviewGuide) : null) : null,
    S.sections.length ? h('div', {class: 'about'}, S.sections.map(x => h('section', {}, h('h2', {}, x.title), h('div', {class: 'prose', html: x.html})))) : null,
    h('section', {class: 'syllabus'}, h('h2', {class: 'section-title'}, W.syllabus),
      h('p', {class: 'dim note'}, W.progressNote, started ? [' ', h('button', {class: 'link', type: 'button', onclick: () => { if (confirm(W.confirmClear)) { progress.clear(); course(null); } }}, W.clearProgress)] : null),
      units().map(u => h('section', {class: 'unit', id: `unit-${u.id}`},
        h('h3', {}, h('span', {class: 'no'}, u.n), u.title, h('small', {}, `${W.count(u.ids.length)} · ${W.span(total(u.ids))}`)),
        u.summary ? h('p', {class: 'unit-sum'}, u.summary) : null,
        u.intro ? h('div', {class: 'prose', html: u.intro}) : null,
        h('ol', {class: 'rows'}, u.ids.map(row)),
        u.later.length ? h('p', {class: 'dim later'}, W.later, u.later.map(id => S.lessons[id].title).join(W.sep)) : null))),
    S.resources.length ? h('section', {}, h('h2', {class: 'section-title'}, W.resources), linkList(S.resources)) : null));
  const at = unit && document.getElementById(`unit-${unit}`);
  if (at) at.scrollIntoView(); else window.scrollTo(0, 0);
}
const linkList = links => h('ul', {class: 'link-list'}, links.map(x => h('li', {}, h('a', {href: x.url, target: '_blank', rel: 'noopener'}, x.title), x.note ? h('span', {class: 'dim'}, `　${x.note}`) : null)));

// ---------------------------------------------------------------- index: the lessons under each tag
function indexPage() {
  forgetOrder();
  drawToc(null);
  document.title = `${W.index} · ${S.title}`;
  app.replaceChildren(h('article', {class: 'page index'}, h('h1', {}, W.index), h('p', {class: 'dim'}, W.indexNote(S.tags.map(g => g.label))),
    S.tags.map(g => h('section', {}, h('h2', {class: 'section-title'}, g.label), h('dl', {class: 'idx'}, g.values.map(v => {
      const ids = S.sequence.filter(id => (S.lessons[id].tags[g.id] || []).includes(v.id));
      return ids.length ? [h('dt', {}, v.label, v.note ? h('small', {}, v.note) : null),
        h('dd', {}, ids.map(id => h('a', {href: `${P()}/lesson/${id}`}, numbered(id))))] : null;
    }))))));
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------- review (logged in): cards, filters, grouping (state in the address)
const STATUS_ORDER = ['review', 'accepted', 'making', 'planned'];
const VERDICT_ORDER = ['none', 'pass', 'change', 'stale'];
const verdictState = L => (L.verdict ? (L.verdict.stale ? 'stale' : L.verdict.result) : 'none');
function query() {
  const q = new URLSearchParams((location.hash.split('?')[1] || ''));
  const f = {};
  for (const key of ['status', 'verdict', ...S.tags.map(g => g.id)]) { const v = q.get(key); if (v) f[key] = v.split(',').filter(Boolean); }
  return {f, group: q.get('group') || 'topic'};
}
function hrefFor(f, group) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v.length) q.set(k, v.join(','));
  if (group && group !== 'topic') q.set('group', group);
  const s = q.toString().replace(/%2C/g, ',');
  return `${P()}/review` + (s ? '?' + s : '');
}
// Previous / next on a lesson page follow the review page's order until the reader goes back to the course.
const ORDER = 'chattutorial-order';   // one order at a time; it names its course
const forgetOrder = () => { try { sessionStorage.removeItem(ORDER); } catch {} };
const valuesOf = (L, key) => (key === 'status' ? [L.status] : key === 'verdict' ? [verdictState(L)] : (L.tags[key] || []));
const passes = (L, f) => Object.entries(f).every(([k, vs]) => !vs.length || valuesOf(L, k).some(v => vs.includes(v)));
const tagLabel = (gid, v) => S.tags.find(g => g.id === gid)?.values.find(x => x.id === v)?.label || v;
const everyLesson = () => { const seen = []; for (const t of S.topics) for (const id of t.lessons) if (!seen.includes(id)) seen.push(id); for (const id of Object.keys(S.lessons)) if (!seen.includes(id)) seen.push(id); return seen; };

function card(id) {
  const L = S.lessons[id];
  const tags = S.tags.flatMap(g => (L.tags[g.id] || []).map((v, i) => h('span', {class: `chip t-${g.id}${g.primary && i === 0 ? ' main' : ''}`, title: g.label}, tagLabel(g.id, v))));
  const fb = L.feedback || {total: 0, open: 0};
  const counts = [
    fb.total ? h('span', {title: W.feedback}, `${W.feedback} ${fb.total}`, fb.open ? h('b', {}, `（${W.open} ${fb.open}）`) : null) : null,
    L.comments ? h('span', {}, `${W.comments} ${L.comments}`) : null,
    L.verdict ? h('span', {class: `verdict v-${L.verdict.stale ? 'stale' : L.verdict.result}`, title: L.verdict.note || ''},
      L.verdict.stale ? W.verdictStates.stale : (W.verdicts?.[L.verdict.result] || L.verdict.result)) : null].filter(Boolean);
  const body = [
    h('div', {class: 'card-head'}, status(L.status), L.date ? h('span', {class: 'dim'}, L.date) : null),
    h('h3', {}, L.title), L.title_en ? h('div', {class: 'en', lang: 'en'}, L.title_en) : null,
    L.summary ? h('p', {class: 'card-summary'}, L.summary) : null,
    tags.length ? h('div', {class: 'chips'}, tags) : null,
    counts.length ? h('div', {class: 'card-counts'}, counts) : null];
  if (!L.video) return h('div', {class: 'lcard stub'}, body);
  return h('a', {class: 'lcard', href: `${P()}/lesson/${id}`},
    h('div', {class: 'thumb'}, L.cover ? h('img', {src: `${M()}/media/${id}/cover?v=${encodeURIComponent(L.cover)}`, alt: '', loading: 'lazy'}) : null,
      L.duration ? h('span', {class: 'dur'}, clock(L.duration)) : null),
    h('div', {class: 'card-body'}, body));
}

function review() {
  drawToc(null);
  document.title = `${W.review} · ${S.title}`;
  const {f, group} = query();
  const all = everyLesson();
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
    filterRow('verdict', W.verdictFilter, VERDICT_ORDER.map(k => [k, W.verdictStates[k]])),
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
  try { sessionStorage.setItem(ORDER, JSON.stringify({course: CID, order})); } catch {}

  const withFilm = ids => [...ids.filter(id => S.lessons[id].video), ...ids.filter(id => !S.lessons[id].video)];
  app.replaceChildren(h('article', {class: 'page home wide'},
    h('h1', {}, W.review),
    S.guide ? h('a', {class: 'guide-review', href: `${P()}/lesson/_guide`},
      S.guide.cover ? h('img', {src: M() + '/guide/cover?v=' + encodeURIComponent(S.guide.cover), alt: ''}) : null,
      h('span', {},
        h('small', {}, W.guideLabel, S.guide.status ? [' ', status(S.guide.status)] : null,
          S.guide.verdict ? [' ', h('span', {class: `verdict v-${S.guide.verdict.stale ? 'stale' : S.guide.verdict.result}`},
            S.guide.verdict.stale ? W.verdictStates.stale : (W.verdicts?.[S.guide.verdict.result] || S.guide.verdict.result))] : null),
        h('strong', {}, S.guide.title || W.guide)),
      h('span', {class: 'go'}, W.reviewGuide)) : null,
    stats,
    S.open_feedback.length ? h('section', {class: 'open-feedback'}, h('h2', {}, `${W.openFeedback} ${S.open_feedback.length}`),
      h('ul', {}, S.open_feedback.map(c => h('li', {}, h('a', {href: `${P()}/lesson/${c.lesson}?c=${c.id}`}, `${c.lesson === '_guide' ? W.reviewGuide : S.lessons[c.lesson].title} ${clock(c.at)}`), h('span', {}, c.body || W.picture))))) : null,
    filters,
    h('p', {class: 'dim shown'}, W.shown(shown.length, all.length)),
    groups.length ? groups.map(([title, note, ids]) => h('section', {class: 'cgroup'},
      title ? h('h2', {}, title, note ? h('small', {}, note) : null) : null,
      h('div', {class: 'cards'}, withFilm(ids).map(card)))) : h('p', {class: 'dim'}, W.none)));
}

// ---------------------------------------------------------------- one lesson
async function lesson(id) {
  if (id === '_guide' && reviewing() && S.guide) {
    drawToc(id);
    const L = await api(`${A()}/lessons/_guide`);
    const meta = h('p', {class: 'lesson-meta'});
    const drawMeta = () => meta.replaceChildren(
      L.status ? status(L.status) : null,
      L.verdict ? h('span', {class: `verdict v-${L.verdict.stale ? 'stale' : L.verdict.result}`},
        `${W.verdict}：${L.verdict.stale ? W.verdictStates.stale : W.verdicts[L.verdict.result]}`) : null);
    drawMeta();
    const head = h('header', {class: 'lesson-head'}, h('h1', {}, S.guide.title || W.guide), meta, h('a', {href: P()}, W.backHome));
    window.scrollTo(0, 0);
    return playerPage(L, head, [], null, null, verdictBox(L, drawMeta));
  }
  if (!S.lessons[id]) return course(null);
  drawToc(id);
  const L = await api(`${A()}/lessons/${id}`);
  L.number = S.lessons[id].number;
  if (reviewing()) {
    try {
      const kept = JSON.parse(sessionStorage.getItem(ORDER) || 'null'), order = kept?.course === CID ? kept.order : null, k = order?.indexOf(id) ?? -1;
      if (k >= 0) { L.prev = order[k - 1] || null; L.next = order[k + 1] || null; L.ordered = true; }
    } catch {}
  }
  document.title = `${L.title} · ${S.title}`;
  window.scrollTo(0, 0);
  const unit = units().find(u => u.ids.includes(id)) || S.topics.find(t => L.topics.includes(t.id));
  const meta = h('p', {class: 'lesson-meta'});
  const drawMeta = () => meta.replaceChildren(...[
    L.duration ? h('span', {}, clock(L.duration)) : null,
    advanced(L),
    ...(reviewing() ? [status(L.status), L.date ? h('span', {class: 'dim'}, L.date) : null,
      L.verdict ? h('span', {class: `verdict v-${L.verdict.stale ? 'stale' : L.verdict.result}`},
        `${W.verdict}：${L.verdict.stale ? W.verdictStates.stale : W.verdicts[L.verdict.result]}`) : null] : []),
  ].filter(Boolean));
  drawMeta();
  const head = h('header', {class: 'lesson-head'},
    unit ? h('p', {class: 'crumb'}, h('a', {href: `${P()}/topic/${unit.id}`}, unit.n ? `${W.unit(unit.n)} · ${unit.title}` : unit.title)) : null,
    h('h1', {}, numbered(id), L.title_en ? h('small', {lang: 'en'}, L.title_en) : null),
    meta,
    reviewing() ? tagChips(L) : null,
    L.summary ? h('p', {class: 'summary'}, L.summary) : null,
    L.needs.length ? h('p', {class: 'needs'}, h('span', {class: 'dim'}, W.needs),
      L.needs.map(x => (S.lessons[x].video ? h('a', {href: `${P()}/lesson/${x}`}, numbered(x), tick(x)) : h('span', {}, S.lessons[x].title)))) : null);
  const section = (title, ...kids) => h('section', {}, h('h2', {class: 'section-title'}, title), ...kids);
  const text = [
    // first, right under the film: the way on to the written pages about the same topic
    L.links.length ? section(W.links, linkList(L.links)) : null,
    L.body ? h('section', {class: 'lesson-text'}, h('div', {class: 'prose', html: L.body})) : null,
    L.exercises.length ? section(W.exercises, h('ol', {class: 'exercises'}, L.exercises.map(e => h('li', {}, h('h3', {}, e.title), h('div', {class: 'prose', html: e.question}),
      h('details', {}, h('summary', {'aria-label': W.answerOf(e.title)}, W.showAnswer), h('div', {class: 'prose', html: e.answer})))))) : null,
    L.lab.length ? section(W.lab, linkList(L.lab)) : null,
    L.sources ? h('section', {class: 'lesson-text'}, h('div', {class: 'prose', html: L.sources})) : null];
  const discussion = h('section', {class: 'discussion', hidden: true});
  if (!L.video) {
    app.replaceChildren(h('article', {class: 'page lesson'}, head, h('p', {class: 'dim'}, W.noVideo), text, discussion));
    mountComments(discussion, L);
    return;
  }
  progress.visit(id);
  playerPage(L, head, text, discussion, pager(L), reviewing() ? verdictBox(L, drawMeta) : null);
  mountComments(discussion, L);
}

// “done” and the way on: the next lesson, and after it the next one of the main line if that skips advanced lessons
function pager(L) {
  const box = h('section', {class: 'onward'});
  const go = (id, label) => h('a', {class: 'next-card', href: `${P()}/lesson/${id}`}, h('small', {}, label), h('strong', {}, numbered(id), advanced(S.lessons[id])),
    S.lessons[id].summary ? h('span', {class: 'dim'}, S.lessons[id].summary) : null);
  const rest = S.sequence.slice(S.sequence.indexOf(L.id) + 1);
  const core = !L.ordered && L.next && S.lessons[L.next].level === 'advanced' ? rest.find(id => S.lessons[id].level === 'core') : null;
  box.draw = () => {
    const on = progress.has(L.id);
    const set = v => { progress.set(L.id, v); redrawTicks(); box.draw(); };
    box.replaceChildren(
      h('p', {class: 'finish'}, on ? [h('span', {class: 'done'}, `✓ ${W.finished}`), h('button', {class: 'link', type: 'button', onclick: () => set(false)}, W.unfinish)]
        : h('button', {class: 'primary', type: 'button', onclick: () => set(true)}, W.finish)),
      L.next ? h('div', {class: 'next-cards'}, go(L.next, W.nextLesson), core ? go(core, W.nextCore) : null)
        : h('p', {}, W.courseEnd, ' ', h('a', {href: P()}, W.backHome)),
      L.prev ? h('p', {class: 'prev'}, h('a', {href: `${P()}/lesson/${L.prev}`}, `← ${W.prev}：`, numbered(L.prev))) : null);
  };
  box.draw();
  return box;
}

function tagChips(L) {
  const chips = S.tags.flatMap(g => (L.tags?.[g.id] || []).map((v, i) => h('a', {class: `chip t-${g.id}${g.primary && i === 0 ? ' main' : ''}`, title: g.label, href: hrefFor({[g.id]: [v]}, 'topic')}, tagLabel(g.id, v))));
  return chips.length ? h('div', {class: 'chips lesson-chips'}, chips) : null;
}

// manual acceptance bar: pass / needs changes directly drives effective acceptance status without editing source files
function verdictBox(L, onChange) {
  const box = h('section', {class: 'verdict-box'});
  let busy = false, errMsg = '';
  const sync = (verdict, st) => {
    L.verdict = verdict;
    if (st) L.status = st;
    if (L.id === '_guide' && S.guide) { S.guide.verdict = verdict; if (st) S.guide.status = st; }
    else if (S.lessons?.[L.id]) { S.lessons[L.id].verdict = verdict; if (st) S.lessons[L.id].status = st; }
    onChange?.();
  };
  const draw = () => {
    const v = L.verdict;
    const stale = !!v?.stale;
    const shown = v
      ? h('p', {class: 'verdict-state'},
          stale
            ? h('b', {class: 'verdict v-stale'}, W.verdictStale(W.verdicts[v.result] || v.result))
            : h('b', {class: `verdict v-${v.result}`}, v.result === 'pass' ? `✓ ${W.verdicts.pass}` : W.verdicts.change),
          v.note ? `　${v.note}` : null,
          h('span', {class: 'dim'}, `　${W.verdictBy(v.who || '', when(v.at))}`))
      : h('p', {class: 'verdict-state dim'}, L.status === 'accepted' ? W.verdictFileAccepted : W.noVerdict);
    if (!S.feedback) return box.replaceChildren(h('div', {class: 'verdict-head'}, h('strong', {}, W.verdict), L.status ? status(L.status) : null), shown, S.login ? h('p', {class: 'dim'}, W.loginToEdit) : null);
    const note = h('input', {placeholder: W.verdictNote, maxlength: 400, disabled: busy});
    const run = async fn => {
      if (busy) return;
      busy = true; errMsg = ''; draw();
      try { await fn(); }
      catch (err) { errMsg = err.status === 401 ? W.expired : W.saveError; }
      finally { busy = false; draw(); }
    };
    const put = result => run(async () => {
      const res = await api(`${A()}/lessons/${L.id}/verdict`, 'PUT', {result, note: note.value});
      sync({result: res.result, note: res.note, at: res.at, who: res.who, media: res.media, stale: !!res.stale}, res.status);
    });
    const clear = () => run(async () => {
      const res = await api(`${A()}/lessons/${L.id}/verdict`, 'DELETE');
      sync(null, res.status);
    });
    const passOn = v && !stale && v.result === 'pass';
    const changeOn = v && !stale && v.result === 'change';
    box.replaceChildren(
      h('div', {class: 'verdict-head'}, h('strong', {}, W.verdict), L.status ? status(L.status) : null),
      shown,
      h('div', {class: 'verdict-form'}, note,
        h('button', {class: `primary${passOn ? ' active' : ''}`, type: 'button', disabled: busy, onclick: () => put('pass')}, `✓ ${W.verdictActions.pass}`),
        h('button', {class: changeOn ? 'active warn' : 'warn', type: 'button', disabled: busy, onclick: () => put('change')}, W.verdictActions.change),
        v ? h('button', {class: 'link', type: 'button', disabled: busy, onclick: clear}, W.undo) : null),
      errMsg ? h('small', {class: 'shot-message', role: 'alert'}, errMsg) : null);
  };
  draw(); return box;
}

// Re-encode locally so EXIF, filenames and clipboard metadata stay on this device.
async function screenshot(file) {
  if (!/^image\/(png|jpeg|webp)$/i.test(file.type)) throw Error(W.imageError);
  const bitmap = await createImageBitmap(file);
  try {
    const canvas = document.createElement('canvas');
    for (const size of [2560, 1920, 1440, 1080]) {
      const scale = Math.min(1, size / Math.max(bitmap.width, bitmap.height));
      canvas.width = Math.max(1, Math.round(bitmap.width * scale));
      canvas.height = Math.max(1, Math.round(bitmap.height * scale));
      canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const format = file.type === 'image/png' && file.size <= 1024 ** 2 && scale === 1 ? 'image/png' : 'image/webp';
      for (const mime of [format, 'image/jpeg']) {
        const blob = await new Promise(resolve => canvas.toBlob(resolve, mime, .9));
        if (!blob || blob.size > 1024 ** 2) continue;
        return await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = reject;
          reader.readAsDataURL(blob);
        });
      }
    }
    throw Error(W.imageError);
  } finally { bitmap.close(); }
}

function imageView(id, name) {
  const url = name.startsWith('data:image/') ? name : A() + '/lessons/' + id + '/images/' + encodeURIComponent(name);
  const img = h('img', {src: url, loading: 'lazy', alt: W.picture});
  return url.startsWith('data:') ? img : h('a', {href: url, target: '_blank', rel: 'noopener', title: W.viewPicture}, img);
}

function feedbackEditor(id, draft, submit, cancel, reply = false) {
  const ta = h('textarea', {rows: reply ? 2 : 3, placeholder: reply ? W.reply : W.placeholder});
  ta.value = draft.text;
  ta.oninput = () => { draft.text = ta.value; };
  const picker = h('input', {type: 'file', accept: 'image/png,image/jpeg,image/webp', multiple: true, hidden: true});
  const add = h('button', {type: 'button', onclick: () => picker.click()}, W.addPicture);
  const thumbs = h('div', {class: 'shots'});
  const msg = h('small', {class: 'shot-message', role: 'status'});
  const save = h('button', {class: 'primary', onclick: send}, reply ? W.reply : W.save);
  const close = h('button', {onclick: cancel}, W.cancel);
  function update() {
    save.disabled = close.disabled = ta.readOnly = !!draft.busy;
    add.disabled = draft.busy || draft.images.length >= 4;
    thumbs.replaceChildren(...draft.images.map((name, i) => h('span', {}, imageView(id, name),
      h('button', {title: W.removePicture, 'aria-label': W.removePicture, disabled: draft.busy,
        onclick: () => { draft.images.splice(i, 1); msg.textContent = ''; update(); }}, '×'))));
  }
  async function attach(files) {
    if (draft.busy || !files.length) return;
    if (files.length + draft.images.length > 4) { msg.textContent = W.maxPictures; return; }
    draft.busy = true;
    update();
    msg.textContent = W.preparing;
    try {
      for (const file of files) draft.images.push(await screenshot(file));
      msg.textContent = '';
    } catch { msg.textContent = W.imageError; }
    finally { draft.busy = false; update(); ta.focus(); }
  }
  picker.onchange = () => { attach([...picker.files]); picker.value = ''; };
  ta.onpaste = e => {
    const files = [...e.clipboardData.files].filter(f => f.type.startsWith('image/'));
    if (files.length) { e.preventDefault(); attach(files); }
  };
  async function send() {
    if (draft.busy) return;
    if (!draft.text.trim() && !draft.images.length) { msg.textContent = W.emptyNote; return; }
    draft.busy = true;
    update();
    msg.textContent = W.saving;
    try {
      await submit(draft.text, draft.images, percent => {
        msg.textContent = percent < 100 ? W.uploading + ' ' + percent + '%' : W.saving;
      });
    }
    catch (err) {
      draft.busy = false;
      update();
      msg.textContent = err.status === 401 ? W.expired : W.saveError;
    }
  }
  ta.onkeydown = e => {
    if (e.isComposing) return;
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); send(); }
    if (e.key === 'Escape' && !draft.busy) cancel();
  };
  update();
  return h('div', {class: 'feedback-editor'}, ta, thumbs, picker,
    h('div', {class: 'row'}, add, save, close), h('small', {class: 'dim'}, W.pasteHint), msg);
}

function playerPage(L, head, text, discussion, onward, reviewBar) {
  const id = L.id, C = L.cues;
  const asked = reviewing() && location.hash.match(/[?&]c=([\w-]+)/)?.[1];
  const st = {tab: 'transcript', filter: 'open', follow: true, extra: false, compose: null, editing: null, cur: -1, flash: null};
  const media = M() + (id === '_guide' ? '/guide' : '/media/' + id);
  const video = h('video', {controls: true, preload: 'metadata', playsinline: true, src: `${media}?v=${encodeURIComponent(L.media || '')}`,
    poster: L.cover ? `${media}/cover?v=${encodeURIComponent(L.cover)}` : null});
  const bar = h('div', {class: 'bar', title: W.chapters});
  const chapters = h('div', {class: 'chapters'});
  const composerBox = h('div');
  const tabs = h('div', {class: 'tabs'});
  const pane = h('div', {class: 'pane'});
  const length = () => video.duration || L.duration || C.at(-1)?.end || 1;
  const seek = t => { video.currentTime = Math.max(0, Math.min(length() - 0.05, t)); };
  const at = t => { let k = -1; for (let i = 0; i < C.length && C[i].start <= t + 0.05; i++) k = i; return k; };
  const where = c => (c.place?.at ?? c.at);

  const left = h('section', {class: 'stage'}, video, bar, chapters,
    S.feedback ? h('div', {class: 'stage-tools'}, h('button', {class: 'primary', onclick: () => mark()}, W.addHere), h('span', {class: 'dim keys'}, W.keys, W.keysM)) : h('p', {class: 'dim keys'}, W.keys),
    composerBox,
    reviewBar || null);
  const right = h('aside', {class: 'side'}, tabs, pane);
  app.replaceChildren(h('article', {class: 'page lesson'}, head, h('div', {class: 'lesson-grid'}, left, right), text, onward, discussion));

  function drawChapters() {
    const T = length();
    const cur = L.chapters.reduce((k, ch, i) => (ch.at <= video.currentTime + 0.05 ? i : k), -1);
    chapters.replaceChildren(...L.chapters.map((ch, i) => h('button', {class: i === cur ? 'on' : '', onclick: () => { seek(ch.at); if (video.paused) video.play().catch(() => {}); }},
      h('span', {class: 'dim'}, clock(ch.at)), ' ', ch.title)));
    bar.replaceChildren(
      ...L.chapters.map((ch, i) => h('div', {class: 'seg', style: `left:${ch.at / T * 100}%;width:${((L.chapters[i + 1]?.at ?? T) - ch.at) / T * 100}%`, title: ch.title})),
      ...L.comments.map(c => h('div', {class: `mk ${c.status}`, style: `left:${where(c) / T * 100}%`, title: c.body,
        onclick: e => { e.stopPropagation(); seek(where(c)); st.flash = c.id; st.tab = 'feedback'; st.filter = c.status; draw(); }})),
      h('div', {class: 'head', style: `left:${video.currentTime / T * 100}%`}));
  }
  bar.addEventListener('click', e => { const r = bar.getBoundingClientRect(); seek((e.clientX - r.left) / r.width * length()); });

  function mark(cue) {
    if (!S.feedback || st.compose?.busy) return;
    video.pause();
    const k = cue ?? at(video.currentTime);
    st.compose = {at: k >= 0 && cue !== undefined ? C[k].start : video.currentTime, cue: k >= 0 ? k : null, text: st.compose?.text || '', images: st.compose?.images || []};
    drawComposer();
    composerBox.querySelector('textarea')?.focus();
  }

  function drawComposer() {
    const c = st.compose;
    if (!c) return composerBox.replaceChildren();
    const cue = c.cue != null ? C[c.cue] : null;
    const editor = feedbackEditor(id, c, async (body, images, report) => {
      const cm = await submitFeedback(`${A()}/lessons/${id}/feedback`, 'POST', {at: c.at, cue: c.cue, body, images}, report);
      L.comments.push({...cm, place: {cue: cm.cue, at: cm.cue != null ? C[cm.cue].start : cm.at, found: true, exact: true}, old: false});
      if (st.tab === 'feedback') st.filter = 'open';
      st.compose = null; st.flash = cm.id; drawComposer(); draw();
    }, () => { st.compose = null; drawComposer(); });
    composerBox.replaceChildren(h('div', {class: 'composer'},
      h('div', {class: 'where'}, h('b', {}, clock(c.at)), '　', cue ? cue.text : h('span', {class: 'dim'}, W.noText)), editor));
  }

  const patch = async (c, body, report) => {
    Object.assign(c, await submitFeedback(`${A()}/lessons/${id}/feedback/${c.id}`, 'PATCH', body, report));
    if (st.editing?.id === c.id) st.editing = null;
    if ('reply' in body && st.filter === 'done') st.filter = 'open';
    draw();
  };

  function edit(c, reply) {
    st.editing = {id: c.id, reply, text: reply ? '' : c.body, images: reply ? [] : [...(c.images || [])]};
    draw();
    pane.querySelector('.feedback-editor textarea')?.focus();
  }

  const shots = entry => h('div', {class: 'shots'}, (entry.images || []).map(name => imageView(id, name)));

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
    const draft = st.editing?.id === c.id ? st.editing : null;
    const editor = draft && feedbackEditor(id, draft, (text, images, report) =>
      patch(c, draft.reply ? {reply: text, images, status: 'open'} : {body: text, images}, report),
      () => { st.editing = null; draw(); }, draft.reply);
    if (draft && !draft.reply) el.append(editor);
    else el.append(h('div', {class: 'body'}, c.body), shots(c));
    for (const r of c.replies || []) el.append(h('div', {class: 'reply'}, h('div', {class: 'who'}, `${W.who[r.who] || r.who} · ${when(r.at)}`), r.body, shots(r)));
    if (!S.feedback) return el;
    if (draft?.reply) el.append(editor);
    if (!draft) {
      el.append(h('div', {class: 'acts'},
        h('button', {class: 'link', onclick: () => edit(c, true)}, W.reply),
        h('button', {class: 'link', onclick: () => edit(c, false)}, W.edit),
        h('button', {class: 'link', onclick: () => patch(c, {status: c.status === 'open' ? 'done' : 'open'})}, c.status === 'open' ? W.done : W.reopen),
        h('button', {class: 'link', onclick: async () => { if (!confirm(W.confirmDelete)) return; await api(`${A()}/lessons/${id}/feedback/${c.id}`, 'DELETE'); L.comments = L.comments.filter(x => x !== c); draw(); }}, W.remove)));
    }
    return el;
  }

  function drawTabs() {
    const open = L.comments.filter(c => c.status === 'open').length;
    const opt = (label, key) => { const cb = h('input', {type: 'checkbox'}); cb.checked = st[key]; cb.addEventListener('change', () => { st[key] = cb.checked; draw(); }); return h('label', {}, cb, ' ', label); };
    tabs.replaceChildren(...[
      h('button', {class: st.tab === 'transcript' ? 'on' : '', onclick: () => { st.tab = 'transcript'; draw(); }}, W.transcript),
      !reviewing() ? null : h('button', {class: st.tab === 'feedback' ? 'on' : '', onclick: () => { st.tab = 'feedback'; draw(); }}, `${W.feedback} ${open}/${L.comments.length}`),
      h('span', {class: 'opts'}, opt(W.follow, 'follow'), C.some(c => c.extra) ? opt(W.extra, 'extra') : null)].filter(Boolean));
  }

  function drawTranscript() {
    const byCue = {};
    for (const c of L.comments) (byCue[c.place?.cue ?? -1] ||= []).push(c);
    const out = [];
    let ch = -1;
    for (const c of C) {
      while (ch + 1 < L.chapters.length && L.chapters[ch + 1].at <= c.start + 0.05) { ch++; out.push(h('div', {class: 'chapter-head'}, h('span', {}, L.chapters[ch].title), h('span', {class: 'dim'}, clock(L.chapters[ch].at)))); }
      const cs = byCue[c.i] || [];
      out.push(h('div', {class: `s${c.i === st.cur ? ' cur' : ''}`, 'data-i': c.i, onclick: () => (st.compose?.busy ? undefined : st.compose ? (st.compose.cue = c.i, st.compose.at = c.start, drawComposer()) : seek(c.start))},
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
    pane.replaceChildren(...(st.tab === 'transcript' ? drawTranscript() : drawFeedback()).filter(Boolean));
    pane.scrollTop = top;
    drawChapters();
    if (st.flash) { pane.querySelector(`[data-id="${st.flash}"]`)?.scrollIntoView({block: 'center'}); st.flash = null; }
  }

  function advance() {
    if (onward && !seen && !video.paused && video.currentTime >= 0.9 * length()) { seen = true; if (!progress.has(id)) { progress.set(id, true); redrawTicks(); onward.draw(); } }
    const k = at(video.currentTime);
    bar.querySelector('.head')?.style.setProperty('left', `${video.currentTime / length() * 100}%`);
    if (k !== st.cur) {
      pane.querySelector('.s.cur')?.classList.remove('cur');
      st.cur = k;
      const row = k >= 0 && pane.querySelector(`.s[data-i="${k}"]`);
      if (row) { row.classList.add('cur'); if (st.follow && st.tab === 'transcript' && !video.paused) row.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }
      drawChapters();
    }
  }
  let raf = 0, seen = false;
  const loop = () => { advance(); raf = requestAnimationFrame(loop); };
  video.addEventListener('play', () => { cancelAnimationFrame(raf); loop(); });
  video.addEventListener('pause', () => { cancelAnimationFrame(raf); advance(); });
  video.addEventListener('seeked', advance);
  video.addEventListener('loadedmetadata', () => { drawChapters(); advance(); });
  const onKey = e => {
    if (typing() || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === ' ') { e.preventDefault(); video.paused ? video.play() : video.pause(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); seek(video.currentTime - 5); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); seek(video.currentTime + 5); }
    else if ((e.key === 'm' || e.key === 'M') && S.feedback) { e.preventDefault(); mark(); }
  };
  document.addEventListener('keydown', onKey);
  stop = () => { cancelAnimationFrame(raf); document.removeEventListener('keydown', onKey); video.pause(); };
  const target = L.comments.find(c => c.id === asked);
  if (target) { st.tab = 'feedback'; st.filter = target.status; st.flash = asked; }
  const start = target ? where(target) : Number(location.hash.match(/[?&]t=([0-9.]+)/)?.[1]);
  if (Number.isFinite(start)) video.addEventListener('loadedmetadata', () => seek(start), {once: true});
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
    await mount({target, api: S.comments.api, site: S.comments.site, page: CID === SH.default ? `/lesson/${id}` : `/c/${CID}/lesson/${id}`, locale: LANG === 'en' ? 'en' : 'zh'});
  } catch (e) {
    note.replaceChildren(W.commentsFail, ' ', h('button', {class: 'link', onclick: () => mountComments(host, L)}, W.retry));
  }
}

function localComments(host, L) {
  const list = L.discussion || (L.discussion = []);
  if (!list.length && !S.feedback) return (host.hidden = true);
  const items = list.map(c => h('div', {class: 'mcomment'},
    h('div', {class: 'who'}, h('b', {}, c.who), h('span', {class: 'dim'}, `　${when(c.at)}`),
      S.feedback ? h('button', {class: 'link', onclick: async () => { if (!confirm(W.confirmDelete)) return; await api(`${A()}/lessons/${L.id}/comments/${c.id}`, 'DELETE'); L.discussion = list.filter(x => x !== c); localComments(host, L); }}, W.remove) : null),
    h('div', {class: 'body'}, c.body)));
  let form = null;
  if (S.feedback) {
    const ta = h('textarea', {rows: 3, placeholder: W.commentPh});
    const post = async () => { if (!ta.value.trim()) return; list.push(await api(`${A()}/lessons/${L.id}/comments`, 'POST', {body: ta.value})); localComments(host, L); };
    ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); post(); } });
    form = h('div', {class: 'composer'}, ta, h('div', {class: 'row'}, h('button', {class: 'primary', onclick: post}, W.post)));
  }
  host.replaceChildren(h('h2', {class: 'section-title'}, `${W.comments}${list.length ? ` ${list.length}` : ''}`),
    items.length ? h('div', {}, items) : h('p', {class: 'dim'}, W.none), form || '');
}

boot().catch(e => { app.replaceChildren(h('p', {class: 'error'}, String(e.message || e))); });
