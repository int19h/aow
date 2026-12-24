unit GlobalEnchantmentSpells;

{ GlobalEnchantmentSpells, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json.
  Global enchantments and their spell effects recovered from the original code. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, Animation, Terrain, AoWE;

type THashFit = record end;
  TGlobalEnchantmentSpellTE = class;
  TGlobalEnchantmentSpell = class;
  TEnchantedRoadsEnchantment = class;
  TEnchantedRoads = class;
  TAirMasteryEnchantment = class;
  TAirMastery = class;
  TWaterMasteryEnchantment = class;
  TWaterMastery = class;
  THatredEnchantment = class;
  THatred = class;
  THarmonyEnchantment = class;
  THarmony = class;
  TPowerLeakEnchantment = class;
  TPowerLeak = class;
  TFloodControl = class;
  TFloodEnchantment = class;
  TFlood = class;
  TLifeMasteryEnchantment = class;
  TLifeMastery = class;
  TDeathMasteryEnchantment = class;
  TDeathMastery = class;
  TFireMasteryEnchantment = class;
  TFireMastery = class;
  TEarthMasteryEnchantment = class;
  TEarthMastery = class;
  TSpellWardEnchantment = class;
  TSpellWard = class;


  { TGlobalEnchantmentSpellTE (instance size 36, VMT 557ED91C): $20 FEnchantment. }
  TGlobalEnchantmentSpellTE = class(TSpellTE)
  private
    FEnchantment: TGlobalEnchantment; { $20 }
  protected
    function Validate(Source: TAbstractUnit): Boolean; override;
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
  public
    destructor Destroy; override;
    class function ClassID: Integer; override;
    property Enchantment: TGlobalEnchantment read FEnchantment;
  end;

  { TGlobalEnchantmentSpell (instance size 56, VMT 557EDA18): $34 FAIBasePriority. }
  TGlobalEnchantmentSpell = class(TSpell)
  public
    FAIBasePriority: Integer; { $34 }
    constructor Create(AOwner: Engine.TECustomNode); override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    procedure AIPrefetchCastSpellActions(Source: TAbstractUnit; Actions: TAICastSpellActionList); override;
    function AIExecuteCastSpellAction(Source: TAbstractUnit): Boolean; override;
    function CanActivate(Source: TAbstractUnit; var MessageText: string): Boolean; override;
    function Activate(Source: TAbstractUnit): Boolean; override;
    function AICanCastSpell(Source: TAbstractUnit): Boolean; virtual; { +09C }
    function CreateEnchantment: TGlobalEnchantment; virtual; { +0A0 }
    procedure SetupEnchantment(Source: TAbstractUnit; Enchantment: TGlobalEnchantment); virtual; { +0A4 }
    function AIUpkeepPriority: Integer;
  private FHashFit_h3UNMMSTY: THashFit; public property HashFit: THashFit read FHashFit_h3UNMMSTY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEnchantedRoadsEnchantment (instance size 36, VMT 557EDB5C) }
  TEnchantedRoadsEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h8SXWLPQJ: THashFit; public property HashFit: THashFit read FHashFit_h8SXWLPQJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEnchantedRoads (instance size 56, VMT 557EDC88) }
  TEnchantedRoads = class(TGlobalEnchantmentSpell)
  protected
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
    procedure ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TAirMasteryEnchantment (instance size 36, VMT 557EDDBC) }
  TAirMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h8JYJNLQQ: THashFit; public property HashFit: THashFit read FHashFit_h8JYJNLQQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TAirMastery (instance size 56, VMT 557EDEE0) }
  TAirMastery = class(TGlobalEnchantmentSpell)
  protected
    procedure ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TWaterMasteryEnchantment (instance size 36, VMT 557EE00C) }
  TWaterMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h4TXVWTMS: THashFit; public property HashFit: THashFit read FHashFit_h4TXVWTMS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWaterMastery (instance size 56, VMT 557EE138) }
  TWaterMastery = class(TGlobalEnchantmentSpell)
  public
    function CreateEnchantment: TGlobalEnchantment; override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { THatredEnchantment (instance size 40, VMT 557EE268): $24 FDaysActive. }
  THatredEnchantment = class(TGlobalEnchantment)
  public
    FDaysActive: Integer; { $24 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
    procedure NewDay;
  private FHashFit_h7RQSRJKY: THashFit; public property HashFit: THashFit read FHashFit_h7RQSRJKY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { THatred (instance size 56, VMT 557EE384) }
  THatred = class(TGlobalEnchantmentSpell)
  public
    function CreateEnchantment: TGlobalEnchantment; override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { THarmonyEnchantment (instance size 40, VMT 557EE4A8): $24 FDaysActive. }
  THarmonyEnchantment = class(TGlobalEnchantment)
  public
    FDaysActive: Integer; { $24 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
    procedure NewDay;
  private FHashFit_h04ZVJQVX: THashFit; public property HashFit: THashFit read FHashFit_h04ZVJQVX; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { THarmony (instance size 56, VMT 557EE5C8) }
  THarmony = class(TGlobalEnchantmentSpell)
  public
    function CreateEnchantment: TGlobalEnchantment; override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TPowerLeakEnchantment (instance size 36, VMT 557EE6F0) }
  TPowerLeakEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h1ROVRUSW: THashFit; public property HashFit: THashFit read FHashFit_h1ROVRUSW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TPowerLeak (instance size 56, VMT 557EE814) }
  TPowerLeak = class(TGlobalEnchantmentSpell)
  public
    function CreateEnchantment: TGlobalEnchantment; override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  PFloodTerrainArray = ^TFloodTerrainArray;
  TFloodTerrainArray = array[0..MaxInt - 1] of Shortint;

  { TFloodControl (instance size 20, VMT 557EE93C): $08 FWidth, $0C FHeight, $10 FOriginalTerrain. }
  TFloodControl = class(TEObject)
  public
    FWidth: Integer; { $08 }
    FHeight: Integer; { $0C }
    FOriginalTerrain: PFloodTerrainArray; { $10 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Setup;
    procedure Flood;
    procedure Restore;
  private FHashFit_h0WVZZTQM: THashFit; public property HashFit: THashFit read FHashFit_h0WVZZTQM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFloodEnchantment (instance size 48, VMT 557EEA10): $24 FRemoved, $25 FRestoreDays, $26 FDispelPlayer, $28 FTurnsActive, $2C FFloodControl. }
  TFloodEnchantment = class(TGlobalEnchantment)
  public
    FRemoved: Boolean; { $24 }
    FRestoreDays: Shortint; { $25 }
    FDispelPlayer: Shortint; { $26 }
    FReserved: Byte; { $27 alignment }
    FTurnsActive: Integer; { $28 }
    FFloodControl: TFloodControl; { $2C }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetName: string; override;
    function GetUpkeep: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function CanDeactivate(Player: Byte; var Reason: string): Boolean; override;
    function Deactivate(Player: Byte): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
    function DaysBeforeActive: Integer;
    procedure NewTurn;
  private FHashFit_h2WWNMUOJ: THashFit; public property HashFit: THashFit read FHashFit_h2WWNMUOJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFlood (instance size 56, VMT 557EEB2C) }
  TFlood = class(TGlobalEnchantmentSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
    procedure ShowAnimation(Anim, XhpSurf, YhpSurf, SurfaceDesc: Integer);  { signature guessed }
  private FHashFit_h5WQNNYNR: THashFit; public property HashFit: THashFit read FHashFit_h5WQNNYNR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TLifeMasteryEnchantment (instance size 36, VMT 557EEC4C) }
  TLifeMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h2MVNNVSW: THashFit; public property HashFit: THashFit read FHashFit_h2MVNNVSW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TLifeMastery (instance size 56, VMT 557EED74) }
  TLifeMastery = class(TGlobalEnchantmentSpell)
  public
    function CreateEnchantment: TGlobalEnchantment; override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TDeathMasteryEnchantment (instance size 36, VMT 557EEEA4) }
  TDeathMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
    procedure NewTurn(Player: Shortint);
  private FHashFit_h3VTQRPSR: THashFit; public property HashFit: THashFit read FHashFit_h3VTQRPSR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDeathMastery (instance size 56, VMT 557EEFD0) }
  TDeathMastery = class(TGlobalEnchantmentSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
    procedure ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
  private FHashFit_h6XPMYJPJ: THashFit; public property HashFit: THashFit read FHashFit_h6XPMYJPJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFireMasteryEnchantment (instance size 36, VMT 557EF100) }
  TFireMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
    procedure UpdateFire(Factor: Integer; Explosions: Boolean);
  private FHashFit_h6WWMPLMK: THashFit; public property HashFit: THashFit read FHashFit_h6WWMPLMK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFireMastery (instance size 56, VMT 557EF228) }
  TFireMastery = class(TGlobalEnchantmentSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
    procedure ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
  private FHashFit_h4PXUQYON: THashFit; public property HashFit: THashFit read FHashFit_h4PXUQYON; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEarthMasteryEnchantment (instance size 36, VMT 557EF358) }
  TEarthMasteryEnchantment = class(TGlobalEnchantment)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAIUpkeepPriority: Integer; override;
    function Deactivate(Player: Byte): Boolean; override;
    function CanActivate(Player: Shortint; var Reason: string): Boolean; override;
    function Activate(Player: Shortint): Boolean; override;
  private FHashFit_h9WVMJQPS: THashFit; public property HashFit: THashFit read FHashFit_h9WVMJQPS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEarthMastery (instance size 56, VMT 557EF484) }
  TEarthMastery = class(TGlobalEnchantmentSpell)
  protected
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
    procedure ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TSpellWardEnchantment (instance size 36, VMT 557EF5B4) }
  TSpellWardEnchantment = class(TGlobalEnchantment)
  protected
    function GetAIUpkeepPriority: Integer; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
  end;

  { TSpellWard (instance size 56, VMT 557EF6D8) }
  TSpellWard = class(TGlobalEnchantmentSpell)
  protected
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    function CreateEnchantment: TGlobalEnchantment; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

