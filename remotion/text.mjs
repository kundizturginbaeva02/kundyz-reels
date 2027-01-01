// node text.mjs бума : әр жазу жолын бөлек мөлдір суретке салады
import {bundle} from '@remotion/bundler';import {selectComposition,renderStill} from '@remotion/renderer';import fs from 'fs';
const out=process.argv[2];fs.mkdirSync(out,{recursive:true});const o={serveUrl:await bundle({entryPoint:'src/index.tsx'}),chromiumOptions:{gl:'angle'},browserExecutable:process.env.CHROME,timeoutInMilliseconds:120000,chromeMode:'chrome-for-testing'};
const from=+(process.argv[3]??0);const L=[2,2,1,1,2,2,2,2,2];for(let i=from;i<L.length;i++)for(let j=0;j<L[i];j++){const inputProps={layer:'text',only:[i,j]};const composition=await selectComposition({...o,id:'Reel',inputProps});await renderStill({...o,composition,inputProps,frame:0,imageFormat:'png',output:`${out}/${i}_${j}.png`})}
console.log('BITTI');process.exit(0);
