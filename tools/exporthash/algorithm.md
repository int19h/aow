# Delphi 3.02 declaration fingerprints

Addresses are preferred virtual addresses in the 32-bit images below.
Structure offsets use hexadecimal. Kind numbers and multipliers are decimal.
All arithmetic wraps modulo 2^32. Read bytes as unsigned unless marked signed.

| Image | Base | SHA-256 |
| --- | --- | --- |
| dcc32.exe | 00400000 | `2eefe2c33c88e0bd466000c57f6b198088343d8e37dba5042f0c3f2f824e8cef` |
| DCC.DLL | 00800000 | `631e1447ca4b1df94cb609755ad606b431d09033e45bcf9ca715d6983cdcd9fa` |

Both contain the implementation. The code below uses EXE addresses. In
these routines the corresponding DLL code address is higher by 00409560.
Data addresses have their own mappings.

| Operation | EXE | DLL |
| --- | --- | --- |
| Next salt, initialize tables | 42C92C, 42CA18 | 835E8C, 835F78 |
| Zero-terminated and counted byte strings | 42DA40, 42DA6C | 836FA0, 836FCC |
| Signature | 42DA84 | 836FE4 |
| Accessor, ordered members | 42DB00, 42DB58 | 837060, 8370B8 |
| Implemented interfaces | 42DC18 | 837178 |
| Type body | 42DC48 | 8371A8 |
| Begin named type, resolve type | 42DD5C, 42DE18 | 8372BC, 837378 |
| Unit pass | 42DEC8 | 837428 |
| Append @, format fingerprint | 447848, 447861 | 850DA8, 850DC1 |

The unit pass has callers at 40E750 and 42E1D4 (DLL 817CB0 and 837734).
The package name writer loads the symbol's 32-bit value at +04 and uses
`%8.8X` at 458CED (DLL 86224D) to produce the eight uppercase digits.
The spelling before the suffix is not fed back into the calculation.

## Salts and identifiers

The seed is at 456F8C (DLL 8604EC). The symbol and type tables start at
45E3D4 and 45E42C (DLL 867954 and 8679AC). Initialization runs once.

```text
seed = 1
for table in [S, T]:
    for k in 0..21:
        seed = 1664525 * seed + 1
        table[k] = seed
S[18] = 0
S[10] = S[11] = S[9]

bytes(data, length):
    h = 0
    for b in the first length bytes of data: h = 17*h + b
    return h

N(s) = bytes(s+18, length up to the first zero byte)
```

Names retain case. Only identifiers explicitly passed to N contribute.
Aliases resolving to the same type node have the same fingerprint.

## Signatures and members

A type's kind is at +00. Symbol and parameter nodes have kind at +00,
flags at +01, type at +08 and next at +10. The compiler has already
lowered source parameters, assigned offsets and chosen slots.

```text
signature(t):                                      # 42DA84
    if t.kind == 0: return 0
    require t.kind == 9
    h = H(ptr(t+10)) + 59 * i8(t+18)
    for p in chain(t+14):
        if p.kind not in [1, 2]: break
        h = 5 * (h + S[p.kind] + H(p.type))
    return h

accessor(a):                                       # 42DB00
    if a == nil: return 0
    if u8(a+18) != 0: return N(a)
    if a.kind == 14: return 97 * i16(a+04)
    require a.kind == 13
    return 101 * u32(a+0C)

members(t):                                        # 42DB58
    h = 0
    dispatch = t.kind == 15 and (u8(t+26) & 2) != 0
    for m in chain(t+10):
        if m.kind == 13:
            x = H(m.type) + u32(m+0C)
        else if m.kind == 17 and not dispatch:
            p = ptr(m+0C)
            x = accessor(ptr(p+08)) + 3*accessor(ptr(p+0C))
            x += 5*accessor(ptr(p+10))
        else:
            # Dispatch properties take the slot path without a reset.
            if t.kind != 15 and ptr(m+0C) != nil: ptr(m+0C).value = 0
            x = H(m.type) + i16(m+04)
        h = 5 * (h + S[m.kind] + m.flags + x)
    return h

implements(t):                                     # 42DC18
    h = 0
    for q in chain(t+3C, next_offset=00):
        h = 43 * (h + H(ptr(q+04)) + u32(q+08))
    return h
```

* Parameters contribute their mode and resolved type. Names and the
  separate flags byte do not enter. Values and small scalar const arguments
  generally use mode 1. Var, out and const records generally use mode 2.
  Use the actual list, including Self and any compiler-generated arguments.
  Register gives convention 0 and stdcall gives 3. A void result still
  contributes H of the void type. A kind-zero signature is a separate case.
* The entire member flags byte counts. Typical visibility values are private
  0, public 2, protected 4 and published 10. Other bits can coexist with
  these, for example virtual 0x40. Every node in declaration order counts,
  including private fields and methods. Field names and method names do
  not directly enter this fold. An accessor can reference either by name.
  Use the compiler's actual identifier, including any class qualification.