procedure RegisterGlobalEnchantmentSpells(AEngine: TAoWEngine);
procedure UnregisterGlobalEnchantmentSpells(AEngine: TAoWEngine);

implementation

type
  PAoWMap = ^TAoWHSMap;
  PAoWSet = ^TAoWHSSet;
  PAoWEngine = ^TAoWEngine;


procedure NotifySpellSphere(Player: Shortint; Sphere: TMagicSphere);
var
  Msg: TEMsg;
begin
  InitMsg(Msg, $20020102, nil);
  Msg.Param[0] := Player;
  Msg.Param[1] := Ord(Sphere);
  AoWE.AoWHSMap.SendMsg(Msg, nil);
end;

destructor TGlobalEnchantmentSpellTE.Destroy;
begin
  if FEnchantment <> nil then
  begin
    FEnchantment.Release;
    FEnchantment := nil;
  end;
  inherited Destroy;
end;

class function TGlobalEnchantmentSpellTE.ClassID: Integer;
begin
  Result := $21312;
end;

procedure TGlobalEnchantmentSpellTE.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwCreateEObject(FEnchantment, nil, $19);
end;

function TGlobalEnchantmentSpellTE.Validate(Source: TAbstractUnit): Boolean;
var
  Reason: string;
begin
  Result := inherited Validate(Source);
  Result := Result and FEnchantment.CanCast(Source.FPlayer, Reason);
end;

function TGlobalEnchantmentSpellTE.Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
begin
  Result := inherited Process(Source, ExecuteCount);
end;

constructor TGlobalEnchantmentSpell.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAIBasePriority := -1;
end;

function TGlobalEnchantmentSpell.CreateEnchantment: TGlobalEnchantment;
begin
  Result := nil;
end;

procedure TGlobalEnchantmentSpell.SetupEnchantment(Source: TAbstractUnit; Enchantment: TGlobalEnchantment);
begin
  Enchantment.FEnchantmentManaUpkeep := FManaUpkeep;
end;

function TGlobalEnchantmentSpell.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
begin
  if ExecuteCount = 0 then TGlobalEnchantmentSpellTE(Event).FEnchantment.Cast(Source.FPlayer);
  Result := False;
end;

function TGlobalEnchantmentSpell.CanActivate(Source: TAbstractUnit; var MessageText: string): Boolean;
var
  Enchantment: TGlobalEnchantment;
begin
  Result := inherited CanActivate(Source, MessageText);
  if Result then
    if not (getSpellWard in AoWE.AoWHSMap.FGlobalMagicControl.FActiveEnchantments) then
    begin
      Enchantment := CreateEnchantment;
      if Enchantment <> nil then
      begin
        SetupEnchantment(Source, Enchantment);
        Result := Enchantment.CanCast(Source.FPlayer, MessageText);
        Enchantment.Release;
      end;
    end
    else
    begin
      Result := False;
      MessageText := TranslateRStr(AoWE.CannotCastGlobalEnchantmentWhenSpellWardIsActiveRStr);
    end;
end;

function TGlobalEnchantmentSpell.Activate(Source: TAbstractUnit): Boolean;
var
  Event: TGlobalEnchantmentSpellTE;
  Reason: string;
begin
  if CanActivate(Source, Reason) and not AoWE.AoWHSMap.FPlayers.GetPlayers(Source.FPlayer).GetBusy then
  begin
    Event := TGlobalEnchantmentSpellTE.Create(nil);
    Event.Initialize(FSpellID, Source.FPlayer, Source.FUnitID, FBaseManaCost);
    Event.FEnchantment := CreateEnchantment;
    SetupEnchantment(Source, Event.FEnchantment);
    AoWE.AoWHSMap.FTokenManager.GetTokenControl(Source.FPlayer).AddEvent(Event);
    Event.Release;
    Result := True;
  end
  else Result := False;
end;

function TGlobalEnchantmentSpell.AICanCastSpell(Source: TAbstractUnit): Boolean;
var
  Reason: string;
begin
  Result := (FAIBasePriority <> -1) and THero(Source).CanCastSpell(FSpellID, Reason);
  Result := Result and CanActivate(Source, Reason);
end;

function TGlobalEnchantmentSpell.AIUpkeepPriority: Integer;
var
  Enchantment: TGlobalEnchantment;
begin
  { Original creates the base enchantment here. }
  Enchantment := TGlobalEnchantment.Create(nil);
  Result := Enchantment.GetAIUpkeepPriority;
  Enchantment.Release;
end;

procedure TGlobalEnchantmentSpell.AIPrefetchCastSpellActions(Source: TAbstractUnit; Actions: TAICastSpellActionList);
var
  Action: TAICastSpellAction;
begin
  if AICanCastSpell(Source) and AIRequestCastSpellExpense(Source, FBaseManaCost, FManaUpkeep, AIUpkeepPriority) then
  begin
    Action := CreateCastSpellAction;
    SetupCastSpellAction(Source, Action);
    Action.FPriority := FAIBasePriority;
    Action.SetOwner(Actions);
  end;
end;

function TGlobalEnchantmentSpell.AIExecuteCastSpellAction(Source: TAbstractUnit): Boolean;
var
  Reason: string;
