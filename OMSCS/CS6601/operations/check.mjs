import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const html=readFileSync(new URL('index.html',import.meta.url),'utf8');
const context={URLSearchParams,location:{search:''}};
const {grade,scenario}=vm.runInNewContext(html.match(/<script>([\s\S]+?)<\/script>/)[1]+'\n({grade,scenario})',context);
const cases=[
 ['S5',0,['AB','B'],'pass'],['S5',1,['LK','L'],'pass'],
 ['S5',0,['A','B'],'discover'],['S5',1,['LK','K'],'priority'],
 ['S6',0,['2','inf','6'],'pass'],['S6',1,['5','inf','8'],'pass'],
 ['S6',1,['6','inf','9'],'compare'],['S6',0,['2','finite','6'],'direct'],
 ['S7',0,['2','8','6','8'],'pass'],['S7',1,['4','12','9','12'],'pass'],
 ['S7',0,['2','6','6','8'],'direct'],['S7',1,['4','12','12','12'],'propagate'],
 ['S7',0,['2','8','6','6'],'closed']
];
for(const row of cases)assert.equal(grade(...row.slice(0,3)),row[3]);
for(const trial of [0,1]){
 const m=scenario('S7',trial);
 assert.equal(m.frames[1].queue[0],m.a);
 assert.ok(m.frames[2].closed.includes(m.a));
 assert.equal(m.frames[3].queue[0],m.a);
 assert.equal(m.frames[3].costs.G,m.frames[2].costs.G);
 assert.equal(scenario('S7',trial,false).frames.at(-1).costs.G,m.d+m.z);
}
console.log('S5–S7: 13/13, both reopen traces passed');
