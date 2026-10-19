// Give the existing primary navigation app-style icons without duplicating links.
(async () => {
  await window.storeReady;
  await new Promise(resolve=>setTimeout(resolve,0));
  const paths = [
    '<path d="m3 15 5-1 2-6 3 1 1 5 7 3v3H3z"/><path d="M4 17h15"/>',
    '<path d="m8 4-5 4 3 4 2-2v10h8V10l2 2 3-4-5-4-2 2h-4z"/>',
    '<path d="M5 8h14l1 12H4z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
    '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7v1"/>'
  ];
  const nav=document.querySelector('header>nav');if(!nav)return;
  nav.classList.add('app-navigation');nav.style.setProperty('--nav-count',nav.children.length);
  nav.querySelectorAll('a').forEach((link,index)=>{
    const label=document.createElement('span');label.textContent=link.textContent;
    link.replaceChildren(label);
    link.insertAdjacentHTML('afterbegin',`<svg viewBox="0 0 24 24" aria-hidden="true">${paths[({shoes:0,clothing:1,accessories:2,other:3,about:4})[link.dataset.icon]??index]||paths[3]}</svg>`);
  });
  function updateAbout(){
    const about=nav.querySelector('a[href$="#about"]');if(!about)return;
    const isAbout=location.hash==='#about';
    if(isAbout){nav.querySelectorAll('a').forEach(link=>{link.classList.toggle('active',link===about);link.removeAttribute('aria-current')});about.setAttribute('aria-current','location')}
    else if(window.catalogState&&typeof applyCategoryBanner==='function'){
      nav.querySelectorAll('a').forEach(link=>{const active=link.dataset.category===window.catalogState.mainCategory;link.classList.toggle('active',active);if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current')});
    }
  }
  window.addEventListener('hashchange',updateAbout);window.addEventListener('popstate',updateAbout);updateAbout();
})();
