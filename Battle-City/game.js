(() => {
  'use strict';
  const E=globalThis.ArcadeTanks, $=id=>document.getElementById(id);
  const canvas=$('field'), ctx=canvas.getContext('2d');
  const C=E.CLASSIC,settings=$('settings'),menu=$('menu'),workshop=$('editor');
  const selectedMode=()=>document.querySelector('input[name=mode]:checked').value;
  const primary=$('primary'),coop=$('coop'),pause=$('pause'),restart=$('restart'),sound=$('sound');
  const directions=[['ArrowUp','ArrowRight','ArrowDown','ArrowLeft'],['KeyW','KeyD','KeyS','KeyA']];
  const keys=new Map(), pointers=new Map();
  const controlKeys=new Set(directions.flat().concat(['Space','KeyF']));
  let s=E.create(), view='title', enabledSound=false, audio, last=0,acc=0,serial=0;
  const pauseLabels={paused:'RESUME',playing:'PAUSE'};
  const tile=E.TILE;
  let custom=null, draft=C.stageMap(0);
  const storageKey='brickline.classic.map.v1';
  try{
    const saved=localStorage.getItem(storageKey);
    if(saved){custom=C.decode(Uint8Array.from(JSON.parse(saved)));draft=custom.slice();}
  }catch{custom=null;}
  function editGrid(){
    const names={'.':'empty',b:'brick',s:'steel',w:'water',g:'brush',i:'ice'};
    const grid=$('work-grid');grid.replaceChildren();
    for(let y=0;y<C.ROWS;y++)for(let x=0;x<E.N;x++){
      const b=document.createElement('button'), k=y*E.N+x;
      b.type='button';b.disabled=y<2||x===1||x===8||x===15;
      const display=()=>{b.dataset.tile=draft[k];b.setAttribute('aria-label',`Row ${y+1}, column ${x+1}: ${names[draft[k]]}`);};
      display();
      b.addEventListener('click',()=>{draft[k]=$('paint').value;display();});
      grid.append(b);
    }
  }
  workshop.addEventListener('toggle',()=>{if(workshop.open)editGrid();});
  $('save-map').addEventListener('click',()=>{
    const packed=C.encode(draft);custom=C.decode(packed);
    try{localStorage.setItem(storageKey,JSON.stringify([...packed]));$('editor-status').textContent='Saved a 91-byte map record in this browser.';}
    catch{$('editor-status').textContent='Custom map saved for this tab only.';}
  });
  $('clear-map').addEventListener('click',()=>{
    custom=null;draft=C.stageMap(0);
    try{localStorage.removeItem(storageKey);}catch{}
    editGrid();$('editor-status').textContent='Restored the built-in first sector.';
  });
  settings.addEventListener('change',()=>{
    $('prototype-label').hidden=selectedMode()!=='classic';
    if(view==='title'){s=E.create({mode:selectedMode(),prototype:$('prototype').checked,custom});stats();}
  });
  const rect=(x,y,w,h,color)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  const resetInputs=()=>{keys.clear();pointers.clear();};
  function selected(code){
    let order=keys.get(code)??-1;
    for(const p of pointers.values())if(p.code===code)order=Math.max(order,p.order);
    return order;
  }
  function playerInput(p){
    let dir=-1,order=-1;
    for(let i=0;i<4;i++){const k=selected(directions[p][i]);if(k>order){dir=i;order=k;}}
    return {dir,fire:selected(p?'KeyF':'Space')>=0};
  }
  function stats(){
    $('stage').textContent=String(s.stage+1).padStart(2,'0')+' / '+String(s.mode==='classic'?70:E.WAVES.length).padStart(2,'0');
    $('remaining').textContent=String(s.queued+s.tanks.filter(x=>x.type!=='player').length).padStart(2,'0');
    $('lives').textContent=s.lives.slice(0,s.players).map((l,i)=>'P'+(i+1)+' × '+l).join(' / ');
    $('score').textContent=String(s.score).padStart(6,'0');
  }
  function setView(next){
    view=next;resetInputs();acc=0;
    $('overlay').hidden=next==='playing';coop.hidden=next!=='title';pause.disabled=next!=='playing'&&next!=='paused';
    pause.textContent=pauseLabels[next]||'PAUSE';restart.disabled=next==='title';menu.disabled=next==='title';settings.hidden=next!=='title';workshop.hidden=next!=='title';
    if(next!=='title')workshop.open=false;
    const labels={
      title:['SIGNAL ACQUIRED','DEFEND THE RELAY',"Protect the relay. Pick Arcade or Classic.",'1 PLAYER'],
      paused:['TRANSMISSION HELD','PAUSED','The relay can wait.','RESUME'],
      clear:['CHECKPOINT SECURED','SECTOR CLEAR',s.mode==='classic'&&s.stage===69?'Cycle complete. Next run resets score and lives.':'The next sector is ready.',s.mode==='classic'&&s.stage===69?'RESET CYCLE':'NEXT SECTOR'],
      won:['MISSION COMPLETE','RELAY SECURE','All three sectors are clear. Score: '+s.score+'.','PLAY AGAIN'],
      lost:['SIGNAL LOST','MISSION FAILED',s.map[E.BASE[1]*E.N+E.BASE[0]]==='x'?'The relay was destroyed.':'No allied tanks remain.','TRY AGAIN']
    };
    if(labels[next]){
      [$('tag').textContent,$('banner').textContent,$('message').textContent,primary.textContent]=labels[next];
      if(next!=='title')primary.focus({preventScroll:true});
    } else canvas.focus({preventScroll:true});
    stats();
  }
  const start=p=>{s=E.create({players:p,mode:selectedMode(),prototype:$('prototype').checked,custom});setView('playing');};
  menu.addEventListener('click',()=>{s=E.create({mode:selectedMode(),custom});setView('title');primary.focus({preventScroll:true});});
  function action(){
    if(view==='title')start(1);
    else if(view==='paused')setView('playing');
    else if(view==='clear'){E.next(s);setView('playing');}
    else if(view==='won'||view==='lost')start(s.players);
  }
  primary.addEventListener('click',action);
  coop.addEventListener('click',()=>start(2));
  restart.addEventListener('click',()=>start(s.players));
  pause.addEventListener('click',()=>{if(view==='playing'||view==='paused')setView(view==='playing'?'paused':'playing');});
  function tone(kind){
    if(!enabledSound||!audio)return;
    const presets={fire:[270,95,.085],hit:[175,66,.14],base:[130,38,.34],bonus:[440,780,.15],clear:[310,620,.23]};
    const p=presets[kind];if(!p)return;
    const now=audio.currentTime, o=audio.createOscillator(),g=audio.createGain();
    o.type=kind==='base'?'triangle':'square';o.frequency.setValueAtTime(p[0],now);o.frequency.exponentialRampToValueAtTime(p[1],now+p[2]);
    g.gain.setValueAtTime(.045,now);g.gain.exponentialRampToValueAtTime(.001,now+p[2]);o.connect(g);g.connect(audio.destination);o.start(now);o.stop(now+p[2]);
  }
  sound.addEventListener('click',async()=>{
    if(enabledSound){enabledSound=false;}
    else{
      try{const Audio=globalThis.AudioContext||globalThis.webkitAudioContext;if(!Audio)return;audio??=new Audio();await audio.resume();enabledSound=true;tone('bonus');}catch{enabledSound=false;}
    }
    sound.textContent=enabledSound?'SOUND ON':'SOUND OFF';
    sound.setAttribute('aria-pressed',String(enabledSound));
  });
  document.addEventListener('keydown',e=>{
    if(e.code==='KeyP'||e.code==='Escape'){
      if(view==='playing'||view==='paused'){e.preventDefault();if(!e.repeat)pause.click();}
      return;
    }
    if(view==='playing'&&controlKeys.has(e.code)){
      // Let keyboard users activate focused interface buttons with Space.
      if(e.code==='Space'&&e.target instanceof HTMLButtonElement)return;
      e.preventDefault();if(!keys.has(e.code))keys.set(e.code,++serial);
    }
  });
  document.addEventListener('keyup',e=>keys.delete(e.code));
  window.addEventListener('blur',()=>{if(view==='playing')setView('paused');else resetInputs();});
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&view==='playing')setView('paused');});
  for(const b of document.querySelectorAll('[data-key]')){
    b.addEventListener('pointerdown',e=>{
      if(view!=='playing'||e.button!==0)return;
      e.preventDefault();b.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId,{code:b.dataset.key,order:++serial});
    });
    for(const name of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(name,e=>pointers.delete(e.pointerId));
  }
  function ground(){
    rect(0,0,E.SIZE,E.SIZE,'#11191a');
    for(let y=0;y<E.N;y++)for(let x=0;x<E.N;x++){
      const a=s.map[y*E.N+x],X=x*tile,Y=y*tile;
      rect(X,Y,tile-1,tile-1,(x+y)%2?'#171f22':'#152022');
      if(a==='b'&&s.brickCuts[y*E.N+x]){
        const cut=s.brickCuts[y*E.N+x];
        for(let q=0;q<4;q++)if(!(cut&(1<<q))){const xx=X+(q%2)*16,yy=Y+(q>>1)*16;rect(xx+1,yy+1,14,14,'#ab593f');rect(xx+1,yy+7,14,2,'#5b3430');}
      }else if(a==='b'){
        rect(X+1,Y+1,30,30,'#5b3430');
        for(let k=0;k<4;k++)for(let j=-1;j<2;j++){
          const x1=Math.max(1,j*16+(k%2)*8+1),x2=Math.min(31,j*16+(k%2)*8+15);
          if(x2>x1)rect(X+x1,Y+k*8+1,x2-x1,6,k%2?'#c67450':'#ab593f');
        }
      }else if(a==='s'){
        rect(X+1,Y+1,30,30,'#728188');rect(X+4,Y+4,24,24,'#394c56');
        rect(X+7,Y+7,18,18,'#7f9aa2');rect(X+9,Y+9,14,3,'#9fb5b5');
      }else if(a==='w'){
        rect(X+1,Y+1,30,30,'#163b4a');
        for(let j=0;j<4;j++)rect(X+2+((Math.floor(s.ticks*14)+j*8+x*3)%17),Y+5+j*7,11,2,'#31798c');
      }else if(a==='i'){
        rect(X+1,Y+1,30,30,'#577f8d');rect(X+5,Y+8,8,2,'#a8d4d7');rect(X+16,Y+23,10,2,'#a8d4d7');
      }else if(a==='B'||a==='x'){
        rect(X+1,Y+1,30,30,a==='B'?'#615e37':'#522e32');
        rect(X+4,Y+4,24,24,'#192526');
        rect(X+7,Y+13,18,7,a==='B'?'#d8e67e':'#8c5047');
        rect(X+13,Y+7,6,18,a==='B'?'#d8e67e':'#8c5047');
        rect(X+14,Y+14,4,4,'#fff1b0');
      }
    }
  }
  function tank(t){
    const friendly=t.type==='player',c=t.carrier&&Math.floor(s.ticks*9)%2?'#ffee74':friendly?['#e7ef8c','#74e0ba'][t.p]:E.TYPES[t.type].color;
    ctx.save();ctx.translate(Math.round(t.x),Math.round(t.y));ctx.rotate(t.d*Math.PI/2);
    rect(-11,-11,7,22,'#38433d');rect(4,-11,7,22,'#38433d');
    for(let y=-10;y<11;y+=5){rect(-10,y,5,2,'#7a8974');rect(5,y,5,2,'#7a8974');}
    rect(-6,-9,12,18,c);rect(-4,-6,8,11,friendly?'#718255':'#683939');rect(-2,-14,4,12,c);
    rect(-2,4,4,3,t.hp>1?'#fff':'#a5b28b');ctx.restore();
    if(t.stun>0){ctx.strokeStyle='#c4cdff';ctx.strokeRect(Math.round(t.x)-14,Math.round(t.y)-14,28,28);}
    if(t.shield>0){
      ctx.strokeStyle='#a9f7d1';ctx.globalAlpha=.55+Math.sin(s.ticks*26)*.25;
      ctx.strokeRect(Math.round(t.x)-15,Math.round(t.y)-15,30,30);ctx.globalAlpha=1;
    }
  }
  function render(){
    ground();
    for(const t of s.tanks)tank(t);
    for(let y=0;y<E.N;y++)for(let x=0;x<E.N;x++)if(s.map[y*E.N+x]==='g'){
      for(let j=0;j<9;j++){
        const X=x*tile+(j*11+x*5)%24,Y=y*tile+(j*7+y*3)%24;
        rect(X+2,Y+1,8,7,['#314f34','#446545','#5d7845'][j%3]);
      }
    }
    for(const b of s.drops){
      if(b.life<2&&Math.floor(s.ticks*8)%2)continue;
      rect(b.x-9,b.y-9,18,18,'#142529');ctx.strokeStyle='#f5ee9a';ctx.strokeRect(b.x-9,b.y-9,18,18);
      ctx.fillStyle='#f5ee9a';ctx.font='bold 12px monospace';ctx.textAlign='center';ctx.textBaseline='middle';
      ctx.fillText({upgrade:'★',shield:'S',freeze:'F',wipe:'!',fortify:'B',life:'+',pistol:'P'}[b.kind],b.x,b.y);
    }
    for(const b of s.shots)rect(Math.round(b.x)-2,Math.round(b.y)-2,5,5,b.friendly?'#fff6cc':'#ff846b');
    for(const p of s.sparks){
      const q=1-p.life/p.max;ctx.globalAlpha=1-q;ctx.strokeStyle=p.color;ctx.lineWidth=2;
      const radius=3+q*18;ctx.strokeRect(p.x-radius,p.y-radius,radius*2,radius*2);ctx.globalAlpha=1;
    }
  }
  function frame(now){
    const elapsed=last?Math.min((now-last)/1000,.1):0;last=now;
    if(view==='playing'){
      acc+=elapsed;
      while(acc>=1/120&&s.status==='playing'){
        E.step(s,1/120,[playerInput(0),playerInput(1)]);acc-=1/120;
      }
      if(s.sound.length)for(const event of s.sound.splice(0))tone(event);
      if(s.status!=='playing')setView(s.status);else stats();
    }
    render();requestAnimationFrame(frame);
  }
  setView('title');requestAnimationFrame(frame);
})();
