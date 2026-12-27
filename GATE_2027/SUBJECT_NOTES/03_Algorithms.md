# 03 - Algorithms (GATE 2027 CS)

**Weight:** about 8 marks (roughly 5-6 questions).
**Official 2027 syllabus (unchanged from 2026):** *Searching, sorting, hashing. Asymptotic worst case time and space complexity. Algorithm design techniques: greedy, dynamic programming and divide-and-conquer. Graph traversals, minimum spanning trees, shortest paths.*
**Note:** P, NP and NP-completeness are **not named** in the 2027 Algorithms section. They were historically tested under Algorithms, so a short optional appendix is at the end.

## Contents
0. Textbooks and resources
1. Asymptotic analysis
2. Recurrences and the Master theorem
3. Searching
4. Sorting
5. Hashing
6. Divide and conquer
7. Greedy algorithms
8. Dynamic programming
9. Graph traversals
10. Minimum spanning trees
11. Shortest paths
12. Other graph results (SCC, flows, bipartite checks)
13. Cheat sheets and traps
14. Practice problems with solutions
15. Optional appendix: P, NP
16. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| Main reference | *Introduction to Algorithms* (CLRS) - Cormen, Leiserson, Rivest, Stein |
| Clear and concise | *Algorithms* - Dasgupta, Papadimitriou, Vazirani (free draft online) |
| Design techniques | *Algorithm Design* - Kleinberg and Tardos |
| Practical | *Algorithms* - Sedgewick and Wayne |
| Classic Indian text | *Fundamentals of Computer Algorithms* - Horowitz, Sahni, Rajasekaran |
| Free video | NPTEL Design and Analysis of Algorithms; MIT OpenCourseWare 6.006 and 6.046; Stanford Algorithms (Roughgarden) |
| Notes and PYQs | PrepWiser Algorithms notes and formula sheet, GATEiit formulas, GeeksforGeeks GATE CS notes, Gyanastra |

The prep notes group Algorithms into analysis and the Master theorem, sorting, greedy methods, dynamic programming and graph algorithms, which is the structure used below.

---

# 1. ASYMPTOTIC ANALYSIS

## 1.1 Notation
| Symbol | Meaning | Definition |
|---|---|---|
| \( O(g) \) | upper bound | \( f\le c\,g \) for \( n\ge n_0 \) |
| \( \Omega(g) \) | lower bound | \( f\ge c\,g \) |
| \( \Theta(g) \) | tight bound | both O and Omega |
| \( o(g) \) | strictly smaller | \( f/g\to0 \) |
| \( \omega(g) \) | strictly larger | \( f/g\to\infty \) |

- Worst case, best case and average case are separate measures; asymptotic notation (upper/lower) is a different axis. "Worst-case \( \Omega(n) \)" is a valid statement.
- **Transitive** (all five), **reflexive** (O, Omega, Theta), **symmetric** (Theta only), **transpose symmetry** (\( f=O(g)\iff g=\Omega(f) \)).
- \( \Theta \) is an equivalence relation.
- Sum rule: \( O(f)+O(g)=O(\max(f,g)) \). Product: \( O(f)\cdot O(g)=O(fg) \).
- Constants and lower-order terms are ignored; \( 2^{n+1}=\Theta(2^n) \) but \( 2^{2n}\ne O(2^n) \); \( \log(n!)=\Theta(n\log n) \); \( \log_ab=\Theta(\log_cb) \) (base is a constant); \( (n+a)^b=\Theta(n^b) \).

## 1.2 Growth order (slow to fast)
\( 1<\log\log n<\log n<(\log n)^k<\sqrt n<n<n\log n<n^2<n^3<n^k<2^n<n!<n^n<2^{2^n} \)

- \( n^{\log n} \) grows faster than any polynomial but slower than \( 2^n \) (since \( n^{\log n}=2^{\log^2n} \)).
- \( (\log n)^{\log n}=n^{\log\log n} \): superpolynomial, subexponential.
- \( \log(n!)\sim n\log n \) (Stirling: \( n!\approx\sqrt{2\pi n}(n/e)^n \)).
- \( 2^{\sqrt{\log n}} \) is slower than \( n \) but faster than any polylog.
- Compare by taking logarithms: to compare \( f=n^{\log n} \) and \( g=2^{\sqrt n} \): \( \log f=\log^2n \) vs \( \log g=\sqrt n \); g wins.
- L'Hopital helps: \( \lim\frac{f}{g} \).
- **Harmonic sum:** \( \sum_{i=1}^n\frac1i=\Theta(\log n) \). \( \sum i=\frac{n(n+1)}2 \). \( \sum i^2=\frac{n(n+1)(2n+1)}6 \). \( \sum_{i=0}^k2^i=2^{k+1}-1 \). \( \sum\log i=\Theta(n\log n) \).

## 1.3 Analyzing loops
- Single loop with i += c: \( n/c \) iterations, \( O(n) \).
- i *= 2 (or i /= 2): \( \log_2n \) iterations.
- i = i^2 style (e.g. `i = i*i`): \( \log\log n \) iterations.
- Nested `for i in 1..n { for j in 1..i }`: \( \frac{n(n+1)}2=\Theta(n^2) \).
- `for i = 1..n; for j = 1; j <= n; j += i`: \( \sum n/i=n\ln n \).
- Loop where j doubles inside i loop: \( n\log n \).
- Inner loop bounded by the outer variable's value: sum it.
- Amortized analysis: aggregate, accounting, potential methods. Dynamic array doubling: amortized \( O(1) \) per append. Binary counter increment: amortized \( O(1) \). Stack with multipop: amortized \( O(1) \).

