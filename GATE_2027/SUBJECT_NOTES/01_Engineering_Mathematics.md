# 01 - Engineering Mathematics (GATE 2027 CS)

**Weight:** about 13 marks. **Official 2027 scope:** Discrete Mathematics, Linear Algebra, Calculus, Probability and Statistics.
**Note:** Numerical methods and vector calculus are not in the CS syllabus; skip them.

## Contents
0. Textbooks and resources
1. Discrete Mathematics: logic, sets, relations, functions, posets and lattices, monoids and groups, graphs, combinatorics
2. Linear Algebra
3. Calculus
4. Probability and Statistics
5. Formula sheet and common traps
6. Practice problems with solutions
7. Study plan

---

# 0. Textbooks and resources

## Main textbooks (in priority order)
| Area | Primary book | Supplement | Free option |
|---|---|---|---|
| Discrete Mathematics | *Discrete Mathematics and Its Applications* - Kenneth H. Rosen (use for logic, sets, functions, relations, counting, recurrences, graphs) | *Discrete Mathematical Structures* - Tremblay and Manohar (groups, monoids, lattices) | NPTEL discrete mathematics lectures |
| Linear Algebra | *Introduction to Linear Algebra* - Gilbert Strang | *Higher Engineering Mathematics* - B.S. Grewal (GATE level is enough) | MIT OpenCourseWare 18.06 (Strang's lectures) |
| Calculus | *Higher Engineering Mathematics* - B.S. Grewal | *Calculus* - Thomas | NPTEL / Khan Academy calculus |
| Probability and Statistics | *A First Course in Probability* - Sheldon Ross | *Introduction to Probability Models* - Ross | Harvard Stat 110 lectures (free) |

Recommendations from prep sources: Rosen for discrete mathematics, Strang for linear algebra, Ross for probability, Grewal or Thomas for calculus. Some guides say Grewal alone is enough for linear algebra and probability at GATE level; Strang and Ross are for deeper concepts. One resource hub suggests Rosen chapters 1, 2, 4-8 and 11.1-11.3.

## Rosen chapter map
| Topic | Chapters (8th ed. numbering) |
|---|---|
| Logic, proofs | 1 |
| Sets, functions | 2 |
| Number theory (mod arithmetic) | 4 |
| Counting, pigeonhole | 6 |
| Discrete probability | 7 |
| Recurrence relations | 8 |
| Relations, posets, lattices | 9 |
| Graphs, trees | 10 and 11 |
| Boolean algebra | 12 |

## Online notes and formula sheets
- PrepWiser Engineering Mathematics revision notes (22 concepts, 7 topics, PYQ weightage)
- GateShala discrete mathematics notes and practice
- GateIIT engineering mathematics formula sheet
- GATE Overflow subject pages and previous-year questions (the largest solved PYQ archive)
- Official syllabus: gate2027.iitm.ac.in (CS paper PDF)

## Practice
- Solve every GATE PYQ from 2010 to 2026 topic by topic (GATE Overflow, PrepWiser).
- Do Rosen end-of-section odd exercises (answers at the back).
- Take one timed topic test per week.

---

# 1. DISCRETE MATHEMATICS

## 1.1 Propositional logic

**Proposition:** a statement that is true or false.

### Connectives and truth tables
| p | q | p AND q | p OR q | p XOR q | p -> q | p <-> q |
|---|---|---|---|---|---|---|
| T | T | T | T | F | T | T |
| T | F | F | T | T | F | F |
| F | T | F | T | T | T | F |
| F | F | F | F | F | T | T |

**Key point:** \( p \to q \) is false **only** when p is true and q is false.

### Equivalences (memorize)
- \( p\to q \equiv \lnot p \lor q \equiv \lnot q \to \lnot p \) (contrapositive).
- Converse \( q\to p \) and inverse \( \lnot p\to\lnot q \) are **not** equivalent to the original, but they are equivalent to each other.
- \( p\leftrightarrow q \equiv (p\to q)\land(q\to p) \equiv \lnot(p\oplus q) \).
- De Morgan: \( \lnot(p\land q)\equiv\lnot p\lor\lnot q \), \( \lnot(p\lor q)\equiv\lnot p\land\lnot q \).
- Distributive, absorption: \( p\lor(p\land q)\equiv p \).
- \( p\to(q\to r)\equiv(p\land q)\to r \).

### Types of formulas
- **Tautology:** always true. **Contradiction:** always false. **Contingency:** neither.
- **Satisfiable:** true for at least one assignment.
- Number of distinct Boolean functions of n variables: \( 2^{2^n} \).
- A formula with n variables has \( 2^n \) rows in its truth table.

### Normal forms
- **DNF:** OR of ANDs (minterms). **CNF:** AND of ORs (maxterms).
- A formula is a tautology iff its CNF has every clause containing some \( x\lor\lnot x \).
- Functionally complete sets: {NAND}, {NOR}, {AND, NOT}, {OR, NOT}, {->, NOT}. {AND, OR} is **not** complete.

### Rules of inference
- Modus ponens: \( p,\; p\to q\;\vdash\; q \).
- Modus tollens: \( \lnot q,\; p\to q\;\vdash\;\lnot p \).
- Hypothetical syllogism: \( p\to q,\; q\to r\;\vdash\; p\to r \).
- Disjunctive syllogism: \( p\lor q,\;\lnot p\;\vdash\; q \).
- Resolution: \( p\lor q,\;\lnot p\lor r\;\vdash\; q\lor r \).
- **Fallacies:** affirming the conclusion (\( q,\;p\to q\;\vdash p \) is invalid); denying the hypothesis.

## 1.2 First-order (predicate) logic
- Predicate \( P(x) \); quantifiers \( \forall \) (for all), \( \exists \) (there exists).
- Negation: \( \lnot\forall x\,P(x)\equiv\exists x\,\lnot P(x) \); \( \lnot\exists x\,P(x)\equiv\forall x\,\lnot P(x) \).
- **Order matters for mixed quantifiers:** \( \forall x\exists y\,P(x,y) \) is not the same as \( \exists y\forall x\,P(x,y) \). The second implies the first, not conversely.
- \( \forall x(P\land Q)\equiv\forall xP\land\forall xQ \), but \( \forall x(P\lor Q) \) is **not** equal to \( \forall xP\lor\forall xQ \).
- \( \exists x(P\lor Q)\equiv\exists xP\lor\exists xQ \), but \( \exists x(P\land Q) \) is **not** equal to \( \exists xP\land\exists xQ \).
- Translating English: "All A are B" = \( \forall x(A(x)\to B(x)) \); "Some A are B" = \( \exists x(A(x)\land B(x)) \). A frequent trap is using \( \land \) with \( \forall \) or \( \to \) with \( \exists \).
- Free vs bound variables; a sentence has no free variables.
- Inference: universal instantiation, existential instantiation, generalization.

### Example
"No student likes every teacher": \( \lnot\exists s\,(\text{Student}(s)\land\forall t\,(\text{Teacher}(t)\to\text{Likes}(s,t))) \).

## 1.3 Sets
- \( |A\cup B|=|A|+|B|-|A\cap B| \).
- Three sets: \( |A\cup B\cup C|=\sum|A|-\sum|A\cap B|+|A\cap B\cap C| \) (inclusion-exclusion).
- Power set \( |P(A)|=2^{|A|} \). Cartesian product \( |A\times B|=|A||B| \).
- Number of subsets of size k: \( \binom nk \).
- Symmetric difference \( A\oplus B=(A\setminus B)\cup(B\setminus A) \).
- De Morgan for sets, \( A\setminus B=A\cap B^c \).
- Countable vs uncountable: integers, rationals and finite strings over a finite alphabet are countable; reals, power set of naturals and infinite binary sequences are uncountable (Cantor diagonalization).

## 1.4 Relations
A relation R on A is a subset of \( A\times A \).

| Property | Definition |
|---|---|
| Reflexive | \( (a,a)\in R \) for all a |
| Irreflexive | \( (a,a)\notin R \) for all a |
| Symmetric | \( (a,b)\in R\Rightarrow(b,a)\in R \) |
| Antisymmetric | \( (a,b),(b,a)\in R\Rightarrow a=b \) |
| Transitive | \( (a,b),(b,c)\in R\Rightarrow(a,c)\in R \) |

### Counting relations on a set of n elements
- All relations: \( 2^{n^2} \).
- Reflexive: \( 2^{n^2-n} \).
- Irreflexive: \( 2^{n^2-n} \).
- Symmetric: \( 2^{n(n+1)/2} \).
- Antisymmetric: \( 2^n\cdot3^{n(n-1)/2} \).
- Asymmetric: \( 3^{n(n-1)/2} \).
- Reflexive and symmetric: \( 2^{n(n-1)/2} \).
- Equivalence relations: Bell number \( B_n \) (1, 2, 5, 15, 52, 203, ...). Recurrence: \( B_{n+1}=\sum_{k=0}^{n}\binom nk B_k \).

### Equivalence relations
- Reflexive + symmetric + transitive. Partitions the set into equivalence classes.
- Number of equivalence relations = number of partitions.
- Partitions into exactly k blocks: Stirling numbers of the second kind \( S(n,k) \); \( S(n,2)=2^{n-1}-1 \), \( S(n,n-1)=\binom n2 \).

### Closures
- Reflexive closure: add the diagonal.
- Symmetric closure: \( R\cup R^{-1} \).
- Transitive closure: Warshall's algorithm, \( O(n^3) \).
- Composition: \( S\circ R \); relation matrix multiplication (Boolean).

## 1.5 Functions
- **One-one (injective), onto (surjective), bijective.**
- For finite sets with \( |A|=m,\;|B|=n \):
  - Total functions: \( n^m \).
  - One-one: \( P(n,m)=\frac{n!}{(n-m)!} \) if \( m\le n \), else 0.
  - Onto: \( \sum_{k=0}^{n}(-1)^k\binom nk(n-k)^m \) (inclusion-exclusion); equals \( n!\,S(m,n) \).
  - Bijections (m = n): \( n! \).
- Composition \( g\circ f \): if both are injective (surjective), so is the composition. If \( g\circ f \) is injective, f is injective; if \( g\circ f \) is surjective, g is surjective.
- Inverse exists iff bijective.
- Pigeonhole: n+1 objects in n boxes means some box has at least 2. Generalized: \( \lceil N/k\rceil \).
- Floor and ceiling: \( \lceil x\rceil = -\lfloor -x\rfloor \).

## 1.6 Partial orders and lattices

### Partial order (poset)
Reflexive + antisymmetric + transitive.

- **Hasse diagram:** draw covering relations only, upward.
- **Maximal / minimal:** no element above / below. **Greatest / least:** above / below every element (unique if exists).
- **Upper bound, lower bound, lub (supremum), glb (infimum)** of a subset.
- **Chain:** every two elements comparable. **Antichain:** no two comparable.
- **Dilworth's theorem:** minimum chains covering the poset = size of the largest antichain.
- **Topological sort:** a linear extension of a poset.
- Divisibility poset on {1..n}; subset poset on a power set; both are lattices.

### Lattice
A poset in which every pair has a lub (join, \( \lor \)) and glb (meet, \( \land \)).

- Properties: commutative, associative, idempotent, absorption.
- **Bounded lattice:** has a greatest (1) and least (0) element. Every finite lattice is bounded.
- **Distributive:** \( a\land(b\lor c)=(a\land b)\lor(a\land c) \). A lattice is non-distributive iff it contains the diamond \( M_3 \) or pentagon \( N_5 \) as a sublattice.
- **Complemented:** every element has a complement. **Boolean algebra:** a complemented distributive lattice; finite ones have \( 2^n \) elements (the power set of an n-set).
- In a distributive lattice, a complement (if it exists) is unique.
- Divisors of n under divisibility: a lattice; it is Boolean iff n is square-free.
- Number of elements of the lattice \( D_n \) = number of divisors of n.

## 1.7 Algebraic structures

| Structure | Requirements |
|---|---|
| Groupoid / magma | closure |
| Semigroup | closure + associativity |
| Monoid | semigroup + identity |
| Group | monoid + inverses |
| Abelian group | group + commutativity |

### Groups
- Identity and inverse are unique. \( (ab)^{-1}=b^{-1}a^{-1} \). Cancellation laws hold.
- **Order of a group** = number of elements; **order of an element** = smallest k with \( a^k=e \).
- **Subgroup test:** non-empty H is a subgroup iff \( a,b\in H\Rightarrow ab^{-1}\in H \).
- **Lagrange's theorem:** \( |H| \) divides \( |G| \); so the order of any element divides \( |G| \). Groups of prime order are cyclic.
- **Cyclic group:** generated by one element. A cyclic group of order n has \( \varphi(n) \) generators, and exactly one subgroup per divisor of n.
- \( \mathbb Z_n \) under addition is cyclic. \( \mathbb Z_n^* \) (units mod n) under multiplication has \( \varphi(n) \) elements.
- Every group of order up to 5 is abelian; order 6 has two groups (\( \mathbb Z_6 \) and \( S_3 \)).
- A group in which every non-identity element has order 2 is abelian.
- Normal subgroup, quotient group, homomorphism and isomorphism: kernel and image; first isomorphism theorem \( G/\ker\phi\cong\operatorname{im}\phi \) (conceptual).
- Symmetric group \( S_n \) has \( n! \) elements; a permutation is a product of disjoint cycles; the order is the LCM of cycle lengths.
- Rings and fields (brief): \( \mathbb Z_p \) is a field iff p is prime.

## 1.8 Graph theory

### Basics
- **Handshake lemma:** \( \sum_v\deg(v)=2|E| \); so the number of odd-degree vertices is even.
- Directed graph: \( \sum\deg^+=\sum\deg^-=|E| \).
- Simple graph on n vertices: at most \( \binom n2 \) edges. Number of labeled simple graphs: \( 2^{\binom n2} \).
- \( K_n \): complete graph, \( \frac{n(n-1)}{2} \) edges. \( K_{m,n} \): complete bipartite, \( mn \) edges.
- Regular graph with degree k: \( |E|=\frac{nk}{2} \).
- Complement: \( |E(G)|+|E(\bar G)|=\binom n2 \).
- Degree sequence realizability: Havel-Hakimi.

### Connectivity
- Connected components; a graph with n vertices and fewer than \( n-1 \) edges is disconnected.
- A simple graph with n vertices and more than \( \frac{(n-1)(n-2)}{2} \) edges is connected.
- Cut vertex, bridge; vertex connectivity \( \kappa \le \) edge connectivity \( \lambda \le \delta_{min} \).
- Strongly connected components (directed): Kosaraju / Tarjan.

### Trees
- Tree: connected and acyclic; n vertices, \( n-1 \) edges; unique path between any two vertices.
- Any two of {connected, acyclic, \( n-1 \) edges} imply a tree.
- Number of labeled trees on n vertices: \( n^{n-2} \) (Cayley).
- A tree with at least two vertices has at least two leaves.
- Rooted binary tree: \( n_0=n_2+1 \) (leaves = degree-2 nodes + 1). Full m-ary tree with i internal nodes has \( mi+1 \) nodes and \( (m-1)i+1 \) leaves.
- Height h binary tree: at most \( 2^{h+1}-1 \) nodes (root at height 0).
- Number of binary trees with n nodes: Catalan \( C_n=\frac1{n+1}\binom{2n}n \).
- Spanning trees of \( K_n \): \( n^{n-2} \). Matrix-tree theorem for general graphs.

### Euler and Hamilton
- **Euler circuit** exists iff the graph is connected (ignoring isolated vertices) and every vertex has even degree. **Euler path** iff exactly 0 or 2 vertices have odd degree.
- **Hamiltonian cycle:** no simple characterization (NP-complete). Sufficient: Dirac (\( \deg(v)\ge n/2 \) for all v, \( n\ge3 \)) and Ore (\( \deg u+\deg v\ge n \) for non-adjacent u, v).
- \( K_n \) (n >= 3) is Hamiltonian; it has \( \frac{(n-1)!}{2} \) distinct Hamiltonian cycles.

### Matching
- A matching is a set of edges with no shared vertex. Maximum matching, perfect matching.
- **Hall's theorem (bipartite):** A matching saturating X exists iff \( |N(S)|\ge|S| \) for every subset \( S\subseteq X \).
- **Konig's theorem:** in a bipartite graph, maximum matching = minimum vertex cover.
- Gallai: \( \alpha(G)+\beta(G)=n \) (independent set + vertex cover) and \( \alpha'(G)+\rho(G)=n \) (matching + edge cover, no isolated vertices).
- A k-regular bipartite graph has a perfect matching.
- A graph is bipartite iff it has no odd cycle iff it is 2-colourable.

### Colouring
- Chromatic number \( \chi(G) \): minimum colours for a proper vertex colouring.
- \( \chi(K_n)=n \); \( \chi(\text{tree})=2 \); \( \chi(C_{n})=2 \) (even n), 3 (odd n); \( \chi(\text{bipartite})\le2 \).
- \( \chi(G)\le\Delta+1 \) (Brooks: equality only for complete graphs and odd cycles).
- \( \chi(G)\ge\omega(G) \) (clique number).
- Four colour theorem: every planar graph is 4-colourable. Every planar graph is 5-colourable (easy proof) and every planar graph is 6-colourable.
- Edge colouring: Vizing, \( \Delta\le\chi'(G)\le\Delta+1 \). For bipartite graphs, \( \chi'=\Delta \).

### Planarity
- Euler's formula for a connected planar graph: \( V-E+F=2 \). With c components: \( V-E+F=1+c \).
- Simple connected planar graph, \( V\ge3 \): \( E\le3V-6 \). If triangle-free: \( E\le2V-4 \).
- \( K_5 \) and \( K_{3,3} \) are non-planar. Kuratowski: a graph is planar iff it has no subdivision of \( K_5 \) or \( K_{3,3} \).
- Every face has boundary degree at least 3 in a simple graph; \( \sum \text{face degrees}=2E \).
- Dual graph: faces become vertices.

### Isomorphism
- Necessary conditions: same vertices, edges, degree sequence, cycle structure. Not sufficient.

## 1.9 Combinatorics

### Counting basics
- Sum and product rules.
- \( P(n,r)=\frac{n!}{(n-r)!} \); \( C(n,r)=\frac{n!}{r!(n-r)!} \).
- Circular arrangements of n distinct objects: \( (n-1)! \) (or \( \frac{(n-1)!}{2} \) if reflections are equal, as in necklaces).
- Arrangements with repeats: \( \frac{n!}{n_1!n_2!\cdots n_k!} \).
- Combinations with repetition: \( \binom{n+r-1}{r} \) (stars and bars). Number of non-negative integer solutions of \( x_1+\dots+x_k=n \): \( \binom{n+k-1}{k-1} \). Positive solutions: \( \binom{n-1}{k-1} \).
- Binomial theorem: \( (x+y)^n=\sum\binom nk x^{n-k}y^k \). \( \sum_k\binom nk=2^n \); \( \sum_k(-1)^k\binom nk=0 \).
- Pascal: \( \binom nk=\binom{n-1}{k-1}+\binom{n-1}k \). Vandermonde: \( \sum_k\binom mk\binom n{r-k}=\binom{m+n}r \).
- Multinomial theorem.

### Inclusion-exclusion
- \( |\bigcup A_i|=\sum|A_i|-\sum|A_i\cap A_j|+\cdots \).
- **Derangements:** \( D_n=n!\sum_{k=0}^n\frac{(-1)^k}{k!} \); \( D_1=0,D_2=1,D_3=2,D_4=9,D_5=44 \); recurrence \( D_n=(n-1)(D_{n-1}+D_{n-2}) \).
- Euler totient: \( \varphi(n)=n\prod_{p|n}\left(1-\frac1p\right) \).

### Recurrence relations
- **Linear homogeneous with constant coefficients:** \( a_n=c_1a_{n-1}+c_2a_{n-2} \). Characteristic equation \( r^2-c_1r-c_2=0 \).
  - Distinct roots \( r_1,r_2 \): \( a_n=\alpha r_1^n+\beta r_2^n \).
  - Repeated root r: \( a_n=(\alpha+\beta n)r^n \).
  - Complex roots: oscillating terms (use polar form).
- **Non-homogeneous:** \( a_n=\text{(homogeneous solution)}+\text{(particular solution)} \). If \( F(n) \) is a polynomial, try a polynomial of the same degree; if the particular form clashes with the homogeneous solution, multiply by n.
- Master theorem (divide and conquer): \( T(n)=aT(n/b)+f(n) \) (see Algorithms file).
- Common results: Fibonacci \( F_n=\frac{\phi^n-\psi^n}{\sqrt5} \); Tower of Hanoi \( T(n)=2T(n-1)+1\Rightarrow2^n-1 \); \( T(n)=T(n-1)+n\Rightarrow\frac{n(n+1)}2 \).
- Catalan: \( C_{n+1}=\sum_{i=0}^{n}C_iC_{n-i} \); counts balanced parentheses, binary trees, monotonic lattice paths below the diagonal, triangulations of a convex polygon of n+2 sides.

### Generating functions
- Ordinary GF of \( (a_n) \): \( A(x)=\sum a_nx^n \).
- \( \frac1{1-x}=\sum x^n \) (sequence 1,1,1,...); \( \frac1{(1-x)^2}=\sum(n+1)x^n \); \( \frac1{1-ax}=\sum a^nx^n \); \( (1+x)^n=\sum\binom nkx^k \); \( \frac1{(1-x)^k}=\sum\binom{n+k-1}{k-1}x^n \).
- Product of GFs corresponds to convolution; multiplying by x shifts the sequence; \( \frac{A(x)}{1-x} \) gives prefix sums.
- Use: number of solutions of \( x_1+x_2+x_3=n \) with bounds = coefficient of \( x^n \) in the product of the corresponding polynomials/series.
- Solving a recurrence: multiply by \( x^n \), sum, solve for \( A(x) \), use partial fractions.

### Number theory (modular arithmetic) (frequently useful)
- Congruence, gcd via Euclid, \( \gcd(a,b)\cdot\operatorname{lcm}(a,b)=ab \).
- Modular inverse exists iff \( \gcd(a,m)=1 \).
- Fermat: \( a^{p-1}\equiv1\pmod p \) for prime p, \( p\nmid a \). Euler: \( a^{\varphi(n)}\equiv1\pmod n \) for \( \gcd(a,n)=1 \).
- Chinese remainder theorem for coprime moduli.

---

# 2. LINEAR ALGEBRA

## 2.1 Matrices
- Order, types: square, diagonal, scalar, identity, upper/lower triangular, symmetric (\( A^T=A \)), skew-symmetric (\( A^T=-A \), diagonal zero), orthogonal (\( A^TA=I \)), idempotent (\( A^2=A \)), nilpotent, involutory (\( A^2=I \)).
- \( (AB)^T=B^TA^T \); \( (AB)^{-1}=B^{-1}A^{-1} \). Matrix multiplication is associative, not commutative.
- Every square matrix = symmetric + skew-symmetric: \( A=\frac{A+A^T}2+\frac{A-A^T}2 \).
- Multiplying an \( m\times n \) by an \( n\times p \) matrix needs \( mnp \) scalar multiplications.
- **Trace** = sum of diagonal entries = sum of eigenvalues. \( \operatorname{tr}(AB)=\operatorname{tr}(BA) \).

## 2.2 Determinants
- \( \det(AB)=\det A\det B \); \( \det A^T=\det A \); \( \det(kA)=k^n\det A \) (n x n); \( \det A^{-1}=\frac1{\det A} \).
- Swapping two rows changes the sign; adding a multiple of a row to another does not change the value; a zero row/column or two equal rows give 0.
- Triangular matrix: determinant = product of diagonal.
- \( \det(A)=\) product of eigenvalues.
- Cofactor expansion; \( A^{-1}=\frac{\operatorname{adj}A}{\det A} \); \( \det(\operatorname{adj}A)=(\det A)^{n-1} \).
- \( 2\times2 \): \( \begin{vmatrix}a&b\\c&d\end{vmatrix}=ad-bc \).
- Vandermonde determinant: \( \prod_{i<j}(x_j-x_i) \).
- \( A \) invertible iff \( \det A\ne0 \) iff rank = n iff \( 0 \) is not an eigenvalue.

## 2.3 Rank
- Rank = number of non-zero rows in row echelon form = maximum number of linearly independent rows (= columns).
- \( \operatorname{rank}(A)\le\min(m,n) \); \( \operatorname{rank}(AB)\le\min(\operatorname{rank}A,\operatorname{rank}B) \); \( \operatorname{rank}(A+B)\le\operatorname{rank}A+\operatorname{rank}B \).
- \( \operatorname{rank}(A)=\operatorname{rank}(A^T) \).
- **Rank-nullity:** \( \operatorname{rank}(A)+\operatorname{nullity}(A)=n \) (number of columns).
- Rank of a matrix with all entries equal and non-zero: 1.

## 2.4 Systems of linear equations \( Ax=b \) (m equations, n unknowns)
| Condition | Result |
|---|---|
| \( \operatorname{rank}(A)\ne\operatorname{rank}([A|b]) \) | no solution (inconsistent) |
| \( \operatorname{rank}(A)=\operatorname{rank}([A|b])=n \) | unique solution |
| \( \operatorname{rank}(A)=\operatorname{rank}([A|b])<n \) | infinitely many solutions, with \( n-r \) free variables |

- **Homogeneous** \( Ax=0 \): always consistent (trivial solution). Non-trivial solutions exist iff \( \operatorname{rank}<n \), i.e. \( \det A=0 \) for square A. If \( m<n \), non-trivial solutions always exist.
- Gaussian elimination: \( O(n^3) \). Gauss-Jordan reduces to reduced row echelon form.
- Cramer's rule: \( x_i=\frac{\det A_i}{\det A} \) (only when \( \det A\ne0 \)).
- Solution set of \( Ax=b \) = particular solution + null space of A.
- Parameter problems: find the value of \( k \) where the determinant is 0; then check consistency by comparing ranks.

## 2.5 Vector spaces
- Subspace test: closed under addition and scalar multiplication, contains 0.
- **Linear independence:** only the trivial combination gives 0. **Span**, **basis** (independent + spanning), **dimension** (size of a basis).
- Any n+1 vectors in an n-dimensional space are dependent.
- Four fundamental subspaces of an \( m\times n \) matrix: column space (dim r), row space (dim r), null space (dim \( n-r \)), left null space (dim \( m-r \)).
- Orthogonality: row space is perpendicular to null space.
- Inner product, norm, Gram-Schmidt orthogonalization; orthonormal basis.

## 2.6 Eigenvalues and eigenvectors
- \( Ax=\lambda x,\;x\ne0 \). Characteristic equation \( \det(A-\lambda I)=0 \). For \( 2\times2 \): \( \lambda^2-(\operatorname{tr}A)\lambda+\det A=0 \).
- **Sum of eigenvalues = trace; product = determinant.**
- Eigenvalues of \( A^k \): \( \lambda^k \); of \( A^{-1} \): \( 1/\lambda \); of \( A+cI \): \( \lambda+c \); of \( cA \): \( c\lambda \); of \( A^T \): same as A.
- Triangular and diagonal matrices: eigenvalues are the diagonal entries.
- Symmetric real matrix: real eigenvalues; eigenvectors for distinct eigenvalues are orthogonal. Skew-symmetric: eigenvalues are zero or purely imaginary. Orthogonal: \( |\lambda|=1 \). Idempotent: \( \lambda\in\{0,1\} \). Nilpotent: all 0.
- **Cayley-Hamilton:** every matrix satisfies its own characteristic equation. Use it to compute \( A^{-1} \) and higher powers.
- Eigenvectors for distinct eigenvalues are linearly independent.
- **Algebraic multiplicity** \( \ge \) **geometric multiplicity** (dimension of the eigenspace).
- **Diagonalizable** iff for each eigenvalue, geometric multiplicity = algebraic multiplicity (equivalently, n independent eigenvectors). Distinct eigenvalues guarantee diagonalizability. \( A=PDP^{-1} \Rightarrow A^k=PD^kP^{-1} \).
- Singular matrix has at least one zero eigenvalue.
- Rank of a matrix \( \ge \) number of non-zero eigenvalues (equal when diagonalizable).
- Quick check of a \( 2\times2 \): \( \begin{pmatrix}a&b\\c&d\end{pmatrix} \): \( \lambda_1+\lambda_2=a+d \), \( \lambda_1\lambda_2=ad-bc \).

### Worked example
\( A=\begin{pmatrix}2&1\\1&2\end{pmatrix} \): trace 4, determinant 3, so \( \lambda^2-4\lambda+3=0 \), \( \lambda=1,3 \). Eigenvectors: \( (1,-1) \) for 1; \( (1,1) \) for 3 (orthogonal because A is symmetric).

## 2.7 LU decomposition (named in the 2027 syllabus)
- Factor \( A=LU \): L unit lower triangular (ones on the diagonal), U upper triangular.
- Obtained from Gaussian elimination: U is the echelon form; L stores the multipliers \( l_{ij}=\frac{a_{ij}^{(j)}}{a_{jj}^{(j)}} \).
- Exists without row exchanges iff all leading principal minors are non-zero. Otherwise use \( PA=LU \) (pivoting).
- Solve \( Ax=b \): forward substitution \( Ly=b \), then back substitution \( Ux=y \). Cost: factorization \( \frac23n^3 \), each solve \( O(n^2) \).
- \( \det A=\det L\cdot\det U=\prod u_{ii} \).
- **Doolittle:** L has unit diagonal. **Crout:** U has unit diagonal. **Cholesky:** \( A=LL^T \) for symmetric positive definite matrices.

### Worked example
\( A=\begin{pmatrix}2&1\\4&5\end{pmatrix} \): multiplier \( l_{21}=4/2=2 \); \( U=\begin{pmatrix}2&1\\0&3\end{pmatrix} \), \( L=\begin{pmatrix}1&0\\2&1\end{pmatrix} \). Check: \( LU=\begin{pmatrix}2&1\\4&5\end{pmatrix} \). \( \det A=2\cdot3=6 \).

---

# 3. CALCULUS

## 3.1 Limits
- Standard limits: \( \lim_{x\to0}\frac{\sin x}x=1 \); \( \lim\frac{\tan x}x=1 \); \( \lim\frac{e^x-1}x=1 \); \( \lim\frac{\ln(1+x)}x=1 \); \( \lim_{x\to0}\frac{1-\cos x}{x^2}=\frac12 \); \( \lim_{x\to\infty}\left(1+\frac1x\right)^x=e \); \( \lim_{x\to0}(1+x)^{1/x}=e \); \( \lim\frac{a^x-1}x=\ln a \).
- **L'Hopital's rule:** for \( \frac00 \) or \( \frac\infty\infty \): \( \lim\frac{f}{g}=\lim\frac{f'}{g'} \). Other indeterminate forms (\( 0\cdot\infty \), \( \infty-\infty \), \( 1^\infty,0^0,\infty^0 \)) are converted using logarithms or algebra.
- Taylor expansions near 0: \( e^x=1+x+\frac{x^2}2+\cdots \); \( \sin x=x-\frac{x^3}6+\cdots \); \( \cos x=1-\frac{x^2}2+\cdots \); \( \ln(1+x)=x-\frac{x^2}2+\cdots \).
- Growth order: \( \log n\ll n^k\ll c^n\ll n!\ll n^n \).
- Squeeze theorem; the limit of a sequence \( \frac{n^a}{c^n}\to0 \) for \( c>1 \).
- One-sided limits: limit exists iff left = right.
- Limits at infinity of rational functions: compare degrees.

## 3.2 Continuity and differentiability
- Continuous at c: \( \lim_{x\to c}f(x)=f(c) \) (limit exists, value exists, they agree).
- Differentiable at c: \( \lim_{h\to0}\frac{f(c+h)-f(c)}h \) exists.
- **Differentiable implies continuous; the converse is false** (e.g. \( |x| \) at 0).
- Types of discontinuity: removable, jump, infinite, oscillating.
- **Intermediate value theorem:** continuous on [a,b] takes every value between f(a) and f(b).
- Continuous on a closed interval implies bounded and attains max and min.
- Piecewise function problems: match left limit, right limit and value; match derivatives for differentiability.

## 3.3 Mean value theorems
- **Rolle:** f continuous on [a,b], differentiable on (a,b), \( f(a)=f(b) \) means some c with \( f'(c)=0 \).
- **Lagrange MVT:** exists c with \( f'(c)=\frac{f(b)-f(a)}{b-a} \).
- **Cauchy MVT:** \( \frac{f'(c)}{g'(c)}=\frac{f(b)-f(a)}{g(b)-g(a)} \).
- Check conditions (continuity on the closed interval, differentiability on the open interval) before applying; GATE often tests when they fail (e.g. \( |x| \) on [-1,1]).
- Taylor with remainder.

## 3.4 Maxima and minima
- **One variable:** critical points where \( f'(x)=0 \) (or f' does not exist). Second derivative test: \( f''>0 \) local min; \( f''<0 \) local max; \( f''=0 \) inconclusive (use higher derivatives or sign change of \( f' \)). Inflection point: \( f'' \) changes sign.
- Absolute extrema on [a,b]: compare values at critical points and endpoints.
- Examples: \( f(x)=x^3-3x \): critical points \( \pm1 \); \( f''=6x \): min at 1 (value -2), max at -1 (value 2). \( f(x)=x\ln x \) has its minimum at \( x=1/e \).
- **Two variables:** solve \( f_x=f_y=0 \). Let \( D=f_{xx}f_{yy}-f_{xy}^2 \). \( D>0,f_{xx}>0 \): min; \( D>0,f_{xx}<0 \): max; \( D<0 \): saddle; \( D=0 \): inconclusive.
- Lagrange multipliers for constrained optimization: \( \nabla f=\lambda\nabla g \).
- AM-GM: \( \frac{a+b}2\ge\sqrt{ab} \); useful for quick optimization.

## 3.5 Integration
### Basic integrals
- \( \int x^n dx=\frac{x^{n+1}}{n+1} \) (n != -1); \( \int\frac1xdx=\ln|x| \); \( \int e^xdx=e^x \); \( \int a^xdx=\frac{a^x}{\ln a} \); \( \int\sin x=-\cos x \); \( \int\cos x=\sin x \); \( \int\sec^2x=\tan x \); \( \int\frac1{1+x^2}=\tan^{-1}x \); \( \int\frac1{\sqrt{1-x^2}}=\sin^{-1}x \).
### Techniques
- Substitution; integration by parts \( \int u\,dv=uv-\int v\,du \) (LIATE order); partial fractions.
### Definite integral properties
- \( \int_a^bf=-\int_b^af \); \( \int_a^bf=\int_a^cf+\int_c^bf \).
- \( \int_a^bf(x)dx=\int_a^bf(a+b-x)dx \); \( \int_0^af(x)dx=\int_0^af(a-x)dx \).
- Even function: \( \int_{-a}^af=2\int_0^af \); odd: \( \int_{-a}^af=0 \).
- \( \int_0^{\pi/2}\sin^nx\,dx=\int_0^{\pi/2}\cos^nx\,dx \) (Wallis); \( \int_0^{\pi/2}\frac{\sin x}{\sin x+\cos x}dx=\frac\pi4 \).
- \( \frac{d}{dx}\int_{a(x)}^{b(x)}f(t)dt=f(b)b'-f(a)a' \) (Leibniz).
- Improper integrals: \( \int_1^\infty\frac1{x^p}dx \) converges iff \( p>1 \); \( \int_0^1\frac1{x^p}dx \) converges iff \( p<1 \); \( \int_0^\infty e^{-x}dx=1 \); \( \int_{-\infty}^\infty e^{-x^2}dx=\sqrt\pi \).
- Area under a curve; the average value of f on [a,b] is \( \frac1{b-a}\int_a^bf \).
- Gamma function: \( \Gamma(n)=(n-1)! \), \( \Gamma(1/2)=\sqrt\pi \).

## 3.6 Series and sequences
- Geometric: \( \sum ar^n=\frac a{1-r} \) for \( |r|<1 \).
- p-series \( \sum\frac1{n^p} \): converges iff \( p>1 \). Harmonic series diverges; \( H_n\approx\ln n \).
- Tests: ratio test, root test, comparison. If \( \lim a_n\ne0 \), the series diverges.
- Partial derivatives and chain rule for functions of 2 variables; \( \frac{\partial^2f}{\partial x\partial y}=\frac{\partial^2f}{\partial y\partial x} \) when continuous.

---

# 4. PROBABILITY AND STATISTICS

## 4.1 Basic probability
- \( P(A)=\frac{\text{favourable}}{\text{total}} \) for equally likely outcomes. Axioms: \( P\ge0 \), \( P(S)=1 \), additive for disjoint events.
- \( P(A^c)=1-P(A) \); \( P(A\cup B)=P(A)+P(B)-P(A\cap B) \).
- **Mutually exclusive:** \( P(A\cap B)=0 \). **Independent:** \( P(A\cap B)=P(A)P(B) \). Mutually exclusive events with non-zero probabilities are **not** independent.
- Pairwise independence does not imply mutual independence.
- Union bound: \( P(\bigcup A_i)\le\sum P(A_i) \).

## 4.2 Conditional probability and Bayes
- \( P(A|B)=\frac{P(A\cap B)}{P(B)} \).
- Multiplication rule: \( P(A\cap B)=P(A|B)P(B) \).
- **Total probability:** \( P(B)=\sum_jP(B|A_j)P(A_j) \) for a partition \( \{A_j\} \).
- **Bayes:** \( P(A_i|B)=\frac{P(B|A_i)P(A_i)}{\sum_jP(B|A_j)P(A_j)} \).
- Worked example: a test is 99% accurate on sick people and 95% on healthy; prevalence 1%. \( P(\text{sick}|+)=\frac{0.99\cdot0.01}{0.99\cdot0.01+0.05\cdot0.99}=\frac{0.0099}{0.0594}\approx0.167 \).
- Birthday problem: \( P(\text{shared})=1-\frac{365!}{(365-n)!\,365^n} \); about 50% for n = 23.
- Classic: two children problem, Monty Hall (switching wins with probability 2/3).

## 4.3 Random variables
- **Discrete:** PMF \( p(x) \), \( \sum p=1 \). **Continuous:** PDF \( f(x)\ge0 \), \( \int f=1 \), \( P(a\le X\le b)=\int_a^bf \), \( P(X=c)=0 \).
- CDF \( F(x)=P(X\le x) \): non-decreasing, right-continuous, limits 0 and 1; \( f=F' \).
- **Expectation:** \( E[X]=\sum xp(x) \) or \( \int xf(x)dx \). **Linearity:** \( E[aX+b]=aE[X]+b \), \( E[X+Y]=E[X]+E[Y] \) always (no independence needed).
- \( E[g(X)]=\sum g(x)p(x) \).
- **Variance:** \( \operatorname{Var}(X)=E[X^2]-(E[X])^2 \); \( \operatorname{Var}(aX+b)=a^2\operatorname{Var}(X) \); for independent X, Y: \( \operatorname{Var}(X+Y)=\operatorname{Var}X+\operatorname{Var}Y \). Standard deviation \( \sigma=\sqrt{\operatorname{Var}} \).
- Covariance \( \operatorname{Cov}(X,Y)=E[XY]-E[X]E[Y] \); correlation \( \rho=\frac{\operatorname{Cov}}{\sigma_X\sigma_Y}\in[-1,1] \). Independent implies uncorrelated, not the converse.
- \( \operatorname{Var}(X+Y)=\operatorname{Var}X+\operatorname{Var}Y+2\operatorname{Cov}(X,Y) \).
- Indicator random variables simplify expected-value counting: the expected number of fixed points in a random permutation is 1; the expected number of heads in n tosses is \( n/2 \).
- Markov: \( P(X\ge a)\le\frac{E[X]}a \) (X >= 0). Chebyshev: \( P(|X-\mu|\ge k\sigma)\le\frac1{k^2} \).
- Law of total expectation: \( E[X]=E[E[X|Y]] \).

## 4.4 Standard distributions

| Distribution | Use | PMF / PDF | Mean | Variance |
|---|---|---|---|---|
| Bernoulli(p) | one trial | \( p^x(1-p)^{1-x} \) | \( p \) | \( p(1-p) \) |
| Binomial(n,p) | successes in n trials | \( \binom nkp^k(1-p)^{n-k} \) | \( np \) | \( np(1-p) \) |
| Geometric(p) | trials to first success | \( (1-p)^{k-1}p \) | \( 1/p \) | \( (1-p)/p^2 \) |
| Poisson(\( \lambda \)) | rare events in an interval | \( \frac{e^{-\lambda}\lambda^k}{k!} \) | \( \lambda \) | \( \lambda \) |
| Uniform(a,b) | equally likely | \( \frac1{b-a} \) | \( \frac{a+b}2 \) | \( \frac{(b-a)^2}{12} \) |
| Exponential(\( \lambda \)) | waiting time | \( \lambda e^{-\lambda x} \) | \( 1/\lambda \) | \( 1/\lambda^2 \) |
| Normal(\( \mu,\sigma^2 \)) | bell curve | \( \frac1{\sigma\sqrt{2\pi}}e^{-(x-\mu)^2/2\sigma^2} \) | \( \mu \) | \( \sigma^2 \) |

- Discrete uniform on {1..n}: mean \( \frac{n+1}2 \), variance \( \frac{n^2-1}{12} \).
- **Exponential is memoryless:** \( P(X>s+t|X>s)=P(X>t) \); CDF \( 1-e^{-\lambda x} \). The geometric distribution is its discrete analog.
- **Poisson** approximates Binomial when n is large and p small (\( \lambda=np \)). Sum of independent Poissons is Poisson with the added rates.
- **Normal:** symmetric; mean = median = mode. About 68%, 95%, 99.7% within 1, 2, 3 standard deviations. Standardize \( Z=\frac{X-\mu}\sigma \). Sum of independent normals is normal (means add, variances add). Linear transformations of normals are normal.
- Normal approximation to binomial: \( N(np,np(1-p)) \) when n is large.
- Expected number of trials to see all n coupons: \( nH_n \).
- Minimum of independent exponentials with rates \( \lambda_i \) is exponential with rate \( \sum\lambda_i \).

### Moments
- MGF \( M_X(t)=E[e^{tX}] \); the k-th moment is its k-th derivative at 0.
- Joint distributions: \( f(x,y) \), marginals by integrating out; independence iff \( f(x,y)=f_X(x)f_Y(y) \). Conditional distributions.

## 4.5 Statistics
- **Mean, median, mode:** for skewed data, mean > median > mode (right skew).
- Sample mean \( \bar x=\frac1n\sum x_i \); sample variance \( s^2=\frac1{n-1}\sum(x_i-\bar x)^2 \) (unbiased).
- Adding a constant shifts the mean but not the variance; multiplying by c scales the mean by c and the variance by \( c^2 \).
- Combined mean of two groups: \( \frac{n_1\bar x_1+n_2\bar x_2}{n_1+n_2} \).
- Median of a sorted sample; quartiles, IQR.
- **Central limit theorem:** the mean of n i.i.d. samples is approximately \( N(\mu,\sigma^2/n) \) for large n.
- **Law of large numbers:** the sample mean converges to \( \mu \).
- Standard error \( \sigma/\sqrt n \).
- Hypothesis testing (basic): null and alternative, type I error \( \alpha \), type II error \( \beta \), p-value. Confidence interval for the mean (known \( \sigma \)): \( \bar x\pm z\frac\sigma{\sqrt n} \).
- Maximum likelihood (basic): maximize the product of densities; for the normal, \( \hat\mu=\bar x \).
- Regression and correlation: least-squares line slope \( \frac{\operatorname{Cov}(x,y)}{\operatorname{Var}(x)} \).

## 4.6 Useful probability problems
- Expected value of a fair die: 3.5; two dice sum: 7; sum 7 has probability \( \frac16 \), the most likely.
- n people toss coins until the first head: expected 2 tosses.
- Random permutation: \( P(\text{no fixed point})\to e^{-1} \).
- Random binary string of length n: expected number of runs \( \frac{n+1}2 \).
- Hashing: with m slots and n keys, the expected number of collisions is \( \binom n2\frac1m \).

---

# 5. Formula sheet and common traps

## Rapid-fire formulas
| Topic | Formula |
|---|---|
| Handshake | \( \sum\deg=2E \) |
| Planar graph | \( V-E+F=2,\;E\le3V-6 \) |
| Labeled trees | \( n^{n-2} \) |
| Catalan | \( \frac1{n+1}\binom{2n}n \) |
| Derangements | \( n!\sum\frac{(-1)^k}{k!} \) |
| Onto functions | \( \sum(-1)^k\binom nk(n-k)^m \) |
| Eigenvalues | sum = trace, product = det |
| Rank-nullity | \( r+\text{nullity}=n \) |
| Bayes | \( \frac{P(B|A)P(A)}{P(B)} \) |
| Var | \( E[X^2]-E[X]^2 \) |

## Common traps
1. \( \forall x\,(P\land Q) \) versus \( \forall x\,(P\to Q) \) in translations.
2. Converse and inverse are not equivalent to the original implication.
3. Antisymmetric is not the opposite of symmetric; a relation can be both or neither.
4. \( \det(A+B)\ne\det A+\det B \).
5. Differentiable implies continuous, but not the reverse.
6. Rolle/MVT need continuity on the **closed** interval.
7. Mutually exclusive does not mean independent.
8. Uncorrelated does not imply independent, except for jointly normal variables.
9. Poisson mean equals its variance; do not apply the binomial formula blindly.
10. Eigenvalue algebraic multiplicity may exceed geometric multiplicity, so the matrix may not be diagonalizable.
11. For a numerical (NAT) answer, check whether the question asks for a count of labeled or unlabeled objects.

---

# 6. Practice problems with solutions

1. **Logic.** How many distinct Boolean functions exist on 3 variables? \( 2^{2^3}=256 \).
2. **Relations.** How many symmetric relations on a set of 4 elements? \( 2^{4\cdot5/2}=2^{10}=1024 \).
3. **Functions.** Onto functions from a 4-set to a 3-set: \( 3!\,S(4,3)=6\cdot6=36 \).
4. **Groups.** A group has order 35. What are the possible orders of its elements? Divisors of 35: 1, 5, 7, 35. (Order 35 groups are cyclic, so all occur.)
5. **Graphs.** A connected planar simple graph has 10 vertices, and every face is a triangle. Edges? \( 3F=2E \) and \( V-E+F=2 \) gives \( E=3V-6=24 \).
6. **Trees.** A full binary tree has 40 leaves. Internal nodes? \( n_2=n_0-1=39 \).
7. **Counting.** Non-negative solutions of \( x+y+z=10 \): \( \binom{12}2=66 \).
8. **Recurrence.** \( a_n=5a_{n-1}-6a_{n-2},\;a_0=1,a_1=2 \): roots 2 and 3; \( a_n=\alpha2^n+\beta3^n \); \( \alpha+\beta=1,\;2\alpha+3\beta=2\Rightarrow\beta=0,\alpha=1 \); \( a_n=2^n \).
9. **Linear algebra.** \( A \) is \( 3\times3 \) with eigenvalues 1, 2, 3. \( \det(A^2+I) \)? \( (1+1)(4+1)(9+1)=100 \).
10. **Rank.** The system \( x+y+z=1,\;x+2y+3z=2,\;x+3y+kz=3 \): rows give \( \det=\)? The determinant is \( k-5 \) after elimination; for \( k\ne5 \) unique solution. At \( k=5 \), the augmented rank equals 2 (consistent), so infinitely many solutions.
11. **Calculus.** \( \lim_{x\to0}\frac{\sin 3x}{x}=3 \). \( \lim_{x\to0}\frac{e^x-1-x}{x^2}=\frac12 \).
12. **Integral.** \( \int_0^{\pi}\sin^2x\,dx=\frac\pi2 \).
13. **Probability.** Two fair dice; \( P(\text{sum}=8|\text{at least one is a 6})\): outcomes with a 6: 11; sum 8 with a 6: (6,2),(2,6) = 2; so \( \frac2{11} \).
14. **Distribution.** A server receives calls at rate 4 per hour (Poisson). \( P(\text{no call in 30 min})=e^{-2}\approx0.135 \).
15. **Expectation.** Expected number of tosses of a fair coin to get 2 consecutive heads: 6.

---

# 7. Study plan (about 5 weeks)

| Week | Topic | Output |
|---|---|---|
| 1 | Logic, sets, relations, functions, posets | Solve all PYQs of these topics |
| 2 | Groups, graphs, combinatorics, recurrences | Graph theory formula sheet |
| 3 | Linear algebra (all) | LU and eigenvalue drills |
| 4 | Calculus and limits | 40 PYQs |
| 5 | Probability and statistics | Timed full-section test |

**Priority:** discrete mathematics, probability and linear algebra give the most marks; calculus usually has 1-2 questions.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Booklists: themlhub.ai, entri.app, gatenotes.org, gate.appliedroots.com
- Notes and formula sheets: PrepWiser, GateShala, GateIIT, GATE Overflow
(Notes written in original wording.)
