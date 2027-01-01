// node frames.mjs шығару_бумасы басы соңы : кадрларды салады, барын қайта салмайды
import {bundle} from '@remotion/bundler';import {selectComposition,renderStill,openBrowser} from '@remotion/renderer';import fs from 'fs';
const [,,out,a,b]=process.argv;fs.mkdirSync(out,{recursive:true});const o={serveUrl:await bundle({entryPoint:'src/index.tsx'}),chromiumOptions:{gl:'angle'},browserExecutable:process.env.CHROME,timeoutInMilliseconds:180000,chromeMode:'chrome-for-testing'};
const composition=await selectComposition({...o,id:'Reel'}),q=[];for(let f=+a;f<=+b;f++)if(!fs.existsSync(`${out}/${String(f).padStart(3,'0')}.jpg`))q.push(f);
const t=Date.now();let n=0;const work=async()=>{const br=await openBrowser('chrome',{...o});while(q.length){const f=q.shift(),p=`${out}/${String(f).padStart(3,'0')}`;await renderStill({...o,puppeteerInstance:br,composition,frame:f,imageFormat:'jpeg',jpegQuality:96,output:p+'.part.jpg'});fs.renameSync(p+'.part.jpg',p+'.jpg');if(++n%20===0)console.log('KADR',n,((Date.now()-t)/1000|0)+'s')}};
await Promise.all([work(),work(),work()]);console.log('BITTI',n);process.exit(0);
