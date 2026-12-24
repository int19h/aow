unit Sign;

{ Sign of AoWEPACK.dpl: recovered bodies and original instance layouts.
  Remaining inherited declaration constraints are documented at local ABI adapters. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, ILTer, AoWE;

type THashFit = record end;
  TSign = class;
  TSignResource = class;
  TUpdateSignTE = class;


  { TSign (instance size 56, VMT 557A4098): +$30 FText, +$34 FTextSeen. }
  TSign = class(TStructure)
  public
    FText: TStringList;
    FTextSeen: TBitList;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetOverlay(Index: Integer): Shortint; override;
    procedure Select; override;
    function GetTextSeen(Player: Shortint): Boolean;
    procedure SetText(Text: TStrings);
    function CanChangeText: Boolean;
    function ChangeText(Player: Integer; Text: TStrings): Boolean;
  private FHashFit_h1OVPMTPM: THashFit; public property HashFit: THashFit read FHashFit_h1OVPMTPM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TSignResource (instance size 100, VMT 557A42EC) }
  TSignResource = class(TStructureResource)
  protected
    procedure Show(X, Y: Integer; const SurfaceDesc: TSurfaceDesc; Structure: TStructure); override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    class function ResourceEditName: string; override;
    function ResourceUserClassID: Integer; override;
  end;

  { TUpdateSignTE (instance size 24, VMT 557A43DC): +$10 FText, +$14 FXhx, +$15 FYhx, +$16 FLhx. }
  TUpdateSignTE = class(TTokenEvent)
  public
    FText: TStringList;
    FXhx: Shortint;
    FYhx: Shortint;
    FLhx: Shortint;
    F_UpdateSignTE_17: array[0..0] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult; override;
  private FHashFit_h4LNSNPXW: THashFit; public property HashFit: THashFit read FHashFit_h4LNSNPXW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure RegisterSign(AEngine: TEngine);

implementation

type
  PAoWHSMap = ^TAoWHSMap;
  PSignSurfaceDesc = ^TSurfaceDesc;
  TSignMapFields = packed record
    Reserved: array[0..163] of Byte;
    CurrentPlayer, SeatedPlayer: Shortint;
    ReservedA6: array[$A6..$139] of Byte;
    StorageType: Byte;
  end;



constructor TSign.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FText := TStringList.Create;
  FTextSeen := TBitList.Create;
end;

destructor TSign.Destroy;
begin
  FText.Free;
  FTextSeen.Free;
  inherited Destroy;
end;

class function TSign.ClassID: Integer;
begin Result := $20102; end;

function TSign.GetOverlay(Index: Integer): Shortint;
begin
  Result := -1;
end;

procedure TSign.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStrings(FText, 7);
  if (AoWE.AoWHSMap <> nil) and (TSignMapFields(Pointer(AoWE.AoWHSMap)^).StorageType <> 1) then
    Stream.rwStreamProc(8, FTextSeen.LoadFromStream, FTextSeen.SaveToStream);
end;

function TSign.GetTextSeen(Player: Shortint): Boolean;
begin Result := FTextSeen[Player]; end;

procedure TSign.SetText(Text: TStrings);
begin FText.Assign(Text); Update; end;

procedure TSign.Select;
begin
  inherited Select;
  if not (msEditting in AoWE.AoWHSMap.Status) then FTextSeen[TSignMapFields(Pointer(AoWE.AoWHSMap)^).SeatedPlayer] := True;
end;

function TSign.CanChangeText: Boolean;
var
  ArmyHS: TArmyHS;
begin
  ArmyHS := TAoWMapField(Owner).GetArmyHS;
  Result := (ArmyHS <> nil) and (Byte(TArmy(ArmyHS.FArmy).FPlayer) =
    Byte(TSignMapFields(Pointer(AoWE.AoWHSMap)^).SeatedPlayer));
end;

function TSign.ChangeText(Player: Integer; Text: TStrings): Boolean;
var
  Event: TUpdateSignTE;
begin
  if not TPlayerList(AoWE.AoWHSMap.FPlayers).GetPlayers(Player).GetBusy and CanChangeText then
  begin
    Event := TUpdateSignTE.Create(nil);
    Event.FXhx := GetXhx;
    Event.FYhx := GetYhx;
    Event.FLhx := GetLhx;
    Event.FText.Assign(Text);
    TTokenManager(AoWE.AoWHSMap.FTokenManager).GetTokenControl(Player).AddEvent(Event);
    Event.Release;
    Result := True;
  end
  else Result := False;
end;

constructor TSignResource.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FConnectRoads := False;
  FTerrainBound := False;
end;

class function TSignResource.ClassID: Integer;
begin Result := $20103; end;

class function TSignResource.ResourceEditName: string;
begin Result := TranslateRStr(SignRStr); end;

function TSignResource.ResourceUserClassID: Integer;
begin Result := $20102; end;

procedure TSignResource.Show(X, Y: Integer; const SurfaceDesc: TSurfaceDesc; Structure: TStructure);
var
  Sequence: TImageSequence;
  Index, Offset, Image: Integer;
  Animate: Boolean;
begin
  if FImageSequenceList <> nil then
  begin
    Index := TSign(Structure).ImageIndex;
    Offset := TMapField(TSign(Structure).Owner).Xhx + TMapField(TSign(Structure).Owner).Yhx * 16;
    Animate := (TSignMapFields(Pointer(AoWE.AoWHSMap)^).SeatedPlayer < 0) or
      not TSign(Structure).GetTextSeen(TSignMapFields(Pointer(AoWE.AoWHSMap)^).SeatedPlayer);
    if Index < FImageSequenceList.Count then Sequence := TImageSequence(FImageSequenceList.List^[Index])
    else Sequence := nil;
    while Sequence <> nil do
    begin
      if Animate then Image := Sequence.GetFrameIndex(AoWE.AoWHSMap.Frame, Offset)
      else Image := Sequence.GetUnloopedFrameIndex(0);
      if Image <> -1 then
        if TSign(Structure).GetSelected and (AoWE.AoWHSMap.Frame and 6 = 6) then
          Sequence.ImageLibrary[Image].ShowTransparent(X + Sequence.dXshift, Y + Sequence.dYshift, SurfaceDesc)
        else
          Sequence.ImageLibrary[Image].Show(X + Sequence.dXshift, Y + Sequence.dYshift, SurfaceDesc);
      Sequence := Sequence.Next;
    end;
  end;
end;

constructor TUpdateSignTE.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FText := TStringList.Create; end;

destructor TUpdateSignTE.Destroy;
begin FText.Free; inherited Destroy; end;

class function TUpdateSignTE.ClassID: Integer;
begin Result := $2010F; end;

procedure TUpdateSignTE.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStrings(FText, 15);
  Stream.rwByte(Byte(FXhx), 16);
  Stream.rwByte(Byte(FYhx), 17);
  Stream.rwByte(Byte(FLhx), 18);
end;

function TUpdateSignTE.Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult;
var
  Sign: TSign;
begin
  Sign := TSign(AoWE.AoWHSMap.MapContainer.GetField(FXhx, FYhx, FLhx).FindOwnedChild($20102));
  if Sign <> nil then
  begin
    Sign.SetText(FText);
    Sign.FTextSeen.Clear;
    Sign.FTextSeen[TSignMapFields(Pointer(AoWE.AoWHSMap)^).CurrentPlayer] := True;
    Result := erDone;
  end
  else Result := erDoneHalt;
end;

procedure RegisterSign(AEngine: TEngine);
begin AEngine.RegisterEClasses([TSign, TSignResource, TUpdateSignTE]); end;


initialization
finalization

end.
