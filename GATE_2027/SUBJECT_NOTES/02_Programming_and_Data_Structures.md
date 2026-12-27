# 02 - Programming and Data Structures (GATE 2027 CS)

**Weight:** about 10-11 marks (roughly 6-8 questions). The official 2027 syllabus lists: *Programming in C. Recursion. Arrays, stacks, queues, linked lists, trees, binary search trees, binary heaps, graphs.* The syllabus text for this section is unchanged from 2026.

## Contents
0. Textbooks and resources
1. Programming in C (types, operators, control, functions, pointers, arrays, strings, structs, memory, preprocessor)
2. Recursion
3. Arrays
4. Stacks
5. Queues
6. Linked lists
7. Trees and binary search trees
8. Binary heaps
9. Graphs (representation and traversal)
10. Hashing (supporting topic, tested here and in Algorithms)
11. Formula sheet and traps
12. Practice problems with solutions
13. Study plan

---

# 0. Textbooks and resources

| Purpose | Resource |
|---|---|
| C language (core) | *The C Programming Language* - Kernighan and Ritchie (K&R). Best for exact semantics. |
| C for beginners | *Let Us C* - Yashavant Kanetkar; *Programming in ANSI C* - E. Balagurusamy |
| Data structures with C | *Data Structures and Algorithm Analysis in C* - Mark Allen Weiss |
| Data structures (classic) | *Data Structures Using C* - Tanenbaum, Langsam, Augenstein; *Fundamentals of Data Structures* - Horowitz and Sahni |
| Rigorous reference | *Introduction to Algorithms* (CLRS) - chapters on heaps, trees, hashing, graphs |
| Video (free) | NPTEL Data Structures and Algorithms (IIT Delhi, Naveen Garg); NPTEL Programming and Data Structures; MIT OpenCourseWare 6.006 |
| Reference | cppreference.com (C section) for library and standard behavior |
| Quick notes | GeeksforGeeks data structure short notes; PrepWiser formula sheet for GATE CS Programming and DS; GATEiit and IAEA Academy C programming notes with PYQs |

Prep guides list Kernighan and Ritchie and Weiss as the reference texts for this section, and note that GATE programming questions use C. GATEiit and IAEA Academy cover C through output-prediction questions: operators, pointers, arrays, strings, parameter passing, scope, storage classes and recursion.

## How GATE tests this section
- **Output prediction:** tracing C code with pointers, recursion, static/global variables, macros, side effects.
- **Data structure operations:** insert/delete/traverse on BST, AVL, heap, hash table; counting nodes/height/swaps.
- **Complexity reasoning:** worst-case of operations on each structure.
- Many questions are NAT with 2 marks. Practice **dry-running** code by hand.

---

# 1. PROGRAMMING IN C

## 1.1 Program structure and compilation
- Phases: preprocessing -> compilation -> assembly -> linking -> loading. Preprocessor expands `#include`, `#define`; the compiler checks syntax and types; the linker resolves external symbols.
- `main` returns int; execution starts there.
- Declaration vs definition: a declaration introduces a name; a definition allocates storage.

## 1.2 Data types and sizes (typical 64-bit Linux model; GATE usually states the assumption)
| Type | Typical size | Notes |
|---|---|---|
| `char` | 1 byte | signed or unsigned depending on implementation |
| `short` | 2 | |
| `int` | 4 | |
| `long` | 8 (Linux 64-bit), 4 (Windows) | |
| `long long` | 8 | |
| `float` | 4 | ~7 decimal digits |
| `double` | 8 | ~15-16 decimal digits |
| pointer | 8 (64-bit), 4 (32-bit) | all pointers same size on common platforms |

