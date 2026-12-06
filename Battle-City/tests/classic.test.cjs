const test=require('node:test');
const assert=require('node:assert/strict');
const E=require('../engine.js'), C=E.CLASSIC;
const dt=1/120;
const x=n=>(n+.5)*E.TILE;
const k=(a,b)=>b*E.N+a;
const game=(extras={})=>E.create({mode:'classic',random:()=>.5,...extras});
function tick(s,n=1,input=[]){for(let i=0;i<n;i++)E.step(s,dt,input);}
test('ordinal carriers and exact eight-bucket pickup distribution',()=>{
  assert.deepEqual(Array.from({length:20},(_,i)=>i+1).filter(C.carrier),[4,11,18]);
  const got=Array.from({length:8},(_,i)=>C.pickup(()=>((i+.5)/8)));
  assert.deepEqual(got,['upgrade','upgrade','wipe','wipe','fortify','freeze','shield','life']);
  assert.equal(C.pickup(()=>0), 'upgrade');assert.equal(C.pickup(()=>0,true),'pistol');
});
test('packed layouts are unique, 91 bytes, and round trip; reserved lanes stay open',()=>{
  const layouts=new Set();
  for(let i=0;i<35;i++){
    const a=C.stageMap(i),packed=C.encode(a);
    assert.equal(packed.length,91);assert.deepEqual(C.decode(packed),a);
    layouts.add(a.join(''));
    for(let y=0;y<C.ROWS;y++)for(const col of [1,8,15])assert.equal(a[k(col,y)],'.');
  }
  assert.equal(layouts.size,35);
  const editable=C.stageMap(0);editable[k(4,4)]='i';
  assert.equal(game({custom:editable}).map[k(4,4)],'i');
});
test('the 36th sector reuses the first layout, scales speeds, then 71 resets',()=>{
  const s=game();const first=s.map.slice();s.stage=34;s.status='clear';E.next(s);
  assert.deepEqual(s.map,first);assert.ok(s.rules.loop);assert.ok(s.rules.speed>C.stageRules(0,1).speed);
  assert.ok(C.stageRules(0,2).interval<C.stageRules(0,1).interval);
  s.stage=69;s.score=200;s.lives=[1,1];s.status='clear';E.next(s);
  assert.equal(s.stage,0);assert.equal(s.queued,20);assert.deepEqual(s.lives,[3,3]);assert.equal(s.score,0);
});
test('spawn schedule assigns exactly three carriers across 20 actual spawns',()=>{
  const s=game();const nums=[];
  for(let i=0;i<20;i++){
    s.spawnTimer=0;tick(s);
    const enemy=s.tanks.find(t=>t.type!=='player');
    assert.equal(enemy.ordinal,i+1);
    if(enemy.carrier) nums.push(enemy.ordinal);
    s.tanks=s.tanks.filter(t=>t.type==='player');
  }
  assert.deepEqual(nums,[4,11,18]);
});
test('dice thresholds are strict and 60 Hz is independent from the 120 Hz game loop',()=>{
  for(const n of [4,16,32]){
    assert.equal(C.roll(()=>1/n-.0001,n),true);assert.equal(C.roll(()=>1/n,n),false);
  }
  const s=game();tick(s,1);assert.equal(s.aiPulse,false);tick(s,1);assert.equal(s.aiPulse,true);
});
test('classic teammate hit stuns without damage or friendly self-hit',()=>{
  const s=game({players:2});s.spawnTimer=999;
  const [a,b]=s.tanks;b.shield=0;
  s.shots.push({owner:a.id,x:b.x,y:b.y,dx:1,dy:0,speed:315,friendly:true});
  tick(s);assert.equal(b.stun,2);assert.deepEqual(s.lives,[3,3]);
  const before=b.x;tick(s,40,[{}, {dir:1}]);assert.equal(b.x,before);
  tick(s,220,[{}, {dir:1}]);assert.ok(b.x>before);
});
test('water passes shots; classic quarters break independently',()=>{
  const s=game();s.spawnTimer=999;
  s.map[k(4,4)]='b';s.map[k(4,5)]='w';
  s.shots.push({x:x(4)-8,y:x(4)-8,dx:0,dy:-1,speed:315,friendly:true});tick(s);
  assert.equal(s.brickCuts[k(4,4)],1);assert.equal(s.map[k(4,4)],'b');
  s.shots.push({x:x(4)-8,y:x(5),dx:0,dy:-1,speed:315,friendly:true});tick(s);
  assert.equal(s.shots.length,1);
  for(const [dx,dy] of [[8,-8],[-8,8],[8,8]]){
    s.shots.push({x:x(4)+dx,y:x(4)+dy,dx:1,dy:0,speed:315,friendly:true});tick(s);
  }
  assert.equal(s.map[k(4,4)],'.');
});
test('ice drifts on release then stops',()=>{
  const s=game();s.spawnTimer=999;const t=s.tanks[0];
  t.x=x(4);t.y=x(4);s.map[k(4,4)]='i';
  tick(s,1,[{dir:1}]);const before=t.x;
  tick(s,20);assert.ok(t.x>before);
  tick(s,60);const rest=t.x;tick(s,60);assert.equal(t.x,rest);
});
test('carrier defeat creates one pickup, and a prototype maxes weapon level',()=>{
  const s=game({random:()=>0,prototype:true});s.spawnTimer=999;
  const t=s.tanks[0];s.map[k(5,14)]='.';
  s.tanks.push({x:x(5),y:x(14),d:2,type:'patrol',hp:1,shield:0,cool:999,carrier:true});
  s.shots.push({owner:t.id,x:x(5),y:x(14),dx:0,dy:-1,speed:315,friendly:true});tick(s);
  assert.equal(s.drops[0].kind,'pistol');tick(s,32,[{dir:0}]);assert.equal(t.level,3);
});
test('fortification restores previous walls, extra life and wipe work',()=>{
  const s=game();s.spawnTimer=999;const t=s.tanks[0];
  const give=kind=>{s.drops.push({x:t.x,y:t.y,r:9,life:5,kind});tick(s);};
  const wall=k(7,14);s.map[wall]='.';give('fortify');assert.equal(s.map[wall],'s');
  tick(s,1450);assert.equal(s.map[wall],'.');
  give('life');assert.equal(s.lives[0],4);
  s.tanks.push({x:x(3),y:x(2),d:2,type:'armor',hp:4,shield:0,cool:999,carrier:false});
  give('wipe');assert.equal(s.tanks.length,1);assert.equal(s.score,400);
});
