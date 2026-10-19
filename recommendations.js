(function(root){
 const norm=value=>String(value||'').toLowerCase().replace(/ё/g,'е').trim();
 const tokens=value=>norm(value).split(/[\s,;/+—–-]+/).filter(Boolean);
 const common=(a,b)=>tokens(a).some(token=>tokens(b).includes(token));
 function recommendProducts(product,items){
  const category=p=>norm(p.mainCategoryKey||p.mainCategory||p.productType);
  return items.filter(item=>String(item.id)!==String(product.id)&&category(item)===category(product))
   .map(item=>{
    const reasons=[];let score=0;
    for(const [key,label,weight,match] of [['brand','Бренд',4,(a,b)=>norm(a)&&norm(a)===norm(b)],['color','Цвет',3,common],['season','Сезон',3,common],['category','Категория',2,(a,b)=>norm(a)&&norm(a)===norm(b)],['material','Материал',1,common]]){
     if(match(product[key],item[key])){score+=weight;reasons.push(label)}
    }
    // Gender alone is too broad to establish similarity; use it to rank matches.
    if(score&&norm(product.gender)&&norm(product.gender)===norm(item.gender))score++;
    return {item,score,reasons};
   }).filter(entry=>entry.score>0).sort((a,b)=>b.score-a.score||Number(Boolean(b.item.inStock))-Number(Boolean(a.item.inStock)))
   .map(entry=>({...entry.item,similarityReasons:entry.reasons}));
 }
 root.recommendProducts=recommendProducts;
 if(typeof module!=='undefined'&&module.exports)module.exports={recommendProducts};
})(typeof window!=='undefined'?window:globalThis);