## 1.4 Space complexity
- Includes auxiliary space and recursion stack. In-place means \( O(1) \) extra (recursion stack counted for quicksort: \( O(\log n) \) best/avg, \( O(n) \) worst).
- Recursive depth d means \( O(d) \) space.

---

# 2. RECURRENCES AND THE MASTER THEOREM

## 2.1 Master theorem
For \( T(n)=aT(n/b)+f(n) \), \( a\ge1,b>1 \). Let \( c^*=\log_ba \).

| Case | Condition | Result |
|---|---|---|
| 1 | \( f(n)=O(n^{c^*-\epsilon}) \) | \( T=\Theta(n^{c^*}) \) |
| 2 | \( f(n)=\Theta(n^{c^*}\log^kn) \), \( k\ge0 \) | \( T=\Theta(n^{c^*}\log^{k+1}n) \) |
| 3 | \( f(n)=\Omega(n^{c^*+\epsilon}) \) and regularity \( af(n/b)\le cf(n) \), \( c<1 \) | \( T=\Theta(f(n)) \) |

**Easy form:** for \( f(n)=\Theta(n^k\log^pn) \): if \( k<\log_ba \): \( \Theta(n^{\log_ba}) \); if \( k=\log_ba \): \( \Theta(n^k\log^{p+1}n) \) (for \( p\ge0 \)); if \( k>\log_ba \): \( \Theta(n^k\log^pn) \).

### Examples
| Recurrence | a, b, f | Result |
|---|---|---|
| \( T(n)=2T(n/2)+n \) | \( \log_22=1,k=1 \) | \( \Theta(n\log n) \) |
| \( T(n)=T(n/2)+1 \) | \( \log_21=0,k=0 \) | \( \Theta(\log n) \) |
| \( T(n)=8T(n/2)+n^2 \) | \( \log_28=3>2 \) | \( \Theta(n^3) \) |
| \( T(n)=4T(n/2)+n^2 \) | equal | \( \Theta(n^2\log n) \) |
| \( T(n)=2T(n/2)+n^2 \) | \( 1<2 \) | \( \Theta(n^2) \) |
| \( T(n)=3T(n/2)+n \) | \( \log_23\approx1.585 \) | \( \Theta(n^{1.585}) \) (Karatsuba) |
| \( T(n)=7T(n/2)+n^2 \) | \( \log_27\approx2.807 \) | \( \Theta(n^{2.807}) \) (Strassen) |
| \( T(n)=2T(n/2)+n/\log n \) | between cases | \( \Theta(n\log\log n) \) (not covered by the basic theorem) |

### When the master theorem does **not** apply
- \( a \) not constant, or \( a<1 \); \( f(n) \) not polynomial-comparable (e.g. \( 2T(n/2)+n/\log n \)); \( T(n)=T(n-1)+\dots \) (subtractive form).
- Non-uniform splits such as \( T(n)=T(n/3)+T(2n/3)+n \): use a recursion tree; the answer is \( \Theta(n\log n) \). Akra-Bazzi handles it.

## 2.2 Subtractive recurrences
| Recurrence | Solution |
|---|---|
| \( T(n)=T(n-1)+c \) | \( \Theta(n) \) |
| \( T(n)=T(n-1)+n \) | \( \Theta(n^2) \) |
| \( T(n)=T(n-1)+\log n \) | \( \Theta(n\log n) \) |
| \( T(n)=2T(n-1)+1 \) | \( \Theta(2^n) \) |
| \( T(n)=T(n-1)+T(n-2)+1 \) | \( \Theta(\phi^n) \) |
| \( T(n)=T(n/2)+T(n/4)+n \) | \( \Theta(n) \) (sum \( 3/4<1 \)) |
| \( T(n)=T(\sqrt n)+1 \) | \( \Theta(\log\log n) \) |
| \( T(n)=2T(\sqrt n)+\log n \) | substitute \( m=\log n \): \( \Theta(\log n\log\log n) \) |

- **Recursion tree:** draw levels, sum the work per level, multiply by the number of levels.
- **Substitution:** guess and verify by induction.
- **Characteristic equation** for linear recurrences (see the Engineering Mathematics notes).

---

# 3. SEARCHING

| Algorithm | Requirement | Time |
|---|---|---|
| Linear search | none | \( O(n) \) worst, \( O(1) \) best, \( (n+1)/2 \) average comparisons (successful) |
| Binary search | sorted array | \( O(\log n) \) |
| Interpolation search | sorted, uniform | \( O(\log\log n) \) average, \( O(n) \) worst |
| Jump search | sorted | \( O(\sqrt n) \) |
| Hash lookup | hash table | \( O(1) \) average |

