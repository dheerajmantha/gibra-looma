// Run the actual standalone interpreter with Node 18+ and no browser dependencies.
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const assert = require("node:assert/strict");
const html = fs.readFileSync(path.join(__dirname,"..","calculator.html"),"utf8");
const engine = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const ctx = {crypto: require("node:crypto").webcrypto, TextEncoder};
vm.runInNewContext(engine, ctx);
const calc = src => ctx.loomaRun(src);
const output = src => calc(src).outputs.join("\n");
assert.equal(output("print(1 / 3)"),"1/3");
assert.equal(output("print(0.1 + 0.2)"),"0.3");
assert.equal(output("print(-3 * (7 - 8) / 4)"),"0.75");
assert.equal(output("def square(x):\n    return x*x\nfor i in range(3):\n    print(square(i))"),"0\n1\n4");
assert.throws(()=>calc("print(1/0)"), /division by zero/);
assert.throws(()=>calc("import os"));
const expanded = ctx.loomaRun("print(6*7)",32);
assert.equal(expanded.outputs[0],"42");
assert.equal(BigInt(expanded.trace[0].choices),322n*101n**32n);
for(let i=0;i<1000;i++){
  const a=i*17%751-441, b=1+i*13%19;
  const expr="print(("+a+" + "+b+") * "+b+" - "+b+")";
  const res=calc(expr);
  assert.equal(res.outputs[0], String((a+b)*b-b));
  for(const t of res.trace){
    assert.equal(t.path.at(-1),t.label);
    assert.equal(t.path.length,t.word.split(" ").length+1);
  }
}
console.log("Offline Looma passed 1,000 expression checks, examples and error cases.");
