# Byte-matching the original compiler

The game modules were built with Delphi 3.02 (`doc/binary-inventory.md`). With the same compiler
installed (the README says how to set it up), a recovered method can be compiled and its machine
code compared with the code in the game's module. When the instruction streams are identical, the
source is right in every detail the compiler can see: field layout, VMT order, evaluation order,
local variable order, loop shape.

## Workflow

1. Read the original: `tools/disasm.py <module> <signatures.json> <names...>` prints functions by
   name with capstone, `--range=lo-hi` prints raw bytes (exception handlers that Ghidra left out of
   a function). The decompiled C in `data/decomp/` gives the logic; the disassembly gives the shape.
2. Write the method in `src/delphi3/*.pas` (Delphi 3 syntax, CRLF line endings, `uses Consts` for the
   list error strings). Keep the original instance layout and VMT order from `data/classes.json`.
3. Build: `python tools/buildgame.py build <new build dir>` compiles every module from a copy of the source.
4. Compare: `python tools/checkall.py --runtime <build dir> --out <new dir>` runs all checks on all
   modules; group names at the end select some of them. For one class, `python tools/match.py --quiet
   --alias src/delphi3/match-aliases.json <build dir>/Enginep.dpl <build dir>/Enginep.map "<game dir>\Enginep.dpl"
   data/signatures/Enginep.dpl.json TPropertyTable TIntegerList ...`. Call, jump and absolute
   addresses are masked; on-exception tables after `jmp @HandleOnException` are skipped. `--show
   Method` prints both streams side by side. The alias file maps nested functions and unit
   procedures that Ghidra named `FUN_xxxxxxxx` to map symbols (`"DefaultRun<TByteList.SaveToStream"`
   picks the nested function emitted right before that method; `"5551761c:5"` names a function
   Ghidra did not create).
5. When a method differs, `python tools/storecheck.py status <build dir>` shows where the files begin to
   differ. Try source variants: append variant copies of one method to its class,
   build, and compare each one against the original.

## State (2026-10-19)

The counts in this section are history: all files are byte-identical now.

| unit / class | functions | matched |
|---|---|---|
| TPropertyTable | 10 | 10 |
| TIntegerList, TByteList, TShortIntList, TWordList, TBitList, TEventList, TDoubleItemList, TQuadItemList (with QuickSort, DefaultRun, ReturnAddr, Fill* and the sort comparison helpers) | 268 | 268 |
| TEObject, TEObjectEditor, TEObjectEditorList, TEObjectList | 33 | 32 |
| TECustomNode, TENode, TEChangeNotifyNode, TEChangeNotifyEventList, TETimerNode, TEReferenceNode, TESortNode and the sort node variants, TEUser | 115 | 114 |
| TEStorageStream, TEReadStorageStream, TEWriteStorageStream, TDebugWriteStream, the text streams, TTranslateStorageStream, TSetupCompareStorageStream, TCompareStorageStream, string stream helpers | 149 | 141 |
| TEngine, TEObjectClassList, TEControlStyleObject, TEControlStyleNode, TECustomOwner, TEResource, TEResourceList, TEResourceEditSettings, TEComponent, TECopyComponent, TPlugIn, TPlugInControl, TCallBackEventList, TCompressStream | 121 | 117 |
| THashList, TIntegerHashList, TIntegerHashTable256, TStringHashList, TStringHashTable256 (`inc/HashTab.PAS`) | 30 | 26 |
| FMemStr.TFastMemoryStream | 11 | 11 |
| unit functions: InitMsg, CRC32, engine and plug-in lookups, string sorting, ReplaceText, HexToInt, clipboard streams, external plug-in loading | 42 | 37 |
| zlib (Borland's unit from the Delphi 3 CD, with the CD's zlib 1.0.4 object files), EList, PlugInM, DebMDlg | 46 | 46 |
| ImgLComp (image grids and panels), EResGrid (resource grid) | 112 | 108 |
| Gfxepack.dpl: GFXE (surfaces, blitters, DirectDraw, blend tables), GFXDiag (`src/delphi3/Gfxepack/`) | 262 | 252 |
| aowDPlay.dpl: aowDPlayComp (DirectPlay component), DPlay, DPLobby; VideoP.dpl: Video, VFW | 74 | 74 |
| Dcpack.dpl: DisplayC (windowed and full-screen DirectDraw display controllers, frame thread), TWindows08DIBSurface | 174 | 169 |
| Adcpack.dpl: ZoomControl, AdvancedDisplay (`{$O-,Q+}`); aowFXpck.dpl: aowFX (particle paths) | 43 | 43 |
| Ilpack.dpl: ImageLib, HashTabU, the editors ILSpin, PerfDlg, ILEdGrid, ImgSetEd, SImgSEd, SubImgEd, ILEdForm (`src/delphi3/Ilpack/`) | 709 | 684 |
| Network.dpl: NetworkE | 148 | 148 |
| SoundP.dpl: Sound, GalSndS, SFXEdDlg, Galaxy, DSound | 176 | 176 |
| aowInt.dpl: the 29 UI control units (`src/delphi3/aowInt/`) | 409 | 383 |
| HSEPack.dpl: HSEngine (with `inc/` HXSPRITE, MAPOBJ, HSMAP, LibImgHS) and the 15 other hex map units | 816 | 777 |

Enginep.dpl as a whole: 893 functions, 871 identical (2026-10-20). The Engine unit alone: 735 functions,
717 identical (51,385 of 54,872 bytes); the value lists are back in it since 2026-10-20: every method of every class of the original Engine unit is
written, plus the FMemStr unit. The 18 that differ are one register choice each (below); the five `Assert` line numbers
match since the unit has the original's layout. The Delphi 3.0 compiler from the original release CD (March 1997) gives worse
results (argument evaluation order differs in 20 more functions), and the 3.02 patch does not change
DCC32.EXE, so the installed compiler is the right one.

Every unit of Enginep.dpl is written. They build against the recovered ImageLib of Ilpack.dpl
(`src/delphi3/Ilpack`), which uses GFXE (`src/delphi3/Gfxepack`).

## What the compiler does (learned from the matches)

- Locals are register candidates in an order that depends on declaration order, use counts and
  whether the live range crosses a call; a local whose value is only needed between two calls can
  live in eax, ecx or edx. Reordering a `var` block or splitting one variable into two changes the
  code. `C := Children[I]; if (C <> nil) and ...` keeps C in a scratch register when nothing is
  called before its last use.
- A value just stored to a field stays tracked in the register, so `FCapacity := NewCapacity; if
  FCapacity < FCount then` reads the register, not the field. A value loaded for a comparison is
  reused for a following loop bound (`if NewCount > FCount then begin OldCount := FCount; ...`).
- `for` loops whose control variable is unused in the body count a register up to zero; `downto`
  evaluates the start value before the end value; `for I := 0 to N - 1` with a `Word` variable gives
  the `dec/test bx,bx/jb` shape; `while` loops are rotated (test at the bottom) and a method pointer
  operand of the condition is copied to a temp before the loop.
- Qualification: unused-index counting depends on the bounds: `7 downto 0` increments from -8, but `A-1 downto 0` can decrement and compare against -1 (codegen catalog o01/o09).
- `@A <> @B` compares only the code pointers of method pointers; the original compares both halves
  through `TMethod` casts and copies the right operand into a `TMethod` local.
- `Assigned(E)` on a method pointer tests the high word of the code address (`cmp word ptr [..+2],0`).
- Records of 8 bytes passed by value arrive by reference and are copied by the callee; `const`
  records arrive by reference without a copy; a by-value record parameter of an `assembler`
  procedure changes the caller's argument evaluation order (FillLargeInteger).
