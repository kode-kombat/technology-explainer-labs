# Why a Node callback can wait

Tested with Node22.19.0; built-in modules only, no package installation.

```sh
node probe.mjs
```

This creates its own temporary fixture and loopback HTTP server, uses an
automatically assigned local port, then cleans up. It makes no outside
network requests. Two file-read callbacks can finish while responses remain
behind an explicit authored gate. A separate intentional CPU loop prevents
the timer callback from running until that loop ends.

Read the source and its assertions. A/B completion order may vary. The gate
is not a real slow disk and this is not a throughput/latency benchmark.
Asynchronous waiting does not imply parallel JavaScript; `async` does not
automatically move CPU work to another thread. Worker/process designs are
separate choices. This example does not claim Node invented server-side
JavaScript or event-driven I/O.
