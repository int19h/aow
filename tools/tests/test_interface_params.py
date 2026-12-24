"""COM interface output parameter ownership in DirectSound declarations."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

import capstone
import linkclock
import modules
import peraw


_CALLER_SOURCE = """\
program ds_out_check;
{$APPTYPE CONSOLE}
uses
  Windows, DSound;

type
  THolder = class(TObject)
  public
    FPad: array[0..$47] of Byte;
    FSoundBuffer: IDirectSoundBuffer;
    FBufferSize: Integer;
    FDirectSound: IDirectSound;
    FDuplicate: IDirectSoundBuffer;
    FCapture: IDirectSoundCapture;
    FCaptureBuffer: IDirectSoundCaptureBuffer;
    function CallCreate(const Desc: DSBUFFERDESC): HResult;
    function CallDuplicate(Orig: IDirectSoundBuffer): HResult;
    function CallCreateCapture(const Desc: DSCBUFFERDESC): HResult;
  end;

function THolder.CallCreate(const Desc: DSBUFFERDESC): HResult;
begin
  Result := FDirectSound.CreateSoundBuffer(Desc, FSoundBuffer, nil);
end;

function THolder.CallDuplicate(Orig: IDirectSoundBuffer): HResult;
begin
  Result := FDirectSound.DuplicateSoundBuffer(Orig, FDuplicate);
end;

function THolder.CallCreateCapture(const Desc: DSCBUFFERDESC): HResult;
begin
  Result := FCapture.CreateCaptureBuffer(Desc, FCaptureBuffer, nil);
end;

var
  H: THolder;
  D1: DSBUFFERDESC;
  D2: DSCBUFFERDESC;
begin
  H := nil;
  FillChar(D1, SizeOf(D1), 0);
  FillChar(D2, SizeOf(D2), 0);
  if H <> nil then
  begin
    H.CallCreate(D1);
    H.CallDuplicate(nil);
    H.CallCreateCapture(D2);
  end;
end.
"""


def _disasm_method(image, map_text, method_name, max_bytes=96):
    code_sec = next(s for s in image.sections if s['name'] == 'CODE')
    code_va = image.image_base + code_sec['rva']
    start = None
    for line in map_text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith('0001:') and parts[1] == method_name:
            start = code_va + int(parts[0].split(':', 1)[1], 16)
            break
    if start is None:
        raise AssertionError(f'{method_name} not found in map')
    slots = {
        imp.address: f'{dep.dll}!{imp.name or ("#" + str(imp.ordinal))}'
        for dep in peraw.imports(image)
        for imp in dep.imports
    }
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    out = []
    for ins in md.disasm(image.bytes_at(start, max_bytes), start):
        target_sym = None
        if ins.mnemonic == 'call' and ins.op_str.startswith('0x'):
            target = int(ins.op_str, 16)
            stub = image.bytes_at(target, 6)
            if len(stub) == 6 and stub[:2] == b'\xff\x25':
                cell = struct.unpack_from('<I', stub, 2)[0]
                target_sym = slots.get(cell)
        out.append((ins.mnemonic, ins.op_str, target_sym))
        if ins.mnemonic == 'ret':
            break
    return out


@unittest.skipUnless(linkclock.DCC32.is_file(), 'no dcc32')
class DirectSoundInterfaceOutputOwnership(unittest.TestCase):
    def test_factory_outputs_clear_destination_slot_before_vtable_call(self):
        tmp = Path(tempfile.mkdtemp(prefix='dsound-out-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        dpr = tmp / 'ds_out_check.dpr'
        dpr.write_text(_CALLER_SOURCE, encoding='latin1')
        dsound_dir = Path(__file__).resolve().parents[2] / 'src' / 'delphi3' / 'SoundP'
        lib_dir = linkclock.DCC32.parent.parent / 'LIB'
        cmd = [
            str(linkclock.DCC32),
            '-GD', '-B', '-Q',
            f'-U{dsound_dir};{lib_dir}',
            f'-E{tmp}',
            f'-N{tmp}',
            '-LUvcl30',
            str(dpr),
        ]
        proc = subprocess.run(cmd, cwd=str(tmp), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

        image = peraw.Image((tmp / 'ds_out_check.exe').read_bytes())
        map_text = (tmp / 'ds_out_check.map').read_text(encoding='latin1')

        cases = [
            ('THolder.CallCreate', '+ 0x4c]', 'dword ptr [eax + 0xc]'),
            ('THolder.CallDuplicate', '+ 0x58]', 'dword ptr [eax + 0x14]'),
            ('THolder.CallCreateCapture', '+ 0x60]', 'dword ptr [eax + 0xc]'),
        ]
        for method_name, field_disp, vtable_op in cases:
            with self.subTest(method=method_name):
                insns = _disasm_method(image, map_text, method_name)
                lea_idx = next(
                    (i for i, (m, op, _) in enumerate(insns) if m == 'lea' and op.startswith('eax, [') and field_disp in op),
                    None,
                )
                self.assertIsNotNone(lea_idx, f'missing field address load {field_disp} in {insns}')
                self.assertLess(lea_idx + 2, len(insns), insns)
                next_m, _, next_sym = insns[lea_idx + 1]
                self.assertEqual(
                    next_m, 'call',
                    f'{method_name} pushed {field_disp} without calling System.@IntfClear first: {insns}',
                )
                self.assertIsNotNone(next_sym, insns[lea_idx + 1])
                self.assertIn('System.@IntfClear', next_sym)
                self.assertEqual(insns[lea_idx + 2][:2], ('push', 'eax'))
                self.assertTrue(
                    any(m == 'call' and op == vtable_op for m, op, _ in insns[lea_idx + 3:]),
                    f'missing COM slot call {vtable_op} after @IntfClear in {insns}',
                )

        shipped_aow = modules.GAME / 'AoW.exe'
        if shipped_aow.is_file():
            aow_img = peraw.Image(shipped_aow.read_bytes())
            slots = {
                imp.address: imp.name
                for dep in peraw.imports(aow_img)
                for imp in dep.imports
            }
            md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
            seq = list(md.disasm(aow_img.bytes_at(0x452154, 27), 0x452154))
            self.assertEqual([i.mnemonic for i in seq],
                             ['push', 'lea', 'call', 'push', 'lea', 'push', 'mov', 'push', 'mov', 'call', 'mov'])
            self.assertEqual(seq[1].op_str, 'eax, [esi + 0x4c]')
            stub = aow_img.bytes_at(int(seq[2].op_str, 16), 6)
            self.assertEqual(stub[:2], b'\xff\x25')
            self.assertTrue((slots.get(struct.unpack_from('<I', stub, 2)[0]) or '').startswith('System.@IntfClear@'))
            self.assertEqual(seq[9].op_str, 'dword ptr [eax + 0xc]')


if __name__ == '__main__':
    unittest.main()
