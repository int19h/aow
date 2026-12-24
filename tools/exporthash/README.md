# Delphi 3 package export hashes

Use the tool from the repository root. Capture needs the buildgame toolchain
and a new directory outside the checkout. The other commands reuse the capture.

```text
python -B tools/exporthash.py capture <directory>
python -B tools/exporthash.py hash <directory>/Enginep.json Engine.TIntegerHashList
python -B tools/exporthash.py validate <directory>
python -B tools/exporthash.py solve <directory>/Enginep.json
python -B tools/exporthash.py solve <directory>/aowDPlay.json
```

Capture compiles the packages under the usual original-paths lock. It uses a
hardware execution breakpoint in the supported dcc32 3.02 on 64-bit Windows
to read each unit's resolved declarations before fingerprinting. It checks
the compiler digest and image base. The last pass includes implementation
uses of resource strings. The compiler supplies offsets, hidden arguments,
visibility bits, virtual slots, and the fingerprints of imported DCU types.
The Python evaluator takes no local export suffixes as inputs. It works
offline on the resulting JSON, including after edits to that graph. Recapture
after changing Pascal source or the declarations in an imported unit.

Each unit has ordered `symbols` and a zero-based `types` list. For example,
this graph represents a variable of an imported type. The import is the
type fingerprint before adding the variable salt.

An imported leaf needs only its name and `import` value. Local nodes need
the fields used by their kind in the [algorithm](algorithm.md). An omitted
or dot-prefixed type name denotes an anonymous node. A root ordinal may
omit its base or refer to itself. Parameter lists end at the first mode
other than 1 or 2. Only classes use `implements`. An ordinary property's
`access` triple supplies its entire payload, even if a type is present.

```json
{"Toy": {"symbols": [{"name": "X", "kind": 0, "type": 0}],
         "types": [{"name": "Integer", "kind": 5, "size": 4, "import": 2689398112}]}}
```

## Calculation

See [the compiler algorithm](algorithm.md) for the two compiler address
maps, exact inputs, recursion rules and pseudocode.

All arithmetic wraps at 32 bits. The compiler generates two tables of 22
salts from the recurrence in `__init__.py`. An identifier folds its original
bytes with multiplier 17. A named type adds this to its body. Within a cycle
a back reference contributes the name alone. At completion each pending
name gets the sum of the component's bodies.

A signature starts with the result fingerprint plus 59 times the convention.
For each argument in order, add its type and mode salt, then multiply by 5.
Mode 1 covers values and small scalar const parameters. Mode 2 covers var,
out and const records. A procedural type adds type salt 9 and its name.
An exported method itself gets only the routine salt. Its signature still
participates in its owning class or interface, including the hidden Self.

For records, classes and interfaces, start the member sum at zero. Add the
member kind salt, flags and payload to the running sum, then multiply by 5.
Fields use type plus offset. Methods use procedural type plus signed slot.
Properties use read + 3 times write + 5 times stored, from the actual accessor
identifiers or anonymous slots. The property identifier is free. Private
members count too. Add the member sum to the type salt and any implemented
interface list. The parent method list affects inherited slot numbers.

## Reading results

`validate` checks the complete PE name tables. A model error means that a
rebuilt suffix disagrees with the prediction. A source difference means
the prediction agrees with the build and differs from the original.
Unhashed entry points and one-sided names are separate. `hash` also lists
declarations that the linker need not export.

`solve` requires a matching build next to its graph. It substitutes known
target fingerprints of completed dependencies and reports the remaining
unsigned difference as `residual`. Zero means the declaration would already
match given those dependencies. A nonzero residual with no candidates is
unresolved. Search includes single argument modes and type spellings,
pointer and callback substitutions, visibility ranges, property accessors
and default flags, swaps, pairs of disjoint edits, member omissions and
moves, permutations of short method lists, and subsequences of up to 20
consecutive non-published properties. Equal target bodies also suggest new
cycles between pairs of types. These are bounded searches. An edit works
on resolved members and can require additional source or layout changes.
Each reported proposal is replayed on a copy of the declarations. The
solver checks a type's computed hash before substituting its target.
Dependent variables and constants cannot change an already constrained
type group. Imported fingerprints alone cannot verify a type rename.

The DirectPlay search lists each group of alternatives in `space`. It joins
two partial sums modulo 2^32, retaining all collisions. For repeated method
prefixes it reports solutions conditional on the earlier interface's change
and separately tests inheritance. The latter assumes unchanged slots.
`const/var` denotes indistinguishable record modes. Check every candidate
against the calling convention, source uses and a strict package comparison.
Hash equality alone cannot establish source identity.

