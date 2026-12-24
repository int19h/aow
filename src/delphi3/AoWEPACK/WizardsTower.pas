unit WizardsTower;

{ Wizards towers of AoWEPACK.dpl: spell generation, purchases and AI targets. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, ILTer, EventLog, AoWE;

type THashFit = record end;
  TWizardsTower = class;
  TWizardsTowerResource = class;
  TEnterWizardsTowerEventLog = class;


  { TWizardsTower: size $38, VMT 557D5508; $30 generate, $31 spheres, $33 level, $34 spell ID. }
  TWizardsTower = class(TStructure)
  public
    FGenerateSpell: Boolean; { $30 }
    FMagicSpheres: TMagicSpheres; { $31 }
    FSpellLevel: Byte; { $33 }
    FSpellID: Integer; { $34 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function ExecuteTE(Event: TStructureTE; Executer: TTokenExecuter): TExecuteResult; override;
    procedure NewDay; override;
    procedure ArmyPlaced(PlacedArmy: TArmyHS); override;
    procedure UpdateAITarget(const Info: TAITargetInfo; var Data: TAITargetData); override;
    function CanDblClick: Boolean; override;
    function ValidAITarget(Player: Shortint): Boolean;
    procedure GenerateSettings;
    function CanEnter(Player: Shortint): Boolean;
    function Enter: Boolean;
    function BuyCost: Integer;
    function CanBuy(Player: Shortint; var Reason: string): Boolean;
    function Buy(Player: Shortint; var Reason: string): Boolean;
  private FHashFit_h01VWYWTP: THashFit; public property HashFit: THashFit read FHashFit_h01VWYWTP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWizardsTowerResource: size $64, VMT 557D5774; no additional fields. }
  TWizardsTowerResource = class(TStructureResource)
  public
    class function ResourceEditName: string; override;
    class function ClassID: Integer; override;
    function ResourceUserClassID: Integer; override;
  end;

  { TEnterWizardsTowerEventLog: size $1C, VMT 557D587C; $18 tower. }
  TEnterWizardsTowerEventLog = class(TEventLog)
  public
    FTower: TWizardsTower; { $18 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  private FHashFit_h3WJUXOXZ: THashFit; public property HashFit: THashFit read FHashFit_h3WJUXOXZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure RegisterWizardsTower(AEngine: TEngine);

implementation

type
  PAoWHSMap = ^TAoWHSMap;
  PAoWHSSet = ^TAoWHSSet;







constructor TEnterWizardsTowerEventLog.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); end;

destructor TEnterWizardsTowerEventLog.Destroy;
begin inherited Destroy; end;

constructor TWizardsTower.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FGenerateSpell := True;
  FMagicSpheres := msAll;
  FSpellLevel := 2;
end;

class function TWizardsTower.ClassID: Integer;
begin Result := $2089E; end;

procedure TWizardsTower.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FGenerateSpell, 30);
  Stream.rwData(FMagicSpheres, 2, 31);
  Stream.rwByte(FSpellLevel, 32);
  Stream.rwData(FSpellID, 4, 33);
end;

function TWizardsTower.CanDblClick: Boolean;
begin Result := CanEnter(AoWE.AoWHSMap.FSeatedPlayer); end;

function TWizardsTower.ValidAITarget(Player: Shortint): Boolean;
begin
  if (Player > 0) and not GetRazed and (FSpellID <> 0) and
    (AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FSpells.IndexOf(FSpellID) = -1) then
    Result := AoWE.AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastDuration > 0
  else Result := False;
end;

procedure TWizardsTower.UpdateAITarget(const Info: TAITargetInfo; var Data: TAITargetData);
var Player: Shortint;
begin
  if not GetRazed or GetBuilding then
    case Info.Mode of
      tmAttack:
        begin
          Player := TAoWMapField(Owner).GetPlayer;
          if (Player <> Info.Player) and
            ((Player <= 0) or ValidAttackRelation(Info.Player, 0, Player, 0)) and
            ValidAITarget(Info.Player) then
          begin
            if Data.Priority < 10 then Data.Priority := 10;
            Data.Cost := BuyCost;
          end;
        end;
    end;
end;

procedure TWizardsTower.ArmyPlaced(PlacedArmy: TArmyHS);
var
  Army: TArmy;
  Group: TAIGroup;
  I: Integer;
  Reason: string;
  Cost: Integer;
  Found: Boolean;
  Location: Integer;