- Binary search: \( T(n)=T(n/2)+1 \). Worst case comparisons: \( \lfloor\log_2n\rfloor+1 \). Beware of mid overflow: `mid = lo + (hi-lo)/2`.
- Binary search on a linked list gains nothing (\( O(n) \)).
- **Selection (k-th smallest):** quickselect \( O(n) \) average, \( O(n^2) \) worst; **median of medians** \( O(n) \) worst (groups of 5; recurrence \( T(n)=T(n/5)+T(7n/10)+O(n) \)). Min and max together need \( \lceil3n/2\rceil-2 \) comparisons. Finding the second smallest: \( n+\lceil\log_2n\rceil-2 \) comparisons.
- Lower bound for comparison-based search in a sorted array: \( \Omega(\log n) \).

---

# 4. SORTING

## 4.1 Comparison table
| Algorithm | Best | Average | Worst | Extra space | Stable | Notes |
|---|---|---|---|---|---|---|
| Bubble | \( n \) (with flag) | \( n^2 \) | \( n^2 \) | 1 | yes | \( n(n-1)/2 \) swaps worst |
| Selection | \( n^2 \) | \( n^2 \) | \( n^2 \) | 1 | no (typical) | at most \( n-1 \) swaps |
| Insertion | \( n \) | \( n^2 \) | \( n^2 \) | 1 | yes | good for nearly sorted; swaps = inversions |
| Merge | \( n\log n \) | \( n\log n \) | \( n\log n \) | \( n \) | yes | best for linked lists, external sort |
| Quick | \( n\log n \) | \( n\log n \) | \( n^2 \) | \( \log n \) stack | no | fast in practice |
| Heap | \( n\log n \) | \( n\log n \) | \( n\log n \) | 1 | no | in place |
| Counting | \( n+k \) | \( n+k \) | \( n+k \) | \( n+k \) | yes | integers in 0..k |
| Radix | \( d(n+k) \) | | | \( n+k \) | yes | d digits, needs a stable inner sort |
| Bucket | \( n+k \) | \( n \) (uniform) | \( n^2 \) | \( n+k \) | yes (if inner stable) | |
| Shell sort | | | depends on gaps | 1 | no | |

## 4.2 Key facts
- **Comparison-based lower bound:** any comparison sort needs \( \Omega(n\log n) \) comparisons in the worst case (decision tree with \( n! \) leaves has height \( \ge\log_2n!\approx n\log_2n-1.44n \)). Merge sort is near optimal; minimum comparisons to sort n elements \( \ge\lceil\log_2n!\rceil \). Sorting 5 elements needs at least 7 comparisons.
- **Inversions:** pairs \( i<j \) with \( a_i>a_j \). Insertion sort does exactly (number of inversions) swaps/shifts; bubble sort does exactly that many swaps. Maximum inversions: \( \frac{n(n-1)}2 \) (reverse sorted); average over random permutations: \( \frac{n(n-1)}4 \). Count inversions in \( O(n\log n) \) using merge sort.
- **Stability:** equal keys keep their original relative order. Needed for radix sort. Make an unstable sort stable by sorting (key, original index).
- **Insertion sort** with binary search reduces comparisons to \( O(n\log n) \) but not shifts.
- **Merge sort:** \( T(n)=2T(n/2)+n \). Merging two sorted lists of sizes m and n needs at most \( m+n-1 \) comparisons. Bottom-up variant avoids recursion. Number of passes \( \lceil\log_2n\rceil \).
- **Quick sort:**
  - Partition (Lomuto or Hoare); pivot choice (first, last, random, median of three).
  - Worst case when the pivot is always the min or max (already sorted input with first/last pivot): \( T(n)=T(n-1)+n=\Theta(n^2) \).
  - Best/balanced: \( T(n)=2T(n/2)+n \). Even a 1:9 split gives \( \Theta(n\log n) \).
  - Expected comparisons for random pivots: about \( 2n\ln n\approx1.39n\log_2n \).
  - Recurse on the smaller part first to keep the stack \( O(\log n) \).
  - With a median-finding pivot (\( O(n) \)), worst case becomes \( O(n\log n) \).
  - All equal elements with Lomuto partition give \( O(n^2) \).
- **Heap sort:** see the Data Structures notes. \( O(n) \) build, \( n\log n \) extractions.
- **Non-comparison sorts** beat \( n\log n \) only with assumptions about keys. Counting sort: count occurrences, prefix sums, place from the right for stability. Radix sort: sort by least significant digit with a stable sort. Sorting n numbers in range \( 0..n^k-1 \): radix with base n takes \( O(kn) \).
- **External sorting:** merge runs; number of passes \( 1+\lceil\log_{k}(\text{runs})\rceil \) for k-way merge.
- Sorting algorithms and data structures: binary tree sort via inorder traversal of a BST is \( O(n\log n) \) average; \( O(n^2) \) worst.
- Choosing: small n or nearly sorted -> insertion; guaranteed \( n\log n \) and stability -> merge; memory-tight -> heap; general-purpose -> quick (randomized).

### Example (merge sort count)
Sorting 8 elements by merge sort uses at most \( n\log_2n-n+1=8\cdot3-8+1=17 \) comparisons.

---

