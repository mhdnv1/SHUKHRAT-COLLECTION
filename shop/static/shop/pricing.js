(()=>{
 const start=()=>{
  const names=['purchase_cost','delivery_cost','promotion_cost','commission_percent','profit_multiplier'];
  const fields=names.map(name=>document.getElementById('id_'+name));
  const auto=document.getElementById('id_auto_price'),price=document.getElementById('id_price'),preview=document.getElementById('pricing-preview');
  if(!auto||!price||!preview||fields.some(field=>!field))return;
  const money=value=>value.toLocaleString('ru-RU',{maximumFractionDigits:2});
  function updateOldPrice(){
   const old=document.getElementById('id_old_price'),discount=document.getElementById('automatic-discount-preview');
   const current=Number(price.value.replace(',','.'));
   const enabled=document.getElementById('id_show_discount')?.checked;
   if(old)old.closest('.form-row').hidden=!enabled;
   if(!enabled){if(old)old.value='';if(discount)discount.textContent='Скидка выключена.';return}
   if(old)old.value=current>0?(Math.ceil(current*100/0.82-1e-8)/100).toFixed(2):'';
   if(discount)discount.textContent=current>0?'−18% · старая цена заполняется автоматически.':'Укажите цену для расчёта скидки.';
  }
  price.addEventListener('input',updateOldPrice);
  document.getElementById('id_show_discount')?.addEventListener('change',updateOldPrice);
  function update(){
   const values=fields.map(field=>Number(field.value.replace(',','.')));
   const [purchase,delivery,promotion,commission,multiplier]=values;
   price.readOnly=auto.checked;
   if(values.some(value=>!Number.isFinite(value)||value<0)||commission>=100){preview.textContent='Проверь расходы и комиссию: она должна быть меньше 100%.';return}
   const cost=purchase+delivery+promotion;
   const calculated=Math.max(0,Math.ceil(((cost+purchase*multiplier)/(1-commission/100))-1e-9));
   const fee=Math.round(calculated*commission)/100;
   preview.textContent=`Себестоимость: ${money(cost)} ₽ · Цена: ${money(calculated)} ₽ · Комиссия: ${money(fee)} ₽ · Чистая прибыль: ${money(calculated-fee-cost)} ₽`+(auto.checked?' · Цена применится при сохранении.':' · Авторасчёт выключен: показана рекомендуемая цена.');
   if(auto.checked)price.value=calculated.toFixed(2);
   updateOldPrice();
  }
  fields.forEach(field=>field.addEventListener('input',update));auto.addEventListener('change',update);update();
 };
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
