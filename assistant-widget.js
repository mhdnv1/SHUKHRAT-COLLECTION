(async()=>{
  const data=await window.storeReady;if(!data)return;
  const base=window.storeApiBase||'';
  let config;try{const response=await fetch(base+'/api/v1/assistant/config/');if(!response.ok)return;config=await response.json()}catch{return}
  if(!config.enabled)return;
  const launcher=document.createElement('button');launcher.className='assistant-launcher';launcher.type='button';launcher.setAttribute('aria-label','Открыть консультанта');launcher.textContent='Помощь ✦';
  const dialog=document.createElement('dialog');dialog.className='assistant-dialog';dialog.setAttribute('aria-label',config.title);
  dialog.innerHTML='<div class="assistant-header"><div><strong></strong><small></small></div><button class="assistant-close" type="button" aria-label="Закрыть чат">×</button></div><div class="assistant-log" role="log" aria-live="polite"></div><div class="assistant-suggestions"></div><form class="assistant-form"><label class="sr-only" for="assistant-question">Твой вопрос</label><input id="assistant-question" autocomplete="off" maxlength="1500" placeholder="Напиши свой вопрос…" required><button type="submit" aria-label="Отправить вопрос">↑</button></form>';
  document.body.append(launcher,dialog);
  const log=dialog.querySelector('.assistant-log'),input=dialog.querySelector('input'),form=dialog.querySelector('form');
  dialog.querySelector('strong').textContent=config.title;
  const mode=dialog.querySelector('small');mode.textContent=config.mode==='ai'?'ИИ-консультант':'База знаний';
  let visitor;try{visitor=sessionStorage.getItem('shop-chat-visitor');if(!visitor){visitor=crypto.randomUUID();sessionStorage.setItem('shop-chat-visitor',visitor)}}catch{visitor='guest_'+Math.random().toString(36).slice(2)}
  function bubble(text,customer=false){const item=document.createElement('div');item.className='assistant-bubble'+(customer?' customer':'');item.textContent=text;log.append(item);log.scrollTop=log.scrollHeight;return item}
  bubble(config.greeting);
  launcher.onclick=()=>{dialog.showModal();input.focus()};
  dialog.querySelector('.assistant-close').onclick=()=>dialog.close();dialog.addEventListener('close',()=>launcher.focus());
  for(const text of config.suggestions){const button=document.createElement('button');button.type='button';button.textContent=text;button.onclick=()=>{input.value=text;form.requestSubmit()};dialog.querySelector('.assistant-suggestions').append(button)}
  let busy=false;
  form.onsubmit=async event=>{
    event.preventDefault();if(busy||!input.value.trim())return;
    busy=true;const message=input.value.trim();input.value='';bubble(message,true);const pending=bubble('Ищу ответ…');form.querySelector('button').disabled=true;
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
    try{
      const payload={message,visitor};const productId=new URLSearchParams(location.search).get('id');if(location.pathname.endsWith('product.html')&&/^\d+$/.test(productId||''))payload.product_id=Number(productId);
      const response=await fetch(base+'/api/v1/assistant/chat/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:controller.signal});
      if(!response.ok)throw new Error(response.status===429?'Слишком много вопросов. Попробуй через минуту.':'Помощник сейчас недоступен. Попробуй позже.');
      const result=await response.json();pending.textContent=result.answer;mode.textContent=result.mode==='ai'?'ИИ-консультант':result.mode==='catalog'?'Данные каталога':'База знаний';
      if(result.products?.length){const cards=document.createElement('div');cards.className='assistant-products';for(const p of result.products){const link=document.createElement('a');link.href='product.html?id='+encodeURIComponent(p.id);link.textContent=p.name+' · '+p.sku+' ↗';cards.append(link)}pending.append(cards)}
    }catch(error){pending.textContent=error.name==='AbortError'?'Ответ занял слишком много времени. Попробуй ещё раз.':error.message}
    finally{clearTimeout(timer);busy=false;form.querySelector('button').disabled=false;log.scrollTop=log.scrollHeight}
  };
})();
