# Open items in the recovered source

The 18 rebuilt files are equal to the shipped ones at every byte. So every item here is about how the
source reads or about the tools. After any change to the source, build and run
`python -B tools/storecheck.py status <build dir>`: all files must stay identical.

## Declarations that are not known

589 classes, 11 records and 47 type names carry a computed name, because their original declaration is
not known. 39 of the classes carry it for a group of classes that use each other, 218 classes together.
[../data/hash-fits.json](../data/hash-fits.json) lists the classes with what a search has tried, and
[tools/exporthash/README.md](../tools/exporthash/README.md#fits-names-that-are-computed-not-recovered)
explains how to replace one: write the declaration without the computed name and run the tool again. A
right declaration needs no computed name any more.

`Adcpack.dpl` was linked against an older Gfxepack whose declarations are not known either
([why](../tools/exporthash/README.md#adcpack-was-linked-against-an-older-gfxe)).

## Names

Parameters, local variables and most private fields have names that we chose. A few fields that
nothing explains still have a name made of their offset, such as `F15C` in `TAOWListBox`.

## Classes and records that only give access to fields

Some units read fields through a helper class or a record that describes the layout, and not
through the declared field. Examples are `TMapFieldTandO` in `src/delphi3/HSEPack/inc/HSMAP.PAS` and
`TRawObject(Pointer(AoWEngine)^).Fields[$48 div 4]` in `src/delphi3/AoWEPACK/MapCtrl.pas`. They were written
when the fields had no name or were private. `data/layout-views.json` lists 178 such places, 124 of them
in `MapCtrl.pas`. Where the declared field gives the same code, it should replace the view.

Two other kinds change the generated code, and the shipped code needs them. Keep them unless the build
stays identical without them:

- a cast that reads a global variable again, such as `TIntGfxMod(Pointer(@IntGfxMod)^)` (rules K02 and
  K45 in [delphi3-codegen.md](delphi3-codegen.md));
- a class that no code creates, such as `TTabView` in `UnitTabC.pas`: the place of a method in it decides
  which registers a call uses.

## Unit order

Solved: all 18 modules have the original's unit table, code order, import tables and `PACKAGEINFO` order.
[unit-order.md](unit-order.md) explains how dcc32 orders units, and why `AoW.exe` is linked in another
way than the other modules. The table is not in strict dependency order: units that use each other through their
implementation parts can stand either way, and a unit that was already in the compiler's memory reads its
`uses` clauses backwards.

`tools/buildgame.py` compares the unit initialization table and `PACKAGEINFO` of each original module
with the rebuilt one and writes `initialization-order.json` and `package-metadata.json`. The order read
from the original modules is in `data/initialization-order.json` (`tools/portdata/make_init_order.py`).

What the file does not show is which `uses` entries the original had where several clauses give the same order.

## classes.json is incomplete

[../data/classes.json](../data/classes.json) lists only some fields of some classes. For example,
it lists 84 fields of `TAoWHSMap`, where the source declares 121. The source class
declarations are the authority for field names and offsets.

## Stubbed-out routines

Five routines have an empty body in our source and a real one in the original. Nothing calls them, and
v1.36 does not load AbilityP:

- AbilityP `RegisterUnitAbilities` (1987 bytes), `RegisterShootAbilities` (843),
  `RegisterStrikeAbilities` (479), `RegisterImmunityAbilities` (463), `RegisterMoveAbilities` (410).

Nothing compiles `src/delphi3/AbilityP` at present: it has no package project, and no check reads it.

## Tools

- `match.py`, `addrcheck.py`, `casecheck.py` and `callcheck.py` compare routines and do not compare the
  contents of tables that a routine reads. `storecheck.py` compares every byte.