begin
  if AICanCastSpell(Source) then
  begin
    AICastSpellExpenseMade(Source, FBaseManaCost, FManaUpkeep, AIUpkeepPriority);
    with THero(Source) do
      if CanCastSpellInstantly(FSpellID, FBaseManaCost, Reason) then
        Result := Self.Activate(Source)
      else if FCastingSpellID <> FSpellID then
      begin
        ExecuteStartCasting(FSpellID);
        Result := True;
      end
      else Result := True;
  end
  else Result := False;
end;

constructor TEnchantedRoadsEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.EnchantedRoadsRStr);
  FEnchantmentType := getNone;
  FDispelMana := 50;
end;

class function TEnchantedRoadsEnchantment.ClassID: Integer;
begin
  Result := $21313;
end;

function TEnchantedRoadsEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 900;
end;

function TEnchantedRoadsEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result and (petEnchantedRoads in AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments) then
  begin
    Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
    Result := False;
  end;
end;

function TEnchantedRoadsEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments + [petEnchantedRoads]);
  Result := True;
end;

function TEnchantedRoadsEnchantment.Deactivate(Player: Byte): Boolean;
begin
  inherited Deactivate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments - [petEnchantedRoads]);
  Result := True;
end;

constructor TEnchantedRoads.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.EnchantedRoadsRStr);
  FSpellID := 44;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 3;
  FMagicSphere := msEarth;
  FCastDuration := 20;
  FAIBasePriority := 750;
end;

procedure TEnchantedRoads.ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  X, MaxX, Y, MaxY, Xhp, Yhp, FieldStep: Integer;
  MapLevel: TMapLevel;
  MapF: TAoWMapField;
begin
  MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(AoWE.AoWHSMap.ViewL);
  FieldStep := MapLevel.FHNOffsets[0, 4];
  MaxX := AoWE.AoWHSMap.ViewXhx + AoWE.AoWHSMap.ViewWidthHX - 1;
  MaxY := AoWE.AoWHSMap.ViewYhx + AoWE.AoWHSMap.ViewHeightHX - 1;
  for X := AoWE.AoWHSMap.ViewXhx to MaxX do
  begin
    HXtoHP(X, AoWE.AoWHSMap.ViewYhx, Xhp, Yhp);
    Xhp := Xhp - XhpSurf + 16;
    Yhp := Yhp - YhpSurf + 16;
    MapF := TAoWMapField(MapLevel.GetField(X, AoWE.AoWHSMap.ViewYhx));
    for Y := AoWE.AoWHSMap.ViewYhx to MaxY do
    begin
      if (MapF.OverlayType = 4) and (AoWE.AoWHSMap.FSeatedPlayer <> -1) and
        MapF.GetExplored(AoWE.AoWHSMap.FSeatedPlayer) then
        FCastImages.Show(0, Xhp, Yhp,
          Anim.FFrameCounter - ((MapF.Xhx + MapF.Yhx * 8 + WordRec(LongRec(MapF.FFieldFlags).Hi).Lo) and 15), SurfaceDesc);
      MapF := TAoWMapField(Integer(MapF) + FieldStep);
      Inc(Yhp, 32);
    end;
  end;
  if Anim.FFrameCounter = 50 then Anim.Destroy;
end;

function TEnchantedRoads.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; { TAnimView cast picks the Activate override position. }
var
  X, Y, L: Shortint;
  Anim: TAnimation;
  Twinkle: TTwinkleAnimation;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  Anim := TAnimation.Create(nil);
  Anim.FAnimationLevel := 27;
  Anim.FOnShow := ShowAnimation;
  Anim.FAnimationMap := AoWE.AoWHSMap;
  Anim.Activate;
  Twinkle := TTwinkleAnimation.Create(nil);
  Twinkle.Setup(AoWE.AoWHSSet.FSpellControl.GetSpell(44).FCastImages.ImageSequences[0],
    [tmRotate], 50, 64, 50, 30);
  AoWE.AoWHSMap.PlaceHX(Twinkle, X, Y, L);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

function TEnchantedRoads.CreateEnchantment: TGlobalEnchantment;
begin
  Result := TEnchantedRoadsEnchantment.Create(nil);
end;

constructor TAirMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.AirMasteryRStr);
  FEnchantmentType := getNone;
  FDispelMana := 175;
end;

class function TAirMasteryEnchantment.ClassID: Integer;
begin
  Result := $2131E;
end;

function TAirMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 1250;
end;

function TAirMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result then
    if petAirMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
    begin
      Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
      Result := False;
    end;
end;

function TAirMasteryEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments + [petAirMastery]);
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msEarth); { Original uses Earth. }
  Result := True;
end;

function TAirMasteryEnchantment.Deactivate(Player: Byte): Boolean;
begin
  inherited Deactivate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments - [petAirMastery]);
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msEarth); { Original uses Earth. }
  Result := True;
end;

constructor TAirMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.AirMasteryRStr);
  FSpellID := 60;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 3;
  FMagicSphere := msEarth; { Default only: Release\Spells.pfs sets Air. }
  FCastDuration := 40;
  FAIBasePriority := 750;
end;

procedure TAirMastery.ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  I, Count, X, Y, Speed, Image: Integer;
begin
  if AoWHSMap.ViewL = 0 then
  begin
    RandSeed := AoWHSMap.Frame - Anim.FFrameCounter;
    case Ord(AoWE.AoWEngine.FAnimationDetail) of
      0: Count := 5;
      2: Count := 20;
    else Count := 10;
    end;
    for I := 0 to Count - 1 do
    begin
      X := Random(Anim.FTag and $FFFF);
      Y := Random(Cardinal(Anim.FTag) shr 16);
      Speed := Random(15) + 5;
      Image := Random(3);
      Inc(X, ((Anim.FFrameCounter - 45) * Speed) * 2);
      Dec(Y, (Anim.FFrameCounter - 45) * Speed);
      FCastImages.Show(Image, SurfaceDesc.ClipRect.Left + X, SurfaceDesc.ClipRect.Top + Y, 0, SurfaceDesc);
    end;
  end;
  if Anim.FFrameCounter = 90 then Anim.Destroy;
end;

function TAirMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; { HeightMap forces a separate map load for ViewHeight; TAnimView cast picks the Activate override position. }
var
  X, Y, L: Shortint;
  Anim: TAnimation;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  NotifySpellSphere(Source.FPlayer, msAir);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  Anim := TAnimation.Create(nil);
  Anim.FAnimationLevel := 28;
  Anim.FOnShow := ShowAnimation;
  Anim.FAnimationMap := AoWE.AoWHSMap;
  Anim.FTag := (AoWE.AoWHSMap.ViewWidth and $FFFF) or (AoWE.AoWHSMap.ViewHeight shl 16);
  Anim.Activate;
  AoWE.AoWHSSet.FSpellControl.GetSpell(60).FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

function TAirMastery.CreateEnchantment: TGlobalEnchantment;
begin
  Result := TAirMasteryEnchantment.Create(nil);
end;

constructor TWaterMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.WaterMasteryRStr);
  FEnchantmentType := getNone;
  FDispelMana := 175;
end;

class function TWaterMasteryEnchantment.ClassID: Integer;
begin
  Result := $21314;
end;

function TWaterMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 1250;
end;

function TWaterMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result then
    if petWaterMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
    begin
      Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
      Result := False;
    end;
end;

function TWaterMasteryEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments + [petWaterMastery]);
  AoWE.AoWHSMap.UpdateVisibility;
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msFire); { Original uses Fire for Water Mastery. }
  Result := True;
end;

function TWaterMasteryEnchantment.Deactivate(Player: Byte): Boolean;
begin
  inherited Deactivate(Player);
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments - [petWaterMastery]);
  AoWE.AoWHSMap.UpdateVisibility;
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msFire); { Original uses Fire for Water Mastery. }
  Result := True;
end;

