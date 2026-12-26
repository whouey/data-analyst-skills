(function () {
  var d = document.documentElement;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  var lang = get('da-lang') || ((navigator.language || '').toLowerCase().indexOf('zh') === 0 ? 'zh' : 'en');
  var theme = get('da-theme');
  var titles = { zh: document.title, en: d.getAttribute('data-title-en') || document.title };
  function apply() {
    d.setAttribute('data-lang', lang);
    d.setAttribute('lang', lang === 'en' ? 'en' : 'zh-Hant-TW');
    if (theme) { d.setAttribute('data-theme', theme); } else { d.removeAttribute('data-theme'); }
    document.title = titles[lang];
  }
  apply();
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-toggle]') : null;
    if (!b) { return; }
    if (b.getAttribute('data-toggle') === 'lang') {
      lang = lang === 'en' ? 'zh' : 'en'; put('da-lang', lang);
    } else {
      var dark = theme ? theme === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
      theme = dark ? 'light' : 'dark'; put('da-theme', theme);
    }
    apply();
  });
})();
