# 04 - Theory of Computation (GATE 2027 CS)

**Weight:** about 7-8 marks (roughly 4-5 questions; PrepWiser counts 114 official TOC questions from 2011 to 2026).
**Official 2027 syllabus (unchanged from 2026):** *Regular expressions and finite automata. Context-free grammars and push-down automata. Regular and context-free languages, pumping lemma. Turing machines and undecidability.*

## Contents
0. Textbooks and resources
1. Foundations: alphabets, strings, languages
2. Finite automata (DFA, NFA, epsilon-NFA, minimization)
3. Regular expressions
4. Regular languages: closure, pumping lemma, decision properties
5. Context-free grammars
6. Pushdown automata
7. Context-free languages: closure, pumping lemma, decision properties
8. Turing machines
9. Decidability and undecidability
10. Chomsky hierarchy and quick tables
11. Counting formulas and traps
12. Practice problems with solutions
13. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Best conceptual book | *Introduction to the Theory of Computation* - Michael Sipser |
| Classic, exhaustive | *Introduction to Automata Theory, Languages and Computation* - Hopcroft, Motwani, Ullman |
| Indian-style, many solved examples | *Theory of Computer Science (Automata, Languages and Computation)* - K.L.P. Mishra and N. Chandrasekaran; *Introduction to Languages and the Theory of Computation* - John Martin |
| Free video | NPTEL Theory of Computation / Automata Theory (IIT Madras, IIT Kharagpur); Shai Simonson lectures; Jeff Ullman's Stanford automata course (free) |
| Quick notes and formula sheets | PrepWiser TOC revision notes and formula sheet (18 concepts, 4 topics); IAE Academy TOC notes and formula sheet; GeeksforGeeks TOC short notes; Success Tracker TOC PYQs |
| Practice | GATE Overflow TOC section; JFLAP (free tool to simulate DFA/NFA/PDA/TM) |

The 2027 TOC section is unchanged from 2026, so older TOC PYQs remain valid. The prep guides single out minimal DFAs, regular vs context-free, closure properties and decidability as the highest-yield topics.

---

# 1. FOUNDATIONS

- **Alphabet** \( \Sigma \): finite non-empty set of symbols. **String**: finite sequence; \( |w| \) = length; \( \varepsilon \) = empty string (length 0).
- \( \Sigma^* \): all strings (including \( \varepsilon \)); \( \Sigma^+ = \Sigma^*\setminus\{\varepsilon\} \); \( \Sigma^n \): strings of length n, count \( |\Sigma|^n \).
- **Language**: any subset of \( \Sigma^* \). \( \emptyset \) (no strings) is not \( \{\varepsilon\} \) (one string).
- Operations: union, intersection, complement (\( \Sigma^*\setminus L \)), concatenation \( L_1L_2 \), Kleene star \( L^* \), plus \( L^+ \), reversal \( L^R \), difference, homomorphism, inverse homomorphism, quotient.
- \( \emptyset^*=\{\varepsilon\} \); \( \emptyset L=\emptyset \); \( \{\varepsilon\}L=L \).
- Substring, prefix, suffix, subsequence. Number of substrings of a length-n string: at most \( \frac{n(n+1)}2+1 \) (with \( \varepsilon \)).
- **Countability:** \( \Sigma^* \) is countably infinite; the set of all languages (power set of \( \Sigma^* \)) is uncountable, so most languages have no finite description, and not every language is recognizable by a TM.

---

# 2. FINITE AUTOMATA

## 2.1 DFA
A DFA is \( (Q,\Sigma,\delta,q_0,F) \) with \( \delta:Q\times\Sigma\to Q \) **total**: exactly one transition per state and symbol.
- A string is accepted iff the run ends in a final state. \( L(M)=\{w:\hat\delta(q_0,w)\in F\} \).
- A complete DFA has a **dead (trap) state** if some transition would otherwise be undefined.
- To get the **complement** of a DFA's language: swap final and non-final states (the DFA must be complete).
- Intersection/union via the **product construction**: states \( Q_1\times Q_2 \); final = both final (intersection) or either final (union). \( m\cdot n \) states.

## 2.2 NFA
\( \delta:Q\times\Sigma\to2^Q \). May have multiple or zero transitions; accepts if **some** path ends in a final state.
- **epsilon-NFA:** allows \( \varepsilon \)-moves; epsilon-closure of a state.
- All three (DFA, NFA, epsilon-NFA) accept exactly the **regular languages**; NFAs add no power, only convenience.
- **Subset construction:** NFA with n states gives a DFA with at most \( 2^n \) states. The bound can be reached: the language "the n-th symbol from the end is a 1" needs \( 2^n \) DFA states but only n+1 NFA states.
- Build only reachable subsets.
- **NFA from regular expression** (Thompson): at most \( 2|r| \) states.
- Reversal: reverse all transitions, swap start and final (add a new start for multiple finals); DFA to NFA reversal is easy; minimal DFA of the reverse can blow up.