function TWaterMastery.CreateEnchantment: TGlobalEnchantment;
begin
  Result := TWaterMasteryEnchantment.Create(nil);
end;

constructor TWaterMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.WaterMasteryRStr);
  FSpellID := 45;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msWater;
  FCastDuration := 40;
  FAIBasePriority := 1000;
end;

function TWaterMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, 0); { Original ignores the event step. }
  Source.GetLocation(X, Y, L);
  NotifySpellSphere(Source.FPlayer, msWater);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  FCastSounds.Play(0);
  AoWE.AoWHSMap.AddEffect(fxWaterMastery);
  CastingDone(Source, FBaseManaCost);
  Result := False;
end;

constructor THatredEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.HatredRStr);
  FEnchantmentType := getHatred;
  FDispelMana := 50;
end;

class function THatredEnchantment.ClassID: Integer;
begin
  Result := $21315;
end;

function THatredEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 500;
end;

procedure THatredEnchantment.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FDaysActive, $14);
end;

procedure THatredEnchantment.NewDay;
begin
  Inc(FDaysActive);
  if FDaysActive <= 10 then Dec(AoWE.AoWHSMap.FRaces.FRelationOffset, 4);
end;

procedure THatredEnchantment.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if (Msg.MsgID = $20020002) and (Msg.Value = FPlayerIndex) then NewDay;
end;

function THatredEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  NewDay;
  Result := True;
end;

function THatredEnchantment.Deactivate(Player: Byte): Boolean;
begin
  inherited Deactivate(Player);
  if FDaysActive > 10 then Inc(AoWE.AoWHSMap.FRaces.FRelationOffset, 40)
  else Inc(AoWE.AoWHSMap.FRaces.FRelationOffset, FDaysActive * 4);
  Result := True;
end;

function THatred.CreateEnchantment: TGlobalEnchantment;
begin
  Result := THatredEnchantment.Create(nil);
end;

constructor THatred.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.HatredRStr);
  FSpellID := 46;
  FSpellType := stGlobal;
  FBaseManaCost := 20;
  FSpellLevel := 4;
  FMagicSphere := msDeath;
end;

function THatred.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  AoWE.AoWHSMap.AddEffect(fxHatred);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor THarmonyEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.HarmonyRStr);
  FEnchantmentType := getHarmony;
  FDispelMana := 50;
end;

class function THarmonyEnchantment.ClassID: Integer;
begin
  Result := $21316;
end;

function THarmonyEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 500;
end;

procedure THarmonyEnchantment.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FDaysActive, $14);
end;

procedure THarmonyEnchantment.NewDay;
begin
  Inc(FDaysActive);
  if FDaysActive <= 10 then Inc(AoWE.AoWHSMap.FRaces.FRelationOffset, 4);
end;

procedure THarmonyEnchantment.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if (Msg.MsgID = $20020002) and (Msg.Value = FPlayerIndex) then NewDay;
end;

function THarmonyEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  NewDay;
  Result := True;
end;

function THarmonyEnchantment.Deactivate(Player: Byte): Boolean;
begin
  inherited Deactivate(Player);
  if FDaysActive > 10 then Dec(AoWE.AoWHSMap.FRaces.FRelationOffset, 40)
  else Dec(AoWE.AoWHSMap.FRaces.FRelationOffset, FDaysActive * 4);
  Result := True;
end;

function THarmony.CreateEnchantment: TGlobalEnchantment;
begin
  Result := THarmonyEnchantment.Create(nil);
end;

constructor THarmony.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.HarmonyRStr);
  FSpellID := 47;
  FSpellType := stGlobal;
  FBaseManaCost := 15;
  FSpellLevel := 4;
  FMagicSphere := msLife;
end;

function THarmony.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  AoWE.AoWHSMap.AddEffect(fxTranquility);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor TPowerLeakEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.PowerLeakRStr);
  FEnchantmentType := getPowerLeak;
  FDispelMana := 25;
end;

class function TPowerLeakEnchantment.ClassID: Integer;
begin
  Result := $21317;
end;

function TPowerLeakEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 750;
end;

function TPowerLeakEnchantment.Activate(Player: Shortint): Boolean;
var
  I: Integer;
begin
  inherited Activate(Player);
  for I := AoWE.AoWHSMap.FPlayers.Count - 1 downto 0 do
    AoWE.AoWHSMap.FPlayers.GetPlayers(I).FMagicControl.Update;
  Result := True;
end;

function TPowerLeakEnchantment.Deactivate(Player: Byte): Boolean;
var
  I: Integer;
begin
  inherited Deactivate(Player);
  for I := AoWE.AoWHSMap.FPlayers.Count - 1 downto 0 do
    AoWE.AoWHSMap.FPlayers.GetPlayers(I).FMagicControl.Update;
  Result := True;
end;

function TPowerLeak.CreateEnchantment: TGlobalEnchantment;
begin
  Result := TPowerLeakEnchantment.Create(nil);
end;

constructor TPowerLeak.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellType := stGlobal;
  FSpellName := TranslateRStr(AoWE.PowerLeakRStr);
  FSpellID := 48;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msCosmos;
  FCastDuration := 20;
  FAIBasePriority := 750;
end;

function TPowerLeak.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
  Anim: TTwinkleAnimation;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  Anim := TTwinkleAnimation.Create(nil);
  Anim.Setup(AoWE.AoWHSSet.FSpellControl.GetSpell(48).FCastImages.ImageSequences[0],
    [tmImplode], 100, 64, 50, 30);
  AoWE.AoWHSMap.PlaceHX(Anim, X, Y, L);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor TFloodControl.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FOriginalTerrain := nil;
end;

destructor TFloodControl.Destroy;
begin
  if FOriginalTerrain <> nil then ReallocMem(FOriginalTerrain, 0);
  inherited Destroy;
end;

procedure TFloodControl.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FWidth, $14);
  Stream.rwInteger(FHeight, $15);
  if FWidth <> 0 then
  begin
    if smRead in Stream.StorageMode then ReallocMem(FOriginalTerrain, FWidth * FHeight * 2);
    Stream.rwData(FOriginalTerrain^, FWidth * FHeight * 2, $16);
  end;
end;

procedure TFloodControl.Setup;
begin
  FWidth := AoWE.AoWHSMap.MapContainer.Width;
  FHeight := AoWE.AoWHSMap.MapContainer.Height;
  ReallocMem(FOriginalTerrain, FWidth * FHeight * 2);
  FillChar(FOriginalTerrain^, FWidth * FHeight * 2, 0);
end;

procedure TFloodControl.Flood;
var
  X, Y: Integer;
  MapLevel: TMapLevel;
  Walk: THNWalkData;
  MapF: TMapField;
  Index: Integer;
  RoadHS: THexagonSprite;
  TerrainType: Shortint;
