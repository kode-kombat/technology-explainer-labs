# From C to executable instructions

Original small C11 example; no dependencies beyond a C toolchain.

```sh
clang -std=c11 -O0 transform.c -o program-O0
clang -std=c11 -O2 transform.c -o program-O2
./program-O0
./program-O2
clang -std=c11 -O2 -S -emit-llvm transform.c -o transform.ll
clang -std=c11 -O2 -S transform.c -o transform.s
```

Run these commands from this directory. `-emit-llvm` is a Clang option, not
a promise for every C compiler. Tested on Apple Clang17.0.0, arm64 macOS.
Both executables print:

```text
0 -> 7
1 -> 10
42 -> 133
4294967295 -> 4
```

Unsigned32-bit wraparound is intentional. Assembly and optimizer decisions
depend on the compiler/target/options. The optimized `main` may precompute
constant results instead of calling `transform`. These four cases are not
a general compiler-equivalence proof or a speed benchmark. No JVM/JIT trace
is captured by this example.
