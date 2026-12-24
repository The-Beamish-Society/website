const { chromium }=require('playwright-core');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true, args:['--disable-gpu']});
 try{
 for(const mode of ["before","after"]){
 const page=await browser.newPage({reducedMotion:'reduce'});
 page.on("requestfailed",r=>console.log(r.url().slice(0,65),r.failure()));
 await page.goto('file://'+process.cwd()+'/'+(mode==='before'?'before.html':'after.html'));
 for(const width of (mode==='before'?[1280,390]:[1280,390,320,375,680,681,768,851,920,1024,1440])){
 await page.setViewportSize({width,height:width<681?844:900});
 await page.evaluate(()=>document.fonts.ready);
 console.log(width,await page.evaluate(()=>{
 const $=s=>document.querySelector(s).getBoundingClientRect(), c=$('.scroll-cue');
 return [document.fonts.check('24px "Pinyon Script"'),document.fonts.check('24px "Cormorant Garamond"'), Math.round(c.x+c.width/2),Math.round($('header').height),Math.round($('nav').height),...[...document.querySelectorAll('.principle h3')].map(el=>el.offsetHeight),...[...document.querySelectorAll('h1,h2,h3,nav,p,.entry,.status')].filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>e.className)]
 }));
 if([1280,390].includes(width))await page.screenshot({path:mode+'-'+width+'.png',fullPage:true});
 }
 }}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