begin
  AoWE.AoWHSMap.LockMapChangedEvent;
  MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(0);
  { Original includes the last row when walking neighbouring hexagons. }
  for Y := 1 to MapLevel.Height - 1 do
    for X := 1 to MapLevel.Width - 2 do
      if MapLevel.GetField(X, Y).TerrainType = 0 then
      begin
        InitHNWalk(Walk, X, Y, 1);
        while Walk.Radius = 1 do
        begin
          MapF := MapLevel.GetField(Walk.X, Walk.Y);
          if (not (MapF.TerrainType in [0, 6, 15]) and not (MapF.OverlayType in [0, 2, 7])) or
            ((MapF.TerrainType = 0) and (MapF.OverlayType = 5)) then
          begin
            Index := (FWidth * Walk.Y + Walk.X) * 2;
            if (FOriginalTerrain^[Index] = 0) and (FOriginalTerrain^[Index + 1] = 0) and
              (MapF.FindNoneTransparentHS(TStructure) = nil) then
            begin
              FOriginalTerrain^[Index] := MapF.TerrainType;
              FOriginalTerrain^[Index + 1] := MapF.OverlayType;
            end;
            if MapF.OverlayType in [4, 5] then
            begin
              RoadHS := MapF.FindOwnedHS(TAbstractRoad);
              if RoadHS <> nil then RoadHS.Destroy;
            end;
          end;
          WalkToNextHN(Walk);
        end;
      end;
  for Y := 1 to MapLevel.Height - 1 do
  begin
    Index := (FWidth * Y + 1) * 2;
    for X := 1 to MapLevel.Width - 2 do
    begin
      if FOriginalTerrain^[Index] <> 0 then
      begin
        MapF := MapLevel.GetField(X, Y);
        TerrainType := MapF.TerrainType;
        if TerrainType <> 0 then
        begin
          MapF.TerrainType := 0;
          MapF.TerrainChanged;
        end;
      end;
      Inc(Index, 2);
    end;
  end;
  AoWE.AoWHSMap.UnlockMapChangedEvent;
  AoWE.AoWHSMap.InvalidateMap;
end;

procedure TFloodControl.Restore;
var
  Resources: TEObjectList;
  Candidates: TList;
  X, Y, I, Index: Integer;
  MapF: TMapField;
  MapLevel: TMapLevel;
  Overlay: Shortint;
  Resource: TMapObjectResource;
begin
  AoWE.AoWHSMap.LockMapChangedEvent;
  MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(0);
  for Y := 1 to MapLevel.Height - 1 do
  begin
    Index := (FWidth * Y + 1) * 2;
    for X := 1 to MapLevel.Width - 2 do
    begin
      if FOriginalTerrain^[Index] <> 0 then
      begin
        MapF := MapLevel.GetField(X, Y);
        if MapF.TerrainType in [0, 6] then
        begin
          MapF.TerrainType := FOriginalTerrain^[Index];
          MapF.TerrainChanged;
        end;
      end;
      Inc(Index, 2);
    end;
  end;
  Resources := AoWE.AoWHSSet.MapObjectResourceList.FChildren;
  Candidates := TList.Create;
  for Y := 1 to MapLevel.Height - 1 do
  begin
    Index := (FWidth * Y + 1) * 2;
    for X := 1 to MapLevel.Width - 2 do
    begin
      Overlay := FOriginalTerrain^[Index + 1];
      if Overlay > 0 then
      begin
        MapF := MapLevel.GetField(X, Y);
        if Overlay in [4, 5] then
          AoWE.AoWHSSet.RoadControl.Place(AoWE.AoWHSMap.MapContainer, X, Y, 0, MapF.TerrainType)
        else
        begin
          Candidates.Clear;
          for I := 0 to Resources.Count - 1 do
          begin
            Resource := TMapObjectResource(Resources.List^[I]);
            if (Resource.ClassID = $20167) and (Resource.TerrainList.UsedTerrain = 1) and
              (Resource.TerrainList.Terrain[0] = MapF.TerrainType) and
              (Overlay = Resource.TerrainList.Overlay[0]) then Candidates.Add(Resource);
          end;
          if Candidates.Count <> 0 then
            TMapObjectResource(Candidates[AoWE.AoWHSMap.Random(Candidates.Count)]).PlaceResourceUser(AoWE.AoWHSMap, X, Y, 0);
        end;
      end;
      Inc(Index, 2);
    end;
  end;
  Candidates.Free;
  AoWE.AoWHSMap.UnlockMapChangedEvent;
  AoWE.AoWHSMap.InvalidateMap;
end;

constructor TFloodEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.FloodRStr);
  FEnchantmentType := getFlood;
  FFloodControl := TFloodControl.Create(nil);
  FDispelMana := 100;
  FRestoreDays := -1;
end;

destructor TFloodEnchantment.Destroy;
begin
  FFloodControl.Free;
  inherited Destroy;
end;

class function TFloodEnchantment.ClassID: Integer;
begin
  Result := $21318;
end;

function TFloodEnchantment.GetAIUpkeepPriority: Integer;
begin
  Result := 500;
end;

procedure TFloodEnchantment.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FTurnsActive, $14);
  Stream.rwEObject(FFloodControl, $15);
  Stream.rwBool(FRemoved, $16);
  Stream.rwByte(Byte(FDispelPlayer), $17);
  Stream.rwShortintEx(FRestoreDays, -1, $18);
end;

function TFloodEnchantment.DaysBeforeActive: Integer;
begin
  if (AoWE.AoWHSMap.FPlayMode = pmSimultaneous) and (FTurnsActive < 2) then
    Result := 2 - FTurnsActive
  else if (AoWE.AoWHSMap.FPlayMode = pmTurn) and (FTurnsActive = 0) then Result := 1
  else Result := 0;
end;

function TFloodEnchantment.GetName: string;
begin
  Result := inherited GetName;
  if FRemoved then Result := Result + ' (' + LowerCase(FmtDaysLeftStr(FRestoreDays)) + ')'
  else if DaysBeforeActive <> 0 then
    Result := SysUtils.Format(AoWE.XinYdaysRStr, [Result, DaysBeforeActive]);
end;

function TFloodEnchantment.GetUpkeep: Integer;
begin
  if not FRemoved then Result := inherited GetUpkeep
  else Result := 0;
end;

procedure TFloodEnchantment.NewTurn;
begin
  if not FRemoved then
  begin
    Inc(FTurnsActive);
    if AoWE.AoWHSMap.FPlayMode = pmSimultaneous then
    begin
      if (FTurnsActive > 1) and (FTurnsActive < 4) then FFloodControl.Flood
      else if TFloodEnchantment(Self).FTurnsActive = 4 then
        if AoWE.AoWHSMap.Random(2) = 1 then FFloodControl.Flood;
    end
    else if AoWE.AoWHSMap.FPlayMode = pmTurn then
    begin
      if FTurnsActive < 3 then FFloodControl.Flood
      else if TFloodEnchantment(Self).FTurnsActive = 3 then
        if AoWE.AoWHSMap.Random(2) = 1 then FFloodControl.Flood;
    end;
  end;
end;

procedure TFloodEnchantment.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020003 then
  begin
    if (Msg.Value = FPlayerIndex) and not FRemoved then NewTurn;
    if (Msg.Value = FDispelPlayer) and FRemoved then
    begin
      Dec(FRestoreDays);
      if FRestoreDays <= 0 then
      begin
        FFloodControl.Restore;
        inherited Deactivate(FDispelPlayer);
      end;
    end;
  end;
end;

function TFloodEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  FRemoved := False;
  FFloodControl.Setup;
  Result := True;
end;

function TFloodEnchantment.CanDeactivate(Player: Byte; var Reason: string): Boolean;
begin
  if not FRemoved then Result := inherited CanDeactivate(Player, Reason)
  else
  begin
    Reason := SysUtils.Format(TranslateRStr(AoWE.XAlreadyRemovedRStr), [FName]);
    Result := False;
  end;
end;

function TFloodEnchantment.Deactivate(Player: Byte): Boolean;
begin
  if not FRemoved then
  begin
    FDispelPlayer := Player;
    FRemoved := True;
    if AoWE.AoWHSMap.FPlayMode = pmSimultaneous then FRestoreDays := 2
    else FRestoreDays := 1;
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.Update;
    AoWE.AoWHSMap.FGlobalMagicControl.Update;
    Result := True;
  end
  else Result := False;
end;

function TFlood.CreateEnchantment: TGlobalEnchantment;
begin Result := TFloodEnchantment.Create(nil); end;

constructor TFlood.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.FloodRStr);
  FSpellID := 50;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msWater;
end;

