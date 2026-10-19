// Shared public API for the website and a future mobile application.
function escapeHTML(value){return String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]))}
function linesHTML(value){return escapeHTML(value).replace(/\n/g,'<br>')}
function safeStoreURL(value, mail=false){
  if(!value)return '';
  try{const url=new URL(value,location.origin);if(['http:','https:'].includes(url.protocol)||(mail&&url.protocol==='mailto:'))return url.href}catch{}
  return '';
}
window.storeReady=(async()=>{
  const local=['localhost','127.0.0.1'].includes(location.hostname);
  const base=window.STORE_API_BASE || (local&&['5500','8000'].includes(location.port)?'http://127.0.0.1:8001':'');
  window.storeApiBase=base;
  const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),7000);
  try{
    const response=await fetch(`${base}/api/v1/bootstrap/`,{signal:controller.signal});
    if(!response.ok)throw new Error(`API: ${response.status}`);
    const data=await response.json();
    // Resolve local upload/asset URLs against the API host when Live Server is used.
    const resolve=value=>value?new URL(value,base||location.origin).href:'';
    data.products.forEach(p=>{p.price=Number(p.price);p.old=p.old?Number(p.old):null;p.image=resolve(p.image);p.media.forEach(m=>{m.src=resolve(m.src);m.poster=resolve(m.poster)});p.sizes=p.sizes.map(String)});
    Object.values(data.banners).forEach(b=>b.image=resolve(b.image));
    ['logo','wordmark','favicon','about_image'].forEach(key=>data.settings[key]=resolve(data.settings[key]));
    window.storeData=data;return data;
  }catch(error){
    window.storeLoadError=error;
    return null;
  }finally{clearTimeout(timeout)}
})();
function hydrateStore(data){
  if(!data){
    products.forEach(p=>{p.discountPercent=p.old>p.price?Math.floor((p.old-p.price)*100/p.old):0;if(p.badge?.includes('%'))p.badge='' });
    // Keep the static prototype usable but make its mode explicit.
    const production=!['localhost','127.0.0.1'].includes(location.hostname);
    if(production)products.splice(0,products.length);
    const notice=document.createElement('div');notice.className='api-notice';notice.textContent=(production||location.port==='8001')?'Не удалось загрузить данные магазина. Обнови страницу или проверь запуск Django.':'Режим макета: локальный API недоступен. Изменения из админки появятся после запуска Django.';if(location.port==='8001')products.splice(0,products.length);document.body.prepend(notice);return;
  }
  products.splice(0,products.length,...data.products);
  if(typeof categoryBanners!=='undefined'){Object.keys(categoryBanners).forEach(key=>delete categoryBanners[key]);Object.assign(categoryBanners,data.banners)}
  const settings=data.settings;
  document.querySelectorAll('.benefits').forEach(root=>{root.replaceChildren();(data.benefits||[]).forEach(benefit=>{const span=document.createElement('span');span.append(document.createTextNode(benefit.icon+' '));const b=document.createElement('b');b.textContent=benefit.text;span.append(b);root.append(span)})});
  document.querySelectorAll('.brand-symbol').forEach(img=>img.src=settings.logo);
  document.querySelectorAll('.brand-wordmark img').forEach(img=>{img.src=settings.wordmark;img.alt=settings.name});
  const favicon=document.querySelector('link[rel=icon]');if(favicon)favicon.href=settings.favicon;
  const announcement=document.querySelector('.announcement');if(announcement){announcement.replaceChildren(document.createTextNode(settings.announcement+' '));const span=document.createElement('span');span.textContent=settings.announcement_note;announcement.append(span)}
  const setText=(selector,value)=>{const el=document.querySelector(selector);if(el)el.textContent=value};
  setText('footer p',settings.footer_text);setText('footer>span',`© ${settings.name}, ${new Date().getFullYear()}`);
  setText('#about .eyebrow',settings.about_eyebrow);const title=document.querySelector('#about h2');if(title)title.innerHTML=linesHTML(settings.about_title);
  setText('#about .editorial-text>p',settings.about_text);const image=document.querySelector('#about .editorial-photo img');if(image)image.src=settings.about_image;
  setText('#about .editorial-photo>span',settings.about_caption);setText('.about-socials h3',settings.social_title);setText('.about-socials p',settings.social_text);
  setText('#contacts h2',settings.contact_title);setText('#contacts p',settings.contact_text);
  document.querySelectorAll('header>nav').forEach(nav=>{
    nav.replaceChildren();data.categories.filter(c=>!c.parent).forEach(c=>{const a=document.createElement('a');a.href=`index.html?category=${encodeURIComponent(c.slug)}`;a.dataset.category=c.name;a.dataset.icon=c.icon;a.textContent=c.name;nav.append(a)});
    const about=document.createElement('a');about.href=document.querySelector('#about')?'#about':'index.html#about';about.textContent='О магазине';about.dataset.icon='about';nav.append(about);
  });
  document.querySelectorAll('.demo-note').forEach(el=>{el.hidden=!data.products.some(p=>p.isDemo)});
}
