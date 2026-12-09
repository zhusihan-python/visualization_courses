// 用固定图 X 与历史答卷回放当前 UCS 业务入口。只在内存中注入图数据。
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const scripts = [...read('../../index.html').matchAll(/<script>([\s\S]*?)<\/script>/g)];
const trials = JSON.parse(read('实际回放.json'));
assert.equal(trials.length, 4);
assert.equal(new Set(trials.map(t => t.model + t.role)).size, 4);
for (const trial of trials) {
  const context = vm.createContext({ URLSearchParams, location: {search: '', pathname: '/ucs-x'} });
  // 路由与判题来自页面，渲染和会话存储与业务判定无关。
  vm.runInContext(scripts[0][1], context);
  vm.runInContext(`
    function render() {}
    graphs.V = [['S','K',1],['S','M',2],['K','G',9],['K','M',4],['M','R',2],['R','G',2]];
    frontierAtDiscovery.V = {candidate:'M',cost:2,goal:10};
    apply('solve',{path:['S','A','G'],cost:5,reason:validReason});
  `, context);
  const state = () => vm.runInContext('[s.action,s.target].join("/")', context);
  assert.equal(state(), 'retest/solve.V');
  context.response = {path: trial.path.split(' '), cost: trial.cost};
  vm.runInContext("apply('solve',response)", context);
  assert.equal(state(), 'probe/queue.V');
  context.choice = {move: trial.move, rule: trial.rule};
  vm.runInContext("apply('queue',choice)", context);
  assert.equal(state(), trial.role === '阿宁' ? 'teach/cost' : 'teach/stop');
}
console.log('UCS 图 X：4/4 固定答卷命中原定补习路线。');