- Range of n-bit signed (two's complement): \( -2^{n-1} \) to \( 2^{n-1}-1 \); unsigned: 0 to \( 2^n-1 \).
- Signed overflow is undefined behaviour; unsigned arithmetic wraps modulo \( 2^n \).
- **Integer promotion:** `char` and `short` convert to `int` in expressions. When mixing signed and unsigned of the same rank, the signed value converts to unsigned (so `-1 < 1u` is **false**).
- Integer division truncates toward zero: `-7/2 == -3`, `-7%2 == -1`; the sign of `%` follows the dividend.
- Float literal `3.5` is double; `3.5f` is float.
- `sizeof` is an operator evaluated at compile time (except for VLAs); it yields `size_t`.
- Type casting: `(int)3.9 == 3`; `(float)1/2 == 0.5` because the cast applies to 1 first.

## 1.3 Operators and expressions
### Precedence (high to low, simplified)
1. `()` `[]` `->` `.` postfix `++ --`
2. Unary: `! ~ ++ -- + - * & sizeof (type)` (right to left)
3. `* / %`
4. `+ -`
5. `<< >>`
6. `< <= > >=`
7. `== !=`
8. `&` then `^` then `|`
9. `&&` then `||`
10. `?:` (right to left)
11. Assignment `= += -= ...` (right to left)
12. `,`

### Key behaviours
- `&&` and `||` **short-circuit** and guarantee left-to-right evaluation; `&&` binds tighter than `||`.
- Order of evaluation of function arguments and of operands of `+` is **unspecified**. Modifying a variable twice between sequence points (`i = i++ + ++i;`) is undefined behaviour. GATE usually avoids it, or the "answer" is undefined.
- `i++` yields the old value; `++i` yields the new value.
- Relational operators give 1 or 0 (an int). `a < b < c` is `(a<b)<c`, not a mathematical chain.
- `=` vs `==`: `if (x = 5)` assigns and is always true.
- Bitwise: `&`, `|`, `^`, `~`, `<<`, `>>`. `x << k` is \( x\cdot2^k \) (if no overflow). `x & (x-1)` clears the lowest set bit; `x & -x` isolates it; `x & 1` tests parity; `x ^ x == 0`.
- Check bit i: `(x >> i) & 1`; set: `x | (1<<i)`; clear: `x & ~(1<<i)`; toggle: `x ^ (1<<i)`.
- Right shift of a negative signed value is implementation-defined (usually arithmetic).
- Comma operator evaluates left to right, value is the last: `x = (1, 2, 3)` gives 3.
- Conditional `a ? b : c`. Compound assignment `x *= y + 1` means `x = x * (y + 1)`.
- `sizeof(arr)/sizeof(arr[0])` gives the element count (not on a pointer parameter).

## 1.4 Control flow
- `if/else`: dangling else binds to the nearest `if`.
- `switch`: expression must be an integer type; falls through without `break`; `default` can be anywhere.
- Loops: `for (init; cond; step)`, `while`, `do..while` (body runs at least once). `break` exits the innermost loop/switch; `continue` jumps to the next iteration (to the step in a `for`).
- A `for(;;)` is an infinite loop. A stray `;` after `for(...)` or `while(...)` makes an empty body.
- `goto` and labels exist but are rarely tested.

## 1.5 Functions
- **Call by value:** arguments are copied. To modify the caller's variable, pass its address (a pointer). Arrays decay to pointers, so array contents are modifiable inside a function.
- Return types; implicit declaration pitfalls; `void` functions.
- **Variadic functions:** `printf(const char*, ...)`. Mismatch between format specifier and argument is undefined (`%d` with a float).
- `printf` returns the number of characters printed; `scanf` returns the number of items read.
- Function pointers: `int (*fp)(int,int) = add; fp(2,3);`. Declaration reading: `int *f()` returns a pointer; `int (*f)()` is a pointer to a function.
- `static` function: internal linkage.

## 1.6 Storage classes, scope and lifetime
| Class | Storage | Lifetime | Default value | Scope |
|---|---|---|---|---|
| `auto` (local) | stack | block | **garbage** | block |
| `register` | register (hint) | block | garbage | block; address cannot be taken |
| `static` local | data segment | whole program | **0** | block (retains value between calls) |
| `static` global | data segment | whole program | 0 | file only |
| `extern` / global | data segment | whole program | 0 | all files |

- A static local is initialized **once**, with a constant expression.
- Name shadowing: an inner block variable hides the outer one.
- Dynamic scoping does not exist in C (static/lexical scoping only).
- Returning the address of a local variable gives a dangling pointer (undefined behaviour).

### Memory layout of a process
- **Text** (code, read-only) -> **initialized data** -> **BSS** (zero-initialized globals/statics) -> **heap** (grows up, `malloc`) <- ... -> **stack** (grows down, local variables and call frames).

## 1.7 Pointers
- A pointer holds an address. `int *p = &x;` `*p` dereferences. Pointer size is independent of the pointee type.
- **Pointer arithmetic:** `p + k` advances by `k * sizeof(*p)` bytes. `p - q` (same array) gives the number of elements between. Comparing and subtracting pointers is valid only within one array.
- `*p++` : increments the pointer, dereferences the old address (postfix `++` higher than `*`). `(*p)++` increments the value. `*++p`: increment first, then dereference. `++*p`: increment the value.
- `a[i]` is `*(a+i)`, so `i[a]` is legal and equal to `a[i]`.
- `int *p[3]` : array of 3 pointers. `int (*p)[3]` : pointer to an array of 3 ints.
- Pointer to pointer: `int **pp = &p;` `**pp` is the int.
- `void *` can hold any object pointer, cannot be dereferenced or used in arithmetic (without a cast).
- **Null pointer** is `NULL` (zero); dereferencing it is undefined behaviour. **Wild pointer**: uninitialized. **Dangling pointer**: points to freed or out-of-scope memory.
- `const int *p` : cannot change `*p`; `int *const p` : cannot change `p`; `const int *const p`: neither.
- Strict aliasing and alignment (rare in GATE).

### Worked trace
```c
int a[] = {10, 20, 30, 40};
int *p = a;
printf("%d ", *p++);   /* prints 10, p now -> a[1] */
printf("%d ", *++p);   /* p -> a[2], prints 30 */
printf("%d ", (*p)++); /* prints 30, a[2] becomes 31 */
printf("%d", a[2]);    /* prints 31 */
```
Output: `10 30 30 31`.

## 1.8 Arrays
- Contiguous storage; the name is a constant address (not an lvalue; cannot be assigned). In most expressions an array name decays to a pointer to its first element, except in `sizeof` and `&`.
- 1-D address: \( \text{Base}+i\cdot w \).
- 2-D **row-major** (C): \( \text{Base}+\big((i-L_1)\cdot n_2+(j-L_2)\big)\cdot w \) (n_2 = columns); **column-major**: \( \text{Base}+\big((j-L_2)\cdot n_1+(i-L_1)\big)\cdot w \).
- For `int a[M][N]`: `a[i][j]` is `*(*(a+i)+j)`. `a+1` jumps one **row** (N elements); `*(a+1)` is the address of the first element of row 1; `**a` is `a[0][0]`. `sizeof(a)` = M*N*4; `sizeof(a[0])` = N*4.
- 3-D: \( \text{Base}+\big(i\cdot n_2n_3+j\cdot n_3+k\big)w \).
- No bounds checking: out-of-range access is undefined.
- Initialization: `int a[5] = {1,2}` zeros the rest; `int a[] = {1,2,3}` has size 3.
- Arrays as parameters: `void f(int a[])` is exactly `void f(int *a)`; for 2-D, the column count is required: `int a[][N]`.
- **Sparse and special matrices:** lower-triangular (n x n) stored row-wise: element \( (i,j) \) (1-indexed, \( i\ge j \)) at index \( \frac{i(i-1)}2+j \). Number of stored elements \( \frac{n(n+1)}2 \). Tridiagonal: \( 3n-2 \) elements. Symmetric: store half.

## 1.9 Strings
- A C string is a `char` array terminated by `'\0'`. `"abc"` needs 4 bytes.
- `strlen` excludes the null; `sizeof` includes it for arrays.
- `char s[] = "hi";` is a modifiable copy. `char *s = "hi";` points to a read-only literal (modifying is undefined).
- `strcpy`, `strcat`, `strcmp` (returns 0 if equal, negative if first is smaller), `strncpy`. `strcpy` into a too-small buffer overflows.
- `gets` is unsafe (removed in C11). `scanf("%s")` stops at whitespace.
- `printf("%s", s)` prints until `'\0'`.
- Char arithmetic: `'a' + 1 == 'b'`; `'0'` is 48, `'A'` is 65, `'a'` is 97.

## 1.10 Structures, unions, enums
- `struct` members are laid out in order with **padding** for alignment; `sizeof(struct)` is a multiple of the largest member's alignment. Example (4-byte int, 1-byte char, 8-byte double alignment 8): `struct {char c; int i;}` is 8 bytes; `struct {char c; double d; char e;}` is 24; reorder to `{double d; char c; char e;}` and it is 16.
- Access `s.m`; through a pointer `p->m` equals `(*p).m`.
- `union`: members share storage; size = largest member; only the last written member is meaningful.
- `enum`: integer constants starting at 0 unless set; the next value is previous + 1.
- Bit-fields: `unsigned int flag:1;`.
- `typedef` gives alias names.
- Structure assignment copies all members (including array members); structures cannot be compared with `==`.

## 1.11 Dynamic memory
- `malloc(n)` allocates n bytes (uninitialized); `calloc(c,n)` zero-initializes; `realloc` resizes; `free(p)` releases. Both return `NULL` on failure.
- Allocation: `p = malloc(n * sizeof *p);`.
- **Errors:** memory leak (no `free`), double free, use after free, freeing a non-heap pointer, buffer overflow.
- `free(NULL)` is safe.
- A heap allocation persists until freed, not until the function returns.
- Typical linked structure: `struct node *n = malloc(sizeof(struct node));`

## 1.12 The preprocessor
- `#define MAX 100`: pure text replacement. Function-like macros need parentheses:
  `#define SQ(x) x*x` with `SQ(a+1)` becomes `a+1*a+1` (a classic trap). Correct form: `#define SQ(x) ((x)*(x))`.
- Macro arguments with side effects are evaluated multiple times: `SQ(i++)` expands to `((i++)*(i++))` (undefined).
- `#ifdef`, `#ifndef`, `#if`, include guards, `#undef`, stringizing `#x`, token pasting `##`.
- Macros have no type checking and no scope.

## 1.13 Parameter passing and common output questions

### Swap example
```c
void swap(int a, int b){ int t=a; a=b; b=t; }   /* does nothing outside */
void swap2(int *a, int *b){ int t=*a; *a=*b; *b=t; } /* works */
```
### Post/pre-increment example
```c
int x = 5;
int y = x++ + ++x;   /* undefined behaviour; do not rely on a value */
```
### Static trap
```c
int f(){ static int c = 0; return ++c; }
/* f()+f()+f() -> 1+2+3 = 6 irrespective of order */
```
### Short-circuit
```c
int a = 0, b = 0;
if (a++ && b++) ;   /* a becomes 1; b++ is skipped, b stays 0 */
```
### Dangling else / switch fallthrough
```c
switch (2) { case 1: printf("A"); case 2: printf("B"); case 3: printf("C"); break; default: printf("D"); }
/* prints BC */
```

---

# 2. RECURSION

## 2.1 Concept
- A function that calls itself with a smaller input until a **base case** stops it. Without a base case: stack overflow.
- Each call has its own **activation record** on the stack (parameters, locals, return address). Depth d uses \( O(d) \) stack space.
- **Tail recursion:** the recursive call is the last action; can be converted to iteration (a compiler may reuse the frame).

## 2.2 Tracing technique
1. Write the call tree.
2. Note what happens **before** and **after** the recursive call (pre-order vs post-order effects).
3. Track globals and statics separately from locals.
4. Evaluate from the base case outward.

### Examples
```c
void f(int n){ if(n==0) return; printf("%d ", n); f(n-1); printf("%d ", n); }
/* f(3) prints: 3 2 1 1 2 3 */
```
```c
int fact(int n){ return n<=1 ? 1 : n*fact(n-1); }   /* fact(5)=120 */
```
```c
int fib(int n){ return n<2 ? n : fib(n-1)+fib(n-2); }
```
- Number of calls for `fib(n)`: \( 2F_{n+1}-1 \) (so fib(5) makes 15 calls; fib(4) makes 9 calls). Time \( O(\phi^n) \), about \( 1.618^n \). With memoization: \( O(n) \).
- Call counts: `fact(n)` makes n calls.

## 2.3 Recurrence relations from code
| Code pattern | Recurrence | Solution |
|---|---|---|
| `f(n-1)` plus constant work | \( T(n)=T(n-1)+c \) | \( O(n) \) |
| `f(n-1)` plus linear work | \( T(n)=T(n-1)+n \) | \( O(n^2) \) |
| `f(n/2)` plus constant work | \( T(n)=T(n/2)+c \) | \( O(\log n) \) |
| two calls on n/2 plus linear work | \( T(n)=2T(n/2)+n \) | \( O(n\log n) \) |
| two calls on n-1 | \( T(n)=2T(n-1)+c \) | \( O(2^n) \) |
| `T(n)=T(n-1)+T(n-2)+c` | Fibonacci | \( O(\phi^n) \) |
| Tower of Hanoi | \( T(n)=2T(n-1)+1 \) | \( 2^n-1 \) moves |

## 2.4 Classic recursive programs
- **GCD:** `gcd(a,b) = b==0 ? a : gcd(b, a%b)`; at most \( O(\log\min(a,b)) \) steps (worst case on consecutive Fibonacci numbers).
- **Power:** `pow(x,n)` by squaring: \( O(\log n) \).
- **Tower of Hanoi:** \( 2^n-1 \) moves.
- **Binary search**, **merge sort**, **quick sort**, **tree traversals**, **subsets/permutations** (n! leaves), **Ackermann** (grows extremely fast), **McCarthy 91** (returns 91 for n <= 100).
- **Reverse a string / print digits** recursion.
- Mutual recursion: `isEven(n)` calling `isOdd(n-1)`.
- Static or global counters inside recursion keep state across calls; a plain local does not.
- Recursion vs iteration: recursion is shorter but uses stack space; any recursion can be done with an explicit stack.

### Worked trace
```c
int g(int n){ static int c = 0; if(n<=0) return c; c += n; return g(n-1); }
/* g(3): c=3, then 5, then 6, then n=0 returns 6 */
```
```c
int h(int x){ if(x>100) return x-10; return h(h(x+11)); }
/* h(x)=91 for x<=100 (McCarthy) */
```

---

# 3. ARRAYS AS A DATA STRUCTURE
| Operation | Cost |
|---|---|
| Access by index | \( O(1) \) |
| Search (unsorted) | \( O(n) \) |
| Search (sorted, binary) | \( O(\log n) \) |
| Insert/delete at end (space available) | \( O(1) \) |
| Insert/delete at position | \( O(n) \) (shift) |
| Dynamic array append (doubling) | amortized \( O(1) \) |

- Binary search needs a sorted array; comparisons in the worst case: \( \lfloor\log_2n\rfloor+1 \).
- Two-pointer, prefix sums and in-place reversal are common coding patterns.
- Rotating an array of n elements by k: reverse three times, \( O(n) \), \( O(1) \) extra space.
- Finding a majority element: Boyer-Moore voting, \( O(n) \), \( O(1) \).
- Merging two sorted arrays: \( O(m+n) \).

---

# 4. STACKS

**LIFO** structure: push, pop, peek; all \( O(1) \).

## Implementations
- **Array:** keep `top` (initially -1). Overflow when `top == n-1`; underflow when `top == -1`.
- **Linked list:** push/pop at the head.

## Applications
- Function call stack / recursion, undo, backtracking, DFS.
- Balanced parentheses check.
- **Expression conversion and evaluation:**
  - Infix to postfix (shunting-yard): operands go to output; operators wait on the stack by precedence; left-associative operators pop equal precedence; `^` is right-associative; `(` is pushed, and `)` pops until `(`.
  - Postfix evaluation: scan left to right, push operands, on an operator pop two (second popped is the left operand) and push the result.
  - Prefix evaluation: scan right to left.
- Number of stack operations to convert/evaluate is \( O(n) \).

### Examples
- `a + b * c` -> postfix `a b c * +`; prefix `+ a * b c`.
- `(a + b) * c` -> `a b + c *`.
- `a - b - c` -> `a b - c -` (left assoc); `a ^ b ^ c` -> `a b c ^ ^`.
- Postfix `5 3 2 * + 4 -` = 5 + 6 - 4 = 7.
- **Maximum stack depth** for a postfix expression with k operand-pushes before operators depends on the shape; e.g. `a b c d + + +` needs depth 4.

## Counting
- The number of distinct pop sequences (stack permutations) of 1..n pushed in order = Catalan number \( C_n=\frac1{n+1}\binom{2n}n \) (n=3: 5; n=4: 14).
- An output permutation (for input 1..n) is achievable iff it never contains three outputs in the relative order "3 1 2" (a larger value, then a smaller, then a middle value). For example, 3,1,2 is impossible.
- Two stacks in one array of size n: grow from both ends; full when `top1 + 1 == top2`.
- Implementing a queue with two stacks: enqueue \( O(1) \); dequeue amortized \( O(1) \) (worst case \( O(n) \)).
- Stack with `getMin` in \( O(1) \): auxiliary stack of minimums.
- Next-greater-element and histogram problems use a monotonic stack in \( O(n) \).

---

# 5. QUEUES

**FIFO** structure: enqueue at rear, dequeue at front.

## Types
- **Linear array queue:** front and rear only move forward, so space is wasted.
- **Circular queue** (array of size n): `rear = (rear + 1) % n`. Empty: `front == rear` (with one slot kept empty). Full: `(rear+1) % n == front`. This sacrifices one slot, so capacity is n-1. Alternatively, keep a `count`.
- **Deque** (double-ended): insert/delete at both ends. Input-restricted and output-restricted variants.
- **Priority queue:** dequeue highest priority first; best implemented with a binary heap.
- Implementation with a linked list: keep both head and tail pointers so both ends are \( O(1) \). Singly linked list with only a head pointer makes enqueue \( O(n) \).
- Implementing a stack with two queues: either push or pop costs \( O(n) \).
- BFS uses a queue; level-order traversal; scheduling (round robin); buffers.
- A queue with a circular linked list and a single tail pointer supports both enqueue and dequeue in \( O(1) \).

### Number of elements in a circular queue
\( \text{size}=(\text{rear}-\text{front}+n)\bmod n \) (with one empty slot convention).

---

# 6. LINKED LISTS

## Types
| Type | Node | Notes |
|---|---|---|
| Singly | `data, next` | traverse forward only |
| Doubly | `data, prev, next` | delete a given node in \( O(1) \) |
| Circular | last node points to the first | no NULL end |
| Header node | dummy first node | simplifies edge cases |

```c
struct node { int data; struct node *next; };
```

## Operation costs
| Operation | Singly (head only) | Singly (head+tail) | Doubly (head+tail) |
|---|---|---|---|
| Insert at front | \( O(1) \) | \( O(1) \) | \( O(1) \) |
| Insert at end | \( O(n) \) | \( O(1) \) | \( O(1) \) |
| Delete front | \( O(1) \) | \( O(1) \) | \( O(1) \) |
| Delete last | \( O(n) \) | \( O(n) \) | \( O(1) \) |
| Delete a given node (pointer known) | \( O(n) \) | \( O(n) \) | \( O(1) \) |
| Search | \( O(n) \) | \( O(n) \) | \( O(n) \) |
| Access k-th | \( O(k) \) | \( O(k) \) | \( O(k) \) |

- Insertion after a given node: \( O(1) \). Binary search on a linked list is **not** efficient (\( O(n) \) to reach the middle).
- A circular singly list with a **tail** pointer gives \( O(1) \) insert at both ends and delete at front.
- Extra memory per node: one pointer (singly), two (doubly). XOR linked list stores one pointer.

## Common algorithms
- **Reverse a list** iteratively with three pointers (prev, curr, next): \( O(n) \), \( O(1) \) space.
```c
struct node* rev(struct node *h){
  struct node *p=NULL,*c=h,*n;
  while(c){ n=c->next; c->next=p; p=c; c=n; }
  return p;
}
```
- **Find the middle:** slow and fast pointers.
- **Detect a cycle:** Floyd's tortoise and hare (fast moves 2, slow 1) in \( O(n) \) time, \( O(1) \) space. To find the start of the loop, reset one pointer to head and move both one step at a time.
- **Merge two sorted lists:** \( O(m+n) \), no extra space.
- **Delete the n-th node from the end:** two pointers n apart.
- **Insertion in a sorted list:** \( O(n) \).
- **Merge sort** on a linked list: \( O(n\log n) \); quicksort and heapsort are awkward on lists.
- **Polynomial addition** with linked lists, **sparse matrix** representation.
- **Josephus problem** with a circular list.
- **Intersection of two lists:** compare lengths or use two pointers swapping heads.
- Memory leak and NULL checks are classic bugs: always handle empty list and single-node cases.

---

# 7. TREES AND BINARY SEARCH TREES

## 7.1 Terminology and facts
- Root, parent, child, leaf, sibling, degree, **depth** (distance from root), **height** (longest path to a leaf; the height of a single node is 0 in GATE's usual convention, and of an empty tree is -1). Always check whether the question counts height in edges or in nodes.
- Binary tree of height h (edges): \( h+1\le n\le2^{h+1}-1 \). Max nodes at level l: \( 2^l \).
- Minimum height with n nodes: \( \lfloor\log_2n\rfloor \).
- \( n_0=n_2+1 \) (leaves = nodes of degree 2 + 1).
- Number of edges = n - 1. Number of null pointers in a binary tree with n nodes: \( n+1 \).
- Full binary tree: each node has 0 or 2 children (n is odd, leaves = (n+1)/2). Complete binary tree: all levels full except possibly the last, filled left to right. Perfect: all leaves at the same depth, \( n=2^{h+1}-1 \). Skewed tree: height n-1.
- **Number of distinct binary trees** with n nodes (unlabeled shapes): Catalan \( C_n \). Labeled (distinct keys) BSTs with n keys: \( C_n \). Number of binary trees with n labeled nodes: \( n!\cdot C_n \).
- Number of binary trees with n nodes and height n-1 (maximum): \( 2^{n-1} \).
- General m-ary tree with n nodes: \( (m-1)i+1=\) leaves for i internal nodes (full m-ary).

## 7.2 Traversals
| Traversal | Order | Uses |
|---|---|---|
| Inorder | Left, Root, Right | sorted order for a BST |
| Preorder | Root, Left, Right | copy a tree, prefix expression |
| Postorder | Left, Right, Root | delete a tree, postfix expression |
| Level order | by level | BFS; uses a queue |

- All depth-first traversals take \( O(n) \) time; recursion uses \( O(h) \) stack space. Morris traversal does inorder in \( O(1) \) extra space.
- **Reconstruction:** inorder + preorder, or inorder + postorder, uniquely determine a binary tree. Preorder + postorder alone do not (unless the tree is full). Preorder alone (or postorder alone) determines a **BST**.
- Preorder and inorder of a tree with distinct keys given: first preorder element is the root; split inorder around it.
- The number of trees with a given preorder sequence of n distinct labels: \( C_n \).
- Expression tree: leaves are operands; internal nodes are operators; inorder gives infix (needs parentheses), postorder gives postfix.

## 7.3 Binary search tree (BST)
Left subtree keys < node < right subtree keys.

| Operation | Average | Worst (skewed) |
|---|---|---|
| Search / insert / delete | \( O(\log n) \) | \( O(n) \) |
| Find min / max | \( O(h) \) | \( O(n) \) |
| Inorder traversal | \( O(n) \) | \( O(n) \) |

- Inserting a sorted sequence yields a skewed tree (height n-1).
- **Deletion:** leaf: remove; one child: replace by the child; two children: replace with the inorder successor (minimum of the right subtree) or the inorder predecessor, then delete that node.
- Inorder successor of a node with a right child = minimum of the right subtree; otherwise the lowest ancestor whose left subtree contains the node.
- The number of comparisons to search = depth of the node + 1.
- A BST built from a given insertion order is determined by the order; the **first key inserted is the root**.
- Check a BST: inorder strictly increasing; or pass down min/max bounds.
- Min and max are the leftmost and rightmost nodes; they can be non-leaf.
- Preorder of a BST: root first; the next greater element splits left and right subtrees.
- Average depth of a random BST: \( O(\log n) \) (about \( 1.39\log_2n \) comparisons).
- **Lowest common ancestor** in a BST: walk down until the keys split.
- Floor/ceiling, k-th smallest (augment with subtree sizes).

## 7.4 AVL tree (self-balancing BST)
- Balance factor = height(left) - height(right) in {-1, 0, 1} at every node.
- Rotations: **LL** (single right rotation), **RR** (single left), **LR** (left then right), **RL** (right then left).
- Insert: at most **one** rotation (single or double) restores balance. Delete may need \( O(\log n) \) rotations.
- Height \( \le1.44\log_2(n+2) \), so all operations are \( O(\log n) \).
- **Minimum nodes** in an AVL tree of height h: \( N(h)=N(h-1)+N(h-2)+1 \), with \( N(0)=1,\;N(1)=2 \) (so 1, 2, 4, 7, 12, 20, 33, ...). Maximum nodes \( 2^{h+1}-1 \).
- **Maximum height** with n nodes: about \( 1.44\log_2n \).
- This formula is frequently asked in GATE.

### Worked example
Insert 10, 20, 30 into an AVL tree: after 30 the root 10 has balance -2 (right-right); a left rotation at 10 gives root 20 with children 10 and 30.

## 7.5 Other balanced and multiway trees (conceptual)
- **Red-black tree:** colours, root black, no two adjacent reds, same black height on all paths; height \( \le2\log_2(n+1) \).
- **B-tree / B+ tree:** order m, used for disk indexes; covered in the Databases notes.
- **Splay tree**, **trie** (string keys), **segment tree** (range queries): rarely tested in detail.

## 7.6 Tree counts to remember
| Quantity | Value |
|---|---|
| Binary trees with n nodes | \( C_n \) |
| BSTs on n distinct keys | \( C_n \) (n=3: 5, n=4: 14, n=5: 42) |
| Labeled rooted trees on n nodes | \( n^{n-1} \) |
| Labeled unrooted trees | \( n^{n-2} \) |
| Max leaves, binary tree of height h | \( 2^h \) |

---

# 8. BINARY HEAPS

## 8.1 Definition
- A **complete binary tree** stored in an array that satisfies the heap property: **max-heap** (parent >= children) or **min-heap** (parent <= children).
- Array indices (1-based): parent \( \lfloor i/2\rfloor \), left child \( 2i \), right child \( 2i+1 \). 0-based: parent \( \lfloor(i-1)/2\rfloor \), children \( 2i+1,\,2i+2 \).
- Height of a heap with n nodes: \( \lfloor\log_2n\rfloor \). Number of leaves: \( \lceil n/2\rceil \). Leaves occupy indices \( \lfloor n/2\rfloor+1\) to n (1-based). Number of nodes at height h: at most \( \lceil n/2^{h+1}\rceil \).
- Number of internal nodes: \( \lfloor n/2\rfloor \).

## 8.2 Operations
| Operation | Cost |
|---|---|
| Find min (min-heap) / max (max-heap) | \( O(1) \) |
| Insert (sift-up / percolate up) | \( O(\log n) \) |
| Delete-min / extract-max (replace root with last, sift-down) | \( O(\log n) \) |
| Decrease-key / increase-key | \( O(\log n) \) |
| Delete an arbitrary element (position known) | \( O(\log n) \) |
| **Build heap** (bottom-up heapify from \( \lfloor n/2\rfloor \) down to 1) | \( O(n) \) |
| Build heap by n repeated insertions | \( O(n\log n) \) |
| Search an arbitrary key | \( O(n) \) |
| Find max in a min-heap | \( O(n) \) (it is among the leaves, about n/2 candidates) |

- Build-heap is \( O(n) \) because \( \sum_{h}\frac n{2^{h+1}}\cdot h=O(n) \).
- **Heap sort:** build heap \( O(n) \) + n extractions \( O(n\log n) \) = \( O(n\log n) \) worst case, in place, not stable.
- Insert comparisons: up to \( \lfloor\log_2n\rfloor \). Delete-min: up to \( 2\lfloor\log_2n\rfloor \) comparisons (two per level).
- **Priority queue** implementation: heap (insert and extract \( O(\log n) \)); an unsorted array gives \( O(1) \) insert, \( O(n) \) extract; a sorted array the opposite.
- Finding the k-th largest of n elements with a min-heap of size k: \( O(n\log k) \).
- Merging two heaps: \( O(n) \) by rebuilding (binomial/Fibonacci heaps do better).
- A sorted array is a valid min-heap; a descending sorted array is a valid max-heap.
- Number of distinct heaps on n distinct keys: n=3 gives 2 max-heaps; n=4 gives 3; n=5 gives 8; n=7 gives 80.

### Worked example (build max-heap)
Array: `[4, 10, 3, 5, 1]`, n = 5. Heapify from index 2 (1-based): node 10 has children 5 and 1, fine. Index 1: node 4 has children 10 and 3; swap with 10 -> `[10, 4, 3, 5, 1]`; then 4 has children 5 and 1; swap with 5 -> `[10, 5, 3, 4, 1]`. Result is a valid max-heap.

---

# 9. GRAPHS (representation and traversal)

## 9.1 Representations
| Representation | Space | Edge check | List neighbors | Best for |
|---|---|---|---|---|
| Adjacency matrix | \( O(V^2) \) | \( O(1) \) | \( O(V) \) | dense graphs |
| Adjacency list | \( O(V+E) \) | \( O(\deg) \) | \( O(\deg) \) | sparse graphs |
| Edge list | \( O(E) \) | \( O(E) \) | \( O(E) \) | Kruskal-style |
| Incidence matrix | \( O(VE) \) | | | |

- Undirected adjacency matrix is symmetric. Sum of the matrix = \( 2E \) (undirected), \( E \) (directed). Number of edges from the matrix: sum of entries / 2 (undirected).
- \( (A^k)_{ij} \) counts walks of length k from i to j.
- Degree of vertex v: row sum (out-degree), column sum (in-degree).
- Dense when \( E=\Theta(V^2) \); sparse when \( E=O(V) \).

## 9.2 Traversals
- **BFS:** queue; visits by increasing distance (fewest edges); \( O(V+E) \) with lists, \( O(V^2) \) with a matrix. Finds shortest paths in unweighted graphs. Bipartite check, connected components, level of nodes.
- **DFS:** stack or recursion; \( O(V+E) \) with lists. Produces tree, back, forward and cross edges (directed graphs). Applications: cycle detection (a back edge exists iff the graph has a cycle), topological sort, strongly connected components, articulation points.
- In an undirected graph, DFS has only tree and back edges. Number of times BFS/DFS is started from scratch = number of connected components.
- BFS tree: non-tree edges connect nodes at the same level or adjacent levels (undirected).
- **Topological sort** (DAG): reverse DFS finishing order, or Kahn's algorithm using in-degrees; \( O(V+E) \). A DAG has at least one source and one sink; the order is not unique in general. A unique topological order exists iff there is a Hamiltonian path in the DAG.
- **Applications of DFS finish times:** SCC via Kosaraju (two passes).
- Number of spanning trees, shortest paths and MST algorithms appear in the Algorithms file; here they are represented as data structure operations.
- Time to check whether a directed graph is a DAG: \( O(V+E) \).

---

# 10. HASHING (supporting topic)

- **Hash function** \( h(k) \) maps keys to slots 0..m-1. Common: division \( h(k)=k\bmod m \) (m prime, away from powers of 2), multiplication method, mid-square, folding.
- **Load factor** \( \alpha=n/m \).
- **Collision resolution:**
  - **Chaining:** each slot has a list. Expected search \( \Theta(1+\alpha) \) (unsuccessful \( \alpha \) probes in the list, successful about \( 1+\alpha/2 \)). Worst case \( O(n) \). Table can have \( \alpha>1 \).
  - **Open addressing:** all keys in the table; \( \alpha\le1 \).
    - Linear probing: \( h(k,i)=(h(k)+i)\bmod m \); primary clustering.
    - Quadratic probing: \( (h(k)+c_1i+c_2i^2)\bmod m \); secondary clustering; may not reach all slots.
    - Double hashing: \( (h_1(k)+i\,h_2(k))\bmod m \); \( h_2 \) coprime to m; best distribution.
    - Expected probes for an unsuccessful search with uniform hashing: \( \frac1{1-\alpha} \); successful: \( \frac1\alpha\ln\frac1{1-\alpha} \).
- **Deletion in open addressing:** use a tombstone ("deleted" marker); otherwise searches can stop early.
- Insert a key sequence manually: compute \( h(k) \), apply the probe sequence to find a free slot, and always keep track of the table state.
- Number of ways keys can map: \( m^n \) possible assignments of n keys to m slots.
- Expected number of collisions with n keys in m slots (uniform): \( \binom n2/m \).
- Perfect hashing, universal hashing, cuckoo hashing (conceptual).

### Worked example
Table size 7, \( h(k)=k\bmod7 \), linear probing, insert 15, 22, 8, 1: 15 -> 1; 22 -> 1 occupied -> 2; 8 -> 1 occupied, 2 occupied -> 3; 1 -> 1, 2, 3 occupied -> 4. Final: index 1:15, 2:22, 3:8, 4:1.

---

# 11. Formula sheet and traps

## Quick formulas
| Topic | Formula |
|---|---|
| Max nodes, binary tree height h | \( 2^{h+1}-1 \) |
| Leaves vs degree-2 nodes | \( n_0=n_2+1 \) |
| BSTs / binary trees on n nodes | \( C_n=\frac1{n+1}\binom{2n}n \) |
| AVL min nodes | \( N(h)=N(h-1)+N(h-2)+1 \) |
| Heap height | \( \lfloor\log_2n\rfloor \) |
| Heap parent/child (1-based) | \( \lfloor i/2\rfloor,\;2i,\;2i+1 \) |
| Build heap | \( O(n) \) |
| Heap sort | \( O(n\log n) \) |
| Circular queue | \( (rear+1)\bmod n \); capacity n-1 |
| Row-major address | \( B+(i\cdot n_2+j)w \) |
| Hash chaining search | \( O(1+\alpha) \) |
| Fibonacci calls | \( 2F_{n+1}-1 \) |
| Tower of Hanoi | \( 2^n-1 \) |
| Stack permutations | \( C_n \) |

## Common traps
1. Operator precedence: `*p++`, `&&` vs `||`, `==` vs `=`.
2. Macros without parentheses, and side effects inside macro arguments.
3. `sizeof` of an array parameter is the pointer size.
4. `char *s = "x"` is read-only; `char s[] = "x"` is writable.
5. Static local variables keep their values; their default is 0.
6. Height defined in edges vs nodes; always read the convention.
7. A BST is not necessarily balanced, and a complete tree is not necessarily a BST.
8. Deleting a node with two children in a BST needs the inorder successor or predecessor.
9. Heap is not sorted; the max of a min-heap is among the leaves.
10. Circular queue: full vs empty ambiguity when `front == rear`.
11. Singly linked list deletion of the last node is \( O(n) \), because the previous node is needed.
12. Integer division and the sign of `%` for negatives; signed overflow is undefined.
13. In recursion, check what happens **after** the call returns.
14. Arrays are passed by reference (as a pointer), everything else by value.

---

# 12. Practice problems with solutions

1. **Pointer output.** `int a[]={1,2,3,4}; int *p=a+1;` then `printf("%d ", *p++); printf("%d", *p);` prints `2 3`. (Putting both in one `printf` leaves the argument evaluation order unspecified.)
2. **Array address.** `int a[10][20]` at base 1000 (row-major, 4-byte int): address of `a[3][5]` = 1000 + (3*20+5)*4 = 1260.
3. **Macro.** `#define SQ(x) x*x`; `SQ(2+3)` = `2+3*2+3` = 11.
4. **Recursion.** `f(n)=n+f(n-1)`, `f(0)=0`: `f(100)=5050`. Stack depth 101 frames.
5. **Call count.** `fib(6)` makes \( 2F_7-1=2\cdot13-1=25 \) calls.
6. **Stack.** Push 1,2,3,4 with pops interleaved. Is the output 3,1,2,4 possible? 3 popped means 1,2 stacked (2 above 1); the next pop must be 2, not 1, so **no**.
7. **Circular queue.** n = 8, front = 5, rear = 2: size \( =(2-5+8)\bmod8=5 \) elements.
8. **Linked list.** Cost of deleting the last node of a singly linked list with only a head pointer is \( O(n) \).
9. **Tree.** A binary tree has 25 nodes with 2 children (degree 2): leaves = 26.
10. **BST.** Insert 50, 30, 70, 20, 40, 60, 80: inorder is 20 30 40 50 60 70 80; preorder is 50 30 20 40 70 60 80; postorder 20 40 30 60 80 70 50; height 2 (edges).
11. **Reconstruct.** Preorder `A B D E C F`, inorder `D B E A F C`: root A; left subtree inorder `D B E`, right `F C`; left root B (children D, E); right root C with left child F.
12. **AVL.** Minimum nodes at height 4 (with N(0)=1, N(1)=2): N(2)=4, N(3)=7, N(4)=12.
13. **Heap.** Minimum number of swaps to insert 1 into a min-heap of 15 nodes (complete, height 3): at most 4 swaps.
14. **Heap array.** Max-heap `[90,80,70,60,50,40,30]`; after deleting the max: move the last element (30) to the root giving `[30,80,70,60,50,40]`; swap 30 with its larger child 80 giving `[80,30,70,60,50,40]`; swap 30 with its larger child 60 giving `[80,60,70,30,50,40]`.
15. **Hash.** Table size 10, \( h(k)=k\bmod10 \), linear probing, keys 42, 12, 22, 32: slots 2, 3, 4, 5. Search for 32 takes 4 probes.
16. **Graph.** An undirected graph with 6 vertices stored as an adjacency matrix has 20 ones: it has 10 edges.
17. **BFS.** Number of connected components = number of BFS starts; for a graph with V = 10 and 7 edges and no cycles, the components = V - E = 3 (a forest).
18. **Topological.** DAG with edges A->B, A->C, B->D, C->D: valid orders ABCD and ACBD (2 orders).

---

# 13. Study plan (about 4 weeks)

| Week | Focus | Practice |
|---|---|---|
| 1 | C basics, operators, pointers, arrays, strings, storage classes | 40 output-prediction PYQs |
| 2 | Recursion, structs, memory, macros | 30 recursion and tracing PYQs |
| 3 | Stacks, queues, linked lists, trees, BST, AVL | 40 PYQs on trees and lists |
| 4 | Heaps, graphs, hashing, full revision | one timed mock for the section |

**Tips:** write the code by hand and trace it on paper; run uncertain snippets on a compiler (gcc) and read the compiler warnings; build a personal list of mistakes.

## Sources used
- GATE 2027 CS syllabus (IIT Madras): gate2027.iitm.ac.in
- Book lists: GATEguide best books for GATE CSE; K&R; Weiss
- Notes, formula sheets and PYQ collections: PrepWiser, GATEiit, IAEA Academy, GeeksforGeeks short notes, AI-ML Companion
(Notes written in original wording; verify uncertain details against K&R and Weiss.)