## Fits: names that are computed, not recovered

Many declarations of the original are not recovered yet. Their code and their
layout are right, and only the hash in their export names is not: the order
or the section of a member, the name behind a property or a type without an
export differs. A **fit** makes the hash right without knowing the
declaration. It is a stopgap. It says nothing about the original, and the
comment beside each one says so:

```pascal
  private FHashFit_h7K2QX0AB: THashFit; public property HashFit: THashFit read FHashFit_h7K2QX0AB; end; { Name suffix fitted to the export hash: the original declaration is not known. }
```

The hash of a class covers the names of the accessors of its properties. So
one property that reads a field with a free name can give the class any hash,
and the last eight characters are computed for that. `THashFit` is
an empty record. Its size is zero, so the field takes no space, and dcc32
writes no type information, initialization or export for it. The two members
stand at the end of the class, behind every virtual method, because the
position of a virtual method in its class can change the registers of its
callers. The package with a fit and the package without it differ in the hash
digits alone (`tools/tests/test_hashfit.py` compiles both).

`git grep HashFit_h` finds every fit. There are three kinds:

* A class or a recursive group of types gets the property above. A group is one
  equation, so one class of the group carries the fit.
* A record without an export whose hash was measured through its users gets a
  last field of size zero, and the name of the field's type has the suffix.
* A type name with the suffix (`PBlendTableBits_HashFit_h...`) stands where
  an interface, a variable or a routine names a type that is not known. A
  person puts these in place. The readable part of the name is a guess, too.

`data/hash-fits.json` is the list of what is still to be recovered. `types`
holds the measured hashes with their evidence. `fits` names each class with a
fit, the other classes of its group, the number of declarations that a search
has tried against its hash (`tried`), and the reason why none was accepted. `open` lists
the names that no fit can repair.

A computed name depends on every type that its declaration mentions. After any
change of a declaration, run the three steps again:

```text
python -B tools/exporthash.py capture <new directory>
python -B tools/exporthash.py fit place <directory>
python -B tools/exporthash.py capture <second directory>
python -B tools/exporthash.py fit solve <second directory>
```

`place` adds the fits that are missing and removes those that are no longer
needed, `solve` computes the characters, and `fit plan <directory>` only
lists. A class that carries a fit keeps it, and never gets a second one. When
you recover a declaration, write it without the fit; the next `place` tells
whether it is right, because a wrong one gets a fit again.

Do not read a fitted package as proof that a declaration is right. To see
which hashes come from recovered declarations, leave out the names in
`data/hash-fits.json`.

### Adcpack was linked against an older GFXE

The original `Adcpack.dpl` imports `GFXE.DD@AC9CF96C`, but the original
`Gfxepack.dpl` exports `GFXE.DD@8F53B98C`. `DD` returns an `IDirectDraw2`, so
the package was linked when GFXE declared that interface differently. No
single source tree can give both hashes.

`buildgame.py` therefore links Adcpack against a variant of Gfxepack. It
copies the Gfxepack source of the build, makes the one substitution that
`data/link-variants.json` holds (another fitted name behind `IDirectDraw2`),
and compiles that. Adcpack's package compile finds the variant's DCP first.
No other module sees it, and the variant package is not delivered. The
manifest records the substitution and the digests (`link_variant`), and
`storecheck.py` checks them. The build's check of the imports accepts this
one name for Adcpack, and no other missing name. `fit solve` keeps both names of the
substitution up to date. The name stands for a declaration that is not
known, like every other fit.

The game does not load this package. No other file of the game imports
`Adcpack.dpl` or contains its name. Windows resolves an import by its
complete name and refuses to load a module when the name is missing, so
with this `Gfxepack.dpl` a load of the original `Adcpack.dpl` has to fail. That
follows from the import and export tables; it was not tried.

## Earlier research scripts

The original HSEPack research scripts are preserved here. As of 2026-10-20,
`th.py` holds the base type hashes and the formulas for names
(`h * 17 + ord(c)` modulo 2^32), records, arrays and routines. `hh.py`, `cls.py` and `var.py`
extend them to classes and variables. `inv.py`, `solve.py` and `solve2.py` invert the formulas to
recover unknown type names. The others are one-off checks. Work files went under `%TEMP%\exporthash`;
the source check that `var.py` ran there (`check.py`) was not kept.
