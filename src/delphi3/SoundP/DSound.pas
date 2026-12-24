unit DSound;

{ The DSound unit of SoundP.dpl: DirectSound declarations (a translation of the DirectX SDK's
  dsound.h, like the DDraw declarations in GFXE), written for the original compiler (Delphi 3.02)
  and compared function by function with the shipped module (tools/match.py).

  What the package shows is declared: the DirectSound COM interfaces (IDirectSound,
  IDirectSoundBuffer, IDirectSound3DListener, IDirectSound3DBuffer, IDirectSoundCapture,
  IDirectSoundCaptureBuffer, IDirectSoundNotify and IKsPropertySet, whose type info and export
  hashes are exported) with the parameter records their signatures reference, the CLSID/IID
  typed constants (exported data, in this order), and the three speaker configuration macros. }

interface

uses
  Windows;

const
  CLSID_DirectSound: TGUID = '{47D4D946-62E8-11CF-93BC-444553540000}';
  CLSID_DirectSoundCapture: TGUID = '{B0210780-89CD-11D0-AF08-00A0C925CD16}';
  IID_IDirectSound: TGUID = '{279AFA83-4981-11CE-A521-0020AF0BE560}';
  IID_IDirectSoundBuffer: TGUID = '{279AFA85-4981-11CE-A521-0020AF0BE560}';
  IID_IDirectSound3DListener: TGUID = '{279AFA84-4981-11CE-A521-0020AF0BE560}';
  IID_IDirectSound3DBuffer: TGUID = '{279AFA86-4981-11CE-A521-0020AF0BE560}';
  IID_IDirectSoundCapture: TGUID = '{B0210781-89CD-11D0-AF08-00A0C925CD16}';
  IID_IDirectSoundCaptureBuffer: TGUID = '{B0210782-89CD-11D0-AF08-00A0C925CD16}';
  IID_IDirectSoundNotify: TGUID = '{B0210783-89CD-11D0-AF08-00A0C925CD16}';
  IID_IKsPropertySet: TGUID = '{31EFAC30-515C-11D0-A9AA-00AA0061BE93}';

