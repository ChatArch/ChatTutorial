// Local UI-only adaptation. See UPSTREAM.md and LICENSE.
export const messages = {
  en: {
    blank: '', title: 'Leave a thought', admin: 'Comment settings',
    initialNote: 'Comments are saved on the server. Email is visible only to administrators.',
    content: 'Comment', required: 'Required', placeholder: 'Write a comment…',
    submit: 'Post comment', preview: 'Preview', emoji: 'Insert emoji', link: 'Link',
    linkTitle: 'Insert a Markdown link', image: 'Image', imageTitle: 'Insert a Markdown image link',
    cancel: 'Cancel reply', refresh: 'Refresh comments', more: 'Earlier comments',
    nickname: 'Name', email: 'Email', website: 'Website', optional: 'Optional',
    anonymous: 'Anonymous', reply: 'Reply', parentReply: '↳ Reply', missing: '↳ Original reply unavailable',
    empty: 'No comments yet. Be the first to leave one.', submitting: 'Posting…',
    pending: 'Posted, awaiting moderation.', saved: 'Saved on the server.', refreshed: 'Refreshed from the server.',
    login: 'Please sign in before posting.', failure: 'The comment request could not be completed.',
    details: 'Details', container: 'ChatComment container not found',
    anonymousNote: 'No comment account is needed; guest posting is available.',
    identityNote: 'A verified site identity is required.', moderationNote: 'Comments appear after moderation.',
    emailNote: 'Email is visible only to administrators.',
    linkMarkup: '[link text](https://example.invalid/)', imageMarkup: '![image description](https://example.invalid/image.png)',
    likes: ({count}) => 'Like ' + count,
    replying: ({name, id}) => 'Replying to ' + name + ' · ' + id,
    field: ({name, required}) => (messages.en[name] || name) + ' (' + (required ? 'Required' : 'Optional') + ')',
  },
  zh: {
    blank: '', title: '留下想法', admin: '留言设置',
    initialNote: '留言保存在服务器，刷新后仍可查看。邮箱仅管理员可见。',
    content: '留言', required: '必填', placeholder: '写下留言…',
    submit: '提交留言', preview: '预览', emoji: '插入表情', link: '链接',
    linkTitle: '插入 Markdown 链接', image: '图片', imageTitle: '插入 Markdown 图片链接',
    cancel: '取消回复', refresh: '刷新留言', more: '更早的留言',
    nickname: '昵称', email: '邮箱', website: '网址', optional: '可选',
    anonymous: '匿名', reply: '回复', parentReply: '↳ 回复', missing: '↳ 原回复已不可用',
    empty: '还没有留言，欢迎留下第一条。', submitting: '正在提交…',
    pending: '已提交，等待审核。', saved: '已保存到服务器。', refreshed: '已从服务器刷新。',
    login: '请先登录后再留言。', failure: '留言请求未能完成。',
    details: '详情', container: '找不到 ChatComment 容器',
    anonymousNote: '无需留言账号，可匿名提交。', identityNote: '需要已验证的站点身份。',
    moderationNote: '留言经审核后显示。', emailNote: '邮箱仅管理员可见。',
    linkMarkup: '[链接文字](https://example.invalid/)', imageMarkup: '![图片说明](https://example.invalid/image.png)',
    likes: ({count}) => '赞 ' + count,
    replying: ({name, id}) => '回复 ' + name + ' · ' + id,
    field: ({name, required}) => (messages.zh[name] || name) + '（' + (required ? '必填' : '可选') + '）',
  },
};

export const normalizeLocale = value => /^zh(?:-|$)/i.test(String(value || '')) ? 'zh' : 'en';

export function createLocale(initial = 'en') {
  let locale = normalizeLocale(initial);
  let bindings = [];
  const t = (key, values = {}) => {
    const message = messages[locale][key];
    if (message === undefined) throw new Error('Unknown ChatComment UI key: ' + key);
    return typeof message === 'function' ? message(values) : message;
  };
  function bind(node, key, values = () => ({}), attribute = null, scope = 'static') {
    const render = () => {
      const value = t(typeof key === 'function' ? key() : key, typeof values === 'function' ? values() : values);
      if (attribute) node.setAttribute(attribute, value);
      else node.textContent = value;
    };
    bindings.push({scope, render}); render(); return render;
  }
  function date(node, value, scope = 'comments') {
    const render = () => { node.textContent = new Date(value).toLocaleString(locale === 'zh' ? 'zh-CN' : 'en'); };
    bindings.push({scope, render}); render();
  }
  return {
    t, bind, date,
    clear(scope) { bindings = bindings.filter(binding => binding.scope !== scope); },
    setLocale(next) {
      const value = normalizeLocale(next);
      if (value === locale) return;
      locale = value;
      for (const binding of bindings) binding.render();
    },
  };
}
