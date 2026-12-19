# Single-pass iteration

See [streams.ez](../examples/functions/streams.ez). A call in `for x in filtered(n,bias):`
evaluates arguments once from left to right. A function returning
`Generator<int>` supplies a single inclusive or half-open range loop.
One yield site can be nested inside if filters. Its value becomes a
read-only binding each time it is reached. Producer names are private.
Arithmetic, comparison and boolean expressions use ordinary ez semantics.
The consumer can stop with break or return without evaluating later items.
No resumable object, buffering, sorting or coroutine is involved.

Use `for x in each(xs):` for an indexable named sequence with len.
The length is read at entry, and the current element is read when visited.
Mutating a later element affects its subsequent value. Shortening the
sequence can cause a bounds error. Ownership checks still apply.

The push expansion runs before specialization and HIR. It preserves one
sink and one actual loop, so nested control flow remains structured. The
source can use concrete numeric and boolean parameters. Shape and free
variables are checked at declaration. HIR checks the resulting typed
expressions on consumption. Captures, effects, multiple yields per iteration,
escape, pull-style next and user-provided iterator protocols are open work.
Use explicit collect for materialization, and see [composition](FUNCTIONS.md)
for static function pipelines. Run tests/test_streams.py with --ezc and --cxx.
