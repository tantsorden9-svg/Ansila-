// Запуск: NODE_PATH=$(npm root -g) node tools/karty_perevir.js <корінь репозиторію>  (після tools/build_book.py)
// Автотест підписів: рамки написів не перетинаються, не виходять за край і не накривають точок; ширина 390.
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();let zle=0;
for(const [th,zu] of [['dark',0],['light',0]]){const p=await b.newPage({viewport:{width:390,height:844}});await p.route(/^https?:/,r=>r.abort());
await p.goto('file://'+process.argv[2]+'/docs/index.html#dvir');await p.waitForTimeout(600);await p.evaluate(t=>document.documentElement.dataset.theme=t,th);
const r=await p.evaluate(()=>{const out=[];const poly=(e,q)=>{const m=e.getScreenCTM();return q.map(([x,y])=>[m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f])};
const sat=(A,B,g=.5)=>{for(const P of [A,B])for(let i=0;i<P.length;i++){const [x1,y1]=P[i],[x2,y2]=P[(i+1)%P.length];const l=Math.hypot(x2-x1,y2-y1)||1,nx=(y2-y1)/l,ny=(x1-x2)/l;const f=Q=>{const d=Q.map(v=>v[0]*nx+v[1]*ny);return[Math.min(...d),Math.max(...d)]};const a=f(A),c=f(B);if(a[1]-g<=c[0]||c[1]-g<=a[0])return false}return true};
document.querySelectorAll('.kzw').forEach(w=>{const s=w.querySelector('svg'),R=s.getBoundingClientRect(),n=s.getAttribute('aria-label');
const T=[...s.querySelectorAll('text')].filter(t=>t.getBoundingClientRect().width>0).map(t=>{const b=t.getBBox(),f=parseFloat(getComputedStyle(t).fontSize),y=+t.getAttribute('y');const px=f*Math.hypot(t.getScreenCTM().a,t.getScreenCTM().b);return{t:t.textContent,px,p:poly(t,[[b.x,y-f*.72],[b.x+b.width,y-f*.72],[b.x+b.width,y+f*.2],[b.x,y+f*.2]])}});
for(let i=0;i<T.length;i++){if(T[i].px<9.5)out.push(n+': дрібно '+T[i].t+' '+T[i].px.toFixed(1));for(const [x,y] of T[i].p)if(x<R.left+1||x>R.right-1||y<R.top+1||y>R.bottom-1){out.push(n+': за краєм — '+T[i].t);break}for(let j=i+1;j<T.length;j++)if(sat(T[i].p,T[j].p))out.push(n+': '+T[i].t+' × '+T[j].t)}
const Z=[...s.querySelectorAll('circle,path.romb')].filter(c=>c.getBoundingClientRect().width>0&&(c.tagName=='path'||(+c.getAttribute('r')<=12&&c.getAttribute('fill')!='transparent'&&!c.getAttribute('opacity'))));
for(const c of Z){const b=c.getBoundingClientRect(),q=.2*b.width,P=[[b.left+q,b.top+q],[b.right-q,b.top+q],[b.right-q,b.bottom-q],[b.left+q,b.bottom-q]];for(const t of T){if(/^\d+$/.test(t.t)&&t.p[0][0]>b.left-3&&t.p[1][0]<b.right+3)continue;if(sat(P,t.p,1))out.push(n+': напис на знаку — '+t.t)}}
out.push(n+': написів '+T.length+', найдрібніший '+Math.min(...T.map(t=>t.px)).toFixed(1)+' px')});return out});
console.log('== '+th);r.forEach(x=>{console.log(x);if(!/написів/.test(x))zle++});await p.close()}
console.log(zle?'ПАДІННЯ: '+zle:'ДОБРЕ: перетинів нема');await b.close();process.exit(zle?1:0)})()
