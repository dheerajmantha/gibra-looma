/*
 * Exact arithmetic using Gibra maps. A key like "120" means 0 → 1,
 * 1 → 2, 2 → 0. The host's apply(key, trit) actually runs the word.
 *
 * Compile two tiny lookup tables for each possible multiplier and offset.
 * Each pair maps one input trit to the result trit and its carry or borrow.
 * Negative totals occur only in subtraction, where the borrow is positive.
 */
const tritMaps = new Map();
for (const m of [1, 2]) {
  for (let offset = m === 1 ? -3 : 0; offset <= 4; offset++) {
    const totals = [0, 1, 2].map(x => m * x + offset);
    const digit = totals.map(v => ((v % 3) + 3) % 3).join("");
    const carry = totals.map(v => Math.abs(Math.floor(v / 3))).join("");
    tritMaps.set(m + ":" + offset, [digit, carry]);
  }
}

function calculate(op, a, b, apply) {
  const abs = n => n < 0n ? -n : n;
  const trits = n => Array.from(abs(n).toString(3), Number).reverse();
  // Place-value conversion only. All digit results have already been computed.
  const pack = digits => digits.reduceRight((n, trit) => 3n * n + BigInt(trit), 0n);

  function combine(x, y) {
    if (x === 0n) return y;
    if (y === 0n) return x;
    if (abs(x) < abs(y)) [x, y] = [y, x];
    const subtract = (x < 0n) !== (y < 0n);
    const left = trits(x), right = trits(y), result = [];
    let carry = 0;
    for (let i = 0; i < left.length; i++) {
      const offset = (right[i] ?? 0) + carry;
      const [low, high] = tritMaps.get("1:" + (subtract ? -offset : offset));
      result.push(apply(low, left[i]));
      carry = apply(high, left[i]);
    }
    if (subtract && carry) throw Error("unexpected final borrow");
    if (carry) result.push(carry);
    return x < 0n ? -pack(result) : pack(result);
  }

  function multiply(x, y) {
    if (x === 0n || y === 0n) return 0n;
    if (abs(x) === 1n) return x < 0n ? -y : y;
    if (abs(y) === 1n) return y < 0n ? -x : x;
    let left = trits(x), right = trits(y);
    if (left.length < right.length) [left, right] = [right, left];
    if (left.length * right.length > 37500)
      throw Error("multiplication exceeds 37,500 trit pairs");
    const result = Array(left.length + right.length).fill(0);
    // Multiply one row at a time. Prior results are folded into each offset.
    for (const [i, m] of right.entries()) {
      if (!m) continue;
      let carry = 0;
      for (const [j, t] of left.entries()) {
        const [low, high] = tritMaps.get(m + ":" + (result[i + j] + carry));
        result[i + j] = apply(low, t);
        carry = apply(high, t);
      }
      result[i + left.length] = carry;
    }
    return (x < 0n) !== (y < 0n) ? -pack(result) : pack(result);
  }

  // Signs, reduction and formatting belong to the host. Division is exact
  // rational division, so no precision is lost for repeating decimals.
  if (op === "+" || op === "-") {
    const y = op === "-" ? -b.n : b.n;
    if (a.d === b.d) return new LoomaNumber(combine(a.n, y), a.d);
    const n = combine(multiply(a.n, b.d), multiply(y, a.d));
    return new LoomaNumber(n, multiply(a.d, b.d));
  }
  if (op === "*") return new LoomaNumber(multiply(a.n, b.n), multiply(a.d, b.d));
  if (op === "/") {
    if (b.n === 0n) throw Error("division by zero");
    return new LoomaNumber(multiply(a.n, b.d), multiply(a.d, b.n));
  }
  throw Error("unknown arithmetic operation");
}
