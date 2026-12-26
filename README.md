# Gibra + Looma

**How many different instructions can give the same answer, even when their execution is unpredictable?**

Gibra is a little machine made of random marks. Looma is a small Python-like language that runs arithmetic through Gibra. Try a calculation twice and compare the two strings of marks that the machine actually used.

## Try the calculator

[Download the project ZIP](https://github.com/dheerajmantha/gibra-looma/archive/refs/heads/main.zip), unpack it and open **[calculator.html](calculator.html)** in a modern browser. It works offline. No install, server or account is needed.

1. Click **Run again**. The default expression is `(12 + 9) × 2`. Compare the two words and follow the path to the final mark.
2. Set **Extra loops per operation** to **32 loops**. The machine executes a longer random word that still selects the same operation.
3. Switch to **Program**. Edit the source and run it. Expand **Inspect the digit work** to see a word used inside the arithmetic.

```python
def total(price, quantity):
    return price * quantity

print(total(6, 7))
print(0.1 + 0.2)
print(10 / 3)
```

The outputs are `42`, `0.3` and `10/3`. Looma keeps exact fractions.

## What emerged from the gibberish?

The first experiment drew nine marks from 1,632 possibilities. Each mark can serve as either the current state or the next instruction. A table assigns one, two or three possible outputs to each pair. The machine draws afresh whenever a pair allows several outcomes.

The survey ran **every one of the 66,429 strings of length one through five** from every starting mark. It compared exact output probabilities. It had no desired operation, target number, example answer or reward for counting.

One five-mark word was especially useful.

```text
ハ⊙ ハ⊙ α⌁ α⌁ α⌁
```

Start at `ハ⊙` and it ends at `□2`. Start anywhere else and it ends at `°η`. It acts like a test for one particular input. A second word makes precisely the same distinction using two different output marks.

From the drawn starting mark, **2,024** words take more than one possible path to a single certain endpoint. Four pairs of words are interchangeable in a stronger sense. Their full output probabilities match from *every* starting mark. In ten more fresh draws, all ten had branching words with certain endpoints, and five had globally interchangeable pairs.

The [experiment notes](EXPERIMENT.md) include the rules, quantitative results, controls and limitations. The [first raw table](data/first/draw.json), [survey](data/first/survey.json) and [ten replication draws](data/replications.json) are included.

## How it became a calculator

After the survey, the compiler assigns the four largest groups of branching words with certain endpoints to arithmetic operators. Every operator word starts at `ハ⊙` in this draw.

| Looma operator | Terminal mark | Short spellings |
| --- | --- | ---: |
| `+` | α⌁ | 498 |
| `-` | 口~ | 356 |
| `*` | प◌ | 322 |
| `/` | 5∘ | 224 |

Two real runs of `6 * 7` used these spellings. The final mark in the **path** selects multiplication.

```text
word   口~  ハ⊙  5∘  प◌  ハ⊙
path   ハ⊙ → α⌁ → प◌ → α⌁ → α⌁ → प◌

word   7⊙  口~  5∘  प◌  ◌月
path   ハ⊙ → ◌月 → प◌ → α⌁ → α⌁ → प◌
```

Gibra also performs digit work. The compiler found three marks with 22 distinct input-output rules. Joining words gave all 27 possible single-input maps on those marks. The arithmetic engine uses these maps to compute base-three digits, carries and borrows. A test replaces a carry word and makes `2 + 1` come out as `0`. The word choice matters.

The downloaded calculator runs in JavaScript. The reference interpreter runs in Python. Both use the same recorded table and library. Human choices include the interaction model, what to measure, the operator meanings, the arithmetic algorithms and the language grammar. This experiment demonstrates controlled variability in software. It makes no claim about faster hardware, general intelligence or LLM performance.

## Run from a terminal

Python 3.10+ with the standard library is enough. Run these commands from the repository root.

```sh
python3 -m looma calc "6 * 7" --trace
python3 -m looma calc "6 * 7" --trace --seed 41
python3 -m looma calc "6 * 7" --trace --padding 32
python3 -m looma run examples/calculator.looma
python3 -m looma run examples/sequence.looma
python3 -m looma serve
```

The last command serves the Python version at [127.0.0.1:8080](http://127.0.0.1:8080/). Stop it with Ctrl+C. On Windows, use `py` in place of `python3`.

Looma supports decimal numbers, exact arithmetic, variables, comparisons, `if/elif/else`, `for i in range(...)`, functions, `return`, comments and `print`. Use spaces for indentation and one statement per line for compatibility with the browser edition. It is a numeric language with bounded execution. It has no module imports, file access or general Python libraries.

## Give it fresh gibberish

```sh
python3 discover.py --fresh --out trials/mine
python3 probe.py 88333 --draw trials/mine/draw.json
```

Use a new output folder for each trial. The generator saves the draw before analysis. Indices such as `88333` follow the marks in draw order. Try the same word in the original world with `python3 probe.py 88333`.

To try making an arithmetic library from your new table, run the following **separate** step.

```sh
python3 build.py trials/mine
python3 -m looma calc "(12 + 9) * 2" --world trials/mine --trace
python3 bundle.py --world trials/mine --output trials/mine/calculator.html
```

Some draws lack the required operations at this search depth. The compiler reports that outcome and preserves the table. The survey works independently of the compiler.

## Verify

```sh
python3 -m unittest discover -s tests -v
python3 build.py --check
python3 bundle.py --check
python3 replicate.py
```

For an optional test of the standalone browser engine, use Node 18+ and run `node tests/browser.cjs`. No npm packages are needed.
