// Build a customer-editable draft. These links never send a message themselves.
function buildOrderMessage(product,selectedSize,pageURL){
  const lines=['Здравствуйте! Хочу заказать:',`${product.brand} ${product.name}`,`Артикул: ${product.sku||`SH-${String(product.id).padStart(4,'0')}`}`];
  if(selectedSize){
    let size=`Размер: ${selectedSize}${product.sizeSystem&&product.sizeSystem!=='ONE'?' '+product.sizeSystem:''}`;
    const cm=product.sizeMeasurements?.[selectedSize];
    if(cm&&(!product.productType||product.productType==='shoes'))size+=` (длина стопы ${String(cm).replace('.',',')} см)`;
    lines.push(size);
  }
  if(!product.inStock)lines.push('Подскажите, когда ожидается поступление?');
  else lines.push('Подскажите, есть в наличии?');
  // Use the canonical product URL: no fragments or incidental query parameters.
  const url=new URL(pageURL);url.search='';url.hash='';url.searchParams.set('id',product.id);
  lines.push(url.href);
  return lines.join('\n');
}
function prepareOrderURL(raw,message){
  let url;try{url=new URL(raw)}catch{return {url:'',prefilled:false,messenger:false}}
  if(!['https:','http:'].includes(url.protocol))return {url:'',prefilled:false,messenger:false};
  const host=url.hostname.toLowerCase(),path=url.pathname.replace(/\/$/,'');
  const whatsapp=['wa.me','api.whatsapp.com','web.whatsapp.com'].includes(host);
  const telegram=['t.me','telegram.me','telegram.dog'].includes(host);
  if(whatsapp){
    const direct=(host==='wa.me'&&/^\/\d{7,15}$/.test(path))||(['api.whatsapp.com','web.whatsapp.com'].includes(host)&&path==='/send'&&/^\+?\d{7,15}$/.test(url.searchParams.get('phone')||''));
    if(direct){url.protocol='https:';url.searchParams.set('text',message);return {url:url.href,prefilled:true,messenger:true}}
    return {url:url.href,prefilled:false,messenger:true};
  }
  if(telegram){
    const target=path.slice(1);
    const reserved=['joinchat','share','msg','contact','addlist','addstickers','addemoji','addtheme','proxy','socks','login','iv','s','c','m','boost','giftcode','invoice','confirmphone','setlanguage','bg'];
    const direct=(/^[A-Za-z][A-Za-z0-9_]{3,31}$/.test(target)&&!reserved.includes(target.toLowerCase()))||/^\+\d{7,15}$/.test(target);
    if(direct){url.protocol='https:';url.searchParams.delete('profile');url.searchParams.set('text',message);return {url:url.href,prefilled:true,messenger:true}}
    return {url:url.href,prefilled:false,messenger:true};
  }
  return {url:url.href,prefilled:false,messenger:false};
}
if(typeof module!=='undefined')module.exports={buildOrderMessage,prepareOrderURL};
