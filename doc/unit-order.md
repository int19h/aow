# The order of units in a Delphi 3.02 program

A program or package that dcc32 3.02 links holds its units in three orders. All three follow from the
`uses` clauses, but by different rules, and they also depend on whether the compiler had the units in its
memory before the compile. This page gives the rules, the places in `DCC32.EXE` where they were read, and
what they say about how Age of Wonders was built. `tools/unitsim.py` implements them.

Addresses are those of `DCC32.EXE` 3.02 (image base `00400000`).

## The three orders

| Name here | Where it is in the file | Meaning |
| --- | --- | --- |
| **T**, the unit table | the table that the startup code passes to `InitUnits`, one row per unit | initialization order |
| **L**, the layout | the CODE, DATA and BSS parts of the units, and the import tables of units in packages | order in the image; the `Detailed map of segments` in the `.map` file |
| **P**, the package info | the list of contained units in the resource `PACKAGEINFO` | own units only |

## Uses lists in memory

The compiler keeps one list per unit with an entry for each used unit, in two parts: interface and
implementation. While a source is parsed, each new entry goes to the front, so the list of a unit that was
**compiled** is the reverse of what was written. A DCU stores the list as it stands, and reading it puts
each entry to the front again. So a unit that was **loaded** from a DCU or a package that dcc32 made has its list in
written order. (Borland's own `vcl30.dcp` stores the lists the other way round.)

## A plain build

This is `dcc32 -B X.dpr`, or the first compile in the IDE after it starts.

- **T**: a depth-first walk from the project's `uses` clause. A unit gets its row after all units it uses:
  first those of its interface part, then those of its implementation part. Each list is read from its end
  (`0040CF70`). The unit was compiled, so this is the written order.
- **L**: a unit of a required package is placed when it is first asked for, *before* the units it uses
  (`004470CC`, called from `0042D534`; appended to the list at `004471C3`). A unit of the project is placed
  when its compile ends, so *after* the units it uses. When units use each other through their implementation
  parts, a unit is set aside until the other's interface is ready; `simulate_v8` in `unitsim.py` has the
  exact order for that.
- **P**: a walk that writes each unit *before* the units it uses. It reads each list from its front,
  implementation part first (`0040CEA8`), so for compiled units it runs through the clauses backwards.
  Units that the project file does not name come first, starting with the last in T, because the walk
  for T adds them to the project's list. They get the flag `$10`.

## A link with the units in memory

dcc32 accepts more than one project on its command line and keeps the units between them. The IDE keeps them
between compiles. Before each compile all units in memory are marked "not checked yet" (state 3, set at
`00401B81`). When such a unit is asked for, the compiler follows its uses lists first (`0042CE90`) and then
moves it to the end of the unit list (`0042D9A5`). So:

- **L**: *every* unit, also one of a package, is placed after the units it uses. Lists are read from the
  front, the interface part first. A unit counts as checked when its implementation part begins. If a unit is
  asked for again while its interface part is being followed, it is followed a second time inside the first,
  and its last move, at the end of the first, decides its place.
- **T** and **P** are the same walks as before. But if the units were loaded and not compiled, their lists are in
  written order now. So T reads every clause **backwards**, and P reads it forwards.

The second point is easy to see in a file. A unit that was compiled asks for its units in the same order in T and
L. A unit that was loaded asks for them in opposite orders.

`dcc32 -M X.dpr X.dpr` gives this state by itself when the units are already built: the first pass loads them, the
second finds them in memory.

## Try it

```pascal
program P1;
uses Forms;
begin
  Application.Initialize;
end.
```

Save the same as `P2.dpr` with `program P2`, and compile both in one run:

```
dcc32 -GD -B -Q -LUvcl30 P1.dpr P2.dpr
```

The code order in the two `.map` files (lines with `C=CODE`):

```
P1: System SysInit Forms Imm Windows Controls Commctrl ActiveX Messages SysUtils Menus Classes TypInfo
    Consts Graphics Printers WinSpool P1
P2: System SysInit Windows Imm Messages ActiveX SysUtils Commctrl TypInfo Consts Classes Graphics WinSpool
    Printers Menus Controls Forms P2
```

The same source, the same command: in `P1` Forms comes first, in `P2` last. `AoWEd.exe` and all 16 packages have the
order of `P1`, `AoW.exe` has the order of `P2`.

To see the effect on own units, build a program with a few units using `-B`, then link it with
`dcc32 -M P.dpr P.dpr`. The DCUs must be newer than the sources by more than two seconds, or the second run
compiles them again. `tests/layout/toys.py` does this for 48 random programs (`corpus_loaded.json`), and
`unitsim.py` predicts all rows of all of them.

## Names inside an import table

An image has one import table per imported unit, in the order L. Inside a table the names stand in the reverse of the
order in which the exporting unit defines them: a routine is defined by its body, everything else by its declaration.
So the routines come first, the last body in front, then the variables, classes and typed constants of the interface,
the last declaration in front. The using code has no influence. In all import tables of the original files between game
packages the addresses fall from name to name inside each section of the exporting package, without an exception.

These tables therefore show parts of the source order of the packages. In `AoWE`, `City`, `AoWTC` and `DSound` the
typed constants are declared before the classes, and in `AoWE` and `AoWTC` the variables after them.

## What this says about Age of Wonders

- `AoW.exe` was linked by a compiler that already had every unit in memory, those of the 18 required packages too.
  None of its own 81 units was compiled in that session: all were loaded from DCUs. The simplest history is a
  project that was compiled twice in one IDE session with no source changed.
- `AoWEd.exe` and the packages were linked by a compiler that had not loaded their units before.
- The project file named every unit of its own except `AoWIntStr`, whose entry in `PACKAGEINFO` has the flag `$10`.
- Whether the original `uses` clauses had our order or the reverse is not in the file. Units compiled in one session and
  kept in memory would give the same bytes from reversed clauses. Many different sets of clauses give the same three
  orders, so ours is one that fits, not a copy of the original's.

## In this repository

`tools/buildgame.py` links the modules in `WARM_LINK_MODULES` this way. It builds the units as for every other module,
then runs `dcc32 -M AoW.dpr AoW.dpr` and stops if that run compiled a unit. The manifest has
`"compile_recipe": "warm_link_v1"` and both logs for it, and `storecheck.py check` refuses a build without them.

The clauses of AoW contain entries that give the unit no name. They are there for the order only, so an entry that looks
unused should not be removed without a look at the orders. `test_unitsim.py` compares the clauses in the source with
the original's orders in `tests/layout/aow_orders.json`:

```
python -B -m unittest discover -s tools -t tools -p test_unitsim.py
```