## 2.3 DFA minimization
- Remove unreachable states; merge **equivalent** states (indistinguishable by any string) with partition refinement (table-filling / Myhill-Nerode): start with {final, non-final}, split when two states go to different blocks on some symbol.
- The **minimal DFA is unique** up to renaming (state names). The number of states in the minimal DFA = number of Myhill-Nerode equivalence classes = index of \( \equiv_L \).
- **Myhill-Nerode theorem:** L is regular iff \( \equiv_L \) has finitely many classes. Use it for lower bounds: if you find k strings pairwise distinguishable, any DFA needs at least k states.
- Minimization is \( O(n\log n) \) (Hopcroft).
- Minimizing an NFA is PSPACE-hard (no unique minimal NFA).

## 2.4 Counting minimal-DFA states (very frequent)
| Language over {a,b} | Minimal DFA states |
|---|---|
| Strings ending in a fixed string of length k | \( k+1 \) |
| Strings containing a fixed substring of length k | \( k+1 \) |
| Strings of length exactly k | \( k+2 \) (with trap state) |
| Strings of length at most k | \( k+2 \) |
| Strings of length at least k | \( k+1 \) |
| Length divisible by k (\( |w|\bmod k=0 \)) | \( k \) |
| \( \#_a(w)\bmod m=r \) | \( m \) |
| \( \#_a(w)\bmod m=r_1 \) **and** \( \#_b(w)\bmod n=r_2 \) | \( mn \) |
| Binary strings whose value is divisible by k (read MSB first) | \( k \) |
| n-th symbol from the end is 1 | \( 2^n \) |
| Strings with exactly k a's | \( k+2 \) |
| Strings with at least k a's | \( k+1 \) |
| Strings with at most k a's | \( k+2 \) |
| Strings not containing "aa" | 3 |
| \( \emptyset \) | 1 |
| \( \Sigma^* \) | 1 |
| \( \{\varepsilon\} \) | 2 |

- Binary divisible by 3: states are remainders 0, 1, 2 (\( r\to(2r+b)\bmod3 \)), 3 states.
- Strings of length divisible by 2 **and** by 3: lengths divisible by 6: 6 states.
- Number of **distinct DFAs** with n states over alphabet size k: \( n^{kn}\cdot2^n \) (choose \( \delta \) and the final set; start state fixed). If the start can be any state, multiply by n.
- Number of **distinct NFAs** (no epsilon): \( 2^{kn^2}\cdot2^n \) with a fixed start.

## 2.5 Special automata
- **Moore machine:** output depends on the state; output length = input length + 1. **Mealy machine:** output on transitions; output length = input length. Every Mealy has an equivalent Moore (and vice versa), the Moore may need more states.
- 2-way DFA, DFA with a stack of bounded size: still regular.
- **Equivalence of two DFAs:** minimize both and compare, or product construction and check no state reachable where exactly one is final.
- Finite automata cannot count unboundedly: \( a^nb^n \) is not regular.

---

# 3. REGULAR EXPRESSIONS

## 3.1 Definition
- Base: \( \emptyset \), \( \varepsilon \), \( a\in\Sigma \). Operators: union \( r+s \) (or \( r|s \)), concatenation \( rs \), star \( r^* \). Precedence: star > concatenation > union.
- Regular languages = languages denoted by regular expressions = languages accepted by finite automata (Kleene's theorem).

## 3.2 Identities (used constantly)
- \( r+r=r \); \( r+\emptyset=r \); \( r\varepsilon=r \); \( r\emptyset=\emptyset \); \( \emptyset^*=\varepsilon^*=\varepsilon \).
- \( (r^*)^*=r^* \); \( r^*r^*=r^* \); \( rr^*=r^*r=r^+ \); \( r^*=\varepsilon+rr^* \).
- \( (r+s)^*=(r^*s^*)^*=(r^*+s^*)^*=(r^*+s)^*r^* \) (all equal \( (r+s)^* \)).
- \( (rs)^*r=r(sr)^* \).
- \( (a+b)^*\ne a^*+b^* \).
- **Arden's lemma:** \( R=Q+RP \) with \( \varepsilon\notin P \) has the unique solution \( R=QP^* \). Used to convert DFA to RE.

## 3.3 Conversions
- **RE -> NFA:** Thompson's construction.
- **DFA/NFA -> RE:** state elimination or Arden's lemma on the equations of states.
- Number of states grows: an RE of size n gives an epsilon-NFA with \( O(n) \) states.

## 3.4 Useful regular expressions over {a,b}
| Language | RE |
|---|---|
| Ends with ab | \( (a+b)^*ab \) |
| Contains aa | \( (a+b)^*aa(a+b)^* \) |
| No two consecutive a's | \( (b+ab)^*(\varepsilon+a) \) |
| Even number of a's | \( b^*(ab^*ab^*)^* \) |
| Starts and ends with the same symbol | \( a(a+b)^*a+b(a+b)^*b+a+b \) |
| Length is even | \( ((a+b)(a+b))^* \) |
| Length is a multiple of 3 | \( ((a+b)^3)^* \) |
| Third symbol from the end is a | \( (a+b)^*a(a+b)(a+b) \) |
| Binary strings divisible by 2 (even values) | \( (0+1)^*0 \) |

---

# 4. REGULAR LANGUAGES: PROPERTIES

## 4.1 Closure (regular languages are closed under)
Union, intersection, complement, difference, concatenation, Kleene star, reversal, homomorphism, **inverse** homomorphism, substitution, quotient (\( L/a \), \( L_1/L_2 \) with any \( L_2 \)), prefix, suffix, subsequence-closure (all give regular languages), cyclic shift, \( \text{half}(L) \), \( \text{init}(L) \). Infinite union/intersection is **not** guaranteed (a union of infinitely many single-string languages can give any language).

Also: finite languages are regular; every subset of a finite set is regular; but a subset of a regular language need not be regular.
- If \( L_1 \) is regular and \( L_2 \) is finite, \( L_1\cup L_2 \), \( L_1\cap L_2 \), \( L_1\setminus L_2 \) are regular.

## 4.2 Pumping lemma (regular)
If L is regular there is \( p\ge1 \) such that every \( w\in L \) with \( |w|\ge p \) can be split \( w=xyz \) with (1) \( |y|\ge1 \), (2) \( |xy|\le p \), (3) \( xy^iz\in L \) for all \( i\ge0 \).
- It is a **necessary** condition, never sufficient: use it only to prove non-regularity.
- Proof pattern (adversary game): the opponent picks p; you pick a string \( w \) of length at least p in L (usually of the form \( a^pb^p \)); the opponent picks the split; you find i making \( xy^iz\notin L \).
- Non-regular: \( \{a^nb^n\} \), \( \{ww^R\} \), \( \{ww\} \), palindromes, \( \{a^{n^2}\} \), \( \{a^{2^n}\} \), \( \{a^p:p\text{ prime}\} \), \( \{a^nb^m:n>m\} \), \( \{a^nb^{2n}\} \), \( \{w:\#_a=\#_b\} \), \( \{a^{n!}\} \).
- **Regular** (surprisingly): \( \{a^mb^n:m,n\ge0\} \), \( \{w:\#_a\equiv\#_b\pmod 3\} \) (counts modulo constants), \( \{w:\text{ number of 01 substrings}=\text{number of 10 substrings}\} \) (it is regular), \( \{a^nb^m\,|\,n+m\text{ even}\} \), any finite language, \( \{a^n:n\ge5\} \).
- Language with an **unbounded** comparison of counts is not regular; with a modulus it is regular.
- A language over a **unary** alphabet is regular iff it is ultimately periodic. Every unary context-free language is regular (Parikh).

## 4.3 Decision problems (all decidable for regular languages)
Membership (\( O(n) \) for a DFA), emptiness (reachability of a final state), finiteness (cycle on a path from start to final), equivalence (minimize or product), containment \( L_1\subseteq L_2 \), universality (\( L=\Sigma^* \)), disjointness.

---

# 5. CONTEXT-FREE GRAMMARS

## 5.1 Definition
\( G=(V,T,P,S) \): variables, terminals, productions \( A\to\alpha \) (A a single variable), start symbol. \( L(G)=\{w\in T^*:S\Rightarrow^*w\} \).
- **Derivation:** leftmost, rightmost. **Parse (derivation) tree:** root S, leaves terminals/\( \varepsilon \); the yield is the string.
- Each parse tree has a unique leftmost and a unique rightmost derivation.
- **Ambiguous grammar:** some string has two distinct parse trees (equivalently two leftmost derivations). **Inherently ambiguous language:** every grammar for it is ambiguous (e.g. \( \{a^ib^jc^k:i=j\text{ or }j=k\} \)). Deciding whether a CFG is ambiguous is **undecidable**.

## 5.2 Simplification
Remove, in order: (1) \( \varepsilon \)-productions, (2) unit productions \( A\to B \), (3) useless symbols (non-generating, then unreachable).
- Removing \( \varepsilon \)-productions: find nullable variables; for each production, add versions with each subset of nullable variables dropped. A grammar can then generate \( L\setminus\{\varepsilon\} \) only.
- If a production has k nullable symbols on the right, up to \( 2^k-1 \) new productions.

## 5.3 Normal forms
- **Chomsky Normal Form (CNF):** \( A\to BC \) or \( A\to a \) (plus \( S\to\varepsilon \) if needed). A string of length n has a derivation of exactly \( 2n-1 \) steps; the parse tree is binary with n leaves; \( n-1 \) internal nodes with two children. Used by **CYK** (\( O(n^3|G|) \)).
- **Greibach Normal Form (GNF):** \( A\to a\alpha \) (a terminal followed by variables). A string of length n is derived in exactly n steps. Gives a PDA without \( \varepsilon \)-moves.
- Left recursion removal: \( A\to A\alpha|\beta \) becomes \( A\to\beta A' \), \( A'\to\alpha A'|\varepsilon \).

## 5.4 Useful grammars
| Language | Grammar |
|---|---|
| \( a^nb^n \) | \( S\to aSb\,|\,\varepsilon \) |
| Palindromes over {a,b} | \( S\to aSa\,|\,bSb\,|\,a\,|\,b\,|\,\varepsilon \) |
| Balanced parentheses | \( S\to(S)S\,|\,\varepsilon \) |
| \( \#_a=\#_b \) | \( S\to aSbS\,|\,bSaS\,|\,\varepsilon \) |
| \( a^nb^{2n} \) | \( S\to aSbb\,|\,\varepsilon \) |
| \( a^ib^jc^k,\ i=j \) | \( S\to XC;\ X\to aXb\,|\,\varepsilon;\ C\to cC\,|\,\varepsilon \) |
| \( ww^R \) | \( S\to aSa\,|\,bSb\,|\,\varepsilon \) |
| Strings of a and b not of the form \( ww \) | context-free (but \( \{ww\} \) is not) |
| Arithmetic: unambiguous | \( E\to E+T\,|\,T;\ T\to T*F\,|\,F;\ F\to(E)\,|\,id \) |

- Ambiguous grammar example: \( E\to E+E\,|\,E*E\,|\,id \) (two parse trees for \( id+id*id \)); fix by layering precedence and associativity (see Compiler Design).
- Dangling else is a classic ambiguity.
- The complement of \( \{ww\} \) is context-free but the complement of \( \{a^nb^nc^n\} \) is also context-free (union of CFLs); yet \( \{a^nb^nc^n\} \) itself is not a CFL.

---

# 6. PUSHDOWN AUTOMATA (PDA)

## 6.1 Definition
\( P=(Q,\Sigma,\Gamma,\delta,q_0,Z_0,F) \): an NFA with a stack. A transition reads an input symbol (or \( \varepsilon \)), pops/inspects the top stack symbol and pushes a string.
- **Acceptance by final state** and **acceptance by empty stack** are equivalent in power for nondeterministic PDAs (convertible both ways).
- **Nondeterministic PDA (NPDA)** accepts exactly the context-free languages (CFG <-> PDA conversion).
- **Deterministic PDA (DPDA)** is **strictly weaker**: DCFLs are a proper subset of CFLs. Example: \( \{ww^R\} \) and palindromes are CFL but not DCFL (the machine must guess the middle). \( \{wcw^R\} \) is a DCFL.
- For DPDA, acceptance by final state is more powerful than by empty stack (empty-stack DPDAs accept only prefix-free DCFLs). A DPDA with a final-state criterion accepts all DCFLs.
- A PDA with **two stacks** is as powerful as a Turing machine. A PDA with **no stack** is an NFA. A PDA with a stack bounded by a constant is a finite automaton. A PDA with a **queue** instead of a stack is TM-equivalent.
- Deterministic context-free languages are closed under complement (but not under union or intersection), and all have unambiguous grammars (the converse is false).

## 6.2 Constructing PDAs
- \( a^nb^n \): push for each a; pop for each b; accept if the stack returns to \( Z_0 \) at the end.
- \( ww^R \): push the first half, nondeterministically guess the middle, pop-match the second half.
- \( \#_a=\#_b \): keep a stack of the surplus symbol (one stack alphabet symbol for each side).
- \( a^ib^jc^k \) with \( i=j \) or \( j=k \): nondeterministically choose which to check.
- Languages needing **two independent counters** (e.g. \( a^nb^nc^n \)) are not CFL.

## 6.3 CFG <-> PDA
- CFG to PDA: one-state PDA that simulates leftmost derivations using the stack (expand variables, match terminals).
- PDA to CFG: variables \( [pXq] \) meaning "go from state p to q while popping X".

## 6.4 Number of stack operations
A DPDA for \( a^nb^n \) needs only 3 states (or 2). The **minimum stack symbols** needed are usually 1-2.

---

# 7. CONTEXT-FREE LANGUAGES: PROPERTIES

## 7.1 Closure properties
| Operation | CFL | DCFL | Regular |
|---|---|---|---|
| Union | yes | **no** | yes |
| Concatenation | yes | no | yes |
| Kleene star | yes | no | yes |
| Intersection | **no** | no | yes |
| Complement | **no** | **yes** | yes |
| Difference | no | no | yes |
| Reversal | yes | no | yes |
| Homomorphism | yes | no | yes |
| Inverse homomorphism | yes | yes | yes |
| **Intersection with a regular language** | **yes** | yes | yes |
| Quotient with a regular language | yes | yes | yes |
| Intersection of CFL and CFL | no | | |

- Counterexample for intersection: \( \{a^nb^nc^m\}\cap\{a^mb^nc^n\}=\{a^nb^nc^n\} \), which is not context-free. Hence CFLs are not closed under complement (else \( L_1\cap L_2=\overline{\overline{L_1}\cup\overline{L_2}} \) would be CFL).
- **CFL with regular:** \( L\cap R \), \( L\setminus R \), \( L\cup R \) are CFL. CFL complement is not always CFL, but CFL \( \cap \) Regular is.
- The complement of a **CFL** may be non-CFL; the complement of a **DCFL** is a DCFL.
- \( L\setminus R \) is CFL for CFL L and regular R, but \( R\setminus L \) is not necessarily CFL (since it uses the complement of L).
- Finite languages: regular, hence CFL.

## 7.2 Pumping lemma for CFLs
If L is context-free there is \( p \) such that every \( w\in L \) with \( |w|\ge p \) can be written \( w=uvxyz \) with (1) \( |vxy|\le p \), (2) \( |vy|\ge1 \), (3) \( uv^ixy^iz\in L \) for all \( i\ge0 \).
- Pumping two places simultaneously: this is why CFLs can match two counts (\( a^nb^n \)) but not three (\( a^nb^nc^n \)).
- **Not context-free:** \( a^nb^nc^n \), \( a^{n^2} \), \( a^{2^n} \), \( \{ww\} \), \( a^p \) (p prime), \( a^nb^mc^k \) with \( n<m<k \), \( \{a^ib^jc^kd^l:i=k,\;j=l\} \), \( \{0^n1^n0^n\} \) type, \( \{a^nb^{n^2}\} \), \( \{w:\#_a=\#_b=\#_c\} \), \( \{a^nb^nc^nd^n\} \), \( \{ww^Rw\} \).
- **Context-free:** \( \{a^ib^jc^k:i\ne j\ \text{or}\ j\ne k\} \), \( \{a^nb^mc^n\} \), \( \{a^nb^nc^m\} \), the complement of \( \{ww\} \), \( \{a^nb^m:n\le m\} \), \( \{w:\#_a(w)=2\#_b(w)\} \), \( \{a^nb^mc^md^n\} \).
- **Ogden's lemma:** a stronger version marking positions.
- Parikh's theorem: the letter-count sets of CFLs are semilinear, so a unary CFL is regular.

## 7.3 Decision problems
| Problem | Regular | CFL |
|---|---|---|
| Membership | decidable | decidable (CYK \( O(n^3) \)) |
| Emptiness | decidable | decidable |
| Finiteness | decidable | decidable |
| Equivalence | decidable | **undecidable** |
| Universality \( L=\Sigma^* \) | decidable | **undecidable** |
| \( L_1\subseteq L_2 \) | decidable | **undecidable** |
| Is \( L_1\cap L_2=\emptyset \)? | decidable | **undecidable** |
| Ambiguity of a CFG | n/a | **undecidable** |
| Is a CFL regular? | | **undecidable** |
| Is L(G) a DCFL? | | undecidable (for a general CFG) |
| Equivalence of two DPDAs | | decidable (Senizergues) |

---

# 8. TURING MACHINES

## 8.1 Model
\( M=(Q,\Sigma,\Gamma,\delta,q_0,B,q_{acc},q_{rej}) \): an infinite tape, a head moving left or right, \( \delta:Q\times\Gamma\to Q\times\Gamma\times\{L,R\} \). The machine can **accept**, **reject** or **loop** forever.
- **Recognizes** (accepts exactly L; may loop on strings outside L) -> **recursively enumerable (RE)** / Turing-recognizable language. **Decides** (halts on every input) -> **recursive** / decidable language.
- \( L(M)=\{w:M\text{ accepts }w\} \): loops and rejects both count as "not in L(M)".

## 8.2 Equivalent models (all same power)
Multi-tape TM, nondeterministic TM, two-way infinite tape, multi-head, multi-dimensional tape, TM with a stay move, RAM model, **two-stack PDA**, queue automaton, two-counter machine, enumerator, lambda calculus, \( \mu \)-recursive functions.
- Deterministic multi-tape TM simulated by a single-tape TM with a **quadratic** time slowdown. NTM simulated by a deterministic TM with an **exponential** slowdown.
- **Linear bounded automaton (LBA):** tape limited to the input length; accepts **context-sensitive languages**. Membership is decidable for CSL; emptiness is undecidable. A DFA/PDA has no tape restriction issue but also less power.
- **Church-Turing thesis:** every effectively computable function is Turing-computable (a thesis, not a theorem).
- **Universal Turing machine:** one TM that simulates any TM given its encoding \( \langle M,w\rangle \). The set of TMs is countable, but the set of languages is uncountable, so there exist non-RE languages.
- **Halting-vs-looping:** TM computing a function: a **total** function (halts on all inputs) versus partial.

## 8.3 Standard TMs
- \( a^nb^n \): mark an a (X), find the matching b (Y), repeat; accept when all marked.
- \( a^nb^nc^n \): same with three symbols (a **decidable** CSL, not context-free).
- \( ww \): needs marking and comparing halves.
- Binary increment, copying a string, unary addition.
- Time: \( a^nb^n \) takes \( O(n^2) \) on a single-tape TM; palindrome recognition takes \( \Theta(n^2) \) on a single-tape TM (crossing sequence argument).
- A 1-tape machine requires \( \Omega(n^2) \) time for palindromes, though a 2-tape machine needs only \( O(n) \).

---

# 9. DECIDABILITY AND UNDECIDABILITY

## 9.1 Classes
- **Decidable (recursive):** a TM halts on all inputs with the correct yes/no answer.
- **Semi-decidable / recognizable (RE):** a TM accepts exactly the "yes" instances; may loop on "no".
- **co-RE:** the complement of an RE language.
- **Theorem:** a language is decidable iff it is both RE and co-RE.
- Closure: decidable languages are closed under union, intersection, concatenation, star, complement, difference, reversal. **RE languages** are closed under union, intersection, concatenation, star, reversal, homomorphism, **but not complement** or difference.
- If L and its complement are both RE, L is recursive.
- **Rice's theorem:** every **non-trivial** semantic property of the language of a TM is undecidable ("non-trivial" = some TMs have it and some do not; "semantic" = about \( L(M) \), not about the machine's structure).

## 9.2 Standard undecidable problems
| Problem | Status |
|---|---|
| \( A_{TM}=\{\langle M,w\rangle:M\text{ accepts }w\} \) | **undecidable, RE** |
| \( HALT_{TM}=\{\langle M,w\rangle:M\text{ halts on }w\} \) | **undecidable, RE** |
| \( \overline{A_{TM}} \) | not RE |
| \( E_{TM}=\{\langle M\rangle:L(M)=\emptyset\} \) | undecidable, **not RE** (its complement is RE) |
| \( EQ_{TM} \) | undecidable, neither RE nor co-RE |
| \( REGULAR_{TM} \) (is L(M) regular) | undecidable |
| Is \( L(M) \) finite / infinite / context-free / contains some string / equals \( \Sigma^* \) | all undecidable (Rice) |
| **Diagonal language** \( L_d \) | not RE |
| **Post correspondence problem (PCP)** | undecidable (RE) |
| Does a TM halt on **empty tape** | undecidable |
| Does TM ever write a non-blank / reach a given state | undecidable |
| Is a given TM a **total** machine (halts on all inputs) | undecidable, not RE, not co-RE |
| Hilbert's tenth problem (Diophantine equations) | undecidable |
| Tiling the plane | undecidable |
| CFG ambiguity, CFG equivalence, CFG universality, CFL intersection emptiness | undecidable |
| Is the intersection of two CFLs empty | undecidable |

## 9.3 Decidable problems for TM-related classes
| Problem | Decidable? |
|---|---|
| Membership for regular, CFL, **CSL (LBA)** | yes |
| Emptiness of regular, CFL | yes |
| Emptiness of **CSL / LBA** | no |
| \( A_{LBA} \) (acceptance) | yes |
| \( E_{LBA} \) | no |
| Does a TM halt in at most k steps | yes (just simulate) |
| Is a given DFA/PDA language finite | yes |
| Halting of a program with no loops/recursion | yes |
| Does a **2-counter machine** halt | no |
| Reachability in a finite state machine | yes |
| Equivalence of two regular expressions | yes (PSPACE-complete) |

## 9.4 Reductions
- To prove B undecidable: **reduce a known undecidable A to B** (A <= B): a computable map f with \( x\in A\iff f(x)\in B \). If B were decidable, A would be too.
- If \( A\le_mB \) and B is decidable (RE), then A is decidable (RE). If A is not RE and \( A\le_mB \), B is not RE.
- Typical proofs: construct a TM \( M' \) that simulates M on w and then does something that depends on whether M accepted.
- A common mistake is reducing in the **wrong direction**.

---

# 10. CHOMSKY HIERARCHY AND QUICK TABLES

| Type | Grammar | Machine | Language class | Production form |
|---|---|---|---|---|
| 3 | Regular | DFA / NFA | Regular | \( A\to aB\) or \( A\to a \) (right-linear) |
| 2 | Context-free | NPDA | CFL | \( A\to\alpha \) |
| 1 | Context-sensitive | LBA | CSL | \( \alpha\to\beta,\ |\alpha|\le|\beta| \) |
| 0 | Unrestricted | Turing machine | RE | \( \alpha\to\beta \) |

\( \text{Regular}\subsetneq\text{DCFL}\subsetneq\text{CFL}\subsetneq\text{CSL}\subsetneq\text{Decidable}\subsetneq\text{RE}\subsetneq\text{all languages} \)

- Every CSL is decidable (so type 1 is inside the recursive languages). There are decidable languages that are not CSL.
- The **left-linear** and **right-linear** grammars both generate regular languages; mixing both can generate non-regular languages.
- Linear CFGs (at most one variable on the right) are strictly between regular and CFL.
- Number of rules in a grammar for a regular language: a DFA with n states and alphabet k has \( nk \) transitions, giving \( nk+|F| \) productions.

## Power order of machines
Finite automaton < DPDA < NPDA < LBA < TM; DFA = NFA = epsilon-NFA; DTM = NTM = multi-tape TM; NPDA with two stacks = TM.

## Quick membership table
| Language | Regular | DCFL | CFL | CSL | Decidable |
|---|---|---|---|---|---|
| \( a^*b^* \) | yes | yes | yes | yes | yes |
| \( a^nb^n \) | no | yes | yes | yes | yes |
| \( ww^R \) | no | no | yes | yes | yes |
| \( wcw^R \) | no | yes | yes | yes | yes |
| \( ww \) | no | no | no | yes | yes |
| \( a^nb^nc^n \) | no | no | no | yes | yes |
| \( a^{2^n} \) | no | no | no | yes | yes |
| \( a^p \) (p prime) | no | no | no | yes | yes |
| \( A_{TM} \) | no | no | no | no | no (RE) |
| \( \overline{A_{TM}} \) | no | no | no | no | no (not RE) |

---

# 11. Counting formulas and common traps

## Formula table
| Item | Formula |
|---|---|
| Strings of length n over \( \Sigma \) | \( |\Sigma|^n \) |
| NFA -> DFA | at most \( 2^n \) states |
| Product DFA | \( m\cdot n \) states |
| DFAs with n states, k symbols | \( n^{kn}2^n \) |
| CNF derivation of length-n string | \( 2n-1 \) steps |
| GNF derivation of length-n string | n steps |
| CYK | \( O(n^3|G|) \) |
| Reversal of DFA -> minimal DFA | up to \( 2^n \) |

## Common traps
1. \( \emptyset \) vs \( \{\varepsilon\} \): \( \emptyset^*=\{\varepsilon\} \), \( \emptyset L=\emptyset \).
2. Complementing a DFA requires it to be **complete**. Complementing an NFA by swapping states is wrong.
3. The pumping lemma proves non-regularity only. Satisfying it proves nothing.
4. Subsets of regular languages need not be regular; infinite unions of regular languages need not be regular.
5. A non-regular language can still be context-free; a non-CFL can be decidable.
6. DPDAs are weaker than NPDAs; DCFLs are closed under complement, CFLs are not.
7. CFL \( \cap \) Regular is CFL; CFL \( \cap \) CFL is not necessarily CFL.
8. Emptiness/membership/finiteness are decidable for CFLs; equivalence/universality/ambiguity are not.
9. RE is not closed under complement; recursive is.
10. "L(M)" excludes inputs where M loops. A decider never loops.
11. Rice's theorem applies to **properties of the language**, not properties of the machine (like "has at least 5 states", which is decidable).
12. For minimal-DFA counting, include the dead state if the language needs it and the question says "complete DFA".
13. Regular expression identities: \( (a+b)^*\ne a^*+b^* \); \( (ab)^*\ne a^*b^* \).
14. Mixing left-linear and right-linear productions in one grammar can generate non-regular languages.

---

# 12. Practice problems with solutions

1. **Minimal DFA.** Binary strings divisible by 5 (MSB first): 5 states.
2. **Minimal DFA.** Strings over {a,b} ending in `abb`: 4 states.
3. **Minimal DFA.** Strings over {0,1} where the third symbol from the end is 1: \( 2^3=8 \) states.
4. **Product.** Number of states for "#a even and #b odd": \( 2\times2=4 \).
5. **NFA -> DFA.** An NFA with 4 states gives at most 16 DFA states.
6. **RE equivalence.** \( (a+b)^*=(a^*b^*)^* \): true. \( a^*+b^*=(a+b)^* \): false (\( ab\in \) right only).
7. **Pumping.** Prove \( \{a^nb^n\} \) is not regular: take \( w=a^pb^p \); \( y \) lies within the a's; pumping up gives more a's than b's, contradiction.
8. **Language class.** \( \{a^nb^mc^n\} \): CFL (push a's, skip b's, pop on c's), not regular.
9. **Language class.** \( \{ww\} \): not CFL (needs two matched copies), but CSL and decidable.
10. **Closure.** \( L_1=\{a^nb^nc^m\} \), \( L_2=\{a^mb^nc^n\} \): both CFL; \( L_1\cap L_2=\{a^nb^nc^n\} \) not CFL.
11. **CNF.** For a CNF grammar, a string of length 7 needs \( 2\cdot7-1=13 \) derivation steps.
12. **Ambiguity.** \( S\to SS\,|\,a \) is ambiguous (e.g. `aaa` has two trees).
13. **PDA.** \( \{a^nb^{2n}\} \): push 2 symbols per a, then pop one per b (works with a deterministic PDA).
14. **Decidability.** Is "L(M) is finite" decidable for TMs? No (Rice).
15. **Decidability.** Given a DFA, is its language infinite? Yes (look for a cycle on a path from the start to a final state).
16. **Reduction direction.** To show \( HALT \) undecidable from \( A_{TM} \): given \( \langle M,w\rangle \), build \( M' \) that loops where M rejects, so M' halts iff M accepts.
17. **Hierarchy.** True or false: every CSL is decidable. True.
18. **Closure.** The union of two DCFLs is not always a DCFL; true.
19. **TM.** Which problem is decidable? (a) \( A_{TM} \) (b) \( E_{DFA} \) (c) \( EQ_{CFG} \). Answer: (b).
20. **RE.** Which is true: L is recursive iff L and \( \overline L \) are both RE. True.

---

# 13. Study plan (about 3 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | DFA, NFA, minimization, RE, closure, pumping lemma | 40 PYQs; minimal-DFA counting drills |
| 2 | CFG, ambiguity, PDA, CFL properties, closure table | 30 PYQs |
| 3 | TM, decidability, Rice's theorem, reductions, hierarchy | 30 PYQs + mock |

**Tips:** keep the closure and decidability tables on one page and memorize them; for each language, decide its class by asking "how many unbounded counts or comparisons does it need": none -> regular; one stack-like (nested) comparison -> CFL; copies (\( ww \)) or three counts -> CSL/decidable.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Syllabus-change checks: IAE Academy and GATE Notes (Theory of Computation unchanged)
- Notes and formula sheets: PrepWiser TOC notes/formula sheet, IAE Academy TOC formula sheet, Success Tracker, GeeksforGeeks TOC short notes, GATEguide
(Notes are written in original wording; verify uncertain details against Sipser or Hopcroft-Motwani-Ullman.)
