# 05 - Compiler Design (GATE 2027 CS)

**Weight:** about 2-3 marks (1-2 questions; PrepWiser counts 75 official questions from 2011 to 2026). Small but very scoring and highly predictable.
**Official 2027 syllabus (unchanged from 2026):** *Lexical analysis, parsing, syntax-directed translation. Runtime environments. Intermediate code generation. Local optimisation. Data flow analyses: constant propagation, liveness analysis, common subexpression elimination.*

## Contents
0. Textbooks and resources
1. Phases of a compiler
2. Lexical analysis
3. Parsing basics: grammars, FIRST and FOLLOW
4. Top-down parsing (recursive descent, LL(1))
5. Bottom-up parsing (shift-reduce, LR(0), SLR, LALR, CLR)
6. Operator precedence, ambiguity and error handling
7. Syntax-directed translation
8. Runtime environments
9. Intermediate code generation
10. Local optimisation and code generation
11. Data flow analysis
12. Quick tables and traps
13. Practice problems with solutions
14. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Standard text | *Compilers: Principles, Techniques and Tools* (the "Dragon Book") - Aho, Lam, Sethi, Ullman |
| Shorter text | *Principles of Compiler Design* - Aho and Ullman; *Compiler Design in C* - Allen Holub |
| Modern | *Engineering a Compiler* - Cooper and Torczon |
| Free video | NPTEL Compiler Design (IIT Kharagpur / IIT Madras); Stanford CS143 lectures |
| Notes and formula sheets | PrepWiser compiler design notes (10 concepts, 5 topics) and formula sheet; IAE Academy parsing notes with 41 solved PYQs; GATEiit; A2Z Prep; GATEguide |

The three data-flow analyses (constant propagation, liveness, common subexpression elimination) have been named in the syllabus since 2021 and remain in 2027.

---

# 1. PHASES OF A COMPILER

| Phase | Input -> Output | Main tools |
|---|---|---|
| 1. **Lexical analysis** (scanner) | characters -> tokens | regular expressions, DFA |
| 2. **Syntax analysis** (parser) | tokens -> parse tree | context-free grammar |
| 3. **Semantic analysis** | parse tree -> annotated tree | symbol table, type checking, SDT |
| 4. **Intermediate code generation** | -> three-address code, etc. | |
| 5. **Code optimisation** | IR -> better IR | data flow analysis |
| 6. **Code generation** | IR -> target code | register allocation |

- **Front end** (analysis: phases 1-3, machine independent), **back end** (synthesis: code generation, machine dependent). **Symbol table** and **error handler** are used by all phases.
- **Pass** = one traversal of the program; one pass can contain many phases.
- **Cross compiler:** runs on one machine, produces code for another. **Bootstrapping:** compiling a compiler with itself. **Interpreter** executes directly; **assembler** converts assembly to machine code; **linker** combines object files; **loader** places the program in memory; **preprocessor** handles macros and includes.
- **Lexical errors:** illegal characters. **Syntax errors:** missing parenthesis. **Semantic errors:** type mismatch, undeclared variable. **Logical errors:** not detected by the compiler.
- Error recovery: panic mode, phrase-level, error productions, global correction.

---

# 2. LEXICAL ANALYSIS

- The scanner reads the source characters and produces **tokens** (token name, attribute value). **Lexeme:** the character sequence matched. **Pattern:** the rule (usually a regular expression) describing the lexemes.
- Example: `count = 10;` yields tokens: identifier (`count`), assignment operator, number (10), separator.
- It removes whitespace and comments, tracks line numbers, and handles preprocessing for the parser.
- Specified with **regular expressions**, implemented as a **DFA** (or NFA converted to DFA). Tools: Lex/Flex.
- **Longest match rule** (maximal munch): choose the longest prefix that matches; ties are resolved by the **earlier rule** (e.g. keywords listed before identifiers).
- **Input buffering:** two-buffer scheme with sentinels; lookahead pointer and lexeme-begin pointer.
- **Counting tokens** in a code fragment is a frequent GATE question. Rules: every keyword, identifier, constant, operator and punctuation mark is one token; a string literal (in quotes) is one token; comments and whitespace are none. Example: `int a = b + 5;` has 7 tokens: `int`, `a`, `=`, `b`, `+`, `5`, `;`. `printf("%d", x);` has 7 tokens: `printf`, `(`, `"%d"`, `,`, `x`, `)`, `;`.
- Operators like `++`, `==`, `->`, `<=` are single tokens.
- The lexical analyzer cannot detect unbalanced parentheses or check nested structure (that needs a CFG).
- Why separate lexing from parsing: simpler design, efficiency (DFA is fast), portability.

---

# 3. PARSING BASICS

