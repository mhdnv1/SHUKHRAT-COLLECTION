function mountGallery(product) {
  const root = document.querySelector('#media-gallery');
  const original = (product.media?.length ? product.media : [{type:'image',src:product.image,alt:`${product.brand} ${product.name}`}]).map(item=>({...item}));
  let media = [...original], index = 0, touchStart = null;
  const urls = new Set();
  root.innerHTML = `<div class="gallery-main" id="gallery-stage" tabindex="0" role="region" aria-label="Фотографии и видео товара"><div id="gallery-content"></div><div class="badge-stack"><span class="badge new">${escapeHTML(product.badge)}</span>${product.discountPercent?`<span class="badge discount">−${product.discountPercent}%</span>`:''}</div><button class="gallery-prev" aria-label="Предыдущее фото или видео">←</button><button class="gallery-next" aria-label="Следующее фото или видео">→</button><button id="zoom" aria-label="Открыть крупным планом">↗</button></div><p class="photo-caption"><span id="media-counter" role="status"></span><span>Демонстрационные материалы</span></p><div class="gallery-thumbnails" aria-label="Выбор фото или видео"></div><details class="media-preview-tools"><summary>Примерить свои фото и видео</summary><p>Выбери несколько файлов сразу. Они появятся только в твоём браузере до обновления страницы.</p><label class="media-upload">+ Добавить фото и видео<input id="media-files" type="file" accept="image/*,video/*" multiple></label><button id="media-reset" hidden>Убрать добавленные файлы</button><p>В постоянный каталог файлы пока не сохраняются — загрузка через админку появится с Django.</p></details>`;
  const dialog = document.createElement('dialog');
  dialog.id = 'gallery-dialog';
  dialog.innerHTML = '<button class="close" aria-label="Закрыть просмотр">×</button><div class="expanded-media"></div><div class="expanded-controls"><button aria-label="Предыдущий файл">←</button><span role="status"></span><button aria-label="Следующий файл">→</button></div>';
  document.body.append(dialog);
  function stop(container){container.querySelectorAll('video').forEach(video=>video.pause())}
  function content(item, container){
    const element = document.createElement(item.type==='video'?'video':'img');
    element.src=item.src;
    if(item.type==='video'){element.controls=true;element.playsInline=true;element.preload='metadata';if(item.poster)element.poster=item.poster}
    else element.alt=item.alt||`${product.brand} ${product.name} — фото ${index+1}`;
    element.addEventListener('error',()=>{container.replaceChildren();const error=document.createElement('p');error.className='media-error';error.textContent='Не удалось открыть файл. Попробуй другое фото или видео.';container.append(error)});
    container.replaceChildren(element);
  }
  function render(){
    stop(root);stop(dialog);
    content(media[index], root.querySelector('#gallery-content'));
    const caption=`${String(index+1).padStart(2,'0')} / ${String(media.length).padStart(2,'0')} · ${media[index].type==='video'?'Видео':'Фото'}`;
    root.querySelector('#media-counter').textContent=caption;
    const thumbs=root.querySelector('.gallery-thumbnails');thumbs.replaceChildren();
    media.forEach((item,i)=>{const button=document.createElement('button');button.className='gallery-thumb';button.setAttribute('aria-label',`${item.type==='video'?'Видео':'Фото'} ${i+1}`);button.setAttribute('aria-pressed',i===index);if(item.type==='image'||item.poster){const img=document.createElement('img');img.src=item.type==='image'?item.src:item.poster;img.alt='';button.append(img)}if(item.type==='video'){const mark=document.createElement('span');mark.textContent='▶ Видео';button.append(mark)}button.onclick=()=>select(i);thumbs.append(button)});
    root.querySelectorAll('.gallery-prev,.gallery-next').forEach(b=>b.hidden=media.length<2);
    if(dialog.open){content(media[index],dialog.querySelector('.expanded-media'));dialog.querySelector('.expanded-controls span').textContent=caption}
    dialog.querySelectorAll('.expanded-controls button').forEach(b=>b.disabled=media.length<2);
    root.querySelector('#media-reset').hidden=urls.size===0;
  }
  function select(next){index=(next+media.length)%media.length;render()}
  root.querySelector('.gallery-prev').onclick=()=>select(index-1);
  root.querySelector('.gallery-next').onclick=()=>select(index+1);
  root.querySelector('#zoom').onclick=()=>{stop(root);dialog.showModal();content(media[index],dialog.querySelector('.expanded-media'));dialog.querySelector('.expanded-controls span').textContent=`${index+1} / ${media.length}`};
  dialog.querySelector('.close').onclick=()=>dialog.close();
  dialog.addEventListener('close',()=>stop(dialog));
  dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()}});
  const controls=dialog.querySelectorAll('.expanded-controls button');controls[0].onclick=()=>select(index-1);controls[1].onclick=()=>select(index+1);
  function keys(e){if(e.target.tagName==='VIDEO')return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();select(index+(e.key==='ArrowLeft'?-1:1))}}
  root.querySelector('#gallery-stage').addEventListener('keydown',keys);dialog.addEventListener('keydown',keys);
  const stage=root.querySelector('#gallery-stage');
  stage.addEventListener('touchstart',e=>{touchStart=e.target.closest('video,button')?null:[e.touches[0].clientX,e.touches[0].clientY]},{passive:true});
  stage.addEventListener('touchend',e=>{if(!touchStart)return;const dx=e.changedTouches[0].clientX-touchStart[0],dy=e.changedTouches[0].clientY-touchStart[1];if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy))select(index+(dx<0?1:-1));touchStart=null},{passive:true});
  root.querySelector('#media-files').onchange=e=>{
    let rejected=0;
    for(const file of e.target.files){if(!file.type.startsWith('image/')&&!file.type.startsWith('video/')){rejected++;continue}const src=URL.createObjectURL(file);urls.add(src);media.push({type:file.type.startsWith('video/')?'video':'image',src,alt:file.name})}
    if(media.length>original.length)index=media.length-1;
    render();e.target.value='';if(rejected)toast('Некоторые файлы пропущены: выбери фото или видео');
  };
  root.querySelector('#media-reset').onclick=()=>{stop(root);stop(dialog);urls.forEach(url=>URL.revokeObjectURL(url));urls.clear();media=[...original];index=0;render()};
  window.addEventListener('pagehide',event=>{if(!event.persisted)urls.forEach(url=>URL.revokeObjectURL(url))});
  const caption=root.querySelector('.photo-caption>span:last-child');
  caption.textContent=(product.isDemo??!window.storeData)?'Демонстрационные материалы':'Фото и видео товара';
  if(window.storeData)root.querySelector('.media-preview-tools').hidden=true;
  render();
}
