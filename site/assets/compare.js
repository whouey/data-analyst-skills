(function () {
  var data = JSON.parse(document.getElementById('scenario-data').textContent);
  var state = { arm: 'spec', run: 1, mode: 'toggle' };
  var panes = document.getElementById('panes');

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function t(zh, en) { return '<span lang="zh-Hant-TW">' + zh + '</span><span lang="en">' + en + '</span>'; }

  function paneHTML(arm, run) {
    var r = data.arms[arm].runs[run - 1];
    var list = r.fails.map(function (f) { return esc(f.id + ' ' + f.name); }).join('、');
    var fails = r.fails.length ? t('未過：' + list, 'Failed: ' + r.fails.map(function (f) { return esc(f.id); }).join(', ')) : t('全部通過', 'All checks pass');
    var src = '../examples/' + data.id + '/' + arm + '-' + run + '.html';
    var armLabel = arm === 'spec' ? t('裝規範', 'With skill') : t('不裝規範', 'Without skill');
    return '<div class="pane"><div class="pane-head">' +
      '<div><span class="arm ' + arm + '">' + armLabel + '・' + t('第 ' + run + ' 次', 'run ' + run) + '</span> ' +
      '<a class="open-link" href="' + src + '" target="_blank" rel="noopener">' + t('另開完整頁面', 'Open full page') + '</a></div>' +
      '<div class="score-line">' + t('檢查器通過 ' + r.pass + ' / ' + r.applicable + ' 項；扣掉只看標記與只有規範要求的 10 項後 ' + r.visible_pass + ' / ' + r.visible_applicable,
                                   'Checker: ' + r.pass + ' / ' + r.applicable + ' pass; ' + r.visible_pass + ' / ' + r.visible_applicable + ' without the 10 markup and skill-only checks') + '</div>' +
      '<div class="fails">' + fails + '</div></div>' +
      '<div class="frame-box"><iframe sandbox="allow-same-origin" loading="lazy" title="' + esc(data.title) + '" src="' + src + '"></iframe></div></div>';
  }

  function sync(f) {
    try {
      var r = f.contentDocument.documentElement, h = document.documentElement;
      r.setAttribute('data-lang', h.getAttribute('data-lang') || 'zh');
      var th = h.getAttribute('data-theme');
      if (th) { r.setAttribute('data-theme', th); } else { r.removeAttribute('data-theme'); }
    } catch (e) {}
  }

  function fit() {
    Array.prototype.forEach.call(panes.querySelectorAll('.frame-box'), function (box) {
      var f = box.querySelector('iframe');
      sync(f);
      var scale = Math.min(1, box.clientWidth / 1040);
      f.style.transform = 'scale(' + scale + ')';
      var h = 1200;
      try { h = f.contentDocument.documentElement.scrollHeight; } catch (e) {}
      f.style.height = h + 'px';
      box.style.height = Math.ceil(h * scale) + 'px';
    });
  }

  function render() {
    if (state.mode === 'side') {
      panes.className = 'panes side';
      panes.innerHTML = paneHTML('bare', state.run) + paneHTML('spec', state.run);
    } else {
      panes.className = 'panes';
      panes.innerHTML = paneHTML(state.arm, state.run);
    }
    Array.prototype.forEach.call(panes.querySelectorAll('iframe'), function (f) { f.addEventListener('load', fit); });
    document.getElementById('arm-seg').style.display = state.mode === 'side' ? 'none' : '';
    Array.prototype.forEach.call(document.querySelectorAll('[data-set]'), function (b) {
      var k = b.getAttribute('data-set'), v = b.getAttribute('data-val');
      b.setAttribute('aria-pressed', String(state[k]) === v ? 'true' : 'false');
    });
    fit();
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-set]');
    if (!b) return;
    var k = b.getAttribute('data-set'), v = b.getAttribute('data-val');
    state[k] = k === 'run' ? Number(v) : v;
    render();
  });
  new MutationObserver(function () { setTimeout(fit, 0); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang', 'data-theme'] });
  window.addEventListener('resize', fit);
  render();
})();