# 5. HASHING (algorithmic view)
- Table size m, n keys, load factor \( \alpha=n/m \).
- **Chaining:** insert \( O(1) \); expected search \( \Theta(1+\alpha) \); worst \( \Theta(n) \). Simple uniform hashing assumption.
- **Open addressing** (\( \alpha<1 \)): linear probing (primary clustering), quadratic (secondary clustering), double hashing. Expected probes under uniform hashing: unsuccessful \( \frac1{1-\alpha} \); successful \( \frac1\alpha\ln\frac1{1-\alpha} \).
- Linear probing expected probes (Knuth): successful about \( \frac12\left(1+\frac1{1-\alpha}\right) \); unsuccessful about \( \frac12\left(1+\frac1{(1-\alpha)^2}\right) \).
- Hash function quality: uniform distribution, fast; good m is a prime not near a power of 2. Universal hashing: \( h_{a,b}(k)=((ak+b)\bmod p)\bmod m \) gives collision probability \( \le1/m \).
- **Rehashing** when \( \alpha \) passes a threshold doubles m; amortized insert \( O(1) \).
- Expected number of collisions with n keys and m slots: \( \binom n2/m \). Birthday bound: collision likely when \( n\approx\sqrt m \).
- Applications: dictionaries, deduplication, two-sum, caches, Bloom filters (conceptual), string matching (Rabin-Karp rolling hash: expected \( O(n+m) \), worst \( O(nm) \)).
- Operation costs with hashing: delete requires tombstones in open addressing.
- Counting distinct elements, finding duplicates, and anagram grouping are typical uses.

---

# 6. DIVIDE AND CONQUER

**Steps:** divide into subproblems, conquer recursively, combine.

| Problem | Recurrence | Time |
|---|---|---|
| Binary search | \( T(n/2)+1 \) | \( \log n \) |
| Merge sort | \( 2T(n/2)+n \) | \( n\log n \) |
| Quick sort (balanced) | \( 2T(n/2)+n \) | \( n\log n \) |
| Max-min (divide and conquer) | \( 2T(n/2)+2 \) | \( 3n/2-2 \) comparisons |
| Karatsuba multiplication | \( 3T(n/2)+n \) | \( n^{1.585} \) |
| Strassen matrix multiplication | \( 7T(n/2)+n^2 \) | \( n^{2.807} \) (naive \( n^3 \)) |
| Closest pair of points | \( 2T(n/2)+n \) | \( n\log n \) |
| Counting inversions | \( 2T(n/2)+n \) | \( n\log n \) |
| Maximum subarray | \( 2T(n/2)+n \) | \( n\log n \) (Kadane: \( O(n) \) via DP) |
| Median of medians | \( T(n/5)+T(7n/10)+n \) | \( n \) |
| Exponentiation by squaring | \( T(n/2)+1 \) | \( \log n \) multiplications |
| Tower of Hanoi | \( 2T(n-1)+1 \) | \( 2^n-1 \) moves |
| FFT | \( 2T(n/2)+n \) | \( n\log n \) |

- Strassen multiplies two \( 2\times2 \) matrices with 7 multiplications instead of 8.
- Naive matrix multiplication: \( O(n^3) \). Matrix chain order is a DP problem (see below).
- Quicksort and binary search are D&C where one part may be ignored; merge sort uses all parts.

---

# 7. GREEDY ALGORITHMS

**Idea:** make the locally best choice at each step, never reconsider. Works when the problem has the **greedy-choice property** (a locally optimal choice is part of some optimal solution) and **optimal substructure**. Prove correctness with an exchange argument or by contradiction.

## 7.1 Classic problems
| Problem | Greedy rule | Time |
|---|---|---|
| **Activity selection** | sort by finish time; pick the next compatible | \( O(n\log n) \) |
| **Fractional knapsack** | sort by value/weight descending; split the last item | \( O(n\log n) \) |
| **Huffman coding** | repeatedly merge the two lowest-frequency nodes | \( O(n\log n) \) |
| **Job sequencing with deadlines** | sort by profit descending; place each in the latest free slot at or before its deadline | \( O(n^2) \), \( O(n\log n) \) with union-find |
| **MST (Kruskal, Prim)** | cut/cycle property (section 10) | see below |
| **Dijkstra** | closest unvisited vertex (non-negative weights) | see section 11 |
| **Minimum platforms / meeting rooms** | sort events by time | \( O(n\log n) \) |
| **Optimal merge pattern** | merge the two smallest files | \( O(n\log n) \) |
| **Coin change (canonical coin systems)** | largest coin first | works only for some systems |

- **0/1 knapsack cannot be solved by greedy;** use DP. Example: capacity 50, items (value, weight) = (60,10), (100,20), (120,30). Greedy by ratio picks 10 + 20 for value 160; the optimum is 20 + 30 for value 220.
- Coin change with {1, 3, 4} and amount 6: greedy gives 4+1+1 (3 coins); optimal is 3+3 (2 coins).

## 7.2 Huffman coding
- Prefix-free variable-length code; frequent symbols get shorter codes.
- Build a min-heap of frequencies; merge two smallest into a new node whose frequency is their sum; repeat n-1 times. Left edge 0, right edge 1.
- Total cost (weighted external path length) = sum of all internal node weights. Number of internal nodes: n-1; total nodes: 2n-1.
- Example: frequencies a:5, b:9, c:12, d:13, e:16, f:45. Merges: 5+9=14; 12+13=25; 14+16=30; 25+30=55; 45+55=100. Total bits per 100 symbols: weighted sum of depths = 45*1 + 12*3 + 13*3 + 5*4 + 9*4 + 16*3 = 45+36+39+20+36+48 = 224.
- Fixed-length code needs \( \lceil\log_2n\rceil \) bits per symbol.
- Optimal merge pattern is the same algorithm applied to file sizes (cost = sum of merge costs).

