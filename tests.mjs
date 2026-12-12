// Run with node --test tests.mjs from the extracted project folder.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const engine=html.split('<script id="engine">')[1].split('</script>')[0];
const {readData,investigate,example,verify,classify}=vm.runInNewContext(
  engine+'\n;({readData,investigate,example,verify,classify})',{}, {timeout:2000});
const demo=readData(example());
const ask=(q,ds=demo)=>investigate(ds,q,ds.months.at(-2),ds.months.at(-1));
const data=rows=>readData('month,sales,region\n'+rows);
const tiny=data('2025-01,10,A\n2025-02,15,A\n2025-01,10,B\n2025-02,15,B');
test('built-in demo has 288 fictional rows',()=>assert.equal(demo.data.length,288));
test('observations choose the second action',()=>{
  const r=ask('Why did sales decline?');
  assert.equal(r.delta,-2160000);
  assert.equal(r.tables[0].key,'region');
  assert.equal(r.tables[1].parent,'North');
  assert.equal(r.tables[1].groups[0].name,'Audio');
  assert.equal(r.tables[1].groups[0].delta,-1800000);
  assert.equal(r.trace.at(-1).label,'Verify results');
});
test('different period changes the chosen action',()=>{
  const r=investigate(demo,'Explain the increase','2026-06','2026-07');
  assert.equal(r.tables[0].key,'channel');
  assert.equal(r.delta,3624000);
});
test('no follow-up for diffuse changes',()=>{
  const rows=['01','02'].flatMap((m,i)=>['A','B','C'].map(x=>`2026-${m},${10+i},${x},${x}`));
  const r=ask('Explain the growth',readData('month,sales,region,channel\n'+rows.join('\n')));
  assert.equal(r.tables.length,1);
  assert.match(r.trace.at(-2).detail,/threshold/);
});
test('equal totals stop early',()=>{
  assert.equal(ask('Explain the change',data('2025-01,8,X\n2025-02,8,X')).tables.length,0);
});
test('a missing group blocks drill-down',()=>{
  const ds=readData('month,sales,region,product\n2025-01,15,A,X\n2025-02,14,B,Y');
  const r=ask('Why did sales fall?',ds);
  assert.equal(r.tables.length,1);
  assert.match(r.notes.join(' '),/coverage/);
});
test('ranking by a named dimension',()=>{
  const r=ask('Show top products');
  assert.equal(r.tables[0].key,'product');
  assert.equal(r.tables[0].groups[0].name,'Cameras');
});
test('ranking respects ties',()=>assert.match(ask('Rank regions',tiny).headline,/share/));
test('absent groups do not outrank negative sales',()=>{
  assert.match(ask('Rank regions',data('2025-01,1,A\n2025-02,-4,B')).headline,/B leads/);
});
test('zero baseline has no invented growth percentage',()=>{
  assert.equal(ask('Compare totals',data('2025-01,0,X\n2025-02,5,X')).rate,'No positive baseline');
});
test('identifies the synthetic July spike',()=>{
  assert.deepEqual([...ask('Detect outliers').flags],['2026-07']);
});
test('flat history abstains on zero MAD',()=>{
  const ds=data([1,2,3,4,5].map(i=>`2025-0${i},10,A`).join('\n'));
  assert.match(ask('Find anomalies',ds).headline,/variation/);
});
test('rejects short outlier samples',()=>assert.throws(()=>ask('Find anomalies',tiny),/five/));
test('CSV quotes, embedded commas, BOM and exact decimal addition',()=>{
  const r=ask('Compare totals',data('2025-01,0.10,"A, B"\r\n2025-01,0.20,"A""B"\r\n2025-02,0.30,B'));
  assert.equal(r.delta,0);
  assert.equal(readData('\uFEFF'+example()).data.length,288);
});
test('malformed data is rejected',()=>{
  for(const line of ['2025-13,1,A','2025-02,5','2025-02,,A','2025-02,1.001,A','2025-02,NaN,A','2025-02,3,"A'])
    assert.throws(()=>data('2025-01,3,A\n'+line));
});
test('repeated or missing headers',()=>{
  assert.throws(()=>readData('sales,sales\n4,5'),/distinct/);
  assert.throws(()=>readData('price,month\n4,2025-01'),/Required/);
});
test('unrecognized requests abstain',()=>{
  assert.throws(()=>classify('tell me a joke'),/clearer/);
  assert.throws(()=>ask('Forecast sales growth'),/supports/);
});
test('rejects reversed dates',()=>assert.throws(()=>investigate(demo,'Rank regions','2026-05','2026-01'),/earlier/));
test('detects corrupted subtotals',()=>{
  const r=ask('Why did sales change?');
  const groups=r.tables[0].groups;
  groups[0].after+=1;
  assert.throws(()=>verify(groups,r.before,r.after,48),/reconcile/);
});
test('label-shaped markup remains plain text',()=>{
  const ds=data('2025-01,1,abc\n2025-02,2,<em>demo</em>');
  assert.equal(ask('Rank region',ds).tables[0].groups[0].name,'<em>demo</em>');
  assert.doesNotMatch(html,/\.innerHTML\s*=|\bfetch\(|XMLHttpRequest|localStorage/);
});
