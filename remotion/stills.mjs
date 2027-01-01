// node stills.mjs шығару_бумасы кадр,кадр,...  : тексеру кадрлары, бір шақыруда
import {bundle} from '@remotion/bundler';import {selectComposition,renderStill,openBrowser} from '@remotion/renderer';import fs from 'fs';
const [,,out,list,scale='0.5']=process.argv;fs.mkdirSync(out,{recursive:true});
const serveUrl=await bundle({entryPoint:'src/index.tsx'});const chromiumOptions={gl:'angle'};const be=process.env.CHROME;
const o={serveUrl,chromiumOptions,browserExecutable:be,timeoutInMilliseconds:120000,chromeMode:'chrome-for-testing'};
const composition=await selectComposition({...o,id:'Reel',inputProps:{layer:process.env.LAYER??'all'}});const fr=list.split(',').map(Number);
const work=async()=>{while(fr.length){const f=fr.shift(),t=Date.now();await renderStill({...o,composition,inputProps:{layer:process.env.LAYER??'all'},frame:f,scale:+scale,imageFormat:'jpeg',jpegQuality:92,output:`${out}/${String(f).padStart(3,'0')}.jpg`,onBrowserLog:(l)=>l.type==='error'&&console.log(l.text.slice(0,400))});console.log(f,((Date.now()-t)/1000).toFixed(1)+'s')}};
await Promise.all([work(),work()]);process.exit(0);