procedure TFlood.ShowAnimation(Anim, XhpSurf, YhpSurf, SurfaceDesc: Integer);
begin end;

function TFlood.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
  Twinkle: TTwinkleAnimation;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  Twinkle := TTwinkleAnimation.Create(nil);
  Twinkle.Setup(AoWE.AoWHSSet.FSpellControl.GetSpell(50).FCastImages.ImageSequences[0],
    [tmRotate], 50, 64, 50, 30);
  AoWE.AoWHSMap.PlaceHX(Twinkle, X, Y, L);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor TLifeMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.LifeMasteryRStr);
  FEnchantmentType := getNone;
  FDispelMana := 175;
end;

class function TLifeMasteryEnchantment.ClassID: Integer;
begin Result := $2131F; end;

function TLifeMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin Result := 1250; end;

function TLifeMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result then
    if petLifeMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
    begin
      Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
      Result := False;
    end;
end;

function TLifeMasteryEnchantment.Activate(Player: Shortint): Boolean;
var
  APlayer: TPlayer;
  I, J: Integer;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msDeath); { Original doubles Death. }
  APlayer := AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex);
  with APlayer.FMagicControl do
    SetActiveEnchantments(FActiveEnchantments + [petLifeMastery]);
  for I := APlayer.FArmies.Count - 1 downto 0 do
    for J := APlayer.FArmies.GetArmy(I).Count - 1 downto 0 do
      APlayer.FArmies.GetArmy(I).GetUnit(J).SetLifeMasteryBlessing;
  Result := True;
end;

function TLifeMasteryEnchantment.Deactivate(Player: Byte): Boolean;
var
  Msg: TEMsg;
begin
  inherited Deactivate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msDeath); { Original doubles Death. }
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments - [petLifeMastery]);
  InitMsg(Msg, $20020100, Self);
  AoWE.AoWHSMap.SendMsg(Msg, Self);
  Result := True;
end;

constructor TLifeMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellType := stGlobal;
  FSpellName := TranslateRStr(AoWE.LifeMasteryRStr);
  FSpellID := 61;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msCosmos; { Default only: Release\Spells.pfs sets Life. }
  FCastDuration := 40;
  FAIBasePriority := 1000;
end;

function TLifeMastery.CreateEnchantment: TGlobalEnchantment;
begin Result := TLifeMasteryEnchantment.Create(nil); end;

function TLifeMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
  Twinkle: TTwinkleAnimation;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  NotifySpellSphere(Source.FPlayer, msLife);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  Twinkle := TTwinkleAnimation.Create(nil);
  Twinkle.Setup(AoWE.AoWHSSet.FSpellControl.GetSpell(61).FCastImages.ImageSequences[0],
    [tmImplode], 100, 64, 50, 30);
  AoWE.AoWHSMap.PlaceHX(Twinkle, X, Y, L);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor TDeathMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.DeathMasteryRStr);
  FEnchantmentType := getNone;
  FDispelMana := 175;
end;

class function TDeathMasteryEnchantment.ClassID: Integer;
begin Result := $21320; end;

function TDeathMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin Result := 1250; end;

function TDeathMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result then
    if petDeathMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
    begin
      Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
      Result := False;
    end;
end;

function TDeathMasteryEnchantment.Activate(Player: Shortint): Boolean;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msLife); { Original doubles Life. }
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments + [petDeathMastery]);
  Result := True;
end;

function TDeathMasteryEnchantment.Deactivate(Player: Byte): Boolean;
var
  Msg: TEMsg;
begin
  inherited Deactivate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msLife); { Original doubles Life. }
  AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.SetActiveEnchantments(
    AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex).FMagicControl.FActiveEnchantments - [petDeathMastery]);
  InitMsg(Msg, $20020101, Self);
  AoWE.AoWHSMap.SendMsg(Msg, Self);
  Result := True;
end;

procedure TDeathMasteryEnchantment.NewTurn(Player: Shortint);
var
  X, Y, L, Index: Integer;
  Flags: PByteArray; Mask: Integer;
  MapLevel: TMapLevel;
  Walk: THNWalkData;
  Border: Boolean;
begin
  Flags := nil;
  Mask := 1 shl (Player - 1);
  for L := 0 to AoWE.AoWHSMap.MapContainer.LevelCount - 1 do
  begin
    MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(L);
    Index := 0;
    ReallocMem(Flags, MapLevel.Width * MapLevel.Height);
    FillChar(Flags^, MapLevel.Width * MapLevel.Height, 0);
    for Y := 1 to MapLevel.Height - 1 do
      for X := 1 to MapLevel.Width - 2 do
      begin
        if TAoWMapField(MapLevel.GetField(X, Y)).FFieldFlags and Mask <> 0 then
        begin
          Border := False;
          InitHNWalk(Walk, X, Y, 1);
          while (Walk.Radius = 1) and not Border do
          begin
            if (Walk.X >= 0) and (Walk.X < MapLevel.Width) and
              (Walk.Y >= 0) and (Walk.Y < MapLevel.Height) then
              Border := TAoWMapField(MapLevel.GetField(Walk.X, Walk.Y)).FFieldFlags and Mask = 0;
            WalkToNextHN(Walk);
          end;
          if Border then Flags[Index] := 1;
        end;
        Inc(Index);
      end;
    Index := 0;
    for Y := 1 to MapLevel.Height - 1 do
      for X := 1 to MapLevel.Width - 2 do
      begin
        if Flags[Index] <> 0 then TAoWMapField(MapLevel.GetField(X, Y)).SetExplored(Player, False);
        Inc(Index);
      end;
  end;
  AoWE.AoWHSMap.UpdateVisibility;
  ReallocMem(Flags, 0);
end;

procedure TDeathMasteryEnchantment.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020002 then
    if LongBool(Msg.Value) then
      if petDeathMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Msg.Value).FMagicControl.FEnemyEnchantments then
        NewTurn(Msg.Value);
end;

constructor TDeathMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellType := stGlobal;
  FSpellName := TranslateRStr(AoWE.DeathMasteryRStr);
  FSpellID := 62;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msCosmos; { Default only: Release\Spells.pfs sets Death. }
  FCastDuration := 40;
  FAIBasePriority := 1000;
end;

function TDeathMastery.CreateEnchantment: TGlobalEnchantment;
begin Result := TDeathMasteryEnchantment.Create(nil); end;

procedure TDeathMastery.ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  I, Count, X, Y, Speed, Image: Integer;
begin
  RandSeed := AoWE.AoWHSMap.Frame - Anim.FFrameCounter;
  case AoWE.AoWEngine.FAnimationDetail of
    0: Count := 5;
    2: Count := 20;
  else
    Count := 10;
  end;
  for I := 0 to Count - 1 do
  begin
    X := Random(Anim.FTag and $FFFF);
    Y := Random(Cardinal(Anim.FTag) shr 16);
    Speed := Random(15) + 5;
    Image := Random(3);
    Dec(X, ((Anim.FFrameCounter - 45) * Speed) * 2);
    Inc(Y, ((Anim.FFrameCounter - 45) * Speed));
    FCastImages.Show(Image, SurfaceDesc.ClipRect.Left + X, SurfaceDesc.ClipRect.Top + Y, 0, SurfaceDesc);
  end;
  if Anim.FFrameCounter = 90 then Anim.Destroy;
end;

function TDeathMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; { HeightMap forces a separate map load for ViewHeight; TAnimView cast picks the Activate override position. }
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  NotifySpellSphere(Source.FPlayer, msDeath);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  with TAnimation.Create(nil) do
  begin
    FAnimationLevel := 28;
    FOnShow := ShowAnimation;
    FAnimationMap := AoWE.AoWHSMap;
    FTag := (AoWE.AoWHSMap.ViewWidth and $FFFF) or (AoWE.AoWHSMap.ViewHeight shl 16);
    Activate;
  end;
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

