// H + S exchange places, resolve into the brand symbol, then reveal the name.
(async () => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const data=await window.storeReady;
  const settings=data?.settings;
  if(settings?.intro_enabled===false)return;
  if(settings?.intro_once){try{if(sessionStorage.getItem('shukhrat-welcomed'))return;sessionStorage.setItem('shukhrat-welcomed','1')}catch{}}
  const overlay = document.createElement('div');
  overlay.className = 'brand-intro intro-swap';
  overlay.setAttribute('aria-hidden', 'true');
  overlay.innerHTML = '<div class="brand-intro-content"><div class="intro-mark"><div class="intro-letters"><span class="intro-letter intro-s">S</span><span class="intro-letter intro-h">H</span></div><img class="intro-bag" src="assets/brand/sh-bag-symbol.png" alt="" width="150" height="150"></div><div class="intro-name">SHUKHRAT</div><div class="intro-collection">COLLECTION</div><div class="intro-line"></div></div>';
  if(settings){overlay.querySelector('.intro-bag').src=settings.logo;overlay.querySelector('.intro-name').textContent=settings.name.replace(/\s+COLLECTION$/i,'');overlay.querySelector('.intro-collection').textContent=/COLLECTION$/i.test(settings.name)?'COLLECTION':'';}
  document.body.append(overlay);
  let finished = false;
  let exitTimer;
  function finish() {
    if (finished) return;
    finished = true;
    clearTimeout(exitTimer);
    overlay.classList.add('leaving');
    document.removeEventListener('keydown', finish);
    document.removeEventListener('visibilitychange', onVisibility);
    setTimeout(() => overlay.remove(), 500);
  }
  function onVisibility() { if (document.hidden) finish(); }
  // Bound duration regardless of image loading or animation events.
  exitTimer = setTimeout(finish, 2650);
  overlay.addEventListener('click', finish);
  document.addEventListener('keydown', finish);
  document.addEventListener('visibilitychange', onVisibility);
})();
