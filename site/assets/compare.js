(function () {
  var data = JSON.parse(document.getElementById('scenario-data').textContent);
  var state = { arm: 'spec', run: 1, mode: 'toggle' };
  var panes = document.getElementById('panes');

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function paneHTML(arm, run) {
    var r = data.arms[arm].runs[run - 1];
    var fails = r.fails.length ? '未過：' + r.fails.map(function (f) { return esc(f.id + ' ' + f.name); }).join('、') : '全部通過';
    var src = '../examples/' + data.id + '/' + arm + '-' + run + '.html';
    return '<div class="pane"><div class="pane-head">' +
      '<div><span class="arm ' + arm + '">' + (arm === 'spec' ? '裝規範' : '不裝規範') + '・第 ' + run + ' 次</span> ' +
      '<a class="open-link" href="' + src + '" target="_blank" rel="noopener">另開完整頁面</a></div>' +
      '<div class="score-line">檢查器通過 ' + r.pass + ' / ' + r.applicable + ' 項；扣掉只看標記的 5 項後 ' + r.visible_pass + ' / ' + r.visible_applicable + '</div>' +
      '<div class="fails">' + fails + '</div></div>' +
      '<div class="frame-box"><iframe sandbox="allow-same-origin" loading="lazy" title="' + esc(data.title) + '" src="' + src + '"></iframe></div></div>';
  }

  function fit() {
    Array.prototype.forEach.call(panes.querySelectorAll('.frame-box'), function (box) {
      var f = box.querySelector('iframe');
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
  window.addEventListener('resize', fit);
  render();
})();