constructor TFireMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.FireMasteryRStr);
  FEnchantmentType := getFireMastery;
  FDispelMana := 175;
end;

class function TFireMasteryEnchantment.ClassID: Integer;
begin Result := $21321; end;

function TFireMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin Result := 1250; end;

function TFireMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  if petFireMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
  begin
    Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [GetName]);
    Result := False;
  end
  else Result := True;
end;

function TFireMasteryEnchantment.Activate(Player: Shortint): Boolean;
var
  APlayer: TPlayer;
  I, J: Integer;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msWater); { Original doubles Water. }
  APlayer := AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex);
  with APlayer.FMagicControl do
    SetActiveEnchantments(FActiveEnchantments + [petFireMastery]);
  for I := APlayer.FArmies.Count - 1 downto 0 do
    for J := APlayer.FArmies.GetArmy(I).Count - 1 downto 0 do
      APlayer.FArmies.GetArmy(I).GetUnit(J).SetFireMasteryProtection;
  UpdateFire(15, True);
  Result := True;
end;

function TFireMasteryEnchantment.Deactivate(Player: Byte): Boolean;
var
  APlayer: TPlayer;
  I, J: Integer;
begin
  inherited Deactivate(Player);
  APlayer := AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex);
  with APlayer.FMagicControl do
    SetActiveEnchantments(FActiveEnchantments - [petFireMastery]);
  for I := APlayer.FArmies.Count - 1 downto 0 do
    for J := APlayer.FArmies.GetArmy(I).Count - 1 downto 0 do
      APlayer.FArmies.GetArmy(I).GetUnit(J).ResetFireMasteryProtection;
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msWater); { Original doubles Water. }
  Result := True;
end;

procedure TFireMasteryEnchantment.UpdateFire(Factor: Integer; Explosions: Boolean);
var
  X, Y, L, Chance: Integer;
  MapLevel: TMapLevel;
  Fire: TFire;
begin
  RandSeed := AoWE.AoWHSMap.Random($FFFFFF);
  for L := 0 to AoWE.AoWHSMap.MapContainer.LevelCount - 1 do
  begin
    MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(L);
    for Y := 1 to MapLevel.Height - 1 do
      for X := 1 to MapLevel.Width - 2 do
      begin
        Chance := IgnitionChance(TAoWMapField(MapLevel.GetField(X, Y)));
        if Chance > 0 then
          if AoWE.AoWHSMap.Random(10000) < Chance * Factor then
          begin
            Fire := AoWE.AoWHSSet.FFireControl.PlaceFire(X, Y, L, ftLarge);
            if Fire <> nil then
            begin
              if Explosions then Fire.SetupExplosion(Random(30));
              Fire.FTurnsLeft := 3;
            end;
          end;
      end;
  end;
end;

procedure TFireMasteryEnchantment.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020003 then
    if LongBool(Msg.Value) then
      if petFireMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Msg.Value).FMagicControl.FActiveEnchantments then
        UpdateFire(2, not AoWE.AoWHSMap.FRequestCombatType);
end;

constructor TFireMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellType := stGlobal;
  FSpellName := TranslateRStr(AoWE.FireMasteryRStr);
  FSpellID := 63;
  FBaseManaCost := 1;
  FSpellLevel := 4;
  FMagicSphere := msFire;
  FCastDuration := 40;
  FAIBasePriority := 1000;
end;

function TFireMastery.CreateEnchantment: TGlobalEnchantment;
begin Result := TFireMasteryEnchantment.Create(nil); end;

procedure TFireMastery.ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  FieldStep, Chance, Delay, X, Y, MaxY, Xhp, Yhp: Integer;
  MapLevel: TMapLevel;
  MaxX: Integer;
  MapF: TAoWMapField;
begin
  case AoWE.AoWEngine.FAnimationDetail of
    0: Chance := 2;
    2: Chance := 5;
  else Chance := 3;
  end;
  MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(AoWE.AoWHSMap.ViewL);
  FieldStep := MapLevel.FHNOffsets[0, 4];
  MaxX := AoWE.AoWHSMap.ViewXhx + AoWE.AoWHSMap.ViewWidthHX - 1;
  MaxY := AoWE.AoWHSMap.ViewYhx + AoWE.AoWHSMap.ViewHeightHX - 1;
  for X := AoWE.AoWHSMap.ViewXhx to MaxX do
  begin
    HXtoHP(X, AoWE.AoWHSMap.ViewYhx, Xhp, Yhp);
    Xhp := Xhp - XhpSurf + 16;
    Yhp := Yhp - YhpSurf + 16;
    MapF := TAoWMapField(MapLevel.GetField(X, AoWE.AoWHSMap.ViewYhx));
    for Y := AoWE.AoWHSMap.ViewYhx to MaxY do
    begin
      if not (MapF.TerrainType in [7, 8, 15] { Original excludes border terrain. }) and (AoWE.AoWHSMap.FSeatedPlayer <> -1) and
        (not AoWE.AoWHSMap.FExplorationEnabled or MapF.GetExplored(AoWE.AoWHSMap.FSeatedPlayer)) then
      begin
        RandSeed := MapF.Xhx + MapF.Yhx * 8 + (PByteArray(MapF)^[$1A] shl 16);
        if Random(100) < Chance then
        begin
          Delay := Random(40);
          FCastImages.Show(0, Xhp, Yhp, Anim.FFrameCounter - Delay, SurfaceDesc);
          if (Anim.FFrameCounter = Delay) and (AoWE.AoWEngine.FAnimationDetail <> 0) then
            Sound.PlaySample(ExplosionSFX[X mod 2]);
        end;
      end;
      MapF := TAoWMapField(Integer(MapF) + FieldStep);
      Inc(Yhp, 32);
    end;
  end;
  if Anim.FFrameCounter = 90 then Anim.Destroy;
end;

function TFireMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; { HeightMap forces a separate map load for ViewHeight; TAnimView cast picks the Activate override position. }
var
  X, Y, L: Shortint;
begin
  if ExecuteCount = 0 then
  begin
    Source.GetLocation(X, Y, L);
    NotifySpellSphere(Source.FPlayer, msFire);
    AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
    with TAnimation.Create(nil) do
    begin
      FAnimationLevel := 27;
      FOnShow := ShowAnimation;
      FAnimationMap := AoWE.AoWHSMap;
      FTag := (AoWE.AoWHSMap.ViewWidth and $FFFF) or (AoWE.AoWHSMap.ViewHeight shl 16);
      Activate;
    end;
    FCastSounds.Play(0);
    CastingDone(Source, Event.FEventMana);
  end;
  if ExecuteCount = 20 then
  begin
    inherited ExecuteTE(Event, Source, 0);
    Result := False;
  end
  else Result := True;
end;

constructor TEarthMasteryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.EarthMasteryRStr);
  FEnchantmentType := getNone;
  FDispelMana := 175;
end;

class function TEarthMasteryEnchantment.ClassID: Integer;
begin Result := $21322; end;

function TEarthMasteryEnchantment.GetAIUpkeepPriority: Integer;
begin Result := 1250; end;

function TEarthMasteryEnchantment.CanActivate(Player: Shortint; var Reason: string): Boolean;
begin
  Result := inherited CanActivate(Player, Reason);
  if Result then
    if petEarthMastery in AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FActiveEnchantments then
    begin
      Reason := SysUtils.Format(TranslateRStr(AoWE.XIsAlreadyActiveRStr), [FName]);
      Result := False;
    end;
end;

function TEarthMasteryEnchantment.Activate(Player: Shortint): Boolean;
var
  APlayer: TPlayer;
  I, J: Integer;
