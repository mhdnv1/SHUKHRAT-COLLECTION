// Add the store's real public profile/group URLs here.
let storeContacts = [
  {name:'Авито', label:'Магазин на Авито', description:'Все объявления и заказ через Авито', url:''},
  {name:'WhatsApp', label:'Группа в WhatsApp', description:'Товары, новинки и общение в группе', url:''},
  {name:'Telegram', label:'Группа в Telegram', description:'Новые поступления и подборки товаров', url:''},
  {name:'Instagram', label:'Мы в Instagram', description:'Фото, видео и образы с нашими товарами', url:''},
  {name:'Email', label:'Электронная почта', description:'Для вопросов о товарах и сотрудничестве', email:true, url:''}
];
function mountStoreContacts(){
  const root=document.querySelector('#store-socials');if(!root)return;
  storeContacts.forEach((contact,index)=>{
    let url=null;try{const parsed=new URL(contact.url);if(parsed.protocol==='https:'||(contact.email&&parsed.protocol==='mailto:'&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(parsed.pathname)))url=parsed.href}catch{}
    const element=document.createElement(url?'a':'button');element.className='store-social'+(index===0?' featured':'');
    if(url){element.href=url;if(!contact.email){element.target='_blank';element.rel='noopener noreferrer'}}
    else{element.type='button';element.setAttribute('aria-label',`${contact.label} — ${contact.email?'адрес скоро появится':'ссылка скоро появится'}`);element.onclick=()=>{document.querySelector('#contact-dialog').showModal()}}
    const title=document.createElement('strong');title.textContent=contact.label;
    const description=document.createElement('span');description.textContent=contact.description;
    const status=document.createElement('small');status.textContent=url?(contact.email?'Написать письмо ↗':'Перейти ↗'):(contact.email?'Адрес скоро появится':'Ссылка скоро появится');
    element.append(title,description,status);root.append(element);
  });
}
window.storeReady.then(data=>{if(data)storeContacts=data.contacts;mountStoreContacts()});
