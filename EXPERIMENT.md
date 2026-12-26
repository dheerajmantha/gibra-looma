# When do different strings agree?

## 1. Freeze a random world

The generator in [looma/draw.py](looma/draw.py) combines 51 characters with 16 smaller marks in either order, yielding 1,632 possible glyphs. It samples nine distinct glyphs, one starting glyph and 81 interaction rules using the operating system's random source. The pool supplies names. The table supplies behavior.

For each current mark and incoming mark, the generator draws a cell size of one, two or three with probabilities 60%, 30% and 10%. It then samples that many distinct outputs uniformly. The table remains fixed. Each visit selects uniformly among the outputs in that cell. The current mark is the only memory within a word.

The first trial was recorded with `python3 discover.py --fresh --out data/first`. The raw table survives independently of the arithmetic library. The file names in this repository use zero-based indices into the table's mark list.

## 2. Catalogue behavior without a target

[The survey](looma/survey.py) enumerates all nonempty words through a fixed length, with no filtering by a preferred function. At length five this is 9 + 81 + 729 + 6,561 + 59,049 = **66,429 words**. For each word it computes a nine-by-nine table of endpoint probabilities, one row per possible starting mark. It also counts execution paths, including paths that rejoin.

Each additional mark averages one, two or three rows. Probabilities are stored as integer weights over a common denominator of 6⁵ = 7,776. This is exact because every possible branching factor divides six. Word lengths one through five share the denominator. Equality compares all 81 weights, with no sampling tolerance. The enumeration works backwards from suffixes. [The probe](probe.py) independently propagates fractions forwards.

The rule generator, length limit and choice of observables are assumptions. The catalogue uses exhaustive enumeration. There is no learning model or supplied task in that phase.

## 3. Findings from the first draw

| Measurement | Count |
| --- | ---: |
| Words | 66,429 |
| Words with a fork from the selected start | 63,060 |
| Words with one certain output from that start | 5,393 |
| Words with both a fork and one certain output from that start | 2,024 |
| Distinct probability distributions from that start | 32,012 |
| Distinct probability tables across all starts | 66,425 |
| Words giving a certain output for each possible input | 2 |
| Words giving the same distribution for all inputs | 0 |

### A pair of reliable tests

Two words produce a single, dependable result from each of the nine inputs. They both partition the inputs eight to one. This happened to isolate the randomly selected origin.

| Incoming word | If the starting mark is ハ⊙ | Otherwise |
| --- | --- | --- |
| `ハ⊙ ハ⊙ α⌁ α⌁ α⌁` | □2 | °η |
| `ハ⊙ ハ⊙ ハ⊙ α⌁ ◌月` | प◌ | 口~ |

Run `python3 probe.py 88333` or `python3 probe.py 88836` to inspect the two tests. They could detect a special input in a stream if a caller supplies one input at a time. They were named and interpreted after enumeration.

### Exact substitutes

Four pairs produce the same *distribution* from every start. For example, swap the first mark in these two words.

```text
प◌  □2  口~  5∘  प◌
◌月  □2  口~  5∘  प◌
```

Run `python3 probe.py 20542` and `python3 probe.py 60542`. All nine rows agree. Because the current mark contains all the state, either spelling can replace the other between any fixed prefix and suffix without changing the final distribution. Two individual executions can still differ.

### Steering the number of choices

Every ordered pair of start and end marks in this draw has at least 23 short branching words that connect them reliably. In particular, 109 words return from the selected start to itself, 101 of them exactly five marks long. The compiler can prepend any number of these five-mark loops to an operator word.

For a multiplication instruction with 32 loops this gives **322 × 101³² ≈ 4.43 × 10⁶⁶** different strings. Each loop has a fixed length, so separate choices produce distinct strings. The interpreter samples one loop at a time. This is a count of equivalent spellings derived by composition. Increasing the loop count increases execution time while preserving the operation.

## 4. Repeat with ten new draws

The [replication script](replicate.py) fixes ten new tables before scoring the first one and retains all of them. The main draw is separate. These are small descriptive results, with no estimate of how often a useful language will arise in general.

| Draw | Branch and rejoin from origin | Equivalent pairs across all starts | Certain endpoint per input |
| ---: | ---: | ---: | ---: |
| 1 | 1,078 | 0 | 0 |
| 2 | 539 | 2 | 0 |
| 3 | 1,128 | 76 | 20 |
| 4 | 788 | 0 | 0 |
| 5 | 2,730 | 3,633 | 99 |
| 6 | 613 | 0 | 1 |
| 7 | 933 | 0 | 0 |
| 8 | 842 | 39 | 8 |
| 9 | 2,666 | 585 | 68 |
| 10 | 1,353 | 0 | 1 |

Recheck the saved results with `python3 replicate.py`. Record a new batch with `python3 replicate.py --fresh --out my-draws.json`. All ten draws had branching words with a certain output from the designated start. Only five had globally interchangeable pairs at this depth.

## 5. Assign meanings and test them

[The compiler](looma/compile.py) separately repeats the enumeration for arithmetic. It ranks branching words with a certain endpoint from the chosen start by the size of each endpoint group. It maps the largest four groups to `+`, `-`, `*`, `/` in that order, with ties resolved by draw index. The terminal mark reached by executing a word selects the arithmetic operation. Each new operation initializes its own register at the origin.

The digit library considers every three-mark subset. It looks at the distinct mappings that stay within each subset with a certain outcome from each of the three inputs. It tries subsets in descending order of coverage, breaking ties by index, and checks which sets can implement all 27 mappings through composition. In the first draw the marks `5∘`, `口~` and `◌月` supply 22 directly. Composition supplies the remaining five. Every compiled word is checked by propagating all reachable endpoints forwards.

A rule like `120` maps input 0 to 1, 1 to 2 and 2 to 0. For the low column of 2 + 1, the arithmetic engine requests that rule for the digit and `001` for the carry. Applying both to 2 gives digit 0 and carry 1, or 10 in base three. Changing the carry word to an all-zero mapping makes the answer zero. A second control substitutes a subtraction word at the operator boundary. The expression 7 + 2 then gives 5. Both interventions are executable tests in [tests/test_gibra.py](tests/test_gibra.py).

The host supplies the interpreter, control flow, map selection, signs, comparison, base conversion, exact fraction reduction and simple zero or unit shortcuts. Division inverts the second fraction and uses multiplication. Small integer divisions may need no digit calls. The language permits 8,192 source bytes, 10,000 execution steps, 1,000 iterations per loop, 32 call levels and 128 outputs. Each run is limited to 150,000 digit calls and a nontrivial integer multiplication to 37,500 digit pairs. Only the first 100 arithmetic traces are displayed. Decimal output switches to exact fractions when more than 20 fractional digits would be needed.

The compiler is deliberately task-specific. The search supplied reusable behavior. The assignment of meaning, the base-three representation and the language are engineering choices made after that search.
