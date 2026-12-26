/*
 * Offline Looma. One statement per line, with space-indented blocks.
 * Expressions stay exact. The host supplies binary(op, left, right), which
 * dispatches each arithmetic operation through the current Gibra rules.
 */
class LoomaNumber {
  constructor(n, d = 1n) {
    if (!d) throw Error("division by zero");
    if (d < 0n) { n = -n; d = -d; }
    let a = n < 0n ? -n : n, b = d;
    while (b) [a, b] = [b, a % b];
    this.n = n / a;
    this.d = d / a;
    const limit = 1n << 2048n;
    if (this.n <= -limit || this.n >= limit || this.d >= limit) throw Error("number too large");
  }

  static literal(text) {
    const [mantissa, exponent = "0"] = text.toLowerCase().split("e");
    if (text.length > 80 || Math.abs(Number(exponent)) > 100)
      throw Error("expected a decimal literal (max 80 characters, exponent ±100)");
    const [whole, fraction = ""] = mantissa.split(".");
    const scale = BigInt(exponent) - BigInt(fraction.length);
    const n = BigInt(whole + fraction);
    return scale < 0n ? new LoomaNumber(n, 10n ** -scale) : new LoomaNumber(n * 10n ** scale);
  }

  toString() {
    if (this.d === 1n) return String(this.n);
    const magnitude = this.n < 0n ? -this.n : this.n;
    let remainder = magnitude % this.d, places = "";
    while (remainder && places.length < 20) {
      remainder *= 10n;
      places += String(remainder / this.d);
      remainder %= this.d;
    }
    if (remainder) return this.n + "/" + this.d;
    return (this.n < 0n ? "-" : "") + (magnitude / this.d) + "." + places;
  }
}

