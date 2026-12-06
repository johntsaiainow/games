/* Original arcade game engine. Plain script for offline file:// support. */
(function (root) {
  'use strict';
  const TILE = 32, N = 17, SIZE = N * TILE, R = 11;
  const DIR = [[0,-1],[1,0],[0,1],[-1,0]];
  const BASE = [8,15], SPAWNS = [[1,1],[8,1],[15,1]];
  const PLAYER = [[5,15],[11,15]];
  const WAVES = [10,14,18];
  const TYPES = {
    scout: {speed:112,hp:1,color:'#fd9361',score:100},
    patrol: {speed:78,hp:1,color:'#ea5e56',score:150},
    heavy: {speed:62,hp:2,color:'#bc82f0',score:300}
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
  function create({players=1, random=Math.random}={}) {
    return loadStage({players:players===2?2:1,random,stage:0,score:0,ticks:0,lives:[3,3],sound:[]});
  }
  function loadStage(s) {
    Object.assign(s,{
      map:makeMap(s.stage),tanks:[],shots:[],sparks:[],drops:[],rejoins:[],
      queued:WAVES[s.stage],spawnTimer:0.7,spawnIndex:0,kills:0,freeze:0,status:'playing',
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
    t.cool=friendly ? .32-.075*t.level : .95+s.random()*1.25;
    s.shots.push({x:t.x+dx*14,y:t.y+dy*14,dx,dy,friendly,power:!!t.level,speed:friendly?315:210});
    if(friendly)s.sound.push('fire');
  }
  function spawn(s){
    if(!s.queued||s.tanks.filter(t=>t.type!=='player').length>=4)return false;
    for(let i=0;i<SPAWNS.length;i++){
      const [x,y]=SPAWNS[(s.spawnIndex+i)%SPAWNS.length].map(center);
      if(s.tanks.some(t=>touches(x,y,R,t)))continue;
      const type=(s.spawnIndex+s.stage)%5===4?'heavy':s.spawnIndex%3===0?'scout':'patrol';
      s.tanks.push({id:s.nextId++,x,y,d:2,type,hp:TYPES[type].hp,turn:.25+s.random(),cool:.55+s.random(),shield:0});
      s.queued--;s.spawnIndex++;return true;
    }
    return false;
  }
  function spark(s,x,y,color){
    s.sparks.push({x,y,color,life:.28,max:.28});
  }
  function hit(s,t,shot){
    if(t.shield>0)return;
    spark(s,t.x,t.y,'#fff0a0');
    s.sound.push('hit');
    if(t.type==='player'){
      t.dead=true;
      if(--s.lives[t.p]>0)s.rejoins.push({p:t.p,time:1.05});
      if(!s.lives.slice(0,s.players).some(Boolean))s.status='lost';
    }else if(--t.hp<=0){
      t.dead=true;s.score+=TYPES[t.type].score;s.kills++;
      if(s.kills%3===0){
        const kinds=['upgrade','shield','freeze'];
        s.drops.push({x:t.x,y:t.y,r:9,life:10,kind:kinds[(s.kills/3+s.stage-1)%3]});
      }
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
        if(a==='b'||a==='s'||a==='B'){
          if(a==='b'||(a==='s'&&b.power))s.map[k]='.';
          if(a==='B'){s.map[k]='x';s.status='lost';s.sound.push('base');}
          spark(s,b.x,b.y,a==='s'?'#b3c3cf':'#ffb56d');b.dead=true;break;
        }
        const opposing=s.shots.find(o=>o!==b&&!o.dead&&o.friendly!==b.friendly&&touches(b.x,b.y,3,{x:o.x,y:o.y,r:3}));
        if(opposing){opposing.dead=b.dead=true;spark(s,b.x,b.y,'#f9f8cc');break;}
        const t=s.tanks.find(o=>!o.dead&&(o.type==='player')!==b.friendly&&touches(b.x,b.y,2,o));
        if(t){hit(s,t,b);b.dead=true;}
      }
      if(s.status!=='playing')break;
    }
    s.shots=s.shots.filter(b=>!b.dead);
  }
  function step(s,dt,inputs=[]){
    if(s.status!=='playing'||!Number.isFinite(dt)||dt<=0)return;
    dt=Math.min(dt,1/30);s.ticks+=dt;s.freeze=Math.max(0,s.freeze-dt);
    if((s.spawnTimer-=dt)<=0)s.spawnTimer=spawn(s)?1.25:.22;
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
        const input=inputs[t.p]||{};
        if(Number.isInteger(input.dir)&&input.dir>=0&&input.dir<4)move(s,t,input.dir,124,dt);
        if(input.fire)fire(s,t);
      } else if(s.freeze<=0){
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
      if(b.kind==='upgrade')player.level=Math.min(2,player.level+1);
      if(b.kind==='shield')player.shield=5;
      if(b.kind==='freeze')s.freeze=4;
      b.life=0;s.sound.push('bonus');
    }
    s.drops=s.drops.filter(b=>b.life>0);
    for(const p of s.sparks)p.life-=dt;
    s.sparks=s.sparks.filter(p=>p.life>0);
    if(s.status==='playing'&&!s.queued&&!s.tanks.some(t=>t.type!=='player')){
      s.shots=[];
      s.status=s.stage===WAVES.length-1?'won':'clear';s.sound.push('clear');
    }
  }
  function next(s){
    if(s.status!=='clear')return false;
    s.stage++;loadStage(s);return true;
  }
  const api={TILE,N,SIZE,BASE,TYPES,WAVES,create,makeMap,step,next};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.ArcadeTanks=api;
})(globalThis);
