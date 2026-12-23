/* ELFA dil seçimi: AZ (əsas) / EN / RU. Saytın bütün mətni (məhsul adları və təsvirləri daxil) Google Translate ilə tərcümə olunur. */
(function () {
  if (window.__elfaLang) return;
  window.__elfaLang = 1;
  var LANGS = [['az', 'AZ', 'Azərbaycanca'], ['en', 'EN', 'English'], ['ru', 'RU', 'Русский']];

  function cur() {
    var m = document.cookie.match(/(?:^|;\s*)googtrans=\/az\/(en|ru)/);
    return m ? m[1] : 'az';
  }
  function setCookie(v) {
    var host = location.hostname, past = 'Thu, 01 Jan 1970 00:00:00 GMT';
    var doms = ['', '; domain=' + host];
    doms.forEach(function (d) {
      document.cookie = 'googtrans=' + (v ? '/az/' + v : '') + '; path=/' + d + (v ? '' : '; expires=' + past);
    });
  }
  function choose(code) {
    try { localStorage.setItem('elfa_lang', code); } catch (e) {}
    setCookie(code === 'az' ? '' : code);
    location.reload();
  }

  // İlk dəfə: yadda saxlanmış seçim varsa tətbiq et
  try {
    var saved = localStorage.getItem('elfa_lang');
    if (saved && saved !== cur() && /^(az|en|ru)$/.test(saved)) { setCookie(saved === 'az' ? '' : saved); }
  } catch (e) {}

  var css = document.createElement('style');
  css.textContent =
    '#google_translate_element,.goog-te-banner-frame,.skiptranslate iframe,#goog-gt-tt,.goog-tooltip,.goog-te-balloon-frame{display:none!important}' +
    'body{top:0!important}' +
    'html.translated-ltr h1,html.translated-ltr h2,html.translated-ltr h3,html.translated-ltr p,html.translated-ltr label{overflow-wrap:anywhere}' +
    '.goog-text-highlight{background:none!important;box-shadow:none!important}' +
    '#elfaLangSlot #elfaLang{position:relative!important;left:auto!important;bottom:auto!important;z-index:60}' +
    '#elfaLangSlot #elfaLang .elb{box-shadow:none;background:#fff;border:1px solid #E4DCC0;padding:0 14px;height:40px;font-size:13px}' +
    '@media(max-width:900px){.top-right #elfaLangSlot #elfaLang .elb{width:36px;height:36px;padding:0;justify-content:center;border-radius:50%;border:0;background:#fff;box-shadow:0 3px 10px rgba(14,75,46,.2)}.top-right #elfaLangSlot #elfaLang .elb span{display:none}}' +
    '#elfaLangSlot #elfaLang .elm{bottom:auto;top:42px;left:auto;right:0}' +
    '#elfaLang{position:fixed!important;right:auto!important;top:auto!important;width:auto!important;height:auto!important;left:10px;bottom:92px;z-index:2147483000;font-family:Montserrat,Arial,sans-serif}' +
    '#elfaLang .elb{display:flex;align-items:center;gap:5px;height:34px;padding:0 11px;border-radius:999px;border:1px solid rgba(67,75,39,.25);background:#F7F0DF;color:#434B27;font:700 13px/1 Montserrat,Arial,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.18);cursor:pointer}' +
    '#elfaLang .elb svg{width:15px;height:15px;stroke:#434B27;fill:none;stroke-width:1.8}' +
    '#elfaLang .elm{position:absolute;left:0;bottom:42px;min-width:150px;background:#fff;border:1px solid #E4DCC0;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.2);padding:6px;display:none}' +
    '#elfaLang.open .elm{display:block}' +
    '#elfaLang .elm button{display:flex;justify-content:space-between;align-items:center;width:100%;padding:10px 12px;border:0;background:none;border-radius:10px;font:600 13px/1 Montserrat,Arial,sans-serif;color:#242424;cursor:pointer;text-align:left}' +
    '#elfaLang .elm button:hover,#elfaLang .elm button.on{background:#F7F0DF;color:#434B27}' +
    '#elfaLang .elm button.on:after{content:"✓";font-weight:800}';
  document.head.appendChild(css);

  function build() {
    var c = cur(), box = document.createElement('div');
    box.id = 'elfaLang';
    box.className = 'notranslate';
    box.setAttribute('translate', 'no');
    var on = LANGS.filter(function (l) { return l[0] === c; })[0];
    box.innerHTML =
      '<div class="elm" role="menu">' +
      LANGS.map(function (l) { return '<button type="button" role="menuitem" data-l="' + l[0] + '"' + (l[0] === c ? ' class="on"' : '') + '>' + l[2] + '</button>'; }).join('') +
      '</div><button type="button" class="elb" aria-label="Dil / Language / Язык"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/></svg><span>' + on[1] + '</span></button>';
    box.querySelector('.elb').onclick = function (e) { e.stopPropagation(); box.classList.toggle('open'); };
    box.querySelectorAll('.elm button').forEach(function (b) {
      b.onclick = function () { var l = b.getAttribute('data-l'); if (l === cur()) { box.classList.remove('open'); return; } choose(l); };
    });
    document.addEventListener('click', function () { box.classList.remove('open'); });
    var slot=document.getElementById('elfaLangSlot');if(slot&&slot.closest('.top-right')&&window.matchMedia('(max-width:900px)').matches){slot.style.display='none';slot=null}if(slot&&!slot.offsetParent)slot=null;(slot||document.body).appendChild(box);

    var holder = document.createElement('div');
    holder.id = 'google_translate_element';
    document.body.appendChild(holder);
  }

  window.elfaTranslateInit = function () {
    new google.translate.TranslateElement({ pageLanguage: 'az', includedLanguages: 'az,en,ru', autoDisplay: false }, 'google_translate_element');
  };

  function start() {
    build();
    if (cur() !== 'az') {
      var s = document.createElement('script');
      s.src = 'https://translate.google.com/translate_a/element.js?cb=elfaTranslateInit';
      s.async = true;
      document.body.appendChild(s);
      document.documentElement.lang = cur();
    }
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
