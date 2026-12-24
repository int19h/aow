unit FlagEvents;

{ Draft declarations of FlagEvents, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Trigger players, message text and help-file references recovered from the original. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, EventLog, AoWE;

type THashFit = record end;
  TFlagEvent = class;
  TFlagEventResource = class;
  TFlagMessageEventLog = class;
  TFlagMessageEvent = class;
  TFlagMessageEventResource = class;
  TTutorialMessageEvent = class;
  TTutorialMessageEventResource = class;

  TFlagEventTriggerMode = (etmInstant, etmNewTurn);  { ot=1 }

  { TFlagEvent (instance size 24, VMT 557D085C):
    +$10 FTriggerMode, +$14 FTriggerPlayers (player 1 is bit 0). }
  TFlagEvent = class(TMapObject)
  public
    FTriggerMode: TFlagEventTriggerMode;
    FReserved11: array[0..2] of Byte;
    FTriggerPlayers: Integer;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    procedure MapFieldMsgProc(var Msg: HSEngine.TMapFieldMsg); override;
    function CanSelect(Xhp, Yhp: Integer): Boolean; override;
    function CanPlace(MapContainer: HSEngine.TMapContainer; Xhx, Yhx, Lhx: Shortint): Boolean; override;
    function Trigger(Player: Shortint): Boolean; virtual; { +11C }
    function GetTriggerPlayer(Player: Shortint): Boolean;
    procedure SetTriggerPlayer(Player: Shortint; Value: Boolean);
    procedure UpdateInstantTrigger;
    procedure UpdateNewTurnTrigger(Player: Shortint);
  private FHashFit_h2WNRZSTS: THashFit; public property HashFit: THashFit read FHashFit_h2WNRZSTS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFlagEventResource (instance size 52, VMT 557D09F0): no additional fields. }
  TFlagEventResource = class(TMapObjectResource)
  protected
    procedure SetLevel(Value: Byte); override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFlagMessageEventLog (instance size 36, VMT 557D0AE4): no additional fields. }
  TFlagMessageEventLog = class(THelpMessageEventLog)
  public
  end;

  { TFlagMessageEvent (instance size 32, VMT 557D0BE8): +$18 FHelpFileName, +$1C FMessage. }
  TFlagMessageEvent = class(TFlagEvent)
  public
    FHelpFileName: string;
    FMessage: TStringList;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function Trigger(Player: Shortint): Boolean; override;
  private FHashFit_h0CWQRRPK: THashFit; public property HashFit: THashFit read FHashFit_h0CWQRRPK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFlagMessageEventResource (instance size 52, VMT 557D0D9C): no additional fields. }
  TFlagMessageEventResource = class(TFlagEventResource)
  public
    function ResourceUserClassID: Integer; override;
    class function ResourceEditName: string; override;
    class function ClassID: Integer; override;
  end;

  { TTutorialMessageEvent (instance size 28, VMT 557D0EA0): +$18 FMessage. }
  TTutorialMessageEvent = class(TFlagEvent)
  public
    FMessage: TStringList;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function Trigger(Player: Shortint): Boolean; override;
  private FHashFit_h7VURTQOK: THashFit; public property HashFit: THashFit read FHashFit_h7VURTQOK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TTutorialMessageEventResource (instance size 52, VMT 557D104C): no additional fields. }
  TTutorialMessageEventResource = class(TFlagEventResource)
  public
    function ResourceUserClassID: Integer; override;
    class function ResourceEditName: string; override;
    class function ClassID: Integer; override;
  end;

procedure RegisterFlagEvents(AEngine: TEngine);

implementation

procedure TFlagEvent.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FTriggerPlayers, 30);
  Stream.rwData(FTriggerMode, SizeOf(FTriggerMode), 31);
end;

function TFlagEvent.CanPlace(MapContainer: HSEngine.TMapContainer; Xhx, Yhx, Lhx: Shortint): Boolean;
begin
  Result := True;
end;

function TFlagEvent.CanSelect(Xhp, Yhp: Integer): Boolean;
begin
  Result := msEditting in AoWHSMap.Status;
end;

function TFlagEvent.GetTriggerPlayer(Player: Shortint): Boolean;
begin
  Result := (Player > 0) and ((FTriggerPlayers and (1 shl (Player - 1))) <> 0);
end;

procedure TFlagEvent.SetTriggerPlayer(Player: Shortint; Value: Boolean);
begin
  if Player > 0 then
    if not Value then
      FTriggerPlayers := FTriggerPlayers and not (1 shl (Player - 1))
    else
      FTriggerPlayers := FTriggerPlayers or (1 shl (Player - 1));