## 7.3 Job sequencing example
Jobs (profit, deadline): (100,2), (19,1), (27,2), (25,1), (15,3). Sort by profit: 100, 27, 25, 19, 15. Slots: 100 -> slot 2; 27 -> slot 1; 25 -> deadline 1 taken, reject; 19 -> reject; 15 -> slot 3. Total profit = 100+27+15 = 142.

## 7.4 Activity selection example
Activities (start, finish): (1,4), (3,5), (0,6), (5,7), (3,9), (5,9), (6,10), (8,11), (8,12), (2,14), (12,16). Sorted by finish; pick (1,4), (5,7), (8,11), (12,16): 4 activities.

---

# 8. DYNAMIC PROGRAMMING

**Use when:** overlapping subproblems + optimal substructure. Store results (memoization top-down, or tabulation bottom-up). Time = (number of states) x (work per state).

## 8.1 Classic problems
| Problem | State / recurrence | Time | Space |
|---|---|---|---|
| **Fibonacci** | \( F(n)=F(n-1)+F(n-2) \) | \( O(n) \) | \( O(1) \) |
| **0/1 Knapsack** | \( K(i,w)=\max\{K(i-1,w),\,v_i+K(i-1,w-w_i)\} \) | \( O(nW) \) pseudo-polynomial | \( O(W) \) |
| **Coin change (number of ways)** | \( ways[a]\mathrel{+}=ways[a-c] \), looping over coins in the outer loop | \( O(nA) \) | \( O(A) \) |
| **Longest Common Subsequence (LCS)** | \( L(i,j)=L(i-1,j-1)+1 \) if equal, else \( \max(L(i-1,j),L(i,j-1)) \) | \( O(mn) \) | \( O(mn) \) or \( O(\min(m,n)) \) for length |
| **Longest Increasing Subsequence** | \( L(i)=1+\max_{j<i,a_j<a_i}L(j) \) | \( O(n^2) \); \( O(n\log n) \) with patience sorting | \( O(n) \) |
| **Edit distance** | \( D(i,j)=\min\{D(i-1,j)+1,\,D(i,j-1)+1,\,D(i-1,j-1)+[a_i\ne b_j]\} \) | \( O(mn) \) | \( O(mn) \) |
| **Matrix chain multiplication** | \( M(i,j)=\min_{i\le k<j}\{M(i,k)+M(k+1,j)+p_{i-1}p_kp_j\} \) | \( O(n^3) \) | \( O(n^2) \) |
| **Floyd-Warshall** | \( d^{(k)}_{ij}=\min(d^{(k-1)}_{ij},\,d^{(k-1)}_{ik}+d^{(k-1)}_{kj}) \) | \( O(V^3) \) | \( O(V^2) \) |
| **Bellman-Ford** | relax all edges \( V-1 \) times | \( O(VE) \) | \( O(V) \) |
| **Subset sum** | \( S(i,s)=S(i-1,s)\lor S(i-1,s-a_i) \) | \( O(nS) \) | \( O(S) \) |
| **Rod cutting** | \( r(n)=\max_{1\le i\le n}(p_i+r(n-i)) \) | \( O(n^2) \) | \( O(n) \) |
| **Longest palindromic subsequence** | LCS of string and its reverse | \( O(n^2) \) | |
| **Optimal BST** | \( O(n^3) \) (Knuth: \( O(n^2) \)) | | |
| **Maximum subarray (Kadane)** | \( best_i=\max(a_i,\,best_{i-1}+a_i) \) | \( O(n) \) | \( O(1) \) |
| **TSP (Held-Karp)** | subsets x last city | \( O(2^nn^2) \) | \( O(2^nn) \) |
| **Weighted interval scheduling** | \( OPT(j)=\max(v_j+OPT(p(j)),OPT(j-1)) \) | \( O(n\log n) \) | |
| **Counting paths in a grid** | \( \binom{m+n}{m} \) or DP | \( O(mn) \) | |

- Knapsack's \( O(nW) \) is **pseudo-polynomial** (polynomial in the numeric value W, exponential in its bit-length).
- LCS length for strings of length m and n uses a table of \( (m+1)(n+1) \) cells.
- **Number of ways to parenthesize** a product of n matrices: Catalan \( C_{n-1} \).
- Matrix chain: multiplying a \( p\times q \) by a \( q\times r \) matrix costs \( pqr \) scalar multiplications.

## 8.2 Worked examples
**LCS** of `ABCBDAB` and `BDCABA`: length 4 (e.g. `BCBA`).

**Edit distance** of `kitten` -> `sitting`: 3 (substitute k->s, e->i, insert g).

**Matrix chain:** dimensions \( p=(10,20,30,40,30) \) (4 matrices). The optimal cost is 30000 with parenthesization \( ((A_1A_2)A_3)A_4 \).
Check: \( A_1A_2 \): 10*20*30 = 6000 giving 10x30; times \( A_3 \): 10*30*40 = 12000 giving 10x40; times \( A_4 \): 10*40*30 = 12000. Total 30000.

