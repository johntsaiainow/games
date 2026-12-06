/* An independent implementation of the rules described in the supplied article.
   This is not the cartridge's implementation or a claim of ROM parity. */
(function(root){
  'use strict';
  const CARRIERS=Object.freeze([4,11,18]);
  const ITEMS=Object.freeze(['upgrade','upgrade','wipe','wipe','fortify','freeze','shield','life']);
  const TILES='.bswgi';
  const N=17, ROWS=14, BYTES=91;
  const BASE_RING=Object.freeze([[7,14],[8,14],[9,14],[7,15],[9,15],[7,16],[9,16]]);
  const roll=(rng,n)=>rng()<1/n;
  const carrier=ordinal=>CARRIERS.includes(ordinal);
  function pickup(rng,prototype=false){
    if(prototype&&roll(rng,32))return 'pistol';
    return ITEMS[Math.min(7,Math.floor(rng()*8))];
  }
  function stageRules(stage,players){
    const index=((stage%70)+70)%70, loop=index>=35, layout=index%35;
    return {index,layout,loop,
      speed:1+layout*.008+(loop?.34:0),shot:1+layout*.011+(loop?.36:0),
      interval:Math.max(.48,1.65-layout*.017-(loop?.25:0))*(players===2?.68:1)};
  }
  function pickState(rng,stage){
    const aggressive=Boolean(stageRules(stage,1).loop), q=rng();
    return q<(aggressive?.42:.27)?'base':q<(aggressive?.80:.62)?'chase':'wander';
  }
  function encode(map){
    if(map.length!==N*N)throw new RangeError('Expected a 17×17 map');
    const bytes=new Uint8Array(BYTES);
    bytes[0]=1;
    for(let k=0;k<N*ROWS;k++){
      const v=TILES.indexOf(map[k]);
      if(v<0)throw new RangeError('Invalid tile in editable area');
      const p=k*3,a=1+(p>>3),shift=p&7;
      bytes[a]|=v<<shift;
      if(shift>=6)bytes[a+1]|=v>>(8-shift);
    }
    return bytes;
  }
  function appendBase(map){
    for(const [x,y] of BASE_RING)map[y*N+x]='b';
    map[15*N+8]='B';
    return map;
  }
  function decode(bytes){
    if(bytes.length!==BYTES||bytes[0]!==1)throw new RangeError('Unrecognized stage record');
    const map=Array(N*N).fill('.');
    for(let k=0;k<N*ROWS;k++){
      const p=k*3,a=1+(p>>3),shift=p&7;
      const v=((bytes[a]|((bytes[a+1]??0)<<8))>>shift)&7;
      if(v>=TILES.length)throw new RangeError('Invalid packed tile');
      map[k]=TILES[v];
    }
    return appendBase(map);
  }
  function stageMap(layout){
    const out=Array(N*N).fill('.');
    // Alternating islands leave intersecting open lanes; combinations yield 35 layouts.
    const palette=['b','s','w','g','i'];
    const band=Math.floor(layout/7);
    for(let y=3;y<=12;y+=3){
      for(const x of [2,5,10,13]){
        const a=palette[(x*7+y*3+band+Math.floor(x/3)*layout)%5];
        const b=palette[(x+y+layout+2*band)%5];
        out[y*N+x]=a;
        if((x+y+layout)%3!==0)out[y*N+x+1]=a;
        if((x*2+y+layout)%3===0)out[(y+1)*N+x]=b;
      }
    }
    out[2*N+[2,3,4,5,6,7,9][layout%7]]='b';
    out[2*N+10+band]='s';
    return decode(encode(out));
  }
  const api={CARRIERS,ITEMS,TILES,ROWS,BYTES,BASE_RING,roll,carrier,pickup,stageRules,pickState,encode,decode,stageMap};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.BricklineClassic=api;
})(globalThis);