- `Comp(Item) = Comp(FDefault)` compares two 8-byte records with `fild/fcompp`.
- Set-typed results (`TStorageModes`, `TEControlStyles`) are bytes loaded from constants placed
  after the function; `StorageMode * [smRead, smCompare, smTranslate] = [smRead]` is an `and` with a
  constant and a byte compare.
- Delphi 3 has no `TMethod` in `Classes` (it is in `SysUtils`), no `resourcestring`-less way to get
  the `LoadResString` shape, and `Free` versus `Destroy` compile differently (static call versus
  VMT -4); the original uses `Destroy` on children it owns and `Free` on its own helper objects.
- The register used for a `try` frame (`xor eax,eax` or `xor edx,edx`) and a few operand register
  orders depend on state the source does not show; the same text compiles differently depending on
  how many methods the class declares (`TECustomNode.DestroyAllChildren` matched with three extra
  methods declared and not with two). These will settle only when the whole unit is assembled with
  the original's declarations.

- A sub-expression that recurs in a statement is computed once and kept in a callee-saved
  register: `FLists[Key and $FF].Find(Key)` followed by `FLists[Key and $FF].Delete(Key)` computes
  `Key and $FF` once (writing it to a local gives a different register order). The same reuse shows
  up for `AClasses[I]` in `TEngine.RegisterEClasses`.
- Two locals whose live ranges do not overlap share a register: `I := IndexOf(Name); if I <> -1
  then Result := Objects[I] else Result := ...` keeps I and Result in one register, and the source
  with `Result` used as the index compiles differently.
- A function result that is also the search index (`TEResourceEditSettings.RemoveEditor` returns
  the index it deleted) keeps the index in a callee-saved register; a procedure with a local keeps
  it in eax.
- A nested call `GetEClass(AClassID).Create(AOwner)` moves all parameters to callee-saved
  registers; `C := GetEClass(AClassID); Result := C.Create(AOwner)` leaves them where they arrive.
  Likewise `L := TList.Create; ...; Result := L` keeps the list in a register where using `Result`
  in the loop spills it.
- `Assert` compiles to a compare, a jump and a call with the message, the file name and the line
  number; the line number counts from the start of the unit through `{$I}` includes, so the
  include file's Asserts tell where it sat in the original unit.
- `Result := Result xor $FFFFFFFF` is `xor eax,-1`; `not Result` is `not eax`.
- `GetHeapStatus.TotalAllocated` in an expression calls into a temp record each time; a ShortString
  `ClassName + '...'` concatenation runs `PStrCat` before the long-string concatenation.
- Package compilation (`-Z` style, a `.dpk` requiring vcl30) produces the same method code as a
  program: class references are read through the VMT self pointer in both.

- A `while` whose condition is one comparison of a register variable is compiled with the test at
  the top and again at the bottom (`GetCRC32`); a condition with `and`/`or` or a memory operand gets
  a `jmp` to the test at the bottom.
- `for I := 7 downto 0` with I unused counts a register up from -8; `for I := 0 to 7` counts down.
- Small sets of chars (`P^ in [#0, #10, #13]`) are tested with a chain of `sub/je`.
- `Dispose(P)` passes the record size to FreeMem; `FreeMem(P, Size)` does not.
- A chain of `if Count = 4 ... else if Count = 1 ... else if Count = 2` keeps the order of the
  compares; a `case` sorts them into a decrement chain.
- An `except` block without `on` is `HandleAnyException` + `DoneExcept`; `raise` inside it is
  `RaiseAgain`.
- A `Byte` parameter passed to an enumerated parameter is loaded into `al` and copied through `eax`
  (`TCompressStream.SaveToStreamEx`); no cast tried reproduces it.
- Passing a parameter straight to a method pointer that mimics a constructor
  (`TEditorConstructor = procedure(Alloc: Boolean; Obj: TEObject) of object`) is how
  `TEObjectEditor.Edit` calls an editor class constructor.
- Stack parameters are pushed left to right (`pushtest`): the first stack parameter has the highest
  address.

- Dynamic methods are numbered per class hierarchy, counting down from one below the lowest index
  of the ancestors; declaration order fixes the numbers, and calls go through `@CallDynaInst` with
  the index in bx.
- A `case` on a Word compiles to an ascending `sub ax,n / je` chain, but the branch bodies are laid
  out in source order.
- Qualification: dense Word cases can instead zero-extend the selector and use a jump table; eight separate labels 0..7 do so (codegen catalog c08).
- Stack slots of locals: in ImgLComp the first declared spilled local got the lower address, in
  aowFX (MakeArcPath) the first declared got the higher address, as under `$O-`; locals that get a
  register take no slot, and which local gets the register moves the others. Try both orders.
- `(FMin <> 0) and (Value < FMin)` gives `cmp ecx,edx / jle`; `FMin > Value` gives `cmp edx,ecx / jge`.
- A nil test `mov eax,[field] / test eax,eax` comes from a local or a `with`; `if F <> nil`,
  `Assigned(F)` and casts all give `cmp dword ptr [..],0`.
- Qualification: a direct field nil test can also emit `mov/test` when the taken branch reuses the field, without a local or `with` (codegen catalog e09/e11).
- A method pointer passed by value is pushed data first, then code. An empty method with a stack
  parameter still gets a frame (`push ebp / mov ebp,esp / pop ebp / ret n`).
