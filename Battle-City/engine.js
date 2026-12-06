/* Original arcade game engine. Plain script for offline file:// support. */
(function (root) {
  'use strict';
  const C = typeof module!=='undefined'&&module.exports ? require('./classic.js') : root.BricklineClassic;
  const TILE = 32, N = 17, SIZE = N * TILE, R = 11;
  const DIR = [[0,-1],[1,0],[0,1],[-1,0]];
  const BASE = [8,15], SPAWNS = [[1,1],[8,1],[15,1]];
  const PLAYER = [[5,15],[11,15]];
  const WAVES = [10,14,18];
  const TYPES = {
    scout: {speed:112,hp:1,color:'#fd9361',score:100},
    patrol: {speed:78,hp:1,color:'#ea5e56',score:150},
    heavy: {speed:62,hp:2,color:'#bc82f0',score:300},
    armor: {speed:53,hp:4,color:'#9ab3ff',score:400}
  };
  const center = v => (v + .5) * TILE;
  const index = (x,y) => y*N+x;
  const touches = (x,y,r,o) => Math.abs(x-o.x)<r+(o.r??R) && Math.abs(y-o.y)<r+(o.r??R);
  function makeMap(stage) {
    const map = Array(N*N).fill('.');
    const h = (x,y,s) => [...s].forEach((v,i) => {if(v!=='.') map[index(x+i,y)]=v;});
    const v = (x,y,s) => [...s].forEach((a,i) => {if(a!=='.') map[index(x,y+i)]=a;});
    if(stage===0){
      h(2,3,'bb.bbb.bbb.bb');h(2,7,'ss.bbb.bbb.ss');h(2,11,'bb.gg.bb.gg.bb');
      v(3,4,'bb..b');v(13,4,'bb..b');h(6,9,'bwwwb');
      h(4,13,'bss...ssb');h(7,14,'bbb');h(7,15,'b.b');h(7,16,'b.b');
    }else if(stage===1){
      h(2,3,'gg.bb.bb.bb.gg');h(3,6,'wb.bsssb.bw');h(2,10,'ww.bb.bb.bb.ww');
      v(2,4,'gbgb');v(14,4,'gbgb');h(6,8,'ggbgg');h(3,12,'bssb.gb.bssb');
      h(7,14,'bbb');h(7,15,'b.b');h(7,16,'b.b');
    }else{
      h(2,3,'sb.bb.bb.bb.bs');h(2,6,'wwb.gg.gg.bww');h(3,9,'bsb.bbb.bsb');
      v(2,8,'bggb');v(14,8,'bggb');h(4,12,'bsb...bsb');
      h(7,14,'bbb');h(7,15,'b.b');h(7,16,'b.b');
    }
    map[index(...BASE)]='B';
    return map;
  }
  function create({players=1, random=Math.random, mode='arcade', prototype=false, custom=null}={}) {
    return loadStage({players:players===2?2:1,random,mode:mode==='classic'?'classic':'arcade',prototype,custom:custom&&C.encode(custom),stage:0,score:0,ticks:0,lives:[3,3],sound:[]});
  }
  function loadStage(s) {
    const classic=s.mode==='classic', rules=C.stageRules(s.stage,s.players);
    Object.assign(s,{
      map:classic?(s.custom&&s.stage===0?C.decode(s.custom):C.stageMap(rules.layout)):makeMap(s.stage),rules,brickCuts:{},fortify:0,fortifyBackup:null,aiTime:0,aiPulse:false,tanks:[],shots:[],sparks:[],drops:[],rejoins:[],
      queued:classic?20:WAVES[s.stage],spawnTimer:0.7,spawnIndex:0,kills:0,freeze:0,status:'playing',
      nextId:1
    });
    for(let p=0;p<s.players;p++) if(s.lives[p]>0) addPlayer(s,p);
    return s;
  }
  function addPlayer(s,p){
    const [x,y] = PLAYER[p].map(center);
    s.tanks.push({id:s.nextId++,x,y,d:0,p,type:'player',cool:0,shield:2,level:0});
  }
  function blocked(s,t,x,y){
    if(x-R<0||y-R<0||x+R>=SIZE||y+R>=SIZE) return true;
    for(let yy=Math.floor((y-R)/TILE); yy<=Math.floor((y+R-.001)/TILE); yy++){
      for(let xx=Math.floor((x-R)/TILE); xx<=Math.floor((x+R-.001)/TILE); xx++){
        if('bswB'.includes(s.map[index(xx,yy)]))return true;
      }
    }
    return s.tanks.some(o=>o!==t&&!o.dead&&touches(x,y,R,o));
  }
  function move(s,t,d,speed,dt){
    t.d=d;
    const [dx,dy]=DIR[d], travel=speed*dt;
    const x=t.x+dx*travel, y=t.y+dy*travel;
    if(!blocked(s,t,x,y)){t.x=x;t.y=y;return true;}
    // A little lane alignment makes corners forgiving without moving diagonally.
    const ax=dx ? t.x : center(Math.floor(t.x/TILE));
    const ay=dy ? t.y : center(Math.floor(t.y/TILE));
    if(Math.abs(ax-t.x)+Math.abs(ay-t.y)<=8&&!blocked(s,t,ax,ay)&&
       !blocked(s,t,ax+dx*travel,ay+dy*travel)){
      t.x=ax+dx*travel;t.y=ay+dy*travel;return true;
    }
    return false;
  }
  function fire(s,t){
    if(t.cool>0)return;
    const [dx,dy]=DIR[t.d], friendly=t.type==='player';
    const classic=s.mode==='classic';
    t.cool=friendly ? .32-(classic?.055:.075)*t.level : classic?.45:.95+s.random()*1.25;
    s.shots.push({owner:t.id,x:t.x+dx*14,y:t.y+dy*14,dx,dy,friendly,power:classic?t.level>=3:!!t.level,speed:friendly?315+(classic?t.level*35:0):210*(classic?s.rules.shot:1)});
    if(friendly)s.sound.push('fire');
  }
  function spawn(s){
    if(!s.queued||s.tanks.filter(t=>t.type!=='player').length>=4)return false;
    for(let i=0;i<SPAWNS.length;i++){
      const [x,y]=SPAWNS[(s.spawnIndex+i)%SPAWNS.length].map(center);
      if(s.tanks.some(t=>touches(x,y,R,t)))continue;
      const classic=s.mode==='classic', ordinal=s.spawnIndex+1;
      const type=classic?['patrol','scout','heavy','armor'][(s.spawnIndex+s.stage)%4]:(s.spawnIndex+s.stage)%5===4?'heavy':s.spawnIndex%3===0?'scout':'patrol';
      s.tanks.push({id:s.nextId++,x,y,d:2,type,hp:TYPES[type].hp,turn:.25+s.random(),cool:.55+s.random(),shield:0,ordinal,carrier:classic&&C.carrier(ordinal),behavior:classic?C.pickState(s.random,s.stage):null});
      s.queued--;s.spawnIndex++;return true;
    }
    return false;
  }
  function spark(s,x,y,color){
    s.sparks.push({x,y,color,life:.28,max:.28});
  }
  function drop(s,t,kind){
    const x=center(Math.floor(t.x/TILE)),y=center(Math.floor(t.y/TILE));
    s.drops.push({x,y,r:9,life:s.mode==='classic'?18:10,kind});
  }
  function defeat(s,t,rollItem=true){
    t.dead=true;s.score+=TYPES[t.type].score;s.kills++;
    if(s.mode==='classic'){
      if(t.carrier&&rollItem)drop(s,t,C.pickup(s.random,s.prototype));
    }else if(s.kills%3===0){
      const kinds=['upgrade','shield','freeze'];
      s.drops.push({x:t.x,y:t.y,r:9,life:10,kind:kinds[(s.kills/3+s.stage-1)%3]});
    }
  }
  function hit(s,t,shot){
    if(t.type==='player'&&shot.friendly){
      if(s.mode==='classic'&&t.shield<=0){t.stun=2;t.slide=0;s.sound.push('hit');}
      return;
    }
    if(t.shield>0)return;
    spark(s,t.x,t.y,'#fff0a0');
    s.sound.push('hit');
    if(t.type==='player'){
      t.dead=true;
      if(--s.lives[t.p]>0)s.rejoins.push({p:t.p,time:1.05});
      if(!s.lives.slice(0,s.players).some(Boolean))s.status='lost';
    }else if(--t.hp<=0){
      defeat(s,t);
    }
  }
  function advanceShots(s,dt){
    for(const b of s.shots){
      // Sample every few pixels, including the muzzle, so narrow hits never tunnel.
      const count=Math.ceil(b.speed*dt/3);
      for(let i=0;i<=count&&!b.dead;i++){
        if(i>0){b.x+=b.dx*b.speed*dt/count;b.y+=b.dy*b.speed*dt/count;}
        if(b.x<0||b.y<0||b.x>=SIZE||b.y>=SIZE){b.dead=true;break;}
        const k=index(Math.floor(b.x/TILE),Math.floor(b.y/TILE)),a=s.map[k];
        let solid=a==='b'||a==='s'||a==='B';
        if(a==='b'&&s.mode==='classic'){
          const q=(b.x%TILE>=TILE/2?1:0)+(b.y%TILE>=TILE/2?2:0), bit=1<<q;
          const old=s.brickCuts[k]??0;solid=!(old&bit);
          if(solid){s.brickCuts[k]=old|bit;if(s.brickCuts[k]===15){s.map[k]='.';delete s.brickCuts[k];}}
        }
        if(solid){
          if((a==='b'&&s.mode!=='classic')||(a==='s'&&b.power))s.map[k]='.';
          if(a==='B'){s.map[k]='x';s.status='lost';s.sound.push('base');}
          spark(s,b.x,b.y,a==='s'?'#b3c3cf':'#ffb56d');b.dead=true;break;
        }
        const opposing=s.shots.find(o=>o!==b&&!o.dead&&o.friendly!==b.friendly&&touches(b.x,b.y,3,{x:o.x,y:o.y,r:3}));
        if(opposing){opposing.dead=b.dead=true;spark(s,b.x,b.y,'#f9f8cc');break;}
        const t=s.tanks.find(o=>!o.dead&&((o.type==='player')!==b.friendly||(s.mode==='classic'&&b.friendly&&o.type==='player'&&o.id!==b.owner))&&touches(b.x,b.y,2,o));
        if(t){hit(s,t,b);b.dead=true;}
      }
      if(s.status!=='playing')break;
    }
    s.shots=s.shots.filter(b=>!b.dead);
  }
  function steerClassic(s,t,dt){
    const speed=TYPES[t.type].speed*s.rules.speed;
    let moved=move(s,t,t.d,speed,dt);
    if(!s.aiPulse)return;
    const gx=Math.floor(t.x/TILE),gy=Math.floor(t.y/TILE),key=index(gx,gy);
    const atCenter=Math.abs(t.x-center(gx))<3&&Math.abs(t.y-center(gy))<3;
    const open=d=>!blocked(s,t,t.x+DIR[d][0]*4,t.y+DIR[d][1]*4);
    const sideA=(t.d+1)%4,sideB=(t.d+3)%4;
    if(!moved){
      if(C.roll(s.random,4))t.d=(t.d+2)%4;
      else if(C.roll(s.random,4))t.d=[sideA,sideB].find(open)??t.d;
    }else if(atCenter&&t.lastCross!==key&&(open(sideA)||open(sideB))){
      t.lastCross=key;
      if(C.roll(s.random,16)){
        t.behavior=C.pickState(s.random,s.stage);
        const player=s.tanks.find(o=>o.type==='player'&&!o.dead);
        const target=t.behavior==='base'?{x:center(BASE[0]),y:center(BASE[1])}:t.behavior==='chase'?player:null;
        if(target){
          const x=target.x-t.x,y=target.y-t.y, xd=x>=0?1:3,yd=y>=0?2:0;
          t.d=(Math.abs(x)>Math.abs(y)?[xd,yd]:[yd,xd]).find(open)??t.d;
        }else t.d=(s.random()<.5?[sideA,sideB]:[sideB,sideA]).find(open)??t.d;
      }
    }
    if(C.roll(s.random,32))fire(s,t);
  }
  function bonus(s,player,b){
    if(b.kind==='upgrade')player.level=Math.min(s.mode==='classic'?3:2,player.level+1);
    if(b.kind==='pistol')player.level=3;
    if(b.kind==='shield')player.shield=5;
    if(b.kind==='freeze')s.freeze=4;
    if(b.kind==='life')s.lives[player.p]++;
    if(b.kind==='wipe')for(const t of s.tanks)if(t.type!=='player'&&!t.dead){
      spark(s,t.x,t.y,'#fff0a0');defeat(s,t);
    }
    if(b.kind==='fortify'){
      if(!s.fortifyBackup)s.fortifyBackup=C.BASE_RING.map(([x,y])=>[index(x,y),s.map[index(x,y)],s.brickCuts[index(x,y)]]);
      for(const [x,y] of C.BASE_RING){const k=index(x,y);s.map[k]='s';delete s.brickCuts[k];}
      s.fortify=12;
    }
    b.life=0;s.sound.push('bonus');
  }
  function step(s,dt,inputs=[]){
    if(s.status!=='playing'||!Number.isFinite(dt)||dt<=0)return;
    dt=Math.min(dt,1/30);s.ticks+=dt;s.freeze=Math.max(0,s.freeze-dt);
    s.aiTime+=dt;s.aiPulse=s.aiTime+1e-9>=1/60;if(s.aiPulse)s.aiTime=Math.max(0,s.aiTime-1/60);
    if(s.fortify>0&&(s.fortify-=dt)<=0&&s.fortifyBackup){
      for(const [k,t,cut] of s.fortifyBackup){s.map[k]=t;if(cut)s.brickCuts[k]=cut;}
      s.fortifyBackup=null;
    }
    if((s.spawnTimer-=dt)<=0)s.spawnTimer=spawn(s)?(s.mode==='classic'?s.rules.interval:1.25):.22;
    for(const resp of s.rejoins){
      resp.time-=dt;
      const [x,y]=PLAYER[resp.p].map(center);
      if(resp.time<=0&&!s.tanks.some(o=>touches(x,y,R,o))){
        addPlayer(s,resp.p);resp.spawned=true;
      }
    }
    s.rejoins=s.rejoins.filter(r=>!r.spawned);
    for(const t of s.tanks){
      t.cool-=dt;t.shield=Math.max(0,t.shield-dt);
      if(t.type==='player'){
        if(t.stun>0){t.stun-=dt;continue;}
        const input=inputs[t.p]||{};
        const ice=s.mode==='classic'&&s.map[index(Math.floor(t.x/TILE),Math.floor(t.y/TILE))]==='i';
        if(Number.isInteger(input.dir)&&input.dir>=0&&input.dir<4){
          move(s,t,input.dir,124,dt);t.slide=ice?.48:0;
        }else if(t.slide>0){
          t.slide=Math.max(0,t.slide-dt);
          if(!move(s,t,t.d,124*t.slide/.48,dt))t.slide=0;
        }
        if(input.fire)fire(s,t);
      } else if(s.freeze<=0){
        if(s.mode==='classic'){steerClassic(s,t,dt);continue;}
        t.turn-=dt;
        const moved=move(s,t,t.d,TYPES[t.type].speed,dt);
        if(!moved||t.turn<=0){
          const target=s.tanks.find(o=>o.type==='player');
          const x=target?.x??center(BASE[0]),y=target?.y??center(BASE[1]);
          const xd=x>=t.x?1:3, yd=y>=t.y?2:0;
          const options=s.random()<.72?[Math.abs(x-t.x)>Math.abs(y-t.y)?xd:yd,yd,xd]:[];
          options.push(Math.floor(s.random()*4),0,1,2,3);
          t.d=options.find(d=>!blocked(s,t,t.x+DIR[d][0]*4,t.y+DIR[d][1]*4))??((t.d+1)%4);
          t.turn=.35+s.random()*1.4;
        }
        if(t.cool<=0)fire(s,t);
      }
    }
    advanceShots(s,dt);
    s.tanks=s.tanks.filter(t=>!t.dead);
    for(const b of s.drops){
      b.life-=dt;
      const player=s.tanks.find(t=>t.type==='player'&&touches(t.x,t.y,R,b));
      if(!player||b.life<=0)continue;
      bonus(s,player,b);
    }
    s.drops=s.drops.filter(b=>b.life>0);
    s.tanks=s.tanks.filter(t=>!t.dead);
    for(const p of s.sparks)p.life-=dt;
    s.sparks=s.sparks.filter(p=>p.life>0);
    if(s.status==='playing'&&!s.queued&&!s.tanks.some(t=>t.type!=='player')){
      s.shots=[];
      s.status=s.mode==='classic'?'clear':s.stage===WAVES.length-1?'won':'clear';s.sound.push('clear');
    }
  }
  function next(s){
    if(s.status!=='clear')return false;
    s.stage++;
    if(s.mode==='classic'&&s.stage===70){s.stage=0;s.lives=[3,3];s.score=0;s.custom=null;s.ticks=0;}
    loadStage(s);return true;
  }
  const api={TILE,N,SIZE,BASE,TYPES,WAVES,CLASSIC:C,create,makeMap,step,next};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.ArcadeTanks=api;
})(globalThis);