## 3.1 Grammar recap
- CFG \( G=(V,T,P,S) \); derivations; parse trees; ambiguity (see Theory of Computation notes).
- **Left recursion** (\( A\to A\alpha \)) breaks top-down parsers. Eliminate: \( A\to A\alpha\,|\,\beta \) becomes \( A\to\beta A' \), \( A'\to\alpha A'\,|\,\varepsilon \).
- **Left factoring:** \( A\to\alpha\beta_1\,|\,\alpha\beta_2 \) becomes \( A\to\alpha A' \), \( A'\to\beta_1\,|\,\beta_2 \). Needed to make a grammar suitable for predictive parsing.
- Left-recursion removal does not change the language but changes the associativity of the parse tree structure (left-assoc becomes right-recursive grammar; use attributes to restore).

## 3.2 FIRST
\( FIRST(\alpha) \) = set of terminals that can begin strings derived from \( \alpha \), plus \( \varepsilon \) if \( \alpha\Rightarrow^*\varepsilon \).
1. \( FIRST(a)=\{a\} \) for a terminal.
2. For \( A\to X_1X_2\cdots X_k \): add \( FIRST(X_1)\setminus\{\varepsilon\} \); if \( \varepsilon\in FIRST(X_1) \), add \( FIRST(X_2)\setminus\{\varepsilon\} \), and so on; add \( \varepsilon \) if all \( X_i \) are nullable.
3. If \( A\to\varepsilon \), add \( \varepsilon \) to \( FIRST(A) \).

## 3.3 FOLLOW
\( FOLLOW(A) \) = set of terminals that can appear immediately to the right of A in some sentential form.
1. Add \( \$ \) to \( FOLLOW(S) \).
2. For \( B\to\alpha A\beta \): add \( FIRST(\beta)\setminus\{\varepsilon\} \) to \( FOLLOW(A) \).
3. For \( B\to\alpha A \), or \( B\to\alpha A\beta \) with \( \varepsilon\in FIRST(\beta) \): add \( FOLLOW(B) \) to \( FOLLOW(A) \).
- \( FOLLOW \) never contains \( \varepsilon \); \( FIRST \) may.

### Worked example
Grammar: \( S\to AB,\ A\to a\,|\,\varepsilon,\ B\to b\,|\,\varepsilon \).
- \( FIRST(A)=\{a,\varepsilon\} \), \( FIRST(B)=\{b,\varepsilon\} \), \( FIRST(S)=\{a,b,\varepsilon\} \).
- \( FOLLOW(S)=\{\$\} \); \( FOLLOW(A)=FIRST(B)\setminus\{\varepsilon\}\cup FOLLOW(S)=\{b,\$\} \); \( FOLLOW(B)=FOLLOW(S)=\{\$\} \).

Another: \( E\to TE',\ E'\to+TE'\,|\,\varepsilon,\ T\to FT',\ T'\to*FT'\,|\,\varepsilon,\ F\to(E)\,|\,id \):
| Symbol | FIRST | FOLLOW |
|---|---|---|
| E | \( \{(,id\} \) | \( \{),\$\} \) |
| E' | \( \{+,\varepsilon\} \) | \( \{),\$\} \) |
| T | \( \{(,id\} \) | \( \{+,),\$\} \) |
| T' | \( \{*,\varepsilon\} \) | \( \{+,),\$\} \) |
| F | \( \{(,id\} \) | \( \{*,+,),\$\} \) |

---

# 4. TOP-DOWN PARSING

- Builds the parse tree from the root, producing a **leftmost derivation**.
- **Recursive descent:** one procedure per non-terminal; may backtrack (exponential) unless predictive.
- **Predictive parser (non-recursive):** stack + input buffer + parse table \( M[A,a] \). No backtracking.

## 4.1 LL(1) grammar
**LL(1):** scans input **L**eft to right, produces a **L**eftmost derivation, **1** symbol lookahead.
- **Table construction:** for each production \( A\to\alpha \):
  - for each terminal \( a\in FIRST(\alpha) \): put \( A\to\alpha \) in \( M[A,a] \);
  - if \( \varepsilon\in FIRST(\alpha) \): for each \( b\in FOLLOW(A) \) (including \$): put \( A\to\alpha \) in \( M[A,b] \).
- **Grammar is LL(1) iff no cell has two productions.** Equivalent condition: for each pair \( A\to\alpha\,|\,\beta \): (1) \( FIRST(\alpha)\cap FIRST(\beta)=\emptyset \); (2) at most one of \( \alpha,\beta \) derives \( \varepsilon \); (3) if \( \beta\Rightarrow^*\varepsilon \), then \( FIRST(\alpha)\cap FOLLOW(A)=\emptyset \).
- **Not LL(1)** if: ambiguous, left-recursive, not left-factored (common prefix), or the conditions above fail. The dangling-else grammar is not LL(1).
- Every LL(1) grammar is LR(1) (indeed, LL(k) is a subset of LR(k)); some LR grammars are not LL. Every LL(1) grammar is **unambiguous**.
- Parser steps: if the top of the stack is a terminal, match it with the input; if a non-terminal, look up \( M[A,a] \) and replace A with the right side reversed (leftmost symbol on top); accept on \$ with an empty stack.
- Time \( O(n) \) for LL(1). **Error recovery:** panic mode using FOLLOW/synchronizing sets.
- Number of non-empty entries in the table = total number of productions counted over their FIRST/FOLLOW terminals.

### Example table (expression grammar above)
| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| E | \( E\to TE' \) | | | \( E\to TE' \) | | |
| E' | | \( E'\to+TE' \) | | | \( E'\to\varepsilon \) | \( E'\to\varepsilon \) |
| T | \( T\to FT' \) | | | \( T\to FT' \) | | |
| T' | | \( T'\to\varepsilon \) | \( T'\to*FT' \) | | \( T'\to\varepsilon \) | \( T'\to\varepsilon \) |
| F | \( F\to id \) | | | \( F\to(E) \) | | |

