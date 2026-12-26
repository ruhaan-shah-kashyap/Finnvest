/* GA4 for adult-facing public pages only. Nothing loads until an adult opts in. */
(function () {
  var id = document.currentScript.dataset.ga, key = 'finnvest_analytics';
  function load() {
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag('js', new Date());
    gtag('config', id, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(s);
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[href^="/play"]');
      if (a) gtag('event', a.href.indexOf('mode=login') > -1 ? 'sign_in_click' : 'sign_up_click');
    });
  }
  var choice = null;
  try { choice = localStorage.getItem(key); } catch (e) {}
  if (navigator.globalPrivacyControl) return;
  if (choice === 'yes') return load();
  if (choice === 'no') return;
  var box = document.createElement('div');
  box.className = 'consent'; box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Analytics choice');
  box.innerHTML = '<p>If you are 18 or older, may we use Google Analytics cookies to see how this page is used?</p><button type="button" data-v="yes">I am 18+, allow</button><button type="button" data-v="no">No thanks</button>';
  box.addEventListener('click', function (e) {
    var v = e.target.dataset.v; if (!v) return;
    try { localStorage.setItem(key, v); } catch (err) {}
    box.hidden = true; if (v === 'yes') load();
  });
  document.body.appendChild(box);
})();
