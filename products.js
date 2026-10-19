const products = [
{id:1,brand:'Nike',name:'Air Force 1 ’07',category:'Кроссовки',section:'Мужские кроссовки',price:12990,old:15990,image:'assets/shoe3.jpg',sizes:[38,39,40,41,42,43,44],badge:'БЕСТСЕЛЛЕР',color:'Белый',gender:'Мужской',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:2,brand:'Nike',name:'Air Max — Sand',category:'Кроссовки',section:'Мужские кроссовки',price:14990,image:'assets/shoe1.jpg',sizes:[40,41,42,43],badge:'НОВИНКА',color:'Коричневый',gender:'Мужской',season:'Демисезон',inStock:true,condition:'Новый'},
{id:3,brand:'Nike',name:'Everyday Essential',category:'Кроссовки',section:'Женские кроссовки',price:11990,image:'assets/shoe2.jpg',sizes:[38,39,40,41,42],badge:'НОВИНКА',color:'Белый / оранжевый',gender:'Женский',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:4,brand:'adidas',name:'Classic Court',category:'Кеды',section:'Кеды',price:9990,old:12990,image:'assets/shoe4.jpg',sizes:[40,41,42,43,44],badge:'−23%',color:'Серый / белый',gender:'Унисекс',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:5,brand:'Nike',name:'Air Max — Urban',category:'Кроссовки',section:'Мужские кроссовки',price:13990,image:'assets/shoe2.jpg',sizes:[40,41,42,43,44],badge:'НОВИНКА',color:'Белый / оранжевый',gender:'Мужской',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:6,brand:'Nike',name:'Everyday — White',category:'Кроссовки',section:'Мужские кроссовки',price:10990,image:'assets/shoe3.jpg',sizes:[40,41,42,43],badge:'БАЗОВАЯ ПАРА',color:'Белый',gender:'Мужской',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:7,brand:'Nike',name:'Air Max — Daily',category:'Кроссовки',section:'Мужские кроссовки',price:15990,image:'assets/shoe1.jpg',sizes:[41,42,43,44],badge:'НОВИНКА',color:'Коричневый',gender:'Мужской',season:'Демисезон',inStock:false,condition:'Новый'},
{id:8,brand:'Nike',name:'Air Force — White',category:'Кроссовки',section:'Женские кроссовки',price:12990,image:'assets/shoe3.jpg',sizes:[36,37,38,39,40],badge:'БЕСТСЕЛЛЕР',color:'Белый',gender:'Женский',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:9,brand:'Nike',name:'Air Max — Soft Sand',category:'Кроссовки',section:'Женские кроссовки',price:14490,image:'assets/shoe1.jpg',sizes:[36,37,38,39],badge:'НОВИНКА',color:'Коричневый',gender:'Женский',season:'Демисезон',inStock:true,condition:'Новый'},
{id:10,brand:'Nike',name:'Everyday — Light',category:'Кроссовки',section:'Женские кроссовки',price:11490,image:'assets/shoe2.jpg',sizes:[36,37,38,39,40],badge:'БАЗОВАЯ ПАРА',color:'Белый / оранжевый',gender:'Женский',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:11,brand:'Nike',name:'City — White',category:'Кроссовки',section:'Женские кроссовки',price:13490,image:'assets/shoe3.jpg',sizes:[37,38,39,40],badge:'НОВИНКА',color:'Белый',gender:'Женский',season:'Лето / демисезон',inStock:true,condition:'Новый'},
{id:12,brand:'adidas',name:'Court — Everyday',category:'Кеды',section:'Кеды',price:9490,image:'assets/shoe4.jpg',sizes:[38,39,40,41,42],badge:'НОВИНКА',color:'Серый / белый',gender:'Унисекс',season:'Лето / демисезон',inStock:true,condition:'Б/у'},
{id:13,brand:'adidas',name:'Court — Weekend',category:'Кеды',section:'Кеды',price:10490,image:'assets/shoe4.jpg',sizes:[39,40,41,42,43],badge:'БАЗОВАЯ ПАРА',color:'Серый / белый',gender:'Унисекс',season:'Лето / демисезон',inStock:false,condition:'Новый'}
];

// Each product accepts any number of media entries, including local videos:
// media: [{type:'image', src:'assets/front.jpg', alt:'Вид спереди'},
//         {type:'video', src:'assets/review.mp4', poster:'assets/front.jpg'}]
products[0].media = [
  {type:'image', src:'assets/shoe3.jpg', alt:'Демонстрационное фото 1'},
  {type:'image', src:'assets/shoe2.jpg', alt:'Демонстрационное фото 2 — пример галереи'},
  {type:'image', src:'assets/shoe1.jpg', alt:'Демонстрационное фото 3 — пример галереи'}
];
// Demonstration values: replace with verified measurements for each model.
// Measurements are FOOT LENGTH, not insole length.
products.forEach(product => {
  product.fit = product.id === 2 ? 'Маломерит' : product.id === 4 ? 'Большемерит' : 'Соответствует размеру';
  product.sizeMeasurements = Object.fromEntries(product.sizes.map(size => [size, ({36:23,37:23.5,38:24,39:24.5,40:25,41:26,42:26.5,43:27.5,44:28})[size]]));
});