end;

function TFlagEvent.Trigger(Player: Shortint): Boolean;
begin
  Result := True;
end;

procedure TFlagEvent.UpdateInstantTrigger;
var
  Player: Shortint;
begin
  Player := TAoWMapField(Owner).GetPlayer;
  if (Player <> -1) and GetTriggerPlayer(Player) and Trigger(Player) then
    SetTriggerPlayer(Player, False);
end;

procedure TFlagEvent.UpdateNewTurnTrigger(Player: Shortint);
begin
  if (Player = TAoWMapField(Owner).GetPlayer) and
    GetTriggerPlayer(Player) and Trigger(Player) then
    SetTriggerPlayer(Player, False);
end;

procedure TFlagEvent.MapFieldMsgProc(var Msg: HSEngine.TMapFieldMsg);
begin
  inherited MapFieldMsgProc(Msg);
  if (Msg.MsgID = $110D) and (FTriggerMode = etmInstant) then
    UpdateInstantTrigger;
end;

procedure TFlagEvent.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if (Msg.MsgID = $20020003) and (FTriggerMode = etmNewTurn) then
    UpdateNewTurnTrigger(Shortint(Msg.Value));
end;

procedure TFlagEvent.Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc);
begin
  if msEditting in AoWHSMap.Status then inherited Show(XhpSurf, YhpSurf, SurfaceDesc);
end;

constructor TFlagEventResource.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  Level := 27;
end;

procedure TFlagEventResource.SetLevel(Value: Byte);
begin
  inherited SetLevel(27);
end;

constructor TFlagMessageEvent.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FMessage := TStringList.Create;
end;

destructor TFlagMessageEvent.Destroy;
begin
  FMessage.Free;
  inherited Destroy;
end;

class function TFlagMessageEvent.ClassID: Integer;
begin
  Result := $2056D;
end;

procedure TFlagMessageEvent.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStrings(FMessage, 40);
  Stream.rwString(FHelpFileName, 41);
end;

function TFlagMessageEvent.Trigger(Player: Shortint): Boolean;
var Log: TFlagMessageEventLog;
begin
  if AoWHSMap.FSeatedPlayer = Player then
  begin
    Log := TFlagMessageEventLog.Create(nil);
    Log.FHelpFileName := FHelpFileName;
    Log.FMessage.Text := FMessage.Text;
    AoWHSMap.TriggerExecuteEventLog(Log, FTriggerMode = etmInstant, nil);
    Log.Release;
  end;
  Result := True;
end;

class function TFlagMessageEventResource.ClassID: Integer;
begin
  Result := $2056E;
end;

class function TFlagMessageEventResource.ResourceEditName: string;
begin
  Result := AoWE.TranslateRStr(FlagMessageEventRStr);
end;

function TFlagMessageEventResource.ResourceUserClassID: Integer;
begin
  Result := $2056D;
end;

constructor TTutorialMessageEvent.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FMessage := TStringList.Create;
end;

destructor TTutorialMessageEvent.Destroy;
begin
  FMessage.Free;
  inherited Destroy;
end;

class function TTutorialMessageEvent.ClassID: Integer;
begin
  Result := $2056B;
end;

procedure TTutorialMessageEvent.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStrings(FMessage, 40);
end;

function TTutorialMessageEvent.Trigger(Player: Shortint): Boolean;
var Log: TTutorialMessageEventLog;
begin
  if AoWHSMap.FSeatedPlayer = Player then
  begin
    Log := TTutorialMessageEventLog.Create(nil);
    Log.FMessage.Text := FMessage.Text;
    AoWHSMap.TriggerExecuteEventLog(Log, FTriggerMode = etmInstant, nil);
    Log.Release;
  end;
  Result := True;
end;

class function TTutorialMessageEventResource.ClassID: Integer;
begin
  Result := $2056C;
end;

class function TTutorialMessageEventResource.ResourceEditName: string;
begin
  Result := AoWE.TranslateRStr(TutorialMessageEventRStr);
end;

function TTutorialMessageEventResource.ResourceUserClassID: Integer;
begin
  Result := $2056B;
end;

procedure RegisterFlagEvents(AEngine: TEngine);
begin
  AEngine.RegisterEClasses([TFlagMessageEvent, TFlagMessageEventResource,
    TTutorialMessageEvent, TTutorialMessageEventResource]);
end;

initialization
finalization

end.
