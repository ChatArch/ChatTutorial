// MIT, Copyright (c) 2026 ChatArch. Fixed v0.4.0 frontend; see UPSTREAM.md.
import {createLocale} from './locale.js';

// The upstream request contract is retained. Exported for dependency-free contract tests.
export function createRequest(api, options, fetcher = (...args) => fetch(...args)) {
  return async function request(path, payload) {
    const headers = {'X-ChatComment-Request': '1'};
    if (payload) {
      headers['Content-Type'] = 'application/json';
      if (options.csrfEndpoint) {
        const session = await fetcher(options.csrfEndpoint, {credentials: 'same-origin'});
        if (!session.ok) { const error = new Error('Sign-in required'); error.code = 'login'; throw error; }
        headers['X-CSRF-Token'] = (await session.json()).csrf_token;
      }
    }
    const response = await fetcher(api + path, {method: payload ? 'POST' : 'GET', headers, credentials: 'same-origin', body: payload ? JSON.stringify(payload) : undefined});
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      const error = new Error('ChatComment request failed');
      error.status = response.status;
      error.detail = typeof data.error === 'string' ? data.error : '';
      throw error;
    }
    return response.json();
  };
}

export async function mount(options) {
  const ui = createLocale(options.locale);
  const root = typeof options.target === 'string' ? document.querySelector(options.target) : options.target;
  if (!root) throw new Error(ui.t('container'));
  const api = options.api.replace(/\/$/, '');
  const site = encodeURIComponent(options.site);
  const page = options.page || location.pathname;
  const link = document.createElement('link');
  link.rel = 'stylesheet'; link.href = new URL('./widget.css', import.meta.url).href; root.append(link);
  const box = document.createElement('section'); box.className = 'chatcomment'; root.append(box);
  box.innerHTML = '<header><div><p class="cc-eyebrow">ChatComment</p><h2 class="cc-title"></h2></div><a class="cc-admin" hidden>⚙</a></header><p class="cc-note"></p><form><div class="cc-fields"></div><p class="cc-replying" hidden></p><label><span class="cc-content-label"></span> <span class="cc-required"></span><textarea name="content" required maxlength="5000" rows="4"></textarea></label><div class="cc-actions"><button type="submit"></button><button type="button" class="cc-preview-button"></button><button type="button" class="cc-emoji">😀</button><button type="button" class="cc-link"></button><button type="button" class="cc-image"></button><button type="button" class="cc-cancel" hidden></button><button type="button" class="cc-refresh"></button><span class="cc-status" role="status" aria-live="polite"></span></div><div class="cc-preview" hidden></div></form><div class="cc-list" aria-live="polite"></div><button type="button" class="cc-more" hidden></button>';
  const node = selector => box.querySelector(selector);
  const form = node('form'), status = node('.cc-status'), list = node('.cc-list');
  const submit = form.querySelector('[type=submit]');
  const request = createRequest(api, options);
  let settings = null, cursor = null, replyTo = null, replyName = '';
  let statusState = {key: 'blank', values: {}};
  for (const [selector, key] of Object.entries({
    '.cc-title': 'title', '.cc-content-label': 'content', '.cc-required': 'required',
    '[type=submit]': 'submit', '.cc-preview-button': 'preview', '.cc-link': 'link',
    '.cc-image': 'image', '.cc-cancel': 'cancel', '.cc-refresh': 'refresh', '.cc-more': 'more',
  })) ui.bind(node(selector), key);
  for (const [selector, key, attribute] of [
    ['.cc-admin', 'admin', 'aria-label'], ['.cc-admin', 'admin', 'title'],
    ['textarea', 'placeholder', 'placeholder'], ['.cc-emoji', 'emoji', 'title'],
    ['.cc-link', 'linkTitle', 'title'], ['.cc-image', 'imageTitle', 'title'],
  ]) ui.bind(node(selector), key, {}, attribute);
  node('.cc-admin').href = api + '/login?site=' + site;
  const paintStatus = ui.bind(status, () => statusState.key, () => statusState.values);
  const paintReply = ui.bind(node('.cc-replying'), () => replyTo ? 'replying' : 'blank',
    () => ({name: replyName || ui.t('anonymous'), id: replyTo ? replyTo.slice(0, 8) : ''}));
  function setStatus(key, values = {}) { statusState = {key, values}; paintStatus(); }
  function showError(error) {
    const key = error.code === 'login' ? 'login' : 'failure';
    statusState = {key, values: {}};
    errorState = error.detail || (error.code ? '' : error.message) || '';
    paintStatus();
  }
  let errorState = '';
  // Error details are untrusted text, never translated or inserted as HTML.
  const statusText = () => {
    paintStatus();
    if (errorState) status.textContent += ' ' + ui.t('details') + ': ' + errorState;
  };
  const originalSetStatus = setStatus;
  setStatus = (key, values = {}) => { errorState = ''; originalSetStatus(key, values); };
  const originalShowError = showError;
  showError = error => { originalShowError(error); statusText(); };
  const paintNote = () => {
    node('.cc-note').textContent = settings
      ? ui.t(settings.allow_anonymous ? 'anonymousNote' : 'identityNote') + (settings.moderation ? ' ' + ui.t('moderationNote') : '') + ' ' + ui.t('emailNote')
      : ui.t('initialNote');
  };
  paintNote();
  function insertMarkup(markup) {
    const field = form.elements.content;
    field.setRangeText(markup, field.selectionStart, field.selectionEnd, 'end'); field.focus();
  }
  async function config() {
    const data = await request('/api/sites/' + site + '/config');
    if (data.auth?.scoped && !data.auth?.delegated) options.csrfEndpoint = data.auth.session_endpoint;
    node('.cc-admin').hidden = !(data.auth?.delegated && data.can_manage === true);
    settings = data.settings;
    const textarea = form.elements.content;
    if (settings.max_content_length === 0) textarea.removeAttribute('maxlength');
    else textarea.maxLength = settings.max_content_length || 5000;
    const fields = node('.cc-fields'); ui.clear('fields'); fields.replaceChildren();
    for (const [name, mode] of Object.entries(settings.fields)) {
      if (mode === 'hidden') continue;
      const label = document.createElement('label'), text = document.createElement('span');
      ui.bind(text, 'field', {name, required: mode === 'required'}, null, 'fields');
      const input = document.createElement('input'); input.name = name; input.required = mode === 'required';
      input.type = name === 'email' ? 'email' : name === 'website' ? 'url' : 'text';
      input.maxLength = name === 'nickname' ? 120 : 500;
      label.append(text, input); fields.append(label);
      if (name === 'email' && data.can_manage === true) {
        let timer;
        input.addEventListener('input', () => {
          clearTimeout(timer); node('.cc-admin').hidden = true;
          const value = input.value.trim();
          if (!value || !input.validity.valid) return;
          timer = setTimeout(async () => {
            try {
              const hint = await request('/api/admin/entry', {site: options.site, email: value});
              node('.cc-admin').hidden = input.value.trim() !== value || hint.show_settings !== true;
            } catch (_) { node('.cc-admin').hidden = true; }
          }, 250);
        });
      }
    }
    paintNote();
  }
  async function load(more = false) {
    const data = await request('/api/sites/' + site + '/comments?threaded=1&page=' + encodeURIComponent(page) + (more && cursor ? '&before=' + encodeURIComponent(cursor) : ''));
    if (!more) { ui.clear('comments'); list.replaceChildren(); }
    function renderItem(item) {
      const article = document.createElement('article'); article.id = 'cc-' + item.id;
      if (item.parent_id || item.missing_target) article.classList.add('cc-reply');
      const heading = document.createElement('div'); heading.className = 'cc-meta';
      const author = document.createElement('strong');
      if (item.nickname) author.textContent = item.nickname;
      else ui.bind(author, 'anonymous', {}, null, 'comments');
      const time = document.createElement('time'); time.dateTime = item.created_at; ui.date(time, item.created_at);
      heading.append(author, time);
      if (item.parent_id) {
        const parent = document.createElement('a'); parent.href = '#cc-' + encodeURIComponent(item.parent_id);
        ui.bind(parent, 'parentReply', {}, null, 'comments'); heading.append(parent);
      }
      if (item.missing_target) {
        const missing = document.createElement('span'); ui.bind(missing, 'missing', {}, null, 'comments'); heading.append(missing);
      }
      const content = document.createElement('div'); content.className = 'cc-content';
      content.innerHTML = item.rendered_html; // Upstream API-sanitized HTML; never localized.
      const actions = document.createElement('div'); actions.className = 'cc-item-actions';
      const reply = document.createElement('button'); reply.type = 'button'; ui.bind(reply, 'reply', {}, null, 'comments');
      reply.onclick = () => {
        replyTo = item.id; replyName = item.nickname || '';
        node('.cc-replying').hidden = false; paintReply(); node('.cc-cancel').hidden = false; form.elements.content.focus();
      };
      const like = document.createElement('button'); like.type = 'button'; const state = {count: item.likes || 0};
      const paintLikes = ui.bind(like, 'likes', () => state, null, 'comments');
      like.onclick = async () => {
        try { const result = await request('/api/sites/' + site + '/like', {id: item.id}); state.count = result.likes; paintLikes(); }
        catch (error) { showError(error); }
      };
      actions.append(reply, like); article.append(heading, content, actions);
      if (item.replies?.length) {
        const children = document.createElement('div'); children.className = 'cc-children';
        for (const child of item.replies) children.append(renderItem(child)); article.append(children);
      }
      return article;
    }
    for (const item of data.comments) list.append(renderItem(item));
    if (!list.children.length) { const empty = document.createElement('p'); empty.className = 'cc-empty'; ui.bind(empty, 'empty', {}, null, 'comments'); list.append(empty); }
    cursor = data.next_cursor; node('.cc-more').hidden = !cursor;
  }
  form.addEventListener('submit', async event => {
    event.preventDefault(); submit.disabled = true; setStatus('submitting');
    try {
      const result = await request('/api/sites/' + site + '/comments', {page, ...Object.fromEntries(new FormData(form)), ...(replyTo ? {parent_id: replyTo} : {})});
      form.elements.content.value = ''; replyTo = null; replyName = '';
      node('.cc-replying').hidden = true; node('.cc-cancel').hidden = true; node('.cc-preview').hidden = true;
      setStatus(result.status === 'pending' ? 'pending' : 'saved'); await load();
    } catch (error) { showError(error); }
    finally { submit.disabled = false; }
  });
  node('.cc-cancel').onclick = () => { replyTo = null; replyName = ''; paintReply(); node('.cc-replying').hidden = true; node('.cc-cancel').hidden = true; };
  node('.cc-emoji').onclick = () => insertMarkup('😀');
  node('.cc-link').onclick = () => insertMarkup(ui.t('linkMarkup'));
  node('.cc-image').onclick = () => insertMarkup(ui.t('imageMarkup'));
  node('.cc-preview-button').onclick = async () => {
    try {
      const result = await request('/api/sites/' + site + '/preview', {content: form.elements.content.value});
      node('.cc-preview').innerHTML = result.html; node('.cc-preview').hidden = false;
    } catch (error) { showError(error); }
  };
  node('.cc-refresh').onclick = async () => { try { await config(); await load(); setStatus('refreshed'); } catch (error) { showError(error); } };
  node('.cc-more').onclick = () => load(true).catch(showError);
  try { await config(); await load(); } catch (error) { showError(error); submit.disabled = true; }
  return {refresh: load, setLocale(next) { ui.setLocale(next); paintNote(); statusText(); }};
}