begin
  inherited ArmyPlaced(PlacedArmy);
  if (AoWE.AoWHSMap.FPlayers.GetPlayers(PlacedArmy.FArmy.FPlayer).FPlayerType in
    [ptCPU1, ptCPU2, ptCPU3, ptCPU4, ptCPU5]) and
    ValidAITarget(PlacedArmy.FArmy.FPlayer) then
  begin
    Army := PlacedArmy.FArmy;
    Group := nil;
    I := 0;
    Cost := BuyCost;
    Found := False;
    Location := Integer(PackXYL(GetXhx, GetYhx, GetLhx));
    while not Found and (I <> Army.Count) do
    begin
      Group := Army.GetUnit(I).FGroup;
      Found := (Group <> nil) and (Integer(Group.FTargetXYL) = Location) and (Group.FGoldBudget = Cost);
      Inc(I);
    end;
    if Found and CanBuy(Army.FPlayer, Reason) then
    begin
      Group.ReturnTargetExpense;
      AoWE.AoWHSMap.FPlayers.GetPlayers(Army.FPlayer).SetGems(
        AoWE.AoWHSMap.FPlayers.GetPlayers(Army.FPlayer).FGems - Cost);
      AoWE.AoWHSMap.FPlayers.GetPlayers(Army.FPlayer).FMagicControl.FSpells.Add(FSpellID);
    end;
  end;
end;

procedure TWizardsTower.GenerateSettings;
begin
  FSpellID := AoWE.AoWHSSet.FSpellControl.GetRandomSpell(FSpellLevel, FSpellLevel, FMagicSpheres);
end;

procedure TWizardsTower.NewDay;
begin
  inherited NewDay;
  if (AoWE.AoWHSMap.FDay = 1) and (FGenerateSpell or (FSpellID = 0)) then GenerateSettings;
end;

function TWizardsTower.CanEnter(Player: Shortint): Boolean;
var ArmyHS: TArmyHS;
begin
  ArmyHS := TArmyHS(Owner.FindOwnedChild($20217));
  if (ArmyHS = nil) or (ArmyHS.FArmy.FPlayer <> Player) then Result := False
  else Result := True;
end;

function TWizardsTower.Enter: Boolean;
var Log: TEnterWizardsTowerEventLog;
begin
  if CanEnter(AoWE.AoWHSMap.FSeatedPlayer) then
  begin
    Log := TEnterWizardsTowerEventLog.Create(nil);
    Log.FTower := Self;
    Log.Execute(True, etUser, nil);
    Log.Release;
    Result := True;
  end
  else Result := False;
end;

function TWizardsTower.ExecuteTE(Event: TStructureTE; Executer: TTokenExecuter): TExecuteResult;
var
  Player: TPlayer;
  Reason: string;
begin
  Result := inherited ExecuteTE(Event, Executer);
  if (Event.FAction = 1) and CanBuy(Event.FParam, Reason) then
  begin
    Player := AoWHSMap.FPlayers.GetPlayers(Event.FParam);
    Player.SetGems(Player.FGems - BuyCost);
    Player.FMagicControl.FSpells.Add(FSpellID);
    if AoWHSMap.FSeatedPlayer = Event.FParam then
    begin
      AoWHSMap.ShowMessage(SysUtils.Format(TranslateRStr(TheyTaughtYouTheSpellXRStr),
        [AoWE.AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName]));
    end;
  end;
end;

function TWizardsTower.BuyCost: Integer;
begin
  if FSpellID <> 0 then Result := AoWE.AoWHSSet.FSpellControl.GetSpell(FSpellID).FResearchCost
  else Result := -1;
end;

function TWizardsTower.CanBuy(Player: Shortint; var Reason: string): Boolean;
begin
  if FSpellID <> 0 then
  begin
    if AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FSpells.IndexOf(FSpellID) = -1 then
    begin
      if AoWE.AoWHSMap.FPlayers.GetPlayers(Player).FGems >= BuyCost then Result := True
      else
      begin
        Result := False;
        Reason := TranslateRStr(NotEnoughGoldRStr);
      end;
    end
    else
    begin
      Result := False;
      Reason := TranslateRStr(SpellIsAlreadyResearchedRStr);
    end;
  end
  else Result := False;
end;

function TWizardsTower.Buy(Player: Shortint; var Reason: string): Boolean;
var TE: TStructureTE;
begin
  Reason := '';
  if CanBuy(Player, Reason) and not AoWE.AoWHSMap.FPlayers.GetPlayers(Player).GetBusy then
  begin
    TE := CreateTE;
    SetupTE(TE);
    TE.FAction := 1;
    TE.FParam := Player;
    AoWE.AoWHSMap.FTokenManager.GetTokenControl(Player).AddEvent(TE);
    TE.Release;
    Result := True;
  end
  else Result := False;
end;

class function TWizardsTowerResource.ResourceEditName: string;
begin Result := TranslateRStr(WizardsTowerRStr); end;

class function TWizardsTowerResource.ClassID: Integer;
begin Result := $2089F; end;

function TWizardsTowerResource.ResourceUserClassID: Integer;
begin Result := $2089E; end;

procedure RegisterWizardsTower(AEngine: TEngine);
begin AEngine.RegisterEClasses([TWizardsTower, TWizardsTowerResource]); end;

initialization
finalization
end.
