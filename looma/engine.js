// The arithmetic operator is decoded from the terminal mark.
// The digit arithmetic below uses the same table and the same word library.
const random = new Uint32Array(1024);
let index = random.length;
function pick(list) {
  if(list.length === 1) return list[0];
  const cap = 4294967296 - (4294967296 % list.length);
  let value;
  do {
    if(index === random.length) {
      crypto.getRandomValues(random);
      index = 0;
    }
    value = random[index++];
  } while(value >= cap);
  return list[value % list.length];
}
const decode = new Map(Object.entries(book.opcodes).map(([op,s])=>[s,op]));
const spell = word => Array.from(word, i => draw.marks[i]).join(" ");
function walk(state, word, path) {
  for(const i of word) {
    state = pick(draw.rules[state][i]);
    if(path) path.push(draw.marks[state]);
  }
  return state;
}
const loops = (book.groups[draw.origin] || []).filter(w => w.length === 5);
globalThis.loomaRun = function(source, padding=0) {
  if(!Number.isInteger(padding) || padding < 0 || padding > 64 || (padding && !loops.length))
    throw Error("Padding needs 0 to 64 five-mark returns available in this draw.");
  const trace = [];
  let total = 0, calls = 0;
  function binary(op, a, b) {
    const group = book.groups[book.opcodes[op]];
    const chosen = Array.from({length:padding}, () => pick(loops)).join("") + pick(group);
    const choices = BigInt(group.length) * (BigInt(loops.length) ** BigInt(padding));
    const path = [draw.marks[draw.origin]];
    const end = walk(draw.origin, chosen, path);
    const keyOp = decode.get(end);
    if(!keyOp) throw Error("word ended outside the instruction set");
    const before = calls;
    let example = null;
    function apply(key, input) {
      if(++calls > 150000) throw Error("program exceeds 150,000 digit operations");
      const word = pick(book.maps[key]);
      const output = book.digits.indexOf(walk(book.digits[input], word));
      if(output < 0) throw Error("invalid digit endpoint");
      if(!example) example = {key, input, output, word:spell(word)};
      return output;
    }
    const v = calculate(keyOp, a, b, apply);
    ++total;
    if(trace.length < 100) trace.push({
      left:String(a), op:keyOp, right:String(b), result:String(v), word:spell(chosen),
      path, choices:String(choices), label:draw.marks[end], digitCalls:calls-before, example
    });
    return v;
  }
  const outputs = offlinePrints(source,binary);
  return {outputs, trace, total};
};
