const categoryBanners = {
  'Обувь': {key:'shoes', image:'assets/hero.jpg',alt:'Красные кроссовки на красном фоне',eyebrow:'НОВЫЙ СЕЗОН / НОВЫЙ РИТМ',title:'ТВОЙ<br>СЛЕДУЮЩИЙ<br><span>ШАГ.</span>',description:'Пары, которые хочется носить.<br>Каждый день. По-своему.',button:'Найти свою пару',footer:'ВЫБИРАЙ. НАДЕВАЙ. ДВИГАЙСЯ.',heading:'Найди свою пару',note:'Любимые силуэты.<br>Новые истории.',number:'01'},
  'Одежда': {key:'clothing',image:'assets/clothing.jpg',alt:'Подборка повседневной одежды',eyebrow:'НОВЫЙ СЕЗОН / ТВОЙ СТИЛЬ',title:'НОСИ<br>СВОЁ<br><span>НАСТРОЕНИЕ.</span>',description:'Вещи, в которых удобно быть собой.<br>Твой стиль начинается с тебя.',button:'Выбрать одежду',footer:'СОЧЕТАЙ. ПРИМЕРЯЙ. БУДЬ СОБОЙ.',heading:'Собери свой образ',note:'Простые сочетания.<br>Твой характер.',number:'02'},
  'Аксессуары': {key:'accessories',image:'assets/accessories.jpg',alt:'Рюкзак — аксессуар для повседневных маршрутов',eyebrow:'МАЛЕНЬКИЕ ДЕТАЛИ / БОЛЬШОЙ ХАРАКТЕР',title:'ВСЁ ДЕЛО<br>В <span>ДЕТАЛЯХ.</span>',description:'Те самые акценты, которые решают.<br>Добавь к образу что-то своё.',button:'Выбрать аксессуары',footer:'ДОПОЛНЯЙ. ВЫДЕЛЯЙСЯ. ВДОХНОВЛЯЙ.',heading:'Добавь свой акцент',note:'Нужные детали.<br>Каждый день.',number:'03'},
  'Другое': {key:'other',image:'assets/other.jpg',alt:'Демонстрационная подборка находок магазина',eyebrow:'НОВЫЕ НАХОДКИ / БОЛЬШЕ ВОЗМОЖНОСТЕЙ',title:'НАЙДИ<br>ЧТО-ТО<br><span>ОСОБЕННОЕ.</span>',description:'Интересные вещи за рамками привычного.<br>Заглядывай за новыми находками.',button:'Посмотреть находки',footer:'НАХОДИ. УДИВЛЯЙСЯ. ВЫБИРАЙ.',heading:'Твои новые находки',note:'Неожиданные вещи.<br>Приятные открытия.',number:'04'}
};
function applyCategoryBanner(category){
 const banner=categoryBanners[category]||Object.values(categoryBanners)[0],hero=document.querySelector('.hero');
 if(!banner)return;
 hero.style.setProperty('--category-accent',banner.accent||'#d9fb71');
 hero.dataset.theme=banner.theme||banner.key;hero.id='category-banner';
 const img=hero.querySelector('img');img.src=banner.image;img.alt=banner.alt;
 hero.querySelector('.eyebrow').textContent=banner.eyebrow;
 hero.querySelector('h1').innerHTML=window.storeData?banner.title.split('\n').map((line,i,all)=>i===all.length-1?`<span>${escapeHTML(line)}</span>`:escapeHTML(line)).join('<br>'):banner.title;
 hero.querySelector('.hero-content p').innerHTML=window.storeData?linesHTML(banner.description):banner.description;
 hero.querySelector('.button').innerHTML=`${escapeHTML(banner.button)} <span>↗</span>`;
 hero.querySelector('.hero-bottom').innerHTML=`<span>${escapeHTML(banner.footer)}</span><span>${banner.number} <i></i> ${String(Object.keys(categoryBanners).length).padStart(2,'0')}</span>`;
 document.querySelector('.title-row h2').innerHTML=`${escapeHTML(banner.heading)}<span>↘</span>`;
 document.querySelector('.catalog-note').innerHTML=window.storeData?linesHTML(banner.note):banner.note;
 document.querySelectorAll('header [data-category]').forEach(link=>{const active=link.dataset.category===category;link.classList.toggle('active',active);if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current')});
 const jumps=document.querySelector('.category-jumps');
 if(window.storeData){jumps.replaceChildren();window.storeData.sections.filter(s=>s.mainCategory===category).forEach(section=>{const link=document.createElement('a');link.href='#'+section.id;link.textContent=section.title;jumps.append(link)});jumps.hidden=!jumps.children.length}else jumps.hidden=category!=='Обувь';
 document.querySelector('#filters').hidden=true;document.querySelector('#filter-toggle').setAttribute('aria-expanded','false');document.querySelector('#filter-toggle').hidden=false;
 document.title=`${window.storeData?.settings.name||"SHUKHRAT COLLECTION"} — ${category}`;
 document.querySelector('#empty').innerHTML=category==='Обувь'?'Пока ничего не найдено.<br><small>Попробуй изменить поиск или фильтры.</small>':`${category==='Одежда'?'Скоро здесь появится одежда':category==='Аксессуары'?'Скоро здесь появятся аксессуары':'Скоро здесь появятся новые находки'}.<br><small>Раздел готов — добавим товары в новую подборку.</small>`;
}
