import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const read = file => readFileSync(new URL(file,import.meta.url),'utf8');
const cases = JSON.parse(read('cases.json'));
const code = read('index.html').match(/<script>([\s\S]+?)<\/script>/)[1];
const {lessons,analyze,run,judge} = vm.runInNewContext(code+'\n({lessons,analyze,run,judge})');
assert.equal(lessons.length,cases.maps.length);
for(const [i,map] of lessons.entries()){
  const [cost,high,broken,closedOrder,closedCost,openOrder,openCost] = cases.maps[i];
  const facts = analyze(map);
  const distances = {G:0};
  for(let n=0;n<Object.keys(map.h).length;n++){
    for(const [a,b,w] of map.edges){
      distances[a]=Math.min(distances[a]??Infinity,w+(distances[b]??Infinity));
    }
  }
  for(const node in map.h)assert.equal(facts.truth[node],distances[node]);
  assert.equal(facts.truth.S,cost);
  assert.deepEqual([...facts.high],high);
  assert.deepEqual(Array.from(facts.broken,([a,b])=>a+b),broken);
  for(const [reopen,order,total] of [[false,closedOrder,closedCost],[true,openOrder,openCost]]){
    const result=run(map,reopen);
    assert.equal(result.steps.map(step=>step.n).join(''),order);
    assert.equal(result.cost,total);
  }
}
for(const i of [1,2]){
  assert.deepEqual(lessons[i].edges,lessons[0].edges);
  assert.equal(Object.keys(lessons[0].h).filter(n=>lessons[0].h[n]!==lessons[i].h[n]).length,1);
}
const results=cases.trials.map(([id,i,answer,expected])=>{
  const actual=judge(i,answer);
  assert.equal(actual,expected,id);
  return {id,actual};
});
console.log(process.argv.includes('--json')?JSON.stringify(results,null,2):'5 张图、10 条搜索轨迹、12 组作答通过');