**0/1 knapsack** W = 5, items (weight, value) = (2,3), (3,4), (4,5), (5,6): best = items 1 and 2, value 7.

**Coin change** (minimum coins) for amount 11 with {1,2,5}: 5+5+1 = 3 coins.

## 8.3 Greedy versus DP versus D&C
| | Divide and conquer | Dynamic programming | Greedy |
|---|---|---|---|
| Subproblems | independent | overlapping | one remaining subproblem |
| Choices | all combined | all tried, best kept | one irrevocable choice |
| Typical use | sort, search | optimization with overlaps | provable local optimum |

---

# 9. GRAPH TRAVERSALS

(Representation is covered in the Programming and Data Structures notes.)

## 9.1 BFS
- Queue; visit in increasing hop-distance. \( O(V+E) \) with adjacency lists; \( O(V^2) \) with a matrix.
- Gives shortest paths (fewest edges) in unweighted graphs; detects bipartiteness (a non-tree edge joining the same level means an odd cycle); counts components; level-order of trees.
- BFS tree edges in an undirected graph: every non-tree edge connects vertices whose levels differ by at most 1.

## 9.2 DFS
- Stack or recursion. \( O(V+E) \).
- **Edge classification** (directed graph): tree, back (to an ancestor), forward (to a descendant), cross. Undirected: only tree and back edges.
- **Cycle detection:** directed graph has a cycle iff DFS finds a **back edge**. Undirected: a non-tree edge (to a non-parent) means a cycle.
- **Discovery/finish times** \( d[v]<f[v] \); parenthesis structure. \( v \) is a descendant of \( u \) iff \( d[u]<d[v]<f[v]<f[u] \).
- **Topological sort** of a DAG: order by decreasing finish time (or Kahn's algorithm with in-degrees); \( O(V+E) \). Unique iff consecutive vertices are joined by edges (a Hamiltonian path). Number of topological orders can be as large as \( V! \) (no edges).
- **Strongly connected components (SCC):** Kosaraju (DFS on G, then DFS on the transpose in decreasing finish order) or Tarjan, \( O(V+E) \). The component graph is a DAG.
- **Articulation points and bridges:** low-link values, \( O(V+E) \). A root is an articulation point iff it has at least 2 DFS children.
- Number of connected components: number of DFS/BFS restarts.
- A DAG with n vertices has at most \( \frac{n(n-1)}2 \) edges.
- Detecting a bipartite graph = 2-colouring by BFS/DFS \( O(V+E) \).

---

# 10. MINIMUM SPANNING TREES

A spanning tree of a connected weighted undirected graph has \( V-1 \) edges. MST has the minimum total weight.

## 10.1 Properties
- **Cut property:** the minimum-weight edge crossing any cut belongs to some MST (to every MST if it is unique).
- **Cycle property:** the maximum-weight edge on any cycle (if unique) is in no MST.
- If all edge weights are **distinct**, the MST is unique. If not, there may be several MSTs, but all have the same total weight and the same multiset of edge weights.
- The path between two vertices in an MST is a minimax path (it minimizes the maximum edge).
- Adding an edge to an MST creates exactly one cycle; removing its maximum edge gives a new MST.
- Maximum spanning tree: negate weights or sort descending.
- **Second-best MST:** differs from the MST by one edge swap.
- Number of spanning trees of \( K_n \): \( n^{n-2} \); general graphs: Kirchhoff's matrix-tree theorem.
- Bottleneck: the MST also minimizes the largest edge weight in a spanning tree.

## 10.2 Kruskal's algorithm
- Sort edges by weight; add an edge if it joins different components (checked with **union-find / disjoint set** with union by rank and path compression, nearly \( O(1) \) amortized, \( O(\alpha(n)) \)).
- Time \( O(E\log E)=O(E\log V) \) (sorting dominates). Good for sparse graphs. Always keeps a forest.

## 10.3 Prim's algorithm
- Grow one tree from a start vertex; repeatedly add the cheapest edge leaving the tree.
| Implementation | Time |
|---|---|
| Adjacency matrix + array | \( O(V^2) \) |
| Binary heap + adjacency list | \( O(E\log V) \) |
| Fibonacci heap | \( O(E+V\log V) \) |

- Always keeps a single connected tree. Better for dense graphs. Works with negative weights, too (MST is unaffected by shifting all weights by a constant).
- **Borůvka's algorithm:** each component picks its cheapest outgoing edge; \( O(E\log V) \), parallelizable.

## 10.4 Example
Graph edges: AB 4, AC 2, BC 1, BD 5, CD 8, CE 10, DE 2. Kruskal order: BC 1, AC 2, DE 2, AB 4 (skip, makes cycle A-B-C), BD 5 (join {A,B,C} with {D,E}). MST weight = 1 + 2 + 2 + 5 = 10.

---

# 11. SHORTEST PATHS

## 11.1 Comparison
| Algorithm | Problem | Negative edges | Time |
|---|---|---|---|
| BFS | single-source, unweighted | n/a | \( O(V+E) \) |
| **Dijkstra** | single-source | **no** | array: \( O(V^2) \); binary heap: \( O((V+E)\log V) \); Fibonacci heap: \( O(E+V\log V) \) |
| **Bellman-Ford** | single-source | yes; detects negative cycles reachable from the source | \( O(VE) \) |
| **DAG shortest paths** | single-source on a DAG | yes | \( O(V+E) \) (topological order) |
| **Floyd-Warshall** | all pairs | yes (no negative cycles) | \( O(V^3) \) |
| **Johnson's** | all pairs, sparse | yes | \( O(VE+V^2\log V) \) |

## 11.2 Dijkstra
- Maintain tentative distances; repeatedly extract the vertex with the smallest distance and **relax** its outgoing edges: \( d[v]=\min(d[v],\,d[u]+w(u,v)) \). Greedy.
- Fails with negative edges (even without a negative cycle). Example: edges s->a (2), s->b (5), b->a (-10): Dijkstra finalizes a with 2, but the true shortest is 5-10 = -5.
- With a binary heap each edge relaxation may do a decrease-key: \( O(E\log V) \). For dense graphs (\( E\approx V^2 \)), the array version \( O(V^2) \) is better.
- Path reconstruction via predecessor pointers.
- Adding a constant to every edge weight **changes** shortest paths (they can use more edges). Multiplying all weights by a positive constant does not.
- Shortest path tree; for a unique-weights graph, shortest paths are unique.
- Dijkstra's order of finalizing vertices is non-decreasing in distance.
- Dijkstra and Prim differ: Dijkstra picks by distance from the source; Prim picks by single edge weight.

## 11.3 Bellman-Ford
- Repeat \( V-1 \) rounds of relaxing all edges. One more round that still improves a distance proves a negative cycle.
- After round i, all shortest paths using at most i edges are correct.
- \( O(VE) \). Used in distance-vector routing (RIP).

## 11.4 Floyd-Warshall
```
for k in 1..V:
  for i in 1..V:
    for j in 1..V:
      d[i][j] = min(d[i][j], d[i][k] + d[k][j])
```
- \( O(V^3) \) time, \( O(V^2) \) space. Handles negative edges. A negative value on the diagonal means a negative cycle. The same triple-loop structure gives **transitive closure** (Warshall) with Boolean OR/AND.
- The order of loops matters: **k must be the outermost loop**.

## 11.5 Example (Dijkstra)
Graph: s->a 4, s->b 1, b->a 2, a->c 1, b->c 5. Distances from s: b = 1, a = 3 (via b), c = 4 (via a). The shortest path to c is s-b-a-c with cost 4.

## 11.6 Number of operations
- Relaxation count in Bellman-Ford: at most \( (V-1)E \) (plus E for detection).
- Dijkstra with a heap: V extractions, up to E decrease-keys.

---

# 12. OTHER GRAPH RESULTS

- **Maximum flow (Ford-Fulkerson):** max flow = min cut. Edmonds-Karp (BFS augmenting paths) \( O(VE^2) \). Integer capacities: Ford-Fulkerson runs in \( O(E\cdot f^*) \). Bipartite matching via flow.
- **Bipartite matching:** Hall's theorem; Hopcroft-Karp \( O(E\sqrt V) \).
- **Transitive closure:** Warshall \( O(V^3) \); repeated BFS \( O(V(V+E)) \).
- **Eulerian circuit:** Hierholzer's algorithm \( O(E) \).
- **Union-find:** `find` with path compression and `union` by rank give amortized \( O(\alpha(n)) \).
- **Topological sort** applications: build order, course scheduling, DP on DAGs (longest path in a DAG in \( O(V+E) \)).
- **Longest path** in a general graph is NP-hard; in a DAG it is polynomial.
- **Tree algorithms:** diameter by two BFS runs; LCA by binary lifting.
- **Detecting a negative cycle:** Bellman-Ford or Floyd-Warshall.
- **Graph colouring (greedy)** uses at most \( \Delta+1 \) colours.

---

# 13. Cheat sheets and traps

## Complexity cheat sheet
| Algorithm | Time |
|---|---|
| Binary search | \( \log n \) |
| Merge / heap sort | \( n\log n \) |
| Quick sort | \( n\log n \) avg, \( n^2 \) worst |
| Counting sort | \( n+k \) |
| BFS / DFS | \( V+E \) |
| Kruskal | \( E\log E \) |
| Prim (heap) | \( E\log V \) |
| Dijkstra (heap) | \( (V+E)\log V \) |
| Bellman-Ford | \( VE \) |
| Floyd-Warshall | \( V^3 \) |
| LCS | \( mn \) |
| 0/1 knapsack | \( nW \) |
| Matrix chain | \( n^3 \) |
| Huffman | \( n\log n \) |

## Common traps
1. Master theorem: check that \( a\ge1 \), \( b>1 \) and that \( f \) is polynomially comparable; do not apply it to \( T(n-1) \) forms.
2. Case 2 with logs: \( n\log^pn \) gives \( n\log^{p+1}n \).
3. Dijkstra with negative edges is wrong; so is "add a constant to make all weights positive".
4. Greedy does not solve 0/1 knapsack or arbitrary coin change.
5. Quick sort's worst case occurs on already sorted input with a first/last pivot.
6. Insertion sort is \( O(n) \) on sorted input; selection sort is always \( n^2 \).
7. Merge sort is stable and needs extra space; heap sort is neither stable nor extra-space.
8. Prim and Kruskal both give a valid MST with ties, but the trees may differ; the total weight is the same.
9. Knapsack's \( O(nW) \) is pseudo-polynomial, not polynomial.
10. Floyd-Warshall's \( k \) loop must be outermost.
11. In a DAG, longest path is solvable in \( O(V+E) \) but not in general graphs.
12. \( \log(n!)=\Theta(n\log n) \) but \( n!\ne\Theta(n^n) \) and \( 2^{n}\ne\Theta(2^{2n}) \).
13. Hash tables: worst case search is \( O(n) \), not \( O(1) \).

---

# 14. Practice problems with solutions

1. **Loops.** `for(i=1;i<=n;i*=2) for(j=1;j<=i;j++) s++;` The inner work sums \( 1+2+4+\dots+n\approx2n \), so \( \Theta(n) \).
2. **Master.** \( T(n)=3T(n/3)+n\log n \): \( \log_33=1 \), \( f=n\log n \) (Case 2 with k=1): \( \Theta(n\log^2n) \).
3. **Master.** \( T(n)=4T(n/2)+n^3 \): \( \log_24=2<3 \): \( \Theta(n^3) \).
4. **Recurrence.** \( T(n)=T(n-1)+\log n \): \( \sum\log i=\log n!=\Theta(n\log n) \).
5. **Comparison.** Order \( n^{\log n},\;2^n,\;n!,\;n^{10} \): \( n^{10}<n^{\log n}<2^n<n! \).
6. **Sorting.** Number of swaps bubble sort makes on the array 3 2 1 equals the inversions: 3.
7. **Sorting.** Minimum comparisons to merge sorted lists of 5 and 7 elements in the best case: 5 (all of one list is smaller); worst case \( 5+7-1=11 \).
8. **Quicksort.** Pivot always the median, \( T(n)=2T(n/2)+n \): \( \Theta(n\log n) \). Pivot always the smallest: \( \Theta(n^2) \).
9. **Heap/sort.** Number of comparisons any comparison sort needs for 4 elements: \( \lceil\log_24!\rceil=\lceil\log_224\rceil=5 \).
10. **Huffman.** Frequencies 5, 9, 12, 13, 16, 45 give a total weighted path length of 224.
11. **Greedy.** Activity selection above gives 4 activities.
12. **MST.** Graph above: weight 10. For a graph with V = 8 vertices, the MST has 7 edges.
13. **Prim vs Kruskal.** A complete graph on 1000 vertices: Prim with an array is \( O(V^2)=10^6 \), preferable to Kruskal's \( O(E\log E) \) with \( E\approx5\times10^5 \).
14. **Dijkstra.** Graph in 11.5: shortest to c = 4.
15. **DP.** LCS of `AGGTAB` and `GXTXAYB` has length 4 (`GTAB`).
16. **DP.** Number of distinct parenthesizations of 5 matrices: \( C_4=14 \).
17. **Floyd.** Number of basic operations for V = 100: \( 10^6 \) updates.
18. **DFS.** In a DFS of a directed graph, an edge from u to v where v is already finished and not a descendant of u is a **cross edge**; if v is an ancestor still on the stack, it is a **back edge** (cycle).
19. **Hashing.** n = 100 keys, m = 200, chaining: \( \alpha=0.5 \), expected successful search about \( 1+\alpha/2=1.25 \) probes.
20. **Selection.** Finding the maximum and minimum of 100 elements by pairing needs \( \lceil3\cdot100/2\rceil-2=148 \) comparisons.

---

# 15. Optional appendix: P, NP (not named in the 2027 syllabus)

Not named in the 2027 CS Algorithms section; it is a historical topic, so treat it as low priority. A short summary for completeness:

- **P:** decision problems solvable in polynomial time. **NP:** a "yes" certificate can be verified in polynomial time. \( P\subseteq NP \).
- **NP-hard:** at least as hard as every problem in NP. **NP-complete:** in NP and NP-hard.
- **Reduction:** \( A\le_pB \) means B can solve A after polynomial-time conversion. To prove B is NP-complete, show B in NP and reduce a known NP-complete problem (SAT, 3-SAT, clique, vertex cover, Hamiltonian cycle, subset sum, partition, 3-colouring) to B.
- **Cook-Levin:** SAT is NP-complete. 2-SAT is in P.
- Polynomial: shortest path, MST, matching, LP, sorting, primality (AKS). NP-complete: TSP (decision), knapsack (decision, pseudo-polynomial DP exists), longest path, graph colouring (k >= 3), independent set.
- **Approximation:** vertex cover 2-approximation via maximal matching.

---

# 16. Study plan (about 4 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | Asymptotics, recurrences, Master theorem, searching, sorting | 50 PYQs |
| 2 | Hashing, divide and conquer, greedy (Huffman, scheduling, knapsack) | 30 PYQs |
| 3 | Dynamic programming (LCS, knapsack, matrix chain, edit distance, Floyd) | 40 PYQs + code by hand |
| 4 | Graph traversals, MST, shortest paths, revision | one timed mock |

**Tips:** write the DP table by hand for small inputs; for each algorithm memorize the time, space and one failure case.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Syllabus-change and topic notes: GATEguide articles (Algorithms unchanged; P/NP not named)
- Notes and formula sheets: PrepWiser, GATEiit, Gyanastra, Suparn Patra, GeeksforGeeks
(Notes are written in original wording; verify uncertain details against CLRS or Dasgupta et al.)
