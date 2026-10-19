const {test}=require('node:test');const assert=require('node:assert/strict');
const {recommendProducts}=require('../recommendations.js');
const base={id:1,mainCategoryKey:'shoes',brand:'Nike',category:'Кроссовки',color:'Белый',season:'Лето',gender:'Унисекс'};
test('All matching products are retained, strongest matches first',()=>{
 const items=Array.from({length:8},(_,i)=>({...base,id:i+2,brand:'Other',category:'Кеды',color:'Чёрный',season:'Лето'}));
 items.push({...base,id:99});
 const result=recommendProducts(base,[base,...items,{...base,id:100,mainCategoryKey:'clothing'}]);
 assert.equal(result.length,9);assert.equal(result[0].id,99);assert.ok(!result.some(p=>p.id===1||p.id===100));
});
test('Empty values and gender alone never recommend unrelated products',()=>{
 assert.equal(recommendProducts({id:1,mainCategoryKey:'other',gender:'Унисекс'},[{id:2,mainCategoryKey:'other',gender:'Унисекс'}]).length,0);
});
test('Colour and season compare normalized individual values',()=>{
 const result=recommendProducts(base,[{id:2,mainCategoryKey:'shoes',color:'Белый / чёрный',season:'Весна, лето'}]);
 assert.deepEqual(result[0].similarityReasons,['Цвет','Сезон']);
});