---

# 5. BOTTOM-UP PARSING

- Builds the tree from the leaves up, tracing a **rightmost derivation in reverse**. Uses a stack; actions: **shift** (push next input), **reduce** (replace a handle \( \alpha \) on top with \( A \) for \( A\to\alpha \)), **accept**, **error**.
- **Handle:** the substring matching the right side of a production whose reduction is a step in the reverse rightmost derivation. **Viable prefix:** a prefix of a right-sentential form that can appear on the stack.
- **Conflicts:** shift-reduce (S/R) and reduce-reduce (R/R). There is never a shift-shift conflict.
- More powerful than top-down: the LR family handles a larger class of grammars.

## 5.1 LR parser family
| Parser | Items | Reduce \( A\to\alpha\cdot \) on | Number of states | Can have conflicts |
|---|---|---|---|---|
| **LR(0)** | LR(0) items | **every** terminal and \$ | \( n_0 \) | S/R, R/R |
| **SLR(1)** | LR(0) items | terminals in \( FOLLOW(A) \) | same as LR(0) | S/R, R/R |
| **LALR(1)** | LR(1) items with same cores merged | the item's own lookaheads | same as LR(0) / SLR | R/R (never new S/R) |
| **CLR (LR(1))** | LR(1) items | the item's lookahead | most (\( \ge n_0 \)) | fewest |