function offlinePrints(source, binary) {
  if (typeof source !== "string" || new TextEncoder().encode(source).length > 8192)
    throw Error("line 1: expected at most 8,192 UTF-8 bytes");

  const zero = new LoomaNumber(0n), one = new LoomaNumber(1n);
  const globals = new Map(), functions = new Map(), output = [];
  let line = 1, steps = 10000, depth = 0, tokensLeft = 2048;
  function tick(at) {
    line = at;
    if (--steps < 0) throw Error("execution exceeds 10,000 steps");
  }

  const reserved = new Set(("False None True and as assert async await break class continue def del " +
    "elif else except finally for from global if import in is lambda nonlocal not or pass raise " +
    "return try while with yield print range").split(" "));
  const comparisons = new Map([
    ["==", (a,b) => a === b], ["!=", (a,b) => a !== b],
    ["<", (a,b) => a < b], ["<=", (a,b) => a <= b],
    [">", (a,b) => a > b], [">=", (a,b) => a >= b]
  ]);

  // Parse one logical line. Each expression compiles to a closure accepting
  // a local environment. Only the explicit operations below can run.
  function parser(text) {
    const pattern = /(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[_\p{ID_Start}]\p{ID_Continue}*|==|!=|<=|>=|\S/gu;
    const tokens = text.match(pattern) || [];
    tokensLeft -= tokens.length;
    if (tokensLeft < 0) throw Error("too many tokens");
    const at = line;
    let i = 0;
    const peek = () => tokens[i];
    function take(s) {
      if (peek() !== s) return false;
      ++i;
      return true;
    }
    function need(s) {
      if (!take(s)) throw Error("expected '" + s + "'");
    }
    function done() {
      if (peek() !== undefined) throw Error("unexpected token '" + peek() + "'");
    }
    function name() {
      const t = tokens[i++];
      if (!t || !/^[_\p{ID_Start}]\p{ID_Continue}*$/u.test(t) || reserved.has(t))
        throw Error("expected a variable or function name");
      return t.normalize("NFKC");
    }
    function list(read) {
      need("(");
      const items = [];
      if (!take(")")) {
        do { items.push(read()); } while (take(",") && peek() !== ")");
        need(")");
      }
      return items;
    }
    function atom() {
      if (take("(")) {
        const value = expr();
        need(")");
        return value;
      }
      if (take("+")) return atom();
      if (take("-")) {
        const value = atom();
        return env => compute("-", zero, value(env));
      }
      if (/^[0-9.]/.test(peek() || "") && peek() !== ".") {
        const value = LoomaNumber.literal(tokens[i++]);
        return () => { tick(at); return value; };
      }
      const id = name();
      if (peek() === "(") {
        const args = list(expr);
        return env => {
          tick(at);
          const fn = functions.get(id);
          if (!fn) throw Error("unknown function '" + id + "'");
          if (args.length !== fn.params.length) throw Error(id + " expects " + fn.params.length + " arguments");
          if (depth >= 32) throw Error("function calls exceed 32 levels");
          const local = new Map(fn.params.map((p, j) => [p, args[j](env)]));
          depth++;
          const result = block(fn.body, local);
          depth--;
          if (!result) { line = at; throw Error(id + " finished without returning a number"); }
          return result;
        };
      }
      return env => {
        tick(at);
        const value = env.get(id) || globals.get(id);
        if (!value) throw Error("unknown variable '" + id + "'");
        return value;
      };
    }
    function compute(op, left, right) {
      tick(at);
      return binary(op, left, right);
    }
    function chain(read, ops) {
      let value = read();
      while (ops.includes(peek())) {
        const op = tokens[i++], left = value, right = read();
        value = env => compute(op, left(env), right(env));
      }
      return value;
    }
    const term = () => chain(atom, ["*", "/"]);
    const sum = () => chain(term, ["+", "-"]);
    function expr() {
      const first = sum(), checks = [];
      while (comparisons.has(peek())) checks.push([comparisons.get(tokens[i++]), sum()]);
      if (!checks.length) return first;
      return env => {
        tick(at);
        let left = first(env);
        for (const [check, read] of checks) {
          const right = read(env);
          if (!check(left.n * right.d, right.n * left.d)) return zero;
          left = right;
        }
        return one;
      };
    }
    return { take, need, done, name, list, expr };
  }

  const rows = [];
  function scan() {
    source.split(/\r\n?|\n/).forEach((raw, i) => {
      const text = raw.split("#", 1)[0].trimEnd();
      if (!text) return;
      line = i + 1;
      if (/^ *\t/.test(text)) throw Error("use spaces for indentation");
      rows.push({at: line, indent: text.length - text.trimStart().length, text: text.trimStart()});
    });
  }
  let pos = 0;
  function suite(indent, inFunction) {
    const body = [];
    while (pos < rows.length && rows[pos].indent >= indent) {
      const {at, indent: level, text} = rows[pos++];
      line = at;
      if (level !== indent) throw Error("unexpected indentation");
      const p = parser(text);
      function nested(fn = inFunction) {
        p.need(":");
        p.done();
        if (!rows[pos] || rows[pos].indent <= indent) throw Error("expected an indented block");
        return suite(rows[pos].indent, fn);
      }
      let execute;
      if (p.take("def")) {
        if (indent) throw Error("functions must be top-level");
        const id = p.name(), params = p.list(p.name);
        if (new Set(params).size !== params.length) throw Error("duplicate parameter");
        const inner = nested(true);
        execute = () => { functions.set(id, {params, body: inner}); };
      } else if (p.take("return")) {
        if (!inFunction) throw Error("return requires a function");
        execute = p.expr();
        p.done();
      } else if (p.take("print")) {
        const args = p.list(p.expr);
        if (args.length !== 1) throw Error("use print(value)");
        p.done();
        execute = env => {
          const value = args[0](env);
          if (output.length >= 128) throw Error("output exceeds 128 numbers");
          output.push(value.toString());
        };
      } else if (p.take("if")) {
        const cases = [[p.expr(), nested()]];
        while (rows[pos]?.indent === indent && /^(elif|else)\b/.test(rows[pos].text)) {
          const branch = rows[pos++];
          line = branch.at;
          const sub = parser(branch.text);
          const fallback = sub.take("else");
          if (!fallback) sub.need("elif");
          const condition = fallback ? () => one : sub.expr();
          sub.need(":");
          sub.done();
          if (!rows[pos] || rows[pos].indent <= indent) throw Error("expected an indented block");
          cases.push([condition, suite(rows[pos].indent, inFunction)]);
          if (fallback) break;
        }
        execute = env => {
          for (const [condition, inner] of cases)
            if (condition(env).n) return block(inner, env);
        };
      } else if (p.take("for")) {
        const id = p.name();
        p.need("in");
        p.need("range");
        const args = p.list(p.expr);
        if (!args.length || args.length > 3) throw Error("range expects 1 to 3 arguments");
        const inner = nested();
        execute = env => {
          const values = args.map(read => read(env));
          if (values.some(x => x.d !== 1n)) throw Error("range expects integers");
          const [start, stop, by = 1n] = (values.length === 1 ? [zero, ...values] : values).map(x => x.n);
          if (!by) throw Error("range step cannot be zero");
          const past = x => by > 0n ? x >= stop : x <= stop;
          if (!past(start + 1000n * by)) throw Error("range exceeds 1,000 iterations");
          for (let i = start; !past(i); i += by) {
            env.set(id, new LoomaNumber(i));
            const result = block(inner, env);
            if (result) return result;
          }
        };
      } else {
        const id = p.name();
        p.need("=");
        const value = p.expr();
        p.done();
        execute = env => { env.set(id, value(env)); };
      }
      body.push({at, execute});
    }
    return body;
  }

  function block(body, env) {
    for (const {at, execute} of body) {
      tick(at);
      const result = execute(env);
      if (result) return result;
    }
  }
  try {
    scan();
    block(suite(0, false), globals);
    return output;
  } catch (error) {
    const reason = error instanceof RangeError ? "program is too deeply nested" : error.message;
    throw Error("line " + line + ": " + reason);
  }
}
