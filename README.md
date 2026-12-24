# aow

Recovered Delphi source of Age of Wonders (1999, version 1.36), with the tools and the documentation
of the recovery. The goal is a source port.

This repository holds no game files. To build or check anything you need your own installed copy of
the game and the original compiler. The tools only read the game, and the build takes the pictures, icons and
version records from it. [What you need and how to set it up](#what-you-need-and-how-to-set-it-up) starts from
nothing.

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

## What you need and how to set it up

You need 64-bit Windows (we use Windows 11), the compiler of 1997, the game, and Python. The tools only read
the game and the compiler; they change nothing in them.

**1. Delphi 3.02 Professional.** The game was built with it. It is a commercial product, and this repository
does not have it. Delphi 3.02 is Delphi 3.01 Professional with Borland's update `dpro302.exe` (Maintenance
Release 2; its `readme302.txt` says how to apply it). You need the
directory that holds `BIN` and `LIB`; a copy of it is enough, wherever it is. A build reads 28 of its files,
and [data/original-files.json](data/original-files.json) lists them with their SHA-256: `DCC32.EXE`,
`CONVERT.EXE` and `RLINK32.DLL` in `BIN`, and 25 units and packages in `LIB`. For example:

| File | SHA-256 |
| --- | --- |
| `BIN\DCC32.EXE` | `2eefe2c33c88e0bd466000c57f6b198088343d8e37dba5042f0c3f2f824e8cef` |
| `LIB\VCL30.DCP` | `67442695d6e2946514b4d227ab6033a5676c950ad79da046107a9e1790d6b932` |

The update changes `LIB` but not `DCC32.EXE`. So a right compiler with a wrong `VCL30.DCP` is Delphi 3.01
without the update.

The compiler finds its library through `BIN\DCC32.CFG`. If you copied or moved Delphi, write the new place
into that file, for example:

```
-U"C:\Delphi3\LIB"
-R"C:\Delphi3\LIB"
-O"C:\Delphi3\LIB"
```

A few tools for the analysis also read `SOURCE`, which has Borland's sources. A build does not need it.

**2. The game.** Age of Wonders 1.36, as GOG.com sells it. The 18 files that we rebuild, and
five packages of Borland and others that they use, must have the SHA-256 that `data/original-files.json` lists.
A copy with a patch or a mod in one of these files is refused; use a second, clean installation for this.

**3. Python 3.13** with two packages:

```bash
python -m pip install pefile capstone
```

**4. A drive `D:`** with the NTFS file system. The shipped files contain the names of the developers' source
files, such as `D:\AoWDev\AoWE\inc\Unit.PAS`. The compiler takes these names from the place where it finds the
source. So for the time of a build, the tools create the directories `D:\AoWDev` and `D:\GEngine`, and point
them at the source with junctions. This place cannot be changed: with another drive letter, the letter differs
in 75 places of the built files. The build refuses to start when somebody's files are in these directories. If
you have no drive `D:`, give the letter to an empty directory of an NTFS drive, until you log off:

```bash
mkdir C:\aow-drive
subst D: C:\aow-drive
```

**5. The settings.** The tools find Delphi and the game by themselves if their installers wrote the registry.
If not, or to choose another copy, set environment variables, or copy `aow.local.ini.example` to
`aow.local.ini` and change the paths there. Git ignores that file. An environment variable wins over the file,
and the file over the registry. A git worktree without its own file uses the one of the main checkout.

| Variable | In `aow.local.ini` | What it is | Without it |
| --- | --- | --- | --- |
| `AOW_DELPHI` | `delphi` | the directory that holds `BIN` and `LIB` | registry |
| `AOW_GAME` | `game` | the directory of the installed game | registry (GOG.com) |
| `AOW_WORK` | `work` | where the builds compile; a build needs less than 100 MB there | `D:\AoWBuild` |
| `AOW_CDB` | `cdb` | the 32-bit `cdb.exe`, only for `tools/playtest.py` | not set |
| `AOW_GHIDRA`, `AOW_GHIDRA_PROJECTS` | `ghidra`, `ghidra_projects` | only for `tools/ghidra/ghidra.ps1` | not set |

The paths of Delphi and of the work directory must consist of ASCII characters and be at most 100 characters
long, because the old compiler gets them. The path of the game can be anything. None of the three changes a
byte of the result.

**6. Check the setup.** This shows each setting and where it comes from, and compares the files:

```bash
python tools/config.py
```

It must say `OK` four times. Otherwise it says what is wrong and what to set. Every build makes the same
checks before it starts.

**7. Build and compare.** The directory of a build must be new or empty, and outside this repository:

```bash
python -B tools/buildgame.py build C:\Temp\aow-build-1
python -B tools/storecheck.py status C:\Temp\aow-build-1
```

The second command must end with `18 of 18 files identical, 0 bytes differ`.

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
- `tools/ghidra/`: headless Ghidra scripts; `ghidra.ps1` wraps `analyzeHeadless` with the paths of `tools/config.py`.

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

They need the compiler and the game too.

## Building the game files

[What you need and how to set it up](#what-you-need-and-how-to-set-it-up) has the requirements.

```bash
python -B tools/buildgame.py build <new build dir>
```

This takes about a minute. The compiler's clock is set to the time that each shipped file records, and
`AoW.exe` is linked in a second pass ([doc/unit-order.md](doc/unit-order.md)). dcc32 compiles two
routines of AoWEPACK and one of SoundP in two ways from the same input, so the build repeats these
packages until the routines are right.

Only one build at a time can use `D:\AoWDev` and `D:\GEngine`. A second one, also from another checkout, waits
until the first is done.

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
container). `tests/asgread.pas` reads a save with it and prints what `tools/asg_dump.py` prints. `fpc` is
Free Pascal 3.2.2 for 64-bit Windows:

```bash
fpc -Mdelphi -Fusrc\recovered -FU%TEMP% -FE%TEMP% tests\asgread.pas
```

## Generated object model and the round trip

`tools/translate_readwrite.py` turns the typed `ReadWrite` decompiles into `src/model/AoWModel.pas`: one class
per persisted class, fields typed by the `rw*` calls, embedded objects created in the constructors, class ids,
and a `ReadWrite` that replays the original calls (what it cannot translate is left as a `TODO` comment and
listed in `AoWModel.pas.report.txt`). Hand-written classes go in `src/model/hand/<Class>.decl.inc` and
`.impl.inc` and replace the generated ones. `tests/roundtrip.pas` loads a save through the model, writes it
back with `TEWriteStorageStream`, and compares the bytes:

```bash
fpc -Mdelphi -Fusrc\recovered -Fusrc\model -Fisrc\model -FU%TEMP% -FE%TEMP% tests\roundtrip.pas
```

Decompiler output goes to `data/decomp/`, which is ignored by git.
