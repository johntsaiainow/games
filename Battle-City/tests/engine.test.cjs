const test=require('node:test');
const assert=require('node:assert/strict');
const E=require('../engine.js');
const dt=1/120, cell=(x,y)=>y*E.N+x, cx=x=>(x+.5)*E.TILE;
const fresh=(players=1)=>{const s=E.create({players,random:()=>.5});s.spawnTimer=999;return s;};
function ticks(s,n,inputs=[]){for(let i=0;i<n;i++)E.step(s,dt,inputs);}
function shot(s,x,y,{friendly=true,power=false}={}){
  s.shots.push({x:cx(x),y:cx(y),dx:0,dy:-1,friendly,power,speed:315});E.step(s,dt);
}
test('three unique maps have relay and clear spawn cells',()=>{
  const maps=[0,1,2].map(E.makeMap);
  assert.equal(new Set(maps.map(x=>x.join(''))).size,3);
  for(const m of maps){
    assert.equal(m.length,E.N**2);assert.equal(m[cell(...E.BASE)],'B');
    for(const [x,y] of [[1,1],[8,1],[15,1],[5,15],[11,15]])assert.equal(m[cell(x,y)],'.');
  }
});
test('movement stops at water and moves over brush',()=>{
  const s=fresh(),t=s.tanks[0],x=t.x;
  s.map[cell(6,15)]='w';ticks(s,80,[{dir:1}]);
  assert.ok(t.x>x&&t.x+11<=6*32);
  s.map[cell(6,15)]='g';ticks(s,30,[{dir:1}]);assert.ok(t.x>6*32);
});
test('brick breaks, steel stops normal shots, and upgraded shots break it',()=>{
  const s=fresh();
  s.map[cell(4,4)]='b';shot(s,4,4);assert.equal(s.map[cell(4,4)],'.');
  s.map[cell(4,4)]='s';shot(s,4,4);assert.equal(s.map[cell(4,4)],'s');
  shot(s,4,4,{power:true});assert.equal(s.map[cell(4,4)],'.');
});
test('either faction can destroy the relay and end the run',()=>{
  for(const friendly of [true,false]){
    const s=fresh();shot(s,...E.BASE,{friendly});assert.equal(s.status,'lost');assert.equal(s.map[cell(...E.BASE)],'x');
    const before=s.ticks;ticks(s,8);assert.equal(s.ticks,before);
  }
});
test('co-op input is independent; friendly shots do not harm allies',()=>{
  const s=fresh(2),[p1,p2]=s.tanks;
  ticks(s,18,[{dir:0},{dir:1,fire:true}]);assert.ok(p1.y<cx(15));assert.ok(p2.x>cx(11));
  p2.shield=0;
  s.shots.push({x:p2.x,y:p2.y,dx:0,dy:-1,friendly:true,power:false,speed:315});ticks(s,1);
  assert.equal(s.lives[1],3);
});
test('spawn shield, loss of life, and respawn',()=>{
  const s=fresh(),p=s.tanks[0];
  shot(s,5,15,{friendly:false});assert.equal(s.lives[0],3);
  p.shield=0;shot(s,5,15,{friendly:false});assert.equal(s.lives[0],2);assert.equal(s.tanks.length,0);
  ticks(s,150);assert.equal(s.tanks.length,1);assert.ok(s.tanks[0].shield>0);
});
test('enemy wave starts, fires, and remains bounded to four active enemies',()=>{
  const s=E.create({random:()=>.45});s.tanks[0].shield=100;
  for(let i=0;i<550;i++){
    E.step(s,dt);
    assert.ok(s.tanks.filter(x=>x.type!=='player').length<=4);
  }
  assert.ok(s.queued<10);assert.ok(s.shots.some(b=>!b.friendly)||s.sparks.length>0);
});
test('third kill yields pickup and upgrades firepower',()=>{
  const s=fresh(),t=s.tanks[0];s.kills=2;
  s.tanks.push({x:cx(5),y:cx(14),d:2,type:'patrol',hp:1,turn:5,cool:5,shield:0});
  shot(s,5,14);assert.equal(s.kills,3);assert.equal(s.drops[0].kind,'upgrade');
  ticks(s,32,[{dir:0}]);assert.equal(t.level,1);
});
test('stage advance preserves score and lives; third sector wins',()=>{
  const s=fresh(2);s.score=900;s.lives=[2,1];
  for(let i=0;i<3;i++){
    s.queued=0;s.spawnTimer=999;ticks(s,1);
    assert.equal(s.status,i===2?'won':'clear');
    if(i<2)assert.equal(E.next(s),true);
  }
  assert.equal(E.next(s),false);assert.equal(s.score,900);assert.deepEqual(s.lives,[2,1]);
});
