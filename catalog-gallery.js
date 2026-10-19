// Independent media selection for every product, preserved through catalog filtering.
const catalogMediaSelection = new Map();
const catalogVideoObserver = 'IntersectionObserver' in window ? new IntersectionObserver(entries=>{
  entries.forEach(entry=>{if(!entry.isIntersecting)entry.target.querySelector('video')?.pause()});
},{threshold:0.15}) : null;
function mountCatalogGalleries(){
  catalogVideoObserver?.disconnect();
  document.querySelectorAll('[data-catalog-gallery]').forEach(card=>{
    const product=products.find(item=>item.id===Number(card.dataset.catalogGallery));
    const media=product.media?.length?product.media:[{type:'image',src:product.image,alt:`${product.brand} ${product.name}`}];
    let index=Math.min(catalogMediaSelection.get(product.id)||0,media.length-1);
    const viewport=document.createElement('div');viewport.className='catalog-media';
    viewport.setAttribute('role','region');viewport.setAttribute('aria-label',`Галерея ${product.brand} ${product.name}`);
    card.querySelector('.product-open').replaceWith(viewport);
    let dots, counter;
    if(media.length>1){
      card.classList.add('has-gallery');
      const controls=document.createElement('div');controls.className='catalog-media-arrows';
      const prev=document.createElement('button'),next=document.createElement('button');
      prev.textContent='‹';next.textContent='›';
      prev.setAttribute('aria-label',`${product.name}: предыдущее фото или видео`);
      next.setAttribute('aria-label',`${product.name}: следующее фото или видео`);
      prev.onclick=()=>select(index-1);next.onclick=()=>select(index+1);
      controls.append(prev,next);card.append(controls);
      dots=document.createElement('div');dots.className='catalog-media-dots';dots.setAttribute('aria-label','Выбор файла');
      media.forEach((item,i)=>{const dot=document.createElement('button');dot.setAttribute('aria-label',`${product.name}: ${item.type==='video'?'видео':'фото'} ${i+1}`);if(item.type==='video'){dot.textContent='▶';dot.className='video-dot'}dot.onclick=()=>select(i);dots.append(dot)});card.append(dots);
      counter=document.createElement('span');counter.className='catalog-media-count';counter.setAttribute('role','status');card.append(counter);
    }
    function render(){
      viewport.querySelector('video')?.pause();
      const item=media[index];
      viewport.replaceChildren();
      const element=document.createElement(item.type==='video'?'video':'img');element.src=item.src;
      if(item.type==='video'){
        element.controls=true;element.playsInline=true;element.preload='none';
        element.setAttribute('aria-label',`${product.brand} ${product.name} — видео ${index+1}`);
        if(item.poster)element.poster=item.poster;
        viewport.append(element);
        element.addEventListener('play',()=>document.querySelectorAll('#product-grid video').forEach(other=>{if(other!==element)other.pause()}));
      }else{
        element.alt=item.alt||`${product.brand} ${product.name} — фото ${index+1}`;element.loading='lazy';
        const link=document.createElement('a');link.className='product-open';link.href=`product.html?id=${product.id}`;link.setAttribute('aria-label',`Открыть ${product.brand} ${product.name}`);link.append(element);viewport.append(link);
      }
      element.addEventListener('error',()=>{const message=document.createElement('a');message.href=`product.html?id=${product.id}`;message.className='catalog-media-error';message.textContent='Файл недоступен. Открыть товар ↗';viewport.replaceChildren(message)});
      if(dots){[...dots.children].forEach((dot,i)=>dot.setAttribute('aria-pressed',i===index));counter.textContent=`${index+1} / ${media.length}${item.type==='video'?' · Видео':''}`;card.classList.toggle('showing-video',item.type==='video')}
    }
    function select(next){index=(next+media.length)%media.length;catalogMediaSelection.set(product.id,index);render()}
    if(media.length>1){
      viewport.tabIndex=0;
      viewport.addEventListener('keydown',e=>{if(e.target.tagName==='VIDEO')return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();e.stopPropagation();select(index+(e.key==='ArrowRight'?1:-1))}});
      let start=null,suppressClick=false;
      viewport.addEventListener('touchstart',e=>{start=e.target.closest('video')?null:[e.touches[0].clientX,e.touches[0].clientY];suppressClick=false},{passive:true});
      viewport.addEventListener('touchend',e=>{if(!start)return;const dx=e.changedTouches[0].clientX-start[0],dy=e.changedTouches[0].clientY-start[1];if(Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)){suppressClick=true;select(index+(dx<0?1:-1));setTimeout(()=>suppressClick=false,400)}start=null},{passive:true});
      viewport.addEventListener('click',e=>{if(suppressClick){e.preventDefault();e.stopPropagation();suppressClick=false}},true);
    }
    catalogVideoObserver?.observe(viewport);render();
  });
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)document.querySelectorAll('#product-grid video').forEach(video=>video.pause())});
