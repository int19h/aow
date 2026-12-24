# aow

Recovered Delphi source of Age of Wonders (1999, version 1.36), with the tools and the documentation
of the recovery. The goal is a source port.

This repository holds no game files. To build or check anything you need your own installed copy of
the game. The tools only read that copy, and the build takes the pictures, icons and version records
from it.

## State

`src/delphi3/` holds the source of the 16 packages of the game, of the game itself (`AoW.exe`) and of
the map editor (`AoWEd.exe`). Built with the original compiler, Delphi 3.02, **all 18 files are equal
to the shipped files at every byte**. `tools/storecheck.py status` checks this.

Equal files do not make the source the developers' text. This is what is not recovered:

- **Names.** The files hold the names of exported and published things. Names of parameters, local
  variables, most private fields and most internal routines are ours.
- **Comments.** The files hold none. All comments are ours.
- **Some declarations.** For many classes the code and the layout are right, but the exact original
  declaration is not known: the order or the section of a member, or the name of a type. Delphi puts
  a hash of the declaration into every export name. So 589 classes carry a computed name that makes
  the hash right; 39 of them do that for a whole group of classes that use each other. 11 records and
  47 type names are treated in the same way. The computed names say nothing about the original.
  `git grep HashFit_h` finds them all, and `data/hash-fits.json` lists the classes. See
  [tools/exporthash](tools/exporthash/README.md#fits-names-that-are-computed-not-recovered).
- **Statement forms.** Many routines can be written in more than one way that gives the same code. We
  cannot tell which one the developers had.

**91 bytes are set after the compile.** The released `AoWEPACK.dpl` was changed after it was linked, and
the build repeats that. 56 bytes switch off the search for the CD drive: its loop is overwritten, and
the source has a loop of the same length that calls the same functions. The other 35 blank three texts
("Europe" and two whose words are lost). `data/layout/register.json` lists these places. It also lists
three more, where the released files hold a changed language code that no Pascal statement gives; there
the source has inline assembler.

The third-party packages (Localize, ims and Vcladdon) are not recovered. `src/delphi3/imports/` has
only their interfaces, and the rebuilt game uses the original files.

`doc/modules.md` describes the modules, and `doc/open-items.md` the work that is known to be open.

## Repository layout

- `doc/`: documentation of the effort as a whole. `doc/match.md` is the byte-matching workflow and
  what a match proves. `doc/delphi3-codegen.md` catalogs the source forms that change the code that
  Delphi 3.02 generates.
- `data/`: data that the tools read and write: the class database, function signatures, symbols,
  RTTI, forms, field tables, and the lists that the build and the checks use.
- `src/`, `tools/`, `tests/`: the recovered source, the tools and the tests.

## Documentation, data and early tools

- `doc/binary-inventory.md`: what the binaries are and what metadata they carry.
- `data/symbols/`: exported units, classes, and methods per package (from `tools/pescan.py` and `tools/symtab.py`).
- `data/rtti/`: class layouts recovered from Delphi RTTI (from `tools/delphi_rtti.py`).
- `doc/samples/`: hand-reconstructed Pascal, as examples of the target output.
- `doc/unit-order.md`: how dcc32 orders the units of a program, and how `AoW.exe` was linked.
- `doc/persistence.md`: how objects are saved (`ReadWrite` on a storage stream) and the save container.
- `data/persisted-fields.md`, `data/field-names.md`, `data/field-overrides.md`: field tables per class
  (generated, generated, hand-written). `doc/engine-classes.md` merges them with the RTTI sizes.
- `data/classes.json`: the class database (2,189 classes, those of the Delphi packages included) that the Ghidra typing script consumes.
- `tools/ghidra/`: headless Ghidra scripts; `ghidra.ps1` wraps `analyzeHeadless` with the local paths.

## Workflow

1. Import: `ghidra.ps1 -Import <module>` (Delphi compiler spec, `CreateDelphiFunctions.java` as pre-script).
2. `ghidra.ps1 -Process '*' -Script FixDelphiFinally.java` repairs the try/finally epilogs.
3. `python tools/build_classdb.py <gamedir> data/classes.json data/persisted-fields.md data/field-names.md data/field-overrides.md`
4. `ghidra.ps1 -Process '*' -Script ApplyDelphiClasses.java -ScriptArgs data/classes.json` creates a struct and a
   vtable per class and types `Self`; the decompiler then prints `this->FExperience` and `(*stream->vtbl->rwByte)(...)`.
5. `ghidra.ps1 -Process AoWEPACK.dpl -Script DecompileFunctions.java -ScriptArgs <outdir>` dumps the package.
6. `python tools/readwrite_table.py <outdir> data/persisted-fields.md data/classes.json` and
   `python tools/field_names.py <outdir> data/field-names.md data/classes.json` refresh the field tables;
   add verified names to `data/field-overrides.md` and go back to step 3.

7. `ghidra.ps1 -Process '*' -Script ExportSignatures.java -ScriptArgs data/signatures` exports every method's
   parameters, then `python tools/emit_pascal.py data/classes.json data/signatures src/skeleton` writes one
   Pascal unit per module (`src/skeleton/`): all classes with fields at their offsets, padding for the unknown
   bytes, virtual methods in VMT order, and stub bodies. Every unit compiles with Free Pascal:
   `fpc -Mdelphi -Sh -Fu src\skeleton -FU <tmp> src\skeleton\AoWEPACK.pas`.
8. `python tools/asg_dump.py <save.asg> data/classes.json data/decomp/AoWEPACK-typed` walks a save or map
   file with the recovered schema and reports what it cannot explain.

## Original toolchain

Delphi 3.02 Professional (the compiler the game was built with) is unpacked at `C:\Tools\Delphi3`:
`BIN\DCC32.EXE` with `DCC32.CFG` pointing at `LIB`, the RTL and VCL sources under `SOURCE`, and the runtime
packages under `WINDOWS\SYSTEM`. After the 3.02 patch, `vcl30.dpl`, `vcldb30.dpl` and `vclx30.dpl` there are
byte-identical to the game's copies. Recovered units can therefore be compiled with the original compiler and
compared with the original code byte for byte.

The Python tools import `pefile` and `capstone`. Install them, or put the directory that holds them on
`PYTHONPATH`.

## Byte-matching

`src/delphi3/` holds one directory per package (the units of `Enginep.dpl` sit in `src/delphi3/` itself).
`tools/match.py` disassembles a built module and the original and compares them function by function, with
addresses masked and branch targets and exception tables compared as offsets inside the function (shared
code in `tools/match_flow.py`). Because addresses are masked, `tools/addrcheck.py` checks separately that a
matched function references the same routines and globals. `tools/checkall.py` runs these checks, and those
of the case tables and calls, for every module of a build:

```bash
python tools/checkall.py --runtime <build dir> --out <new dir>
```

They say which routine is not right while a change is in work. Whether the files are equal is decided by
`tools/storecheck.py status`. `doc/match.md` has the workflow, what the compiler does, and what a match
does and does not prove.

The tests of the tools:

```bash
python -B -m unittest discover -s tools/tests -t tools
```

## Building the game files

You need Windows, Delphi 3.02 (see [Original toolchain](#original-toolchain)), the installed game in
version 1.36, and Python 3 (3.13 is what we use) with `pefile` and `capstone`. The paths of the game
and of the compiler are constants at the top of `tools/buildgame.py`; `tools/original_paths.py` has the
path of the lock file.
For the time of a build it creates the directories `D:\AoWDev` and `D:\GEngine`, because the shipped
files contain these paths.

```bash
python -B tools/buildgame.py build <new build dir>
```

This takes about a minute. The compiler's clock is set to the time that each shipped file records, and
`AoW.exe` is linked in a second pass ([doc/unit-order.md](doc/unit-order.md)). dcc32 compiles two
routines of AoWEPACK and one of SoundP in two ways from the same input, so the build repeats these
packages until the routines are right.

## Checking the result

```bash
python -B tools/storecheck.py status <build dir>
```

This compares the 18 files with those of the installed game, byte by byte. It fails when a file that
`data/strict-status.json` calls identical is not, and it names the routines or data that differ. For a
closer look:

```bash
python -B tools/storecheck.py check <build dir>                      # every differing place
python -B tools/checkall.py --runtime <build dir> --out <new dir>    # routine by routine
python -B tools/buildgame.py verify <build dir>                      # exports, imports, unit lists
```

## Playing the rebuilt game

```bash
python -B tools/buildgame.py install <build dir> <game copy dir>
```

This copies the installed game and replaces the recovered modules in the copy. The game reads its
settings, including its root directory, from
`HKEY_CURRENT_USER\Software\Triumph Studios\Age of Wonders`; point `General\Root Directory` at the
copy before you run it there. `tools/playtest.py` runs seeded computer-only games in the original
and the rebuilt copy on a hidden desktop and compares their saves turn by turn.

## Working method

Byte equality is the measure: after any change, the build must pass `tools/storecheck.py status`.

## Recovered source

`src/recovered/` holds hand-translated units, as opposed to the generated skeletons. `Engine.pas` is the
persistence part of the original `Engine` unit (property tables, the storage streams, the compressed
container). `tests/asgread.pas` reads a save with it and prints what `tools/asg_dump.py` prints:

```bash
C:\lazarus\fpc\3.2.2\bin\x86_64-win64\fpc.exe -Mdelphi -Fusrc\recovered -FU%TEMP% -FE%TEMP% tests\asgread.pas
```

## Generated object model and the round trip

`tools/translate_readwrite.py` turns the typed `ReadWrite` decompiles into `src/model/AoWModel.pas`: one class
per persisted class, fields typed by the `rw*` calls, embedded objects created in the constructors, class ids,
and a `ReadWrite` that replays the original calls (what it cannot translate is left as a `TODO` comment and
listed in `AoWModel.pas.report.txt`). Hand-written classes go in `src/model/hand/<Class>.decl.inc` and
`.impl.inc` and replace the generated ones. `tests/roundtrip.pas` loads a save through the model, writes it
back with `TEWriteStorageStream`, and compares the bytes:

```bash
C:\lazarus\fpc\3.2.2\bin\x86_64-win64\fpc.exe -Mdelphi -Fusrc\recovered -Fusrc\model -Fisrc\model -FU%TEMP% -FE%TEMP% tests\roundtrip.pas
```

Decompiler output goes to `data/decomp/`, which is ignored by git.