* A regular property's three inputs are read, write and stored. A named
  stored predicate or constant such as False contributes its identifier.
  Its property name, declared type, index number, default **value** and
  nodefault directive have no separate term. The default **array property**
  directive can set bit 0x20 of the member flags. An index or type change
  can still change an accessor or a method signature.
  In the EXE property parser, 40870B writes the index at descriptor +00.
  The accessor resolver at 407D84 uses +08 plus four times the selector
  (407E70, 407EDF, 407F15). The stored path passes selector 2 at 4088AA.
  The default value and nodefault paths write +14 at 408914 and 408967.
  The separate default property path sets the owner link at 408A37 and
  the member flag at 408A3A.
* There is no walk of a parent class or parent interface, published RTTI,
  VMT or additional method list. Explicit redeclarations appear on the
  local chain. Inheritance can change field offsets, slots and accessor
  bindings. RTTI can change the binary even when the fingerprint is fixed.
  Class name case enters via N, recursive Self and any qualified accessors.

For an ordinary interface method with flags 66, slot `s` and anonymous
procedural type, let `E = T[15] + N(interface)`. Starting at `h = E`, the
equivalent recurrence including the fixed part on each step is
`h = 5*h + 5*(S[14] + 66 + s + T[9] + signature) - 4*E`. Self normally
sees the active name. An edit to argument i of method j, both zero-based
and including Self, has multiplier `5^((method_count-j)+(argument_count-i))`
for the change in its mode salt plus type, with all other inputs fixed.

## Type bodies and cycles

The body dispatch uses tables at 42DC61 and 42DC77. H takes a type node.
The scalar size is u32 at +08. The type symbol is at +0C.

```text
body(t):                                           # 42DC48
    k = t.kind
    x = 0
    case k:
        1..5:   if ptr(t+10) != t: x = H(ptr(t+10))
                x += t.size + 23*(17*u32(t+14) + u32(t+18))
        6,8,20: x = H(ptr(t+10))
        7:      x = implements(t) + members(t)     # evaluate in that order
        9:      x = signature(t)
        10:     x = i8(t+10) + i16(t+12)
        11:     if ptr(t+10) != nil: x = H(ptr(t+10))
        12:     x = t.size
        16:     x = 41*H(ptr(t+10)) + H(ptr(t+14))
        15,17,18: x = members(t)
    return T[k] + x

H(t):                                              # 42DE18
    s = t.symbol
    if s == nil or u8(s+18) == '.': return body(t)
    if s.flags & 4: return s.value
    if s.flags & 1:
        low = min(low, t.depth)
        return s.value

    s.value = N(s)                                 # 42DD5C
    s.flags |= 1
    outerLow, outerTotal = low, total
    total = 0
    t.depth = low = pending.length
    pending.push(s)
    x = body(t)
    if t.depth > low:
        low = min(low, outerLow)
        total += outerTotal + x
    else:
        repeat:
            q = pending.pop()
            q.value += x + total
            q.flags ^= 5
        until q == s
        low, total = outerLow, outerTotal
    return s.value
```

The stack top, low and total are at 45E3C8, 45E3CC and 45E3D0. The links
use symbol +0C and depth uses type +04. A completed imported type returns
its defining fingerprint. For a named record add its name to T[17] and
the ordered member fold. Padding matters through field offsets. There is
no extra record-size term. A named procedural type adds its name to T[9]
and the signature. An anonymous metaclass adds T[8] to H of the class.

## Unit and export symbols

The enabled pass at 42DEC8 uses the unit's symbol chain at +60. The
dispatch tables are at 42DF31 and 42DF44. Value means symbol +04.

```text
for s in chain(unit+60):
    if s.kind == 18: s.flags &= 0xFA
pending = empty
for s in chain(unit+60):
    if not (s.flags & 0x40): continue
    t = s.type
    case s.kind:
        0,7,8: s.value = H(t)
        18:    if not (s.flags & 4):
                   H(t)
                   s.value = t.symbol.value
        4:     s.value = H(t) + (u32(s+0C) if s.flags & 1 else N(ptr(s+0C)))
        6:     s.value = H(t)
               p = ptr(s+0C)
               if t.kind <= 9: s.value += u32(s+0C)
               else if t.kind == 13: s.value += bytes(p+08, u32(p+04))
               else if t.kind == 14: s.value += bytes(p+04, 2*u32(p))
               else: s.value += bytes(p, t.size)
        9..11: s.value = 0 if u8(t+1A) & 4 else signature(t)
        12:    s.value = 0
               continue
        other: keep the incoming value
    s.value += S[s.kind]
ptr(unit+64).value = 0
```

The declaration graph normalizes compiler state such as the incoming
resource-string accumulator and anonymous type markers. A method export
gets the common routine salt even though its owner includes its signature.
For a class C with the usual anonymous metaclass, the kind-7 export
`Unit..C` differs from the kind-18 export `Unit.C` by exactly S[7] + T[8].
These two suffixes give only one independent constraint.
