(()=>{
  const start=async()=>{
    const category=document.querySelector('#id_category');if(!category)return;
    let profiles;try{const response=await fetch('/admin/shop/product/category-profiles/');if(!response.ok)return;profiles=await response.json()}catch{return}
    const clothing=['chest_cm','waist_cm','hips_cm','length_cm','sleeve_cm'];
    const toggle=(field,visible)=>{document.querySelectorAll('.field-'+field+', .column-'+field).forEach(node=>node.hidden=!visible)};
    let previous=null;
    function update(changed=false){
      const type=profiles[category.value]||'other';
      toggle('fit',type==='shoes');toggle('material',true);toggle('composition',type==='clothing');toggle('dimensions',type==='accessories'||type==='other');toggle('measurements_verified',type==='shoes'||type==='clothing');
      toggle('foot_length_cm',type==='shoes');clothing.forEach(field=>toggle(field,type==='clothing'));
      const system=document.querySelector('#id_size_system');
      if(changed&&previous!==type&&system)system.value=type==='shoes'?'EU':type==='clothing'?'INT':'ONE';
      previous=type;
    }
    update();category.addEventListener('change',()=>update(true));
    if(window.django?.jQuery)django.jQuery(category).on('change',()=>update(true));
    document.addEventListener('formset:added',()=>update());
    new MutationObserver(()=>update()).observe(document.querySelector('#variants-group')||category,{childList:true,subtree:true});
  };
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