begin
  inherited Activate(Player);
  AoWE.AoWHSMap.FGlobalMagicControl.IncDoubleSphereManaCount(msAir); { Original doubles Air. }
  APlayer := AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex);
  with APlayer.FMagicControl do
    SetActiveEnchantments(FActiveEnchantments + [petEarthMastery]);
  for I := APlayer.FArmies.Count - 1 downto 0 do
    for J := APlayer.FArmies.GetArmy(I).Count - 1 downto 0 do
      APlayer.FArmies.GetArmy(I).GetUnit(J).SetEarthMasteryStoneSkin;
  Result := True;
end;

function TEarthMasteryEnchantment.Deactivate(Player: Byte): Boolean;
var
  APlayer: TPlayer;
  I, J: Integer;
begin
  inherited Deactivate(Player);
  APlayer := AoWE.AoWHSMap.FPlayers.GetPlayers(FPlayerIndex);
  with APlayer.FMagicControl do
    SetActiveEnchantments(FActiveEnchantments - [petEarthMastery]);
  for I := APlayer.FArmies.Count - 1 downto 0 do
    for J := APlayer.FArmies.GetArmy(I).Count - 1 downto 0 do
      APlayer.FArmies.GetArmy(I).GetUnit(J).ResetEarthMasteryStoneSkin;
  AoWE.AoWHSMap.FGlobalMagicControl.DecDoubleSphereManaCount(msAir); { Original doubles Air. }
  Result := True;
end;

constructor TEarthMastery.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.EarthMasteryRStr);
  FSpellID := 64;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 3;
  FMagicSphere := msEarth;
  FCastDuration := 40;
  FAIBasePriority := 1000;
end;

procedure TEarthMastery.ShowAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  X, MaxX, Y, MaxY, Xhp, Yhp, FieldStep: Integer;
  MapLevel: TMapLevel;
  MapF: TAoWMapField;
begin
  MapLevel := AoWE.AoWHSMap.MapContainer.GetMapLevel(AoWE.AoWHSMap.ViewL);
  FieldStep := MapLevel.FHNOffsets[0, 4];
  MaxX := AoWE.AoWHSMap.ViewXhx + AoWE.AoWHSMap.ViewWidthHX - 1;
  MaxY := AoWE.AoWHSMap.ViewYhx + AoWE.AoWHSMap.ViewHeightHX - 1;
  for X := AoWE.AoWHSMap.ViewXhx to MaxX do
  begin
    HXtoHP(X, AoWE.AoWHSMap.ViewYhx, Xhp, Yhp);
    Xhp := Xhp - XhpSurf + 16;
    Yhp := Yhp - YhpSurf + 16;
    MapF := TAoWMapField(MapLevel.GetField(X, AoWE.AoWHSMap.ViewYhx));
    for Y := AoWE.AoWHSMap.ViewYhx to MaxY do
    begin
      if Smallint(MapF.OverlayType) = 4 then
        FCastImages.Show(0, Xhp, Yhp,
          Anim.FFrameCounter - ((Cardinal(MapF) shr 8) and 15), SurfaceDesc); { Original uses the field address. }
      MapF := TAoWMapField(Integer(MapF) + FieldStep);
      Inc(Yhp, 32);
    end;
  end;
  if Anim.FFrameCounter = 50 then Anim.Destroy;
end;

function TEarthMastery.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  NotifySpellSphere(Source.FPlayer, msEarth);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  AoWE.AoWHSMap.AddEffect(fxEarthMastery);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

function TEarthMastery.CreateEnchantment: TGlobalEnchantment;
begin Result := TEarthMasteryEnchantment.Create(nil); end;

constructor TSpellWardEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FName := TranslateRStr(AoWE.SpellWardRStr);
  FEnchantmentType := getSpellWard;
  FDispelMana := 50;
end;

class function TSpellWardEnchantment.ClassID: Integer;
begin Result := $21323; end;

function TSpellWardEnchantment.GetAIUpkeepPriority: Integer;
begin Result := 500; end;

constructor TSpellWard.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.SpellWardRStr);
  FSpellID := 65;
  FSpellType := stGlobal;
  FBaseManaCost := 1;
  FSpellLevel := 3;
  FMagicSphere := msEarth;
end;

function TSpellWard.ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
var
  X, Y, L: Shortint;
begin
  inherited ExecuteTE(Event, Source, ExecuteCount);
  Source.GetLocation(X, Y, L);
  AoWE.AoWHSMap.ValidateObservation(Source.FPlayer, X, Y, L, 0);
  AoWE.AoWHSMap.AddEffect(fxSpellWard);
  FCastSounds.Play(0);
  CastingDone(Source, Event.FEventMana);
  Result := False;
end;

function TSpellWard.CreateEnchantment: TGlobalEnchantment;
begin Result := TSpellWardEnchantment.Create(nil); end;

procedure RegisterGlobalEnchantmentSpells(AEngine: TAoWEngine);
var
  Control: TSpellControl;
begin
  Control := AEngine.FGameSet.FSpellControl;
  AEngine.RegisterEClasses([TEnchantedRoadsEnchantment, TGlobalEnchantmentSpellTE, TGlobalEnchantmentEventLog]);
  AEngine.RegisterEClasses([TWaterMasteryEnchantment, THatredEnchantment, THarmonyEnchantment, TPowerLeakEnchantment, TFloodEnchantment, TAirMasteryEnchantment]);
  AEngine.RegisterEClasses([TLifeMasteryEnchantment, TDeathMasteryEnchantment, TFireMasteryEnchantment, TEarthMasteryEnchantment, TSpellWardEnchantment]);
  Control.RegisterSpell(TEnchantedRoads.Create(nil));
  Control.RegisterSpell(THatred.Create(nil));
  Control.RegisterSpell(THarmony.Create(nil));
  Control.RegisterSpell(TPowerLeak.Create(nil));
  Control.RegisterSpell(TFlood.Create(nil));
  Control.RegisterSpell(TAirMastery.Create(nil));
  Control.RegisterSpell(TLifeMastery.Create(nil));
  Control.RegisterSpell(TDeathMastery.Create(nil));
  Control.RegisterSpell(TFireMastery.Create(nil));
  Control.RegisterSpell(TEarthMastery.Create(nil));
  Control.RegisterSpell(TWaterMastery.Create(nil));
  Control.RegisterSpell(TSpellWard.Create(nil));
end;

procedure UnregisterGlobalEnchantmentSpells(AEngine: TAoWEngine);
var
  Control: TSpellControl;
begin
  Control := AEngine.FGameSet.FSpellControl;
  Control.UnregisterSpellID(44);
  Control.UnregisterSpellID(46);
  Control.UnregisterSpellID(47);
  Control.UnregisterSpellID(48);
  Control.UnregisterSpellID(50);
  Control.UnregisterSpellID(60);
  Control.UnregisterSpellID(61);
  Control.UnregisterSpellID(62);
  Control.UnregisterSpellID(63);
  Control.UnregisterSpellID(64);
  Control.UnregisterSpellID(45);
  Control.UnregisterSpellID(65);
  AEngine.UnregisterEClasses([TEnchantedRoadsEnchantment, TGlobalEnchantmentSpellTE, TGlobalEnchantmentEventLog]);
  AEngine.UnregisterEClasses([TWaterMasteryEnchantment, THatredEnchantment, THarmonyEnchantment, TPowerLeakEnchantment, TFloodEnchantment, TAirMasteryEnchantment]);
  AEngine.UnregisterEClasses([TLifeMasteryEnchantment, TDeathMasteryEnchantment, TFireMasteryEnchantment, TEarthMasteryEnchantment, TSpellWardEnchantment]);
end;


initialization
finalization

end.