- **Power of grammars accepted:** \( LR(0)\subset SLR(1)\subset LALR(1)\subset CLR(1) \). LL(1) \( \subset \) LR(1); LL(1) and LR(0) are incomparable in general (LL(1) allows \( \varepsilon \) productions that LR(0) cannot handle).
- **Number of states:** SLR = LALR = LR(0) automaton. CLR has the most states (LALR merges CLR states with identical cores). \( \#LR(0)=\#SLR=\#LALR\le\#CLR \).
- LALR merging cannot introduce new shift-reduce conflicts (a shift-reduce conflict in the merged state would exist in one of the originals) but **can introduce reduce-reduce conflicts**.
- Parse tables: ACTION (shift s_i, reduce r_j, accept, error) for terminals, GOTO for non-terminals.
- **Canonical collection:** start from the augmented grammar \( S'\to S \); closure and goto operations.
- **YACC/Bison** generates LALR(1) parsers.

## 5.2 Building an LR(0)/SLR automaton
1. Augment: add \( S'\to S \).
2. **Closure(I):** for an item \( A\to\alpha\cdot B\beta \), add \( B\to\cdot\gamma \) for every production of B (repeat).
3. **Goto(I,X):** move the dot over X in all items with the dot before X, then take the closure.
4. Table: shift on terminal edge, goto on non-terminal edge; item \( A\to\alpha\cdot \) gives reduce (all terminals for LR(0); \( FOLLOW(A) \) for SLR); \( S'\to S\cdot \) gives accept on \$.
- A state with items \( A\to\alpha\cdot \) and \( B\to\beta\cdot a\gamma \) on terminal a has an S/R conflict (LR(0), and SLR if \( a\in FOLLOW(A) \)). Two completed items give R/R (LR(0); SLR if the FOLLOW sets intersect).

### Worked example (S/R conflict in SLR)
Grammar: \( S\to L=R\,|\,R,\ L\to *R\,|\,id,\ R\to L \). State with items \( S\to L\cdot=R \) and \( R\to L\cdot \): \( = \in FOLLOW(R) \), so SLR sees a shift-reduce conflict on `=`. The grammar is unambiguous and LR(1)/LALR(1), but **not SLR(1)**.

### LR(1) items
\( [A\to\alpha\cdot\beta,\,a] \): reduce only if the next input is a. Closure: for \( [A\to\alpha\cdot B\beta,\,a] \) add \( [B\to\cdot\gamma,\,b] \) for each \( b\in FIRST(\beta a) \).

## 5.3 Operator precedence parsing
- Works for operator grammars (no \( \varepsilon \) productions, no two adjacent non-terminals in any right side). Uses precedence relations \( \lessdot,\ \doteq,\ \gtrdot \) between terminals. Simple, but covers a smaller class; cannot handle unary minus easily.
- Number of parse table entries grows with the square of the number of terminals.

## 5.4 Ambiguity and parsers
- An **ambiguous grammar is not LR(k) for any k** (so it cannot be LL(1) either); but parser generators allow precedence and associativity declarations to resolve conflicts.
- To make an expression grammar unambiguous: layer non-terminals by precedence (low precedence at the top), left-recursion for left-associative operators, right-recursion for right-associative operators (e.g. `^`).
- A grammar can be unambiguous and still not LR(1) (e.g. \( \{ww^R\} \) grammar is unambiguous but not LR(k) because the middle must be guessed).

## 5.5 Comparison of parsing methods
| | Top-down LL(1) | Bottom-up LR |
|---|---|---|
| Derivation | leftmost | rightmost reversed |
| Direction | root to leaves | leaves to root |
| Left recursion | not allowed | allowed |
| Class of grammars | smaller | larger |
| Decision made | before reading the production's body (predict) | after the whole body is seen (reduce) |
| Typical tool | hand-written, ANTLR | YACC, Bison |

---

# 6. SYNTAX-DIRECTED TRANSLATION (SDT)

## 6.1 Syntax-directed definitions (SDD)
Attach **attributes** to grammar symbols and **semantic rules** to productions.
- **Synthesized attribute:** computed from the attributes of the **children** (and the node itself); passes information **up**. Example: expression value \( E.val=E_1.val+T.val \).
- **Inherited attribute:** computed from the parent and/or **siblings**; passes information down or sideways. Example: type declaration \( L.in=T.type \).
- **S-attributed SDD:** only synthesized attributes. Can be evaluated bottom-up during LR parsing (when reducing). Every S-attributed definition is also L-attributed.
- **L-attributed SDD:** inherited attributes depend only on the parent's inherited attributes and **left siblings** (so evaluation works in a single left-to-right depth-first pass; fits top-down/LL parsing, and can be done in bottom-up with marker non-terminals).
- **Dependency graph:** nodes = attribute instances; edges = dependencies. The order of evaluation is a topological sort; a cycle in the dependency graph means the SDD is circular (not well defined).
- **Annotated parse tree:** parse tree with attribute values.

## 6.2 SDT schemes (translation schemes)
- Semantic **actions** (code in braces) embedded at positions in the production body; executed when the parser reaches that point.
- For bottom-up parsing (postfix SDT), actions are at the right end of productions.

### Example: infix to postfix SDT
\( E\to E+T\ \{print('+')\} \), \( E\to T \), \( T\to T*F\ \{print('*')\} \), \( T\to F \), \( F\to id\ \{print(id.name)\} \).
For `a + b * c`, output is `a b c * +`. Actions run in the order of reductions.

### Worked example: number of reductions
For a bottom-up parser with action at each reduction, an input requiring 7 reductions prints 7 times in a postfix SDT.

## 6.3 Typical uses
Expression evaluation, building syntax trees, type checking, declaration processing, generating intermediate code, computing the number of nodes, counting.

---

# 7. RUNTIME ENVIRONMENTS

## 7.1 Storage organization
| Region | Contents |
|---|---|
| Code (text) | machine instructions |
| Static / global data | global and static variables (size known at compile time) |
| **Heap** | dynamic allocations (grows upward) |
| **Stack** | activation records (grows downward) |

## 7.2 Activation records (stack frames)
Typical fields: **return value**, **actual parameters**, **control (dynamic) link** (caller's frame), **access (static) link** (lexically enclosing scope's frame), **saved machine status** (registers, return address), **local variables**, **temporaries**.
- A new record is pushed on a call and popped on return.
- **Activation tree:** a tree showing the calls. The stack always holds the path from the root to the current activation.
- **Frame/stack pointer** (fp, sp) for addressing locals via offsets.

## 7.3 Scope and access to non-local names
- **Static (lexical) scope:** a name refers to the declaration in the nearest enclosing block in the program text. Languages with nested procedures (Pascal) use **access links**; the **display** (an array of pointers by nesting depth) gives \( O(1) \) access.
- **Dynamic scope:** a name resolves via the most recent active binding at runtime (the call chain), using the **control (dynamic) link**.
- C is statically scoped and has no nested functions.
- Worked trace (static vs dynamic): `int x=10; void f(){print(x);} void g(){int x=20; f();}`. Static scope prints 10; dynamic scope prints 20.

## 7.4 Parameter passing
| Mode | Behaviour |
|---|---|
| Call by value | copy of the actual parameter; no effect on the caller |
| Call by reference | address passed; changes visible; aliasing possible |
| Copy-restore (copy-in copy-out) | copy in, copy back out on return; differs from call-by-reference with aliasing |
| Call by name | the expression is re-evaluated at each use (macro-like; "thunks"); classic example is Jensen's device |

- Trace questions: swapping `swap(i, a[i])` gives different results under value, reference, copy-restore and name.

## 7.5 Memory management
- **Stack allocation** (LIFO) for locals; **heap** for dynamic data (malloc/free, new).
- **Garbage collection:** reference counting (cannot reclaim cycles), mark-and-sweep, copying collection.
- **Dangling reference:** pointer to freed storage. Heap fragmentation; first-fit, best-fit.
- A recursive function with depth d uses d activation records.

---

# 8. INTERMEDIATE CODE GENERATION

## 8.1 Forms of intermediate representation
- **Syntax tree / DAG:** a DAG shares identical subexpressions (common subexpression detection). For `a + a*(b-c) + (b-c)*d` the DAG has the node `b-c` shared.
- **Postfix notation.**
- **Three-address code (TAC):** at most one operator on the right: `x = y op z`. Operands are names, constants or compiler temporaries.
  - Instructions: assignment `x = y op z`, copy `x = y`, unary `x = op y`, unconditional jump `goto L`, conditional jump `if x relop y goto L`, indexed `x = y[i]`, `x[i] = y`, address and pointer `x = &y`, `x = *y`, procedure `param x`, `call p, n`, `return y`.
- **Representations of TAC:**
| Representation | Fields | Notes |
|---|---|---|
| **Quadruples** | op, arg1, arg2, result | easy to move code around (optimization) |
| **Triples** | op, arg1, arg2 | result referenced by instruction number; movement requires renumbering |
| **Indirect triples** | list of pointers to triples | allows reordering without renumbering |
- Space: triples use less than quadruples (no result field). Quadruple count equals the number of TAC instructions; the number of temporaries equals number of operators (for expressions without sharing).
- **Static single assignment (SSA):** each variable assigned exactly once; \( \phi \)-functions at join points.

## 8.2 Translating expressions
For `x = a + b * c - d`: 
```
t1 = b * c
t2 = a + t1
t3 = t2 - d
x  = t3
```
- Number of temporaries (naive) = number of operators = 3.
- **Array references:** for a 1-D array `A[i]` with base address \( base \) and element width w: address \( = base+(i-low)\cdot w \). For 2-D row-major with \( n_2 \) columns: \( base+((i-low_1)\cdot n_2+(j-low_2))\cdot w \). Three-address code: `t1 = i * n2; t2 = t1 + j; t3 = t2 * w; t4 = base[t3]` style.
- **Boolean expressions:** (a) numerically (true=1, false=0), (b) by flow of control (jumps) using **short-circuit** evaluation; `a < b || c < d && e < f` generates conditional jumps with labels, no value computation.

## 8.3 Control flow and backpatching
- `if (B) S1 else S2`: B's code jumps to the true or false label; after S1, `goto next`.
- `while (B) S`: begin label, B's jumps, S, `goto begin`.
- **Backpatching:** generate jumps with unspecified targets, keep lists (truelist, falselist), and fill them when the target label becomes known; avoids a second pass. Functions: `makelist(i)`, `merge(p1,p2)`, `backpatch(p,i)`.
- **Counting basic blocks and instructions** in generated code is a common question.
- A statement `if (a<b) x=1; else x=2;` generates: `if a<b goto L1; goto L2; L1: x=1; goto L3; L2: x=2; L3:`.
- **Switch statements:** sequence of tests or jump table.
- **Procedure calls:** `param` instructions, then `call`; the callee builds its activation record.

## 8.4 Type checking and declarations (brief)
- **Type expressions**, type equivalence (structural vs name), coercion, overloading, polymorphism.
- **Symbol table:** hash table keyed by name; stores type, scope, offset; scoped by nesting (stack of tables). Operations: insert, lookup (\( O(1) \) with hashing).
- Offsets: in a record/frame, each field gets an offset computed from the sizes of earlier fields (plus alignment).

---

# 9. LOCAL OPTIMISATION AND CODE GENERATION

## 9.1 Basic blocks and flow graphs
- **Basic block:** maximal straight-line sequence with one entry (the first instruction) and one exit (the last), no jumps into the middle or out of the middle except at the end.
- **Finding leaders:** (1) the first instruction; (2) any instruction that is the **target** of a jump; (3) any instruction **immediately after** a jump. Each leader starts a basic block, which extends to just before the next leader.
- **Flow graph:** nodes are basic blocks; an edge B -> C if C can follow B (a fall-through or a jump). Add entry/exit nodes.
- **Loops:** natural loops via back edges (an edge whose head dominates its tail). **Dominators:** d dominates n if every path from the entry to n goes through d.

### Worked example
Code:
```
1: i = 0
2: if i >= 10 goto 7
3: a[i] = 0
4: i = i + 1
5: goto 2
6: x = 1      (unreachable)
7: print i
```
Leaders: 1 (first), 2 (target of jump at 5), 6 (follows the jump at 5), 7 (target of the jump at 2), 3 (follows the conditional jump at 2). Blocks: B1 {1}, B2 {2}, B3 {3,4,5}, B4 {6}, B5 {7}. Back edge B3 -> B2 forms a loop.

## 9.2 Local (within a basic block) optimisations
- **Common subexpression elimination:** reuse a previously computed value. `t1 = a+b; t2 = a+b` becomes `t2 = t1` (if a and b are unchanged in between). Detected with **value numbering** or a **DAG** for the block.
- **Dead-code elimination:** remove assignments to variables never used afterwards (use liveness).
- **Constant folding:** evaluate constant expressions at compile time (`x = 2*3` becomes `x = 6`).
- **Copy propagation:** after `x = y`, replace uses of x with y.
- **Algebraic simplification:** `x*1`, `x+0`, `x*2` -> `x<<1`. **Strength reduction:** replace costly operations with cheaper ones (multiply by shift/add).
- **Peephole optimisation:** inspect a small window of instructions: redundant loads/stores, jump over jump, unreachable code, use of machine idioms.
- **DAG construction** for a basic block: node for each operand/operator; node reuse equals common subexpressions; the number of nodes in the DAG shows the minimum number of instructions. The **number of temporaries** and instruction **ordering** (topological order of the DAG) affect register use.

## 9.3 Global and loop optimisations (conceptual)
- **Code motion** (loop-invariant): hoist computations that produce the same value in every iteration.
- **Induction-variable elimination** and strength reduction in loops.
- **Loop unrolling**, function inlining, tail-call elimination.
- **Partial redundancy elimination.**

## 9.4 Code generation
- Choose instruction selection, register allocation (graph colouring: nodes = live ranges; edges = interfering ranges; colours = registers; \( k \) registers need k-colourability; spill if not colourable), instruction ordering.
- **Register allocation by graph colouring:** variables live at the same time interfere. The minimum number of registers needed (without spilling) = chromatic number of the interference graph.
- **Sethi-Ullman** labelling gives the minimum number of registers for evaluating an expression tree: leaf (left child) = 1, leaf (right child) = 0; internal node: if the children's labels differ, take the max; if equal, label + 1.
- **Liveness** determines when a register can be reused.

---

# 10. DATA FLOW ANALYSIS (named in the 2027 syllabus)

## 10.1 Framework
- Analyse how information flows along the control-flow graph (CFG). For each basic block B define \( IN[B] \), \( OUT[B] \), and per-block \( GEN[B] \), \( KILL[B] \).
- **Transfer function:** \( OUT[B]=GEN[B]\cup(IN[B]\setminus KILL[B]) \) (forward analyses), or \( IN[B]=USE[B]\cup(OUT[B]\setminus DEF[B]) \) (backward).
- **Meet operator:** union (may analyses) or intersection (must analyses).
- Solved iteratively until a **fixed point** (round-robin or worklist); converges because the lattice is finite and the functions are monotone. Iterating in reverse postorder (forward) or postorder (backward) is fastest; for reducible flow graphs, the number of passes is bounded by the loop-nesting depth plus a constant.

## 10.2 Summary table
| Analysis | Direction | Meet | Domain | Goal |
|---|---|---|---|---|
| **Reaching definitions** | forward | \( \cup \) | sets of definitions | which definitions may reach a point (constant folding/propagation, def-use) |
| **Live variable analysis (liveness)** | **backward** | \( \cup \) | sets of variables | which variables may be used later (dead code, register allocation) |
| **Available expressions** | forward | \( \cap \) | sets of expressions | which expressions have already been computed (**common subexpression elimination**) |
| **Very busy (anticipable) expressions** | backward | \( \cap \) | expressions | code hoisting |
| **Constant propagation** | forward | pointwise meet in a lattice (\( \bot,\ c,\ \top \)) | variable -> constant | replace variables by known constants |

## 10.3 Live variable analysis
- Variable v is **live** at point p if its current value may be used along some path from p before being redefined.
- Equations (backward, may): \( OUT[B]=\bigcup_{S\in succ(B)}IN[S] \); \( IN[B]=USE[B]\cup(OUT[B]\setminus DEF[B]) \), where USE = variables used in B before any definition in B, and DEF = variables defined in B.
- Initial: \( OUT[exit]=\emptyset \), all \( IN=\emptyset \).
- Applications: dead-code elimination, register allocation (interference graph).

### Worked example
Blocks: B1: `a = 1; b = 2` -> B2: `c = a + b; d = c - a` -> B3: `print d`.
- B3: USE={d}, DEF={}: IN[B3]={d}; OUT[B3]={}.
- B2: OUT[B2]={d}; USE={a,b} (used before def), DEF={c,d}; \( IN[B2]=\{a,b\}\cup(\{d\}\setminus\{c,d\})=\{a,b\} \).
- B1: OUT[B1]={a,b}; DEF={a,b}; USE={}; IN[B1]={}.
Variable c is dead after its use inside B2 (not live at block exit).

## 10.4 Reaching definitions
- A definition d of x **reaches** a point p if there is a path from d to p on which x is not redefined.
- \( IN[B]=\bigcup_{P\in pred(B)}OUT[P] \); \( OUT[B]=GEN[B]\cup(IN[B]\setminus KILL[B]) \). Initialize \( OUT[B]=\emptyset \) (entry also empty).
- Use: constant propagation, loop-invariant detection, use-def chains.

## 10.5 Available expressions and common subexpression elimination
- Expression \( x\ op\ y \) is **available** at p if on every path to p it has been computed and neither x nor y was redefined afterwards.
- \( IN[B]=\bigcap_{P\in pred(B)}OUT[P] \); \( OUT[B]=e\_gen[B]\cup(IN[B]\setminus e\_kill[B]) \). Initialize \( IN[entry]=\emptyset \) and \( OUT[B]=U \) (the universal set of all expressions) for other blocks to make the intersection correct.
- If \( x\ op\ y \) is available at a point where it is recomputed, replace the second computation with the stored result: this is **global common subexpression elimination**.

## 10.6 Constant propagation
- Each variable gets a value in the lattice: **\( \top \) (undefined/unknown yet)**, a **constant c**, or **\( \bot \) (not a constant, NAC)**. Meet: \( c\wedge c=c \); \( c_1\wedge c_2=\bot \) if \( c_1\ne c_2 \); \( \top\wedge x=x \); \( \bot\wedge x=\bot \).
- Forward analysis. At a join, a variable remains a constant only if it has the same constant value on **all** incoming paths.
- Constant propagation (together with folding) turns `x = 3; y = x + 4` into `y = 7`.
- It is **not distributive**: the classic example `if (c) {a=1;b=2} else {a=2;b=1}; z = a+b;` gives z = 3 in reality, but the data flow solution says \( \bot \) for z, because a and b are each \( \bot \) at the join. (Distributive frameworks give the exact MOP solution; constant propagation gives only a safe approximation.)
- **MOP vs MFP:** meet-over-all-paths is the ideal; the maximal-fixed-point solution is safe, and equals MOP for distributive frameworks.

## 10.7 Comparison summary
| Analysis | May/Must | Used for |
|---|---|---|
| Reaching definitions | may | constant propagation, copy propagation |
| Liveness | may | dead-code elimination, register allocation |
| Available expressions | must | CSE |
| Anticipable expressions | must | partial redundancy elimination |
- "May" analyses use union and start from \( \emptyset \); "must" analyses use intersection and start from the universal set (except at the entry).

---

# 11. Quick tables and traps

## Parser comparison
| | LL(1) | LR(0) | SLR(1) | LALR(1) | CLR(1) |
|---|---|---|---|---|---|
| Lookahead | 1 | 0 | FOLLOW sets | exact (merged) | exact |
| Direction | top-down | bottom-up | bottom-up | bottom-up | bottom-up |
| Table states | n/a | \( n_0 \) | \( n_0 \) | \( n_0 \) | \( \ge n_0 \) |
| Power | weakest class of the five unless noted | | | | strongest |
| Example tool | ANTLR | | | YACC | |

## Traps
1. **FOLLOW(S) always contains \$**; FOLLOW never contains \( \varepsilon \).
2. LL(1) grammars can have \( \varepsilon \) productions; fill the \( \varepsilon \) entries using FOLLOW.
3. Left-recursive and ambiguous grammars are never LL(1); ambiguous grammars are never LR(k).
4. SLR, LALR and LR(0) have the **same number of states**; CLR can have more.
5. LALR can create reduce-reduce conflicts by merging, never new shift-reduce conflicts.
6. An LR(0) parser reduces on **every** terminal, SLR only on FOLLOW.
7. S-attributed implies L-attributed, not the converse.
8. A new leader is the instruction **after** a jump and the **target** of a jump.
9. A live-variable analysis runs **backward**; reaching definitions and available expressions run forward.
10. Available expressions use **intersection** and initialize interior blocks to the universal set.
11. Call-by-name re-evaluates the argument at each use.
12. Token counting: string literals are one token; `==`, `++` are one token.
13. Lexical analysis cannot check balanced parentheses.
14. Static scope depends on the program text; dynamic scope depends on the call stack.

---

# 12. Practice problems with solutions

1. **Tokens.** How many tokens in `if (a >= 10) { x = x + 1; }`? Tokens: `if`, `(`, `a`, `>=`, `10`, `)`, `{`, `x`, `=`, `x`, `+`, `1`, `;`, `}` = 14.
2. **FIRST/FOLLOW.** \( S\to aSb\,|\,\varepsilon \): \( FIRST(S)=\{a,\varepsilon\} \); \( FOLLOW(S)=\{b,\$\} \).
3. **LL(1).** \( S\to aS\,|\,a \): not LL(1) (both start with a); after left factoring \( S\to aS',\ S'\to S\,|\,\varepsilon \) it is LL(1).
4. **LL(1).** \( S\to iEtSS'\,|\,a,\ S'\to eS\,|\,\varepsilon,\ E\to b \) (dangling else): \( FOLLOW(S')\ni e \) and \( FIRST(S')\ni e \), so the cell \( M[S',e] \) holds two productions: not LL(1).
5. **LR(0) items.** Production \( A\to XYZ \) generates 4 items: \( A\to\cdot XYZ,\ X\cdot YZ,\ XY\cdot Z,\ XYZ\cdot \). A production \( A\to\varepsilon \) generates one item \( A\to\cdot \).
6. **Number of items.** A grammar with productions of lengths 2, 3 and 1 (non-empty bodies) has \( 3+4+2=9 \) LR(0) items (a body of length k gives k+1 items).
7. **Conflicts.** \( S\to Aa\,|\,bAc\,|\,Bc\,|\,bBa,\ A\to d,\ B\to d \): LALR(1) has a reduce-reduce conflict, though CLR(1) does not (classic example of LALR merging).
8. **SDT.** For \( E\to E_1+T\{E.val=E_1.val+T.val\} \), the attribute is synthesized; the SDD is S-attributed.
9. **Inherited.** In \( D\to TL,\ L.in=T.type \), `L.in` is inherited (from a left sibling); the SDD is L-attributed.
10. **TAC.** `x = (a+b)*(a+b)` with a DAG: `t1 = a+b; x = t1*t1` (2 instructions, one temporary), versus 3 instructions without sharing.
11. **Leaders.** A program of 20 instructions with jumps at 5 (target 12), 9 (target 15) and 17 (target 3): leaders at 1, 3, 6 (after 5), 10 (after 9), 12, 15, 18 (after 17) = 7 basic blocks.
12. **Dominance.** In a loop `B1 -> B2 -> B3 -> B2`, B2 dominates B3; the edge B3 -> B2 is a back edge.
13. **Liveness.** At the exit, if only `y` is used later, then the assignment `x = 5` just before (with no other use of x) is dead code.
14. **Reaching definitions.** If block B has IN = {d1, d2}, GEN = {d3}, KILL = {d1}: OUT = {d3} union ({d1,d2} minus {d1}) = {d2, d3}.
15. **Available expressions.** At a join with predecessors OUT = {a+b, c*d} and {a+b}, the IN set is {a+b}.
16. **Parameter passing.** `void f(int x, int y){ x = x+1; y = y+x; }` with `a=1`, call `f(a,a)`. By value: a stays 1. By reference: x and y alias a: after x=x+1, a=2; y=y+x gives a = 2+2 = 4. Call by copy-restore: x=2, y=1+2=3 (y started at 1, x=2); copy-out order matters; typically a ends as 2 or 3 depending on the order.
17. **Scope.** In the static vs dynamic trace in section 7.3, static gives 10, dynamic 20.
18. **Register allocation.** An interference graph that is a triangle (3 mutually live variables) needs 3 registers; with 2 registers one must spill.
19. **Sethi-Ullman.** For `a - (b + c*d)`: Labels: c,d leaves: right-side leaf of `c*d` gets 0, left gets 1 -> `c*d` = 1 (labels 1 and 0 differ, so max = 1); `b + (c*d)`: b = 1, c*d = 1 -> equal -> 2; `a - (...)`: a = 1, right = 2 -> max = 2. So 2 registers suffice.
20. **Grammar classes.** Which is true? \( LL(1)\subset LR(1) \): true; \( SLR(1)\subset LALR(1) \): true; \( LR(0)\subset SLR(1) \): true.

---

# 13. Study plan (about 1.5 weeks; small weightage, high predictability)

| Day | Focus | Practice |
|---|---|---|
| 1 | Phases, lexical analysis, token counting | 10 PYQs |
| 2-3 | FIRST, FOLLOW, LL(1) tables | 15 PYQs |
| 4-5 | LR(0), SLR, LALR, CLR; conflicts | 20 PYQs (practice building item sets) |
| 6 | SDT, S- and L-attributed | 10 PYQs |
| 7 | Runtime environments, intermediate code | 10 PYQs |
| 8-9 | Basic blocks, local optimisation, data flow (liveness, reaching definitions, available expressions, constant propagation) | 15 PYQs |

**Tips:** FIRST/FOLLOW and parser-state counting questions are mechanical; practise until they take under 3 minutes. Keep a one-page comparison of the five parsers and the data flow table.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Syllabus checks: GATEguide and ML Hub (Compiler Design unchanged; data flow analyses named since 2021)
- Notes and formula sheets: PrepWiser compiler design notes/formula sheet, IAE Academy parsing notes, GATEiit, A2Z Prep, GATEguide parsing article
(Notes are written in original wording; verify uncertain details against the Dragon Book.)
