# Static requirements and closed choices

See [traits.ez](../examples/functions/traits.ez) and [commands.ez](../examples/functions/commands.ez).
A unary `trait Combine<T>` lists named function signatures. Each
`impl Combine<int>` must bind every entry exactly once to an ordinary
concrete ez function in this program. The parameter and return types after
substituting int must agree, even when the implementation is unused.
A generic function with `<T: Combine>` may use `T::identity()` or
`T::combine(a,b)`. Selection is static at specialization. A dictionary
check imposes no vtable, and establishes no algebraic law. Associativity,
identity and commutativity require separate evidence. There is no blanket
implementation, overlapping resolution, trait object or implicit coercion.

An `enum` lists 2 to 64 distinct constructors, each with up to 32 copyable
fields. Constructor names are program-wide. Types can be inferred from
payloads or given explicitly, as in `Reset[int]()`. Use a named subject or
call in `match`. Each constructor occurs exactly once. The scrutinee is
evaluated once, and the selected arm binds read-only fields in order.
`_` discards one payload. A tag check precedes projection, except for the
exhaustive final branch. C++ uses indexed std::variant alternatives, so
two cases can share a payload type. No default or partial arm, guard,
nested pattern, recursive owned payload or module-exported declaration
is provided. Use an explicit tag test through match.

Run `python3 -B tests/test_traits_choices.py --ezc build/ezc --cxx g++`.
The suite covers both native profiles and 18 rejected programs.