type
  TWaveFormatEx = packed record
    wFormatTag: Word;
    nChannels: Word;
    nSamplesPerSec: DWORD;
    nAvgBytesPerSec: DWORD;
    nBlockAlign: Word;
    wBitsPerSample: Word;
    cbSize: Word;
  end;
  PWaveFormatEx = ^TWaveFormatEx;

  D3DVALUE = Single;
  D3DVECTOR = record
    case Integer of
      0: (x, y, z: D3DVALUE);
      1: (dvX, dvY, dvZ: D3DVALUE);
  end;

  DSCAPS = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwMinSecondarySampleRate: DWORD;
    dwMaxSecondarySampleRate: DWORD;
    dwPrimaryBuffers: DWORD;
    dwMaxHwMixingAllBuffers: DWORD;
    dwMaxHwMixingStaticBuffers: DWORD;
    dwMaxHwMixingStreamingBuffers: DWORD;
    dwFreeHwMixingAllBuffers: DWORD;
    dwFreeHwMixingStaticBuffers: DWORD;
    dwFreeHwMixingStreamingBuffers: DWORD;
    dwMaxHw3DAllBuffers: DWORD;
    dwMaxHw3DStaticBuffers: DWORD;
    dwMaxHw3DStreamingBuffers: DWORD;
    dwFreeHw3DAllBuffers: DWORD;
    dwFreeHw3DStaticBuffers: DWORD;
    dwFreeHw3DStreamingBuffers: DWORD;
    dwTotalHwMemBytes: DWORD;
    dwFreeHwMemBytes: DWORD;
    dwMaxContigFreeHwMemBytes: DWORD;
    dwUnlockTransferRateHwBuffers: DWORD;
    dwPlayCpuOverheadSwBuffers: DWORD;
    dwReserved1: DWORD;
    dwReserved2: DWORD;
  end;

  DSBCAPS = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwBufferBytes: DWORD;
    dwUnlockTransferRate: DWORD;
    dwPlayCpuOverhead: DWORD;
  end;

  DSBUFFERDESC = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwBufferBytes: DWORD;
    dwReserved: DWORD;
    lpwfxFormat: PWaveFormatEx;
  end;

  DS3DBUFFER = record
    dwSize: DWORD;
    vPosition: D3DVECTOR;
    vVelocity: D3DVECTOR;
    dwInsideConeAngle: DWORD;
    dwOutsideConeAngle: DWORD;
    vConeOrientation: D3DVECTOR;
    lConeOutsideVolume: Longint;
    flMinDistance: D3DVALUE;
    flMaxDistance: D3DVALUE;
    dwMode: DWORD;
  end;

  DS3DLISTENER = record
    dwSize: DWORD;
    vPosition: D3DVECTOR;
    vVelocity: D3DVECTOR;
    vOrientFront: D3DVECTOR;
    vOrientTop: D3DVECTOR;
    flDistanceFactor: D3DVALUE;
    flRolloffFactor: D3DVALUE;
    flDopplerFactor: D3DVALUE;
  end;

  DSCCAPS = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwFormats: DWORD;
    dwChannels: DWORD;
  end;

  DSCBUFFERDESC = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwBufferBytes: DWORD;
    dwReserved: DWORD;
    lpwfxFormat: PWaveFormatEx;
  end;

  DSCBCAPS = record
    dwSize: DWORD;
    dwFlags: DWORD;
    dwBufferBytes: DWORD;
    dwReserved: DWORD;
  end;

  IDirectSound = interface;
  IDirectSoundBuffer = interface;
  IDirectSound3DListener = interface;
  IDirectSound3DBuffer = interface;
  IDirectSoundCapture = interface;
  IDirectSoundCaptureBuffer = interface;
  IDirectSoundNotify = interface;
  IKsPropertySet = interface;

  IDirectSound = interface(IUnknown)
    ['{279AFA83-4981-11CE-A521-0020AF0BE560}']
    function CreateSoundBuffer(const lpDSBufferDesc: DSBUFFERDESC;
      out lplpDirectSoundBuffer: IDirectSoundBuffer; pUnkOuter: IUnknown): HResult; stdcall;
    function GetCaps(var lpDSCaps: DSCAPS): HResult; stdcall;
    function DuplicateSoundBuffer(lpDsbOriginal: IDirectSoundBuffer;
      out lplpDsbDuplicate: IDirectSoundBuffer): HResult; stdcall;
    function SetCooperativeLevel(hwnd: HWND; dwLevel: DWORD): HResult; stdcall;
    function Compact: HResult; stdcall;
    function GetSpeakerConfig(var lpdwSpeakerConfig: DWORD): HResult; stdcall;
    function SetSpeakerConfig(dwSpeakerConfig: DWORD): HResult; stdcall;
    function Initialize(lpGuid: PGUID): HResult; stdcall;
  end;

  IDirectSoundBuffer = interface(IUnknown)
    ['{279AFA85-4981-11CE-A521-0020AF0BE560}']
    function GetCaps(var lpDSBufferCaps: DSBCAPS): HResult; stdcall;
    function GetCurrentPosition(var lpdwCurrentPlayCursor, lpdwCurrentWriteCursor: DWORD): HResult; stdcall;
    function GetFormat(var lpwfxFormat: TWaveFormatEx; dwSizeAllocated: DWORD;
      var lpdwSizeWritten: DWORD): HResult; stdcall;
    function GetVolume(var lplVolume: Longint): HResult; stdcall;
    function GetPan(var lplPan: Longint): HResult; stdcall;
    function GetFrequency(var lpdwFrequency: DWORD): HResult; stdcall;
    function GetStatus(var lpdwStatus: DWORD): HResult; stdcall;
    function Initialize(lpDirectSound: IDirectSound; const lpcDSBufferDesc: DSBUFFERDESC): HResult; stdcall;
    function Lock(dwWriteCursor, dwWriteBytes: DWORD; var lplpvAudioPtr1: Pointer;
      var lpdwAudioBytes1: DWORD; var lplpvAudioPtr2: Pointer; var lpdwAudioBytes2: DWORD;
      dwFlags: DWORD): HResult; stdcall;
    function Play(dwReserved1, dwReserved2, dwFlags: DWORD): HResult; stdcall;
    function SetCurrentPosition(dwNewPosition: DWORD): HResult; stdcall;
    function SetFormat(const lpcfxFormat: TWaveFormatEx): HResult; stdcall;
    function SetVolume(lVolume: Longint): HResult; stdcall;
    function SetPan(lPan: Longint): HResult; stdcall;
    function SetFrequency(dwFrequency: DWORD): HResult; stdcall;
    function Stop: HResult; stdcall;
    function Unlock(lpvAudioPtr1: Pointer; dwAudioBytes1: DWORD; lpvAudioPtr2: Pointer;
      dwAudioBytes2: DWORD): HResult; stdcall;
    function Restore: HResult; stdcall;
  end;

  IDirectSound3DListener = interface(IUnknown)
    ['{279AFA84-4981-11CE-A521-0020AF0BE560}']
    function GetAllParameters(var lpListener: DS3DLISTENER): HResult; stdcall;
    function GetDistanceFactor(var lpflDistanceFactor: D3DVALUE): HResult; stdcall;
    function GetDopplerFactor(var lpflDopplerFactor: D3DVALUE): HResult; stdcall;
    function GetOrientation(var lpvOrientFront, lpvOrientTop: D3DVECTOR): HResult; stdcall;
    function GetPosition(var lpvPosition: D3DVECTOR): HResult; stdcall;
    function GetRolloffFactor(var lpflRolloffFactor: D3DVALUE): HResult; stdcall;
    function GetVelocity(var lpvVelocity: D3DVECTOR): HResult; stdcall;
    function SetAllParameters(const lpcListener: DS3DLISTENER; dwApply: DWORD): HResult; stdcall;
    function SetDistanceFactor(flDistanceFactor: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetDopplerFactor(flDopplerFactor: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetOrientation(xFront, yFront, zFront, xTop, yTop, zTop: D3DVALUE;
      dwApply: DWORD): HResult; stdcall;
    function SetPosition(x, y, z: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetRolloffFactor(flRolloffFactor: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetVelocity(x, y, z: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function CommitDeferredSettings: HResult; stdcall;
  end;

  IDirectSound3DBuffer = interface(IUnknown)
    ['{279AFA86-4981-11CE-A521-0020AF0BE560}']
    function GetAllParameters(var lpDs3dBuffer: DS3DBUFFER): HResult; stdcall;
    function GetConeAngles(var lpdwInsideConeAngle, lpdwOutsideConeAngle: DWORD): HResult; stdcall;
    function GetConeOrientation(var lpvOrientation: D3DVECTOR): HResult; stdcall;
    function GetConeOutsideVolume(var lplConeOutsideVolume: Longint): HResult; stdcall;
    function GetMaxDistance(var lpflMaxDistance: D3DVALUE): HResult; stdcall;
    function GetMinDistance(var lpflMinDistance: D3DVALUE): HResult; stdcall;
    function GetMode(var lpdwMode: DWORD): HResult; stdcall;
    function GetPosition(var lpvPosition: D3DVECTOR): HResult; stdcall;
    function GetVelocity(var lpvVelocity: D3DVECTOR): HResult; stdcall;
    function SetAllParameters(const lpcDs3dBuffer: DS3DBUFFER; dwApply: DWORD): HResult; stdcall;
    function SetConeAngles(dwInsideConeAngle, dwOutsideConeAngle, dwApply: DWORD): HResult; stdcall;
    function SetConeOrientation(x, y, z: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetConeOutsideVolume(lConeOutsideVolume: Longint; dwApply: DWORD): HResult; stdcall;
    function SetMaxDistance(flMaxDistance: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetMinDistance(flMinDistance: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetMode(dwMode, dwApply: DWORD): HResult; stdcall;
    function SetPosition(x, y, z: D3DVALUE; dwApply: DWORD): HResult; stdcall;
    function SetVelocity(x, y, z: D3DVALUE; dwApply: DWORD): HResult; stdcall;
  end;

  IDirectSoundCapture = interface(IUnknown)
    function CreateCaptureBuffer(const lpDSCBufferDesc: DSCBUFFERDESC;
      out lplpDirectSoundCaptureBuffer: IDirectSoundCaptureBuffer; pUnkOuter: IUnknown): HResult; stdcall;
    function GetCaps(var lpDSCCaps: DSCCAPS): HResult; stdcall;
    function Initialize(lpGuid: PGUID): HResult; stdcall;
  end;

  IDirectSoundCaptureBuffer = interface(IUnknown)
    ['{B0210782-89CD-11D0-AF08-00A0C925CD16}']
    function GetCaps(var lpDSCBCaps: DSCBCAPS): HResult; stdcall;
    function GetCurrentPosition(var lpdwCapturePosition, lpdwReadPosition: DWORD): HResult; stdcall;
    function GetFormat(var lpwfxFormat: TWaveFormatEx; dwSizeAllocated: DWORD;
      var lpdwSizeWritten: DWORD): HResult; stdcall;
    function GetStatus(var lpdwStatus: DWORD): HResult; stdcall;
    function Initialize(lpDirectSoundCapture: IDirectSoundCapture;
      const lpcDSCBufferDesc: DSCBUFFERDESC): HResult; stdcall;
    function Lock(dwReadCursor, dwReadBytes: DWORD; var lplpvAudioPtr1: Pointer;
      var lpdwAudioBytes1: DWORD; var lplpvAudioPtr2: Pointer; var lpdwAudioBytes2: DWORD;
      dwFlags: DWORD): HResult; stdcall;
    function Start(dwFlags: DWORD): HResult; stdcall;
    function Stop: HResult; stdcall;
    function Unlock(lpvAudioPtr1: Pointer; dwAudioBytes1: DWORD; lpvAudioPtr2: Pointer;
      dwAudioBytes2: DWORD): HResult; stdcall;
  end;

  IDirectSoundNotify = interface(IUnknown)
    ['{B0210783-89CD-11D0-AF08-00A0C925CD16}']
    function SetNotificationPositions(cPositionNotifies: DWORD; const lpcPositionNotifies): HResult; stdcall;
  end;

  IKsPropertySet = interface(IUnknown)
    ['{31EFAC30-515C-11D0-A9AA-00AA0061BE93}']
    function Get(const rguidPropSet: TGUID; ulId: DWORD; var pInstanceData; ulInstanceLength: DWORD;
      var pPropertyData; ulDataLength: DWORD; var pulBytesReturned: DWORD): HResult; stdcall;
    function Set_(const rguidPropSet: TGUID; ulId: DWORD; var pInstanceData; ulInstanceLength: DWORD;
      var pPropertyData; ulDataLength: DWORD): HResult; stdcall;
    function QuerySupport(const rguidPropSet: TGUID; ulId: DWORD; var pulTypeSupport: DWORD): HResult; stdcall;
  end;

function DSSPEAKER_COMBINED(c, g: Byte): DWORD;
function DSSPEAKER_CONFIG(a: DWORD): Byte;
function DSSPEAKER_GEOMETRY(a: DWORD): Byte;

implementation

function DSSPEAKER_COMBINED(c, g: Byte): DWORD;
begin
  Result := c or (g shl 16);
end;

function DSSPEAKER_CONFIG(a: DWORD): Byte;
begin
  Result := Byte(a);
end;

function DSSPEAKER_GEOMETRY(a: DWORD): Byte;
begin
  Result := Byte(a shr 16);
end;

end.