- `if not Cancel then <big block> else R.Free` lays the big block out first.
- A dead store to a parameter is dropped, but its condition is still compiled.
- A record reached through a typecast of a dereferenced pointer (`TRec(Pointer(P)^).Field`) reloads
  the pointer for every field and evaluates the fields before the call's object expression; `with
  PRec(P)^ do` evaluates the object expression first.
- A field-backed property (`TList.Count`) can be passed to an untyped `const` parameter, giving
  `lea edx,[Self+8]`.
- A Boolean loop flag set from `FindFirst(...) = 0` lives in al through the loop.
- A loop body with its own `try...except` keeps Self, the loop variable and the loop count in memory.
- Every unit gets the init/fini pair that counts a per-unit counter inside an empty try/finally, with
  or without an `initialization` section.
- Delphi 3 ignores a missing `{$L file.obj}` silently: the error is an unsatisfied external.
- A `case` jump table follows `jmp dword ptr [reg*4 + table]`, with a byte index table in front when
  the case values are sparse; the table base is entry 0 even if the lowest value is higher.
  `match.py` compares every bounded address entry as an offset into the function and
  every sparse index byte verbatim. Invalid entries are reported, not skipped.

- A multi-line `Assert` records the line where the statement ends.
- A `TLargeInteger(C)` typecast of a local forces an EBP frame; `PLargeInteger(@C)^` keeps the
  frame-less form.
- A pure-asm function that names `Result` gets an extra `mov al,Result` at the end; using a local
  in the asm avoids it.
- `Result := TClass(Items[I])` saves and restores the arguments; `P := Items[I]; Result :=
  TClass(P)` compiles to `call; ret`.
- Register-convention arguments: deferred simple arguments are loaded right to left; a field
  reached through a pointer is evaluated at once, a field of Self is deferred; an untyped `var`
  argument is loaded before the other deferred ones.
- `if F(...) = X then` uses eax for temporaries while pushing stdcall arguments; `Result := F(...);
  if Result = X` uses ecx.
- `for J := 0 to 255 do ... Pal[J].rgbRed` steps a pointer through the local array.
- With tied weights the first declared local gets eax; `Inc(P)` versus `P := Pointer(Integer(P) +
  n)` changes which local gets edx or ecx.
- A `const R: TRect` parameter copied into a local spills the pointer first; a by-value TRect is
  copied at entry.
- `2 * (A - B)`, `(A - B) * 2` and `shl 1` all compile to `add r,r`.
- Inline assembler compiles verbatim; Delphi 3's assembler has no MMX or CPUID mnemonics, so the
  original encodes them with `DB`.

- Under `$O-` the stack frame holds the parameters, then Result, then the locals, in declaration
  order going down; a parameter that is never read comes after the locals, and a local used in an
  `asm` block gets the first slot.
- Under `$O-` a nil test of a `const` record parameter's address gives `mov eax,[ebp+8]; test eax,eax`,
  while `P = nil` and `Assigned(P)` on a pointer give `cmp [ebp+8],0`.
- A one-label `case` on an enumeration gives `sub al,n / jne`, an `if` gives `cmp`. An empty case
  branch gets a jump table entry to the end of the statement.
- `@S[1]` on a global string calls UniqueString; `Char + Char` builds short string temporaries.
- Under `Q+`, `Inc(X)` gives `add [mem],1 / jno`.

- `while Target - T > 0` compiles with the test only at the bottom; `D := Target - T; while D > 0
  do ... D := Target - T` gives a test at the top and the bottom.
- The order in which parameters move into registers at entry follows their uses.
- A local that the optimizer removes still takes a callee-saved register (`D := GetDisplay;
  D.ShowError(...)`).
- A typecast of Self (`TX(Self).F`, `with TX(Self)`) gets its own register, so cracker classes
  change the code: the original reached protected fields directly.
- An `out` interface argument is cleared by the caller before the call, a `var` one is not, so the
  call sites tell which one the declaration used.
- A field used twice in a condition that contains a call goes into a callee-saved register.
- Consecutive managed locals of one type are finalized together with one `FinalizeArray` or
  `LStrArrayClr`.

- When both operands of a comparison or an addition are register variables, the right operand is
  emitted first: `X1 = X2` gives `cmp X2,X1`, `Dist + Seg` gives `lea [right+left]`.
- Under `$O-` a declared but unused local still takes a stack slot.
- `case B of 0..89: ... else` compiles to `sub eax,90 / jae else`; a case on a two-value enumeration
  to `sub al,1 / jb / je`.
- Division of a real by a constant becomes a multiplication by the reciprocal.

## Checking declarations with export hashes

A package exports every interface symbol as `Unit.Name@XXXXXXXX`; the suffix is a hash of the
declaration (parameter and result types, calling convention, class layout, visibility and
properties, not parameter names). `tools/exports.py <built.dpl> <original.dpl>` compares the
exports of a package built from the recovered source with the original: equal hashes confirm a
declaration the machine code cannot show (types, visibility, published properties), different ones
point at a declaration to fix. Build the package with the `.dpk` of the package directory and
`-LE<dir> -LN<dir>` (Windows paths). Enginep.dpl, first run (2026-10-19): 645 exports equal, 127
different, 257 missing; the missing ones are the value lists, which the original declares in the
Engine unit and Engine.pas keeps in EngineLists.pas. (2026-10-20, after the fold: 700 same, 113
different, 0 missing.)

What test packages showed about the hash (2026-10-20, one declaration changed per build): the hash
of a class symbol (`Unit..TClass` and `Unit.TClass`) covers the class name, the types of all fields
including private ones, the signatures and visibility of all methods including private ones, and
the names of property accessors (`read FCount` versus `read GetCount`); it does not cover the names
of fields, methods, parameters or properties. Every method of a class exports the same hash, so
method symbols add nothing. Type names count everywhere (`TStringsSortCompare` versus
`TStringCompareFunc` changed `SortStrings`). A unit-level routine's hash ignores parameter names
and `const` on a string parameter; a method-pointer type's hash ignores parameter names too. So
the remaining class differences are type, visibility or accessor differences, which are
recoverable; only a private accessor method's name is a guess (Delphi convention: Get/Set plus the
property name). Thirteen Engine classes match today (`TIntegerHashTable`, `TStringHashList`, the
string hash tables, `TEBufferStream`, `TSetupCompareStorageStream`, the exception classes and the
five anonymous enumerations).

## Compiler switches (sweep, 2026-10-19)

Every `-$` switch of DCC32 was flipped one at a time against the whole Engine unit (734 functions,
711 identical with the defaults):

| switch | identical | effect |
|---|---|---|
| defaults (`O+ W- B- G+ A+ R- Q- Z1 ...`) | 711 | |
| `O-` | 8 | no register variables at all |
| `W+` | 344 | stack frames everywhere |
| `Q+` / `R+` | 406 / 534 | overflow and range checks |
| `B+` | 570 | full boolean evaluation |
| `A-` | 613 | packed records change field offsets |
| `G-` | 654 | imported data through the import table |
| `D-`, `L-`, `Y+`, `U+`, `I-`, `C-`, `T+`, `P-`, `V-`, `J-` | 711 | code byte-identical to the default build |
| `Z2`, `Z4` | build fails | internal error C4436 |

So Enginep.dpl was compiled with the default switches, and no switch explains the 18 register-choice
leftovers. The switches differ per package, though: aowDPlay.dpl's aowDPlayComp was compiled with
`{$O-,R+,Q+}` (range and overflow checks in the code) and VideoP.dpl with `{$O-}`; their units
carry those directives. Check the switches of every new package first: no register variables means
`$O-`, `bound` and `jno @IntOver` mean `R+` and `Q+`. Delphi 3 has no optimization levels: `$O` is only on or off. `$L-` also drops private
methods and implementation-only routines from the `-GD` map, so a build with it hides functions
from `match.py` instead of matching them. Not tested: the IDE's compiler (`BIN\DCC.DLL`, the same
date and version as `DCC32.EXE`), and Delphi 3 builds other than 3.0 and 3.01.

## Open items

- 18 functions differ in one register choice: `TEReadStorageStream.rwBool`, the `try` frame
  register after a call whose result was just tested or stored (`TEReadStorageStream.rwCreateEObject`,
  `TEWriteStorageStream.rwCreateEObject`, `rwEObject`, `rwEObjectStream`, `CopyStreamToClipboard`,
  `PasteStreamFromClipboard`), a parameter or `Self` left in eax by the original where this compiler
  moves it to a callee-saved register (`TEngine.GetEClass`, `GetEngine`, `TECopyComponent.GetEObject`,
  the three text stream `rwCreateEObject`s, `TCompareStorageStream.rwCreateEObject`,
  `TDebugWriteStream.rwCreateEObject`), a loop variable kept in memory
  (`TPlugInControl.InitializePlugIns`), an unsigned branch (`SortStringsEx`) and the enum conversion in
  `TCompressStream.SaveToStreamEx`. All variants tried compile to the same code, so they look like a
  difference in the compiler build rather than in the source; the original keeps value tracking
  across a `try` frame and does not allocate single-use parameters, this DCC32 (10.0, 4 Aug 1997,
  identical on the 3.01 CD and after the 3.02 patch) does the opposite.
- The five `Assert` line numbers settle only when the whole unit is laid out as the original.
- `GetEngine`, `GetPlugIn`: the same source compiles with Index in ebx for one and in eax for the
  other in the original.
- Every unit of Enginep.dpl and thirteen more packages are done (the state table above).
  `python tools/checkall.py` measures every module; the coverage section below has the totals.
  `doc/open-items.md` lists the declaration work still open.

## AoWEPACK.dpl (2026-10-20)

About 6,155 of 6,872 functions identical. The AoWE unit is one interface cut into per-package include runs and one
implementation file `inc\AoWEimpl.inc` in the original's address order; all 52 of its Asserts are on
the original lines since 2026-12-15 (see "Original source paths" below). Of the roughly
690 functions that differ, about 490 differ first in a register, a saved register or the frame size,
the pattern no source variant changes in any package; the others were reviewed once
and the fixable causes fixed.

New compiler observations from this package: moving whole routines within a unit can change the
exception cleanup of an unrelated routine (`Format` lost its match when the implementation was put
in address order); a stub override of a method that became a function must return
`inherited` (a statement call keeps an extra register save).

## What a match proves, and the checks beyond it (2026-10-21)

`tools/match.py` masks every address before it compares: a called routine is `TARGET` and a
global is `ADDR`. A MATCH therefore proves the instruction shapes, not the references. A function
that calls the wrong routine, reads the wrong global or loads the wrong resource string still
matches. This happened: a near-miss rewrite of `ShowProductionInfo` matched while showing the wrong
text (reverted in 3cac2e4). The first run of the address check found 337 suspect references over
the game modules; in a sample of 20, 15 were real (`TLeader` for `THero`, swapped VMTs,
"Holy Woods" for "Holy Ground", `CompareStr` for `CompareText`).

`tools/match_fields.py` decides what an address is. An immediate or displacement is an address
only when the image's base relocation directory has a HIGHLOW at exactly its four encoded bytes;
a direct relative transfer is a target. Any other field is a literal and is compared by value,
even when the value lies inside an image (a colour such as $678376, or `[ebp+$402000]`). When
the directory is missing, stripped, malformed or partial, every encoded field and every data
word is unverified, even one with a record exactly on it: the row equals no other row, not even
its own copy, and it is no address evidence. An immediate whose bytes the decoder does not
locate (ENTER, a far pointer) is unverified unless coverage is complete. Any known record, of any
type, that touches an instruction anywhere but exactly on one of its four-byte fields makes the
whole instruction unverified. A directory that could not be read to its end (truncated,
malformed, outside initialized data) is opaque: the loader may patch bytes no record names, so
every instruction is unverified. A missing or stripped directory patches nothing. A data word is
read through `reloc_index.read`: a short, zero-filled, cross-section or unmapped word is
unverified. The same rule applies to exception class words and
handler pointers (a null class word stays a literal), case table bases and entries, absolute
call slots, import thunk cells, and VMT class-name and type-information words. A word read as a
count or an identifier must be a checked literal: exception descriptor counts (in the closure,
the graph, the exception tables and the legacy decoder), the selector bound of a case dispatch
and resource identifiers. `tools/reloc_index.py`
holds the index: every relocation record as (address, size, type), complete only when nothing
in the directory is missing, malformed, overlapping or unsupported; a checked query on an
incomplete index raises instead of answering empty. Its `read` returns a span's status (ok,
bad_length, unmapped, cross_section, short_raw or zero_fill), the bytes only when ok, and every
relocation record that meets the span, including one that starts before it. Zero fill is only
the part of a section past its declared raw data; bytes the file should hold but does not (a
truncated file) are short_raw, and a function's bound stops where the file's bytes do.

Case dispatch data and scalar constant loads are also part of MATCH. The shared decoder
uses the selector's `cmp`/unsigned-branch bound to read every dword address entry, including
entry zero, and compares sparse byte-index tables without masking. The bound counts only when
it is proved on every path: `CMP r32, imm`, `JA` (imm+1 cases) or `JAE` (imm cases), an
optional `MOVZX r32, byte [r32+index]` (or `MOV low8, byte [r32+index]` for at most 256 cases)
and `JMP dword [r32*4+table]`, all on the same register with flat 32-bit addressing. After the
closure, every instruction after the `CMP` must be entered only by fallthrough from the one
before it: no branch, arm, handler, call or root may enter the guard, the load or the jump,
and the guard may not branch into its own dispatch. A dispatch that fails is retracted (its
arms are no evidence, the closure is recomputed) and the failure stays. A table without such a
bound, such as an unguarded assembler table, is an unproved dispatch and never a MATCH; its
run of plausible pointers is shown only as a diagnostic. Index bytes and entries must lie in
initialized read-only data; every entry needs its HIGHLOW and a target inside the function,
and index bytes may not carry one. Direct memory reads
of initialized read-only cells with no overlapping relocations compare their contents at
the operand's width. Mutable globals, pointer cells with relocations, indexed arrays and
data reached through pointers still need separate checks; equal scalar bytes do not prove
the identity of the object being read.

Each side of a pair is bounded on its own and compared through what the entry reaches
(`match_flow.analyze_pair`, shared by match, addrcheck, casecheck and callcheck).
The original's bound is the next start of any signature or `address:size` alias of the binary
(sibling groups' claims included), or the end of its code section; the compiled bound is the
next CODE map start or the section end. A declared size is only a hint: a hint past the bound,
an invalid hint or two different alias sizes without a signature is an incomplete extent.
From the entry the closure follows fallthrough, both branch edges, loops, local calls,
case arms, exception descriptors and their handlers, and finally pushes; RET stops. A
recognized finally or descriptor push is an entry edge of its target whether or not that target
was decoded first, so the dispatch and slot proofs see it; each root is tried once, and one
analysis has one decode budget across all its rounds. A jump
or a direct call out of the bound must reach a known start, an import thunk or a helper (an
import thunk is six initialized bytes in an executable section, `JMP dword [cell]` with a lone
HIGHLOW on the cell operand and the cell one of the image's import address cells; addrcheck
names and resolves thunks by the same test, `match_fields.thunk_cell`, and a `JMP` through any
other cell is local code or an unknown routine); the
address and call layers compare only such a callee, so a call to an unnamed routine (one with
no signature on the original, no map symbol on the compiled side) leaves the extent incomplete. An unexplained outside
target, a fallthrough past the bound, a target inside an instruction or table, an instruction
cut by the bound or a decode failure is an incomplete extent, never a MATCH. RET, `CALL r/m`
and `JMP r/m` take their targets from data, so every relocated pointer into the function itself
must name a reached instruction start, claimed data (a table, an index, a descriptor), a
read-only relocation-free constant at a direct load's width, or a recognized literal: an
AnsiString (refcount -1, length, characters, NUL), printable text up to a NUL, or a ShortString of
printable characters. Constants and literals are claimed and compared byte for byte. Any other
local pointer (unreached code such as `PUSH label; RET`, a set or record constant) is an
`unfollowed_local_pointer`, an incomplete extent, and so is a pointer into an instruction, also
a relocated word elsewhere in the image that points strictly inside a reached instruction. A
word that points into an unreached gap of the bound names another routine or data there; that
code is not this function's and is not compared. An indirect call leaves the function, and its
callee is a question for the address and call layers. This
assumes that code addresses are not computed by arithmetic and that a recognized literal is
read as data, not executed. Unreached padding and data are ignored. The reached rows are compared in address order, and a relocated pointer
into the function itself (a finally label, a string literal) must have the same offset on both
sides. The byte totals stay the signatures' nominal sizes; match prints the instruction and
data bytes the closures reached on a separate line. Each side's analysis keeps everything it
saw: the claimed spans (instruction, table, index, exception descriptor, out-of-line tables
included), the unclaimed gaps inside the bound, which are neither compared nor counted, and
every typed field with its address, width, role, target, relocation and owner. A claim keeps
its full span and its origin; storage that several origins share must be the same span of the
same kind (each origin is listed), any other overlap, out-of-line storage included, is an
incomplete extent, and every data field must lie in a span its own origin claimed. Only pooled
constants may overlap each other (Delphi lets a byte load read the first byte of a dword
constant); each is a checked read-only direct load with its own span, origin and row. A
store, a transfer (`CALL`/`JMP` through the cell) or a read whose reach is not proved through a
local cell makes it an `unfollowed_local_pointer`, not a constant.

Some Gfxepack assembler routines keep code labels in their stack frame: `LEA r32, [label]`,
`MOV [EBP-n], r32`, later `JMP dword [EBP-n]`. `tools/match_slots.py` follows such a jump only
where it proves the slot's content on every path, by a finite path-sensitive interpretation
from the entry. It needs a stable frame (`PUSH EBP; MOV EBP, ESP` and a fixed allocation) and
tracks ESP relative to EBP (or unknown), the registers and the aligned four-byte slots of the
locals. A label comes only from `LEA r32, [disp32]` with a HIGHLOW exactly on the displacement
and a target inside the function. Any other write that can reach a slot kills it: a partial or
ESP-relative store, an implicit stack write while ESP is unknown, a call, a string operation or
a store through any register. Only a listed set of plain instructions is stepped; anything
else (calls, string operations, `ENTER`, `PUSHAD`, MMX and FPU stores) loses the frame.

One classifier, `match_fields.access`, decides for every checker (the closure's constants,
the scalar constant comparison, the slots and addrcheck) whether a memory operand is read,
written, a transfer or only an address, and how far it reaches. The mode is decided by
position (the source of a two-operand instruction, `CMP`, `TEST`, `BT`, `PUSH`), never by the
decoder's access flags. The reach is the operand's width, or the full size of what the
instruction touches where that differs (`FXSAVE`/`FXRSTOR` 512, `FNSAVE`/`FRSTOR` 108,
`FNSTENV`/`FLDENV` 28, a far pointer or descriptor-table register 6, `BOUND` both limits,
`CMPXCHG8B` 8), or it is not proved: `BT`/`BTS`/`BTR`/`BTC` with a register bit offset
reach `EA + 4*(offset >> 5)`, a repeated string operation runs `ECX` elements, and 16-bit
addressing, an FS- or GS-relative operand and an operand of unknown size are not bounded
either. A write of unproved reach kills every slot, a read of unproved reach of a read-only
cell is an `unverified_constant`, and addrcheck counts such a site as variable. `PUSH` and `POP` move ESP by their real
width, and only 32-bit pushes and pops of general registers (pushes also of immediates and dwords)
are modelled; a 16-bit or segment push or pop, `POP ESP` and `POP` to memory lose the frame. Stack
adjustments, frame displacements and the displacement of a destination-cursor `LEA` must be
literal fields. An unknown ESP alone is harmless
while the stack is not used (some loops count with `DEC ESP`); a saved ESP can be restored. After the frame is torn down
nothing is used. Roots, exception handlers and helper returns start with nothing known. At a
slot jump every reaching state must hold a label, each state continues
at its own label, and the closure is recomputed with those edges; a jump that fails once stays
an unresolved indirect jump. Nothing is inferred from matching unknowns.

Stores through EDI would kill every slot, but ten Gfxepack routines copy rows into a
caller's buffer that way: `RegisterBltRect`, `BltTransparent555`, `BltTransparent565`,
`RemapSurface16to08`, `RemapSurface16to16`, `RemapSurface16to32`, `RemapSurface555to32`,
`RemapSurface555to565`, `RemapSurface565to32` and `RemapSurface565to555`. For these alone the
checker assumes a documented precondition: the destination buffer the caller passes does not
overlap the routine's own frame (its locals, saved registers, return address and arguments).
The routines are bound by original address and a digest of their bytes, inside the shipped
`Gfxepack.dpl` only (its file name and the SHA-256 of the whole file), and the compiled side
of the pair uses the original's contract. EDI counts as the destination cursor only when it is
loaded from the declared destination argument (`[EBP+18h]`, or `[EBP+1Ch]` for the
`RemapSurface16to*` routines) and then moved only by saved cursor loads and stores, `INC`,
`LEA [EDI+constant]` or `ADD EDI` with the routine's row stride. Only `MOV byte, word or dword
[EDI+constant], reg` through that cursor is admitted, and each admitted store is a row that must
correspond on both sides. A stack-derived EDI, another destination or any other store still
kills the slots. No other routine gets a non-alias assumption.

One range check decides which bytes are initialized constant data, for these scalar reads
and for addrcheck's pooled constants (`match_fields.checked_read`): the span has a positive
width, does not wrap, lies wholly inside one section's virtual size and raw data, and no
HIGHLOW `[r, r+4)` intersects it, so a relocation starting up to three bytes before the
read counts. Unknown relocation coverage never passes. addrcheck accepts one original
constant with two compiled partners (or the reverse) only when both slices pass, the
original is read-only, the bytes are equal, every use of the pair is a direct read of one
width on both sides, and every relocated reference that can touch either slice is a
direct read, on the compiled side wholly inside the slice: a read starting before it, a
write over it, an LEA, an indexed access or an escaping pointer into it keeps the bijection
finding. A direct access counts for the bytes it covers, at whatever distance it starts.
Nothing bounds any other reference (indexed or based, a register-selected bit string, LEA,
an immediate address, a site outside the matched code): a map symbol or signature is a name,
not a limit on how far an index reaches, so one such reference anywhere on a side blocks
every exemption on that side. In practice no real image qualifies, so the exemption is
inert and a split or merged pool keeps its bijection finding. Whether an operand is written
and how far it reaches is decided by `match_fields.access`, since the decoder marks some
stores (FSTP, MOVQ, CMPXCHG8B) as reads and gives a register-selected bit string the width
of one dword.

`tools/casecheck.py` takes the same arguments as `match.py` and audits tables even in
functions whose instructions differ. Optional `--json FILE` writes the inventory and
findings. Target offsets are strict, so existing compiler layout differences are reported
alongside routing defects. The tool exits nonzero for either kind of difference or an
incomplete table. Scalar constant comparisons require corresponding reachable instructions.

The following checks complement MATCH. Each accepts the arguments of `tools/match.py`:

- `tools/addrcheck.py` pairs address operands of functions that pass the strict control-flow
  check, names both sides (the original's imports, exports and signatures; the map file's
  symbols) and reports name conflicts and inconsistent pairings. It runs in about a minute for all
  modules. After the fix round, 72 findings remain; most of them were classified as false
  (identical constant tables placed twice, same-named `Register` routines in different units).
- `tools/callcheck.py` checks direct call identities, indirect memory selectors (including VMT
  slots), and Delphi dynamic indexes independently of MATCH. `--all` uses qualified symbols and
  every existing alias to include unmatched functions and duplicate implementations. It reports
  missing pairs, unknown targets, incomplete decoding and unpairable call sequences explicitly;
  those are unsettled, not evidence of a wrong target or of equivalence. Computed or indexed
  indirect dispatches remain unresolved. It compares selectors, not receiver types or arguments. After `python tools/buildgame.py build <build>`, run
  `python tools/callcheck.py --build <build> --json <report.json>` to audit every runtime module
  and the three link-only import packages. A nonzero exit includes coverage diagnostics.
  A call pair is a `changed_call_target` when either target is bound, by an alias or a name
  pairing, to a routine the other side's target is not, even if one side has no name
  (`TTCMapEvents.TCMapActivateMap` called `FUN_00457584` in the original and
  `TTBWindow.TCCurPUpdate`, which the aliases bind to 004579A8, in ours). That binding is the
  same on both sides, including an alias owned by another coverage group of the binary. A
  same-named routine of another unit, kept as a copy, does not bind the call. Two calls that
  reach two different bound routines of one name in one unit are a sequence difference when
  their order changes, and they are not a changed target. Unnamed calls of one target are one
  token. The token's address is tagged with its side, so an original address equal to a compiled
  address is not one routine; a routine that did not move is still one token. A same-named copy of a routine stands for that routine on both sides of the comparison,
  so an unbound call of the name is not that copy.
- One original address names one routine, and the checkers measure that routine once. The claim
  may be an alias or a signature, in this group or in another group of the same binary. Two alias
  entries for one address are an alias conflict even when both name the same routine: two keys
  in one group, or the same routine in two groups of one binary. An alias and the signature of
  that same routine are a single claim, measured by the group whose units own it. An alias key
  that is also a unit signature keeps that signature when the alias names a different routine,
  and both bodies are compared. An `addr:size` alias keeps a signature at that address when the
  signature names a different routine. Loading the same file, key and routine again does not add
  a claim, and reading the group's aliases again does not measure a routine another group owns.
  Match prints the conflict, and addrcheck, casecheck and callcheck report it. Callcheck no longer
  lets either routine name or pair a call to that address. Each checker also reads the alias
  files of the module's other groups. The group whose units own the routine counts it; when none
  does, or more than one does, the earliest group in `tools/modules.py` counts it. An unaliased
  `FUN_` original of a binary with several groups is in scope for exactly one group's casecheck
  and `callcheck --all`. A `Name<Class.Method` alias and a `FUN_` or `address:size` alias claim
  the map unit of that symbol. A program's own `.pas` units are in scope for the unpaired scan.
  A compiled body that another group of the same binary pairs is not an unpaired row of this group.

`tools/ownership.py` is the only resolver those checkers use, and its claim registry is the
only place that decides a conflict or a second measurement. `ownership.locate` places every
signature and alias once, in CODE only: a key that names a unit (`Unit.Name`,
`Unit.Class.Method`, including a renamed class) is placed inside that unit's map range, and
`Name<Owner` is the closest `Name` before the one eligible `Owner` in Owner's unit: every
`Owner` occurrence the required unit allows is eligible, whether or not a `Name` precedes it,
and exactly one must remain. A two-part key `Head.Tail` names a unit when `Head` is a unit of
the map. Otherwise the value it is placed by decides, never whether some unit declares a class
called `Head`: a dotted value (`Class.Method`) makes the key a class method, which names no
unit, also when the class was renamed; a bare value makes `Head` a required unit. A signature
without a separate map name is `Class.Method` only when the map has that exact symbol. A key's
unit is required even when the map has no such unit. A
missing or repeated occurrence where a unit is required, or an ambiguous owner, is reported as
not placed; it never falls back to another unit's copy. Only an executable's `Class.Method`
signature keeps its first CODE occurrence. match, addrcheck, casecheck and callcheck use that
placement instead of resolving the spelling again. An alias hides a signature only when both
are the same original address placed at the same occurrence and name the same routine (the
same identity, or, when one key is an address key (`FUN_`, `address:size`) that spells no
routine, the same map symbol at that occurrence); the signature, with its real size, is then
the measurement. Two named keys that spell different routines at one original address
(`A.F` and `A.T.G`) are an alias conflict even when both resolve to one map symbol. Two
routines at one address and
occurrence are both kept and are an alias conflict, and a sibling group's alias suppresses
only its own routine's claim. A routine whose original address is in conflict gives no
positional address evidence. An alias for `B.F` does not hide `A.F` because both are spelt
`F`. One identity placed at two compiled bodies is an alias conflict. A signature pairing, an alias, a
sibling group's signature or alias, and a copy are claims. A copy is recorded and does not
conflict, and it does not bind a compiled call.

| Key | Rule |
| --- | --- |
| `Unit.Name` | The first component is the unit. `(unit, unit)` and `(unit, Finalization)` are not measurements. |
| `Unit.Class.Method` | A group owns it when it owns that class and that unit. A unit this group lists, and that no sibling copies, is in scope for every compiled symbol. |
| `Class.Method` | The first component is a class, not a unit. The group that lists the class owns it. The key is the same routine as the alias of that method. |
| `Name<Owner` | The owner token selects the unit. Several units are cut down to the units this group owns. |
| `FUN_` and `addr:size` | The unit is the value symbol's unit, cut down the same way. |
| `Class.vmtNN` | The prefix is never a unit. The value supplies the unit. |
| initializer | Unaliased `(unit, unit)` and `(unit, Finalization)` are out of scope on both sides. An alias of either name still claims its owner. `Initialization` is an ordinary symbol. |
| program `.pas` | After initializers, a program owns each unit in its directory. |
| multi-map | A signature's identity is its key. The host map need not contain the symbol. One identity is measured by the group whose units own it, otherwise by the earliest group. |

A rewrite of a near miss counts only when the address check stays clean for it. The first round fixed
96 of 171 functions and about 20 real behavior differences.

## Coverage sweep (2026-12-15)

`tools/modules.py` lists every module with recovered source: the source directory, the units, the alias
files and the AoWEPACK parts. Vcladdon, Localize and ims are link-only. v1.36 does not load AbilityP, so
neither the game build nor the checks include it.

`python tools/checkall.py --runtime BUILD --out DIR` runs match, addrcheck, casecheck and callcheck on
a finished build, with the build's own copy of the source for aliases and interface slices. DIR must be
new, empty or an earlier `--out` of this tool, which carries the marker file `.aow-output`. A DIR that is,
contains or lies inside the repository, the installed game, the compiler, the build workspace, the lock
file or a junction root is refused before anything is written, not even an error summary. `buildgame.py`
refuses its build directory and game copy the same way (`tools/owned.py`).

dcc32 3.02 can compile a routine differently when only the path text of a dependency changes (Assert
embeds it; `GetSongName` and `Format<FmtTurnsStr` changed their `try` epilogue). So `buildgame.py`
compiles under the original-paths lock, in one workspace next to the lock file, whatever the build
directory is. The place of that workspace (`AOW_WORK`) did not matter when it was tried: 15 other
places with paths of 4 to 100 characters gave 18 identical files each, and so did other places of the compiler
and of the game. From the repository root the tests of the tools are
`python -m unittest discover -s tools/tests -t tools`. The tests import the checkers
from `tools` and use package-relative imports, so `python -m unittest discover tools/tests`
does not discover them.

dcc32 also changes a `try/finally` exit now and then with the same inputs and paths. The three
routines where this was seen (`AoWE.Format`, `TAoWEngine.RegisteredTo`, `Sound.GetSongName`) are in
`UNSTABLE_SITES` of `buildgame.py`: the build looks at their bytes and compiles the module again when
they have the other form. If another routine does it, `storecheck.py status` reports the file and
names the routine; build again, and add the routine to that list.

What the four checkers do not see: a table in DATA that code reaches only through a pointer can
change while every routine still matches. They compare the bytes that a routine reads directly.
`storecheck.py status` compares every byte of a runtime build and names the changed variable.

The rest of this section is history. Its counts come from separate host programs that linked one
package each and are gone; `--runtime` checks the game's own modules instead.

On d2713b0 the fifteen groups the old script named match 4089 of 4191. AoWEPACK matches in parts:
P1 1310/1342, P2 991/1013, P3 364/375, P4 709/721, P5 855/895, P6a 479/491, P6b 473/492, P6c 309/310,
P7 705/738, P8 295/303. AoW.exe matches 1274 of 1335, AOWTools 84 of 86 and ILToolsP 53 of 53.
AoWEd.exe matches 825 of 864 on this revision. The 818 of 864 figure is the 2026-10-23 measurement;
eight functions have matched since. AbilityP, covered for the first time, matches 11 of 25.

Two constant cells differed from the original bytes. `TStrikeAbility.Create` wrote `[0]`; the
original stores `$09` (`[0, 3]`) at 0x00402584. `THeroLibraryEditForm.DeleteLibraryClick` passed
`[mbOK, mbCancel]`; the original loads `$000B` (`mbYesNoCancel`) from 0x00424ff8. After those edits
both functions match. The host map emits `TStrikeAbility.Create` and
`TImmunityAbility.Create` in both AoWE and the
AbilityP units. Taking the first copy of each name counted `StrikeAb.TStrikeAbility.Create`
twice and never compared `ImmAb.TImmunityAbility.Create`, which matches 56 of 56 instructions.
Resolved in the owning unit, AbilityP is 13 of 23, 1173 of 7187 bytes. The 13 matches are the
same functions. The same rule pairs `Register` with the unit that owns it: HSEPack is 795 of
816 (68428 of 71657) because `HSEngine.Register` is the HSEngine copy. AOWTools, P1, P7 and P8
keep their match counts.

The other new case findings are later-arm shifts, not wrong labels. `UpdateScenarioRow`, `ShowUnit`
and `ShowDiplomaticEvent` differ first in a register move, and two of `ShowDiplomaticEvent`'s tables
point outside the original function. `UpdateCampaignState` and `TMainForm.FormCreate` differ at the
table because an arm is a few bytes shorter. Those were left unchanged.

Each group loads every alias file that belongs to it, and two files may not share a key.
AoWTCPCK therefore reads `aliases/T1.json` through `T3.json` as well as `match-aliases.json`:
512 of 515 functions, 175515 of 178825 bytes. One original address is aliased in the part
that owns the routine. `FindTarget` and `ChooseTarget` differ. `BreathDir` is the original
global name, so the address check reports 0 name conflicts in those 515 functions. AoW.exe is
1276 of 1336 (216165 of 251550): 0x00455DFC is `TGeneral.PlayButtonSound`, and the extra alias
at that address is gone. AoWEd.exe is 827 of 865 (83341 of 90518):
`TAbilitySelectionDlg.CreateSelection` matches, and 818 of 864 remains the 2026-10-23
measurement. P2 is 1005 of 1031 (90829 of 106860). Fourteen of the eighteen newly named routines
match; `InitializeMovePoints`, `RegistrationCode`, `RegisterTouches` and
`RegisterEnhancements` differ. P6c is 309 of 311 (38405 of 38687); `BltColumn` differs.
P4 is 699 of 711 (64804 of 66152). Its ten `Register` routines belong to P6c, where they still
match. P7 is 704 of 737 (79302 of 88560). `AoWEReg` belongs to P8, where it still matches.
P5 stays 856 of 896 after `ConstructRoad` was recovered. Every other group keeps both its
matching count and its byte count. Those three drops are a duplicate address leaving the part
that does not own it. No other matching function stopped matching. AbilityP's total fell by
two because those two addresses had been counted twice.

The same sweep, run again after the checker rules above, reproduces every match, address, case
and call count in this section. Compiled addresses in the JSON moved with that rebuild. The
classifications, functions, original addresses and named call targets stayed. The run recorded
revision f84e1b8, the committed source it compiled; the checker edits were still in the worktree.
The alias files contain no duplicate address, so the wider conflict rule added no finding.
`checkall` does not pass `callcheck --all`, and the case counts stayed where they were, so
assigning each unaliased `FUN_` original to one group added no recorded finding.

The same sweep, run with one resolver and one claim registry, again reproduces every match,
address, case and call count in this section. The hosts were compiled at 3c257f3. Before a
`Class.Method` key was the same routine as its sized alias, that build reported seven alias
conflicts on AoW (`TRelWindow.ASelectClick`, `TPopupWindows.SettingsMenuSelect`,
`TPopupWindows.HelpMenuSelect`, `TCityScreen.CityBtn1Click`, `TCityScreen.CityBtn2Click`,
`TCityScreen.DlgKeyDown`, `TProductionScreen.DlgKeyDown`) and two on AoWEd
(`TFireResourceEditForm.FormCreate`, `TTCUnitPositionEditForm.FormCreate`). Callcheck for those
two groups was run again at 558bcaf on the same hosts, and those conflicts are gone. No other
summary line moved. `checkall` still does not pass `callcheck --all`.

`callcheck --all` now drops an unaliased `(unit, unit)` or `(unit, Finalization)` on the
compiled side, as `select_pairs` and `in_scope` already do on the original side.
`Initialization` stays in scope. An alias of either name still claims its unit. No original-side
unpaired name moved. AoW keeps 50 original unpaired rows and AoWEd keeps 37, including the
`final_rva` `FUN_` stubs.

The compiled rows that left are initializers, except the five groups named after the table.
The package initializer rows sum to 328.

| Group | unpaired before | after | compiled rows that left |
| --- | ---: | ---: | --- |
| AbilityP | 43 | 12 | 14 initializers and 17 methods |
| AoW | 248 | 64 | 184 initializers |
| AoWEd | 249 | 81 | 168 initializers |
| AoWTCPCK | 57 | 13 | 44 initializers |
| AOWTools | 28 | 12 | 16 initializers |
| Dcpack | 10 | 8 | 2 initializers |
| Engine | 16 | 12 | 4 initializers |
| Gfxepack | 10 | 6 | 4 initializers |
| HSEPack | 39 | 7 | 32 initializers |
| ILToolsP | 20 | 12 | 8 initializers |
| Network | 8 | 6 | 2 initializers |
| P1 | 3095 | 123 | 8 initializers and 2,964 methods |
| P6a | 11 | 1 | 10 initializers |
| P6b | 69 | 15 | 54 initializers |
| P6c | 63 | 31 | 32 initializers |
| P7 | 32 | 0 | 30 initializers and 2 methods |
| P8 | 2 | 1 | 1 method |
| Small | 81 | 71 | 8 initializers and 2 symbols |
| X1 | 2 | 0 | 2 initializers |
| aowInt | 64 | 6 | 58 initializers |

AoW's 14 compiled unpaired that stay are the previous 6
(`AoWFileDialog.TFileDlgWindow.FileLBDrawItem`, `AoWMagic.TMagicWin.MinimizeClick`,
`AoWUnit.TMainForm.PlayInterfaceSound`, `AoWVideoDlg.TVideoDialog.ApplyMode`,
`aowMapEvents.TMapEvents.TheMapLogbookChanged`, `aowMapEvents.TMapEvents.TheMapPlayerTerminated`)
and the 8 program-unit bodies (`E3EventDialogs.OriginalAssert`,
`E3IMSTypes.TmsAddressList.AddAddress`, `E3IMSTypes.TmsAddressList.Clear`,
`E3IMSTypes.TmsAttList.AddFile`, `E3IMSTypes.TmsAttList.Clear`, `AoWSMTPDlg.TmsMessage.SetBody`,
`AoWSMTPDlg.TmsSMTP.Send`, `AoWSMTPDlg.TmsSMTP.SetWinsockLoaded`). AoWEd's 44 compiled unpaired
that stay include `EUnitGFX.TEditStringGrid.SetRowCount` and the 43 that were already unpaired.
AbilityP's 17 methods are `PassiveAb.TImmunityAbility.Create`, `GetImmunityTypes` and
`GetMoveTypes`, and 14 `AoWE.TStrikeAbility` methods (`CanExecuteMelee`, `Create`, `Destroy`,
`GetCombatInfo`, `GetCombatMode`, `GetControlType`, `GetDamageTypes`, `GetDamageValue`,
`GetDamageValueEx`, `GetOffensiveStrength`, `Remove`, `fcExecuteCombatCommand`,
`fcGetDamageValueEx`, `fcPrefetchCombatCommands`). P1's 2,964 methods are `AoWE` class methods.
The 3,081 compiled `AoWE` symbols that are not initializers are those methods plus 117 `AoWE`
unit routines. The 8 initializers are the unit name and
`Finalization` of `Animation`, `AoWE`, `AoWReg` and `EventLog`. P7's two methods are
`BehaviorAG.TRegistrator.MapLoaded` and `IndependentAG.TRegistrator.MapLoaded`, and P8's is
`MainAG.TRegistrator.MapLoaded`. `TRegistrator` is not a class those parts list.
Small's two symbols are map entries in `zlib` whose name is `.`.
Ilpack, Grids, aowDPlay, VideoP, SoundP, Adcpack, aowFXpck, P2, P3, P4 and P5 did not move.
No classification other than `unpaired_function` moved once the class-method identity was in
place.

The same sweep, compiled from ebb57d7, again reproduces every match, address, case and call
count in this section. `callcheck --all` on the hosts above, and `callcheck --build` on that
round's game build, use the rules that follow. A call token is the side and the address, so an
original virtual address that equals a compiled one is not the same routine, and a routine that
did not move stays one token. A compiled address that a sibling group pairs is not an unpaired
row. A unit this group lists, and that no sibling copies, is in scope for every compiled symbol.
`AoWE` is copied by every interface slice, so it is not such a unit. P1's unpaired count is 71:
the 6 original `FUN_` rows stay, and 52 compiled `AoWE` routines leave because P2 (24), P3 (2),
P4 (6) and P5 (20) pair them. The 65 that stay are compiled `AoWE` helpers from `P2AbAttack`
through the `P5` names. P7's unpaired count is 2, both `TRegistrator.MapLoaded` methods. P8's
stays 1: `MainAG.TRegistrator.MapLoaded` returns, and `MainAG.CompareFortifyUnits` leaves because
P7 pairs that body (`557daed8:115`, compiled `0x549284`). Small's unpaired count is 73 because
the two `zlib` symbols named `.` belong to a unit Small lists alone. No other group's
classification moved, and the call-sequence differences in P2, P4 and P5 stay. The game build
drops Gfxepack's three false findings on `GFXE.TDIBSurface.Cls` (two `call_sequence_difference`,
one `changed_call_target`). `GFXE.FillInt` and `GFXE.FillTrippleByte` meet at `0x55004868`. No
other module's counts moved. P7's `changed_call_target` stays 1, and AoW's stays 6.

The original's Assert filenames show AoWE's original layout: one include file per topic under
`D:\AoWDev\AoWE\inc\` (`AoWHSMap.PAS`, `Ability.PAS`, `Combat.pas`, `CombatPredictor.pas`,
`UnitHS.PAS`, `AoWAb.PAS`, `AIGroup.pas`, `MoveT.PAS`, ...). Since c6464b5 our AoWE has the same 19 include files in address order
(Combat.pas, Combat2.pas, CombatPredictor.pas, Diplomacy.pas, AI.pas, AIGroup.pas, MoveT.PAS,
Ability.PAS, Player.PAS, PlayerC.PAS, Structur.PAS, AoWAb.PAS, AoWHSMap.PAS, Spells.PAS, Unit.PAS,
UnitHS.PAS, UnitRes.PAS, Hero.PAS, Army.PAS), and all 52 Asserts pass the original file name. The
boundaries are certain only where an Assert anchors them; functions between anchors went to the
neighboring file by topic. Delphi 3 passes the include's name but counts the Assert line through
the whole unit, include lines included. AoWTCPCK names `D:\AoWDev\AoWTC\inc\TCUnitHS.pas` the
same way, and AoW.exe's Asserts name its form files in `D:\AoWDev\`.

## Original source paths (2026-12-15)

`Assert` passes System.@Assert the message, the name of the source file the statement is in, and
its line. The game modules record the developers' paths, for example
`D:\AoWDev\AoWE\inc\Unit.PAS` and `d:\gengine\hsengine\edit\Hsmedit.pas`;
`python tools/asserts.py ORIGINAL BUILT` lists the calls of two modules and compares them.
dcc32 takes the directory part of that name from the path text it was given (current directory,
`-U` entry, `in` clause, `{$I}` directive), not from the disk and not through junctions, and the
file name part from the disk (K22 in delphi3-codegen.md has the probes). So the source is built
from the original paths instead of faking them: every Assert is a plain `Assert`.

`ORIGINAL` in `tools/modules.py` gives the path text of each source directory that has Asserts:
`src/delphi3` is `D:\GEngine\Engine`, Gfxepack `D:\GEngine\GFXE\GFXMAIN`, Dcpack
`D:\GEngine\GFXE\DisplayC`, HSEPack `D:\GEngine\HSENGINE` (its `edit` subdirectory, which
holds `Hsmedit.pas`, is the `-U` text `d:\gengine\hsengine\edit`), AoWEPACK `D:\AoWDev\AoWE`,
AoWTCPCK `D:\AoWDev\AoWTC` and AoW `D:\AoWDev`. When checkall.py or buildgame.py compiles a
project in one of those directories, `tools/original_paths.py` points a junction at the original
path to the directory of the tree being built (buildgame's copy), starts
dcc32 there, and passes every other path absolute, because a relative `-U` entry would resolve
against the original path. buildgame also passes the project directory with `-R`, so the packages'
`{$R '..\..\res\X.res'}` still finds the resources. A project in any other directory, and
dcc_probe.py, compile as before. An `in '..\Dir\Unit.pas'` clause cannot be used in a project
that builds from an original path.

`D:\AoWDev` and `D:\GEngine` are single places on the machine, so builds take turns: staging,
compiling and removing the junction happen under an exclusive lock. It has two parts, because two
checkouts can have different work directories (`AOW_WORK`, see the README). The build opens
`original-paths.lock` in the work directory with no sharing, which guards the workspace there, and
creates a kernel object that exists once on the machine, which guards the two directories. Windows closes
both handles when the build exits, so a killed build leaves no stale lock. dcc32 must not outlive the lock, or it would
read and write another tree once the next build repoints the junction. So each process started
under the lock is created suspended, put in a job object that kills its processes when its one
handle closes (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, held only by the build), given a duplicate of
the lock handles, and only then resumed: if the build dies, Windows kills dcc32, and the lock is
held until dcc32 is gone. Leaving the lock normally, by an error or by Ctrl-C kills and
waits for those processes before the junction is removed and the lock is closed. A waiting build
prints the holder that `original-paths.lock.owner` names (pid, directory, start time). Staging
empties both roots first and refuses to delete anything there that is not a directory or a junction.
`python tools/original_paths.py` shows the last holder and whether the roots exist.

Putting the Asserts on the original lines moved source in a few places. The line count runs through
the includes, so the stand-ins had hidden layouts that were off by up to 350 lines:
- New include files: `Gfxepack\inc\DIBSURF.PAS` (the TDIB*Surface classes), `inc\DDSurf.PAS`
  (TDDrawSurface), `Dcpack\inc\TDisplay.PAS` (TCustomDisplay) and `AoWTCPCK\inc\TCUnitHS.pas`
  (TTacticalCombatUnitHS); `ShowDiplomaticEvent` moved from E3EventDialogs to AoWRelations, where
  the original has it; HSMEdit moved to `HSEPack\edit\Hsmedit.pas`.
- Between two Asserts the original sometimes had fewer lines than our source, and more after the
  next one: 350 lines around `TUnitEnchantmentAbility.Expand` (AoWAb.PAS), 282 around
  `TSpellControl.GetSpell` (Spells.PAS) and 150 before `THSMap.UnlockTerrainChangedEvent`
  (HSMAP.PAS). The routines before those Asserts are written more compactly (no blank lines,
  one-line bodies and var sections), and a comment and blank lines after them keep the following
  Asserts in place.
- A source line must stay under 1024 characters; see K22.
