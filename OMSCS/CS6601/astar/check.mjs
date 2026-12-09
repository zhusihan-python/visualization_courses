// Node 自带的 VM 运行与离线页面相同的搜索及判分函数。
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const cases = JSON.parse(read('cases.json'));
const scripts = [...read('index.html').matchAll(/<script>([\s\S]*?)<\/script>/g)];
const ctx = vm.createContext({location: {pathname:'/astar'}});
vm.runInContext(scripts[0][1], ctx);
vm.runInContext(scripts[1][1].replace(/\brender\(\);\s*$/, ''), ctx);
for(const [i,expected] of cases.graphs.entries()){
  const map=vm.runInContext('maps['+i+']',ctx);
  for(const [a,b,w] of map.edges)assert.ok(w>=0 && map.h[a]<=w+map.h[b]);
  assert.equal(map.h.G,0);
  for(const method of ['ucs','astar']){
    const result=vm.runInContext('search(maps['+i+'],'+(method==='astar')+')',ctx);
    assert.equal(result.frames.map(s=>s.node).join(' '),expected[method]);
    assert.equal(result.path.join(' '),expected.path);
    assert.equal(result.cost,expected.cost);
  }
}
const decisions=[];
for(const [id,i,answer,expected] of cases.answers){
  ctx.fields=new Map(Object.entries(answer));
  const actual=vm.runInContext('assess(maps['+i+'],fields,'+(i>0)+')[0]',ctx);
  assert.equal(actual,expected,id);
  decisions.push({id,actual});
}
if(process.argv.includes('--json'))console.log(JSON.stringify(decisions,null,2));
else console.log(`A*：3 张图的 UCS/A* 轨迹与一致性条件通过，${decisions.length} 组提交分流通过。`);
