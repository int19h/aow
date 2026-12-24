unit CombatSpells;

{ CombatSpells, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json.
  All class bodies and registration routines are recovered below. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, AoWE;

type THashFit = record end;
  TCombatSpellCA = class;
  TExclusiveCombatSpellCA = class;
  TMultiTargetCombatSpellCA = class;
  TCombatSpell = class;
  TSolarFlare = class;
  TTurnUndeadSpellCA = class;
  TTurnUndead = class;
  TFastCombatHighPrayerCA = class;
  TTacticalCombatHighPrayerCA = class;
  THighPrayer = class;
  TDeathRay = class;
  TDiseaseCloud = class;
  TMindDecayCA = class;
  TMindDecay = class;
  TChainLightning = class;
  TColdBreath = class;
  TSlowCA = class;
  TSlow = class;
  TEntangleSpellCA = class;
  TEntangle = class;
  TTremors = class;
  TCallFlames = class;
  TFireBreath = class;
  TSwarm = class;
  TGreatHail = class;
  TFireBall = class;
  TGeyser = class;
  TIceShards = class;
  TFrostBeams = class;
  TVaporize = class;
  TFlamingArrow = class;
  TStoning = class;
  TOoze = class;
  TSacredWrath = class;
  TFastCombatTerrorCA = class;
  TTacticalCombatTerrorCA = class;
  TTerror = class;
  TWindsOfFury = class;
  TShockwave = class;
  TSacrificialFlame = class;
  TRecallSpiritCA = class;
  TRecallSpirit = class;
  TAnimateDeadCA = class;
  TAnimateDead = class;


  { TCombatSpellCA (instance size 32, VMT 557F3CC8):
    $18 spell ID, $1C casting mana; source and target IDs inherited at $0D/$0E. }
  TCombatSpellCA = class(TDamageCA)
  public
    FSpellID: Integer;
    FManaCost: Integer;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
  private FHashFit_h7SUKVXKK: THashFit; public property HashFit: THashFit read FHashFit_h7SUKVXKK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TExclusiveCombatSpellCA (instance size 28, VMT 557F3DB8):
    $0C source ID, $0D target ID, $10 casting mana, $14 success, $18 spell ID. }
  TExclusiveCombatSpellCA = class(TCombatAction)
  public
    FSourceID: Byte;
    FTargetID: Byte;
    F_ExclusiveCombatSpellCA_0E: array[0..1] of Byte;
    FManaCost: Integer;
    FSucceeded: Boolean;
    F_ExclusiveCombatSpellCA_15: array[0..2] of Byte;
    FSpellID: Integer;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
  private FHashFit_h6NTTNJLN: THashFit; public property HashFit: THashFit read FHashFit_h6NTTNJLN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TMultiTargetCombatSpellCA (instance size 32, VMT 557F3EAC):
    $0C source ID, $10 target byte list, $14 casting mana, $18 success, $1C spell ID. }
  TMultiTargetCombatSpellCA = class(TCombatAction)
  public
    FSourceID: Byte;
    F_MultiTargetCombatSpellCA_0D: array[0..2] of Byte;
    FTargetIDs: TByteList;
    FManaCost: Integer;
    FSucceeded: Boolean;
    F_MultiTargetCombatSpellCA_19: array[0..2] of Byte;
    FSpellID: Integer;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc); override;
  private FHashFit_h4PPZTSYT: THashFit; public property HashFit: THashFit read FHashFit_h4PPZTSYT; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCombatSpell (instance size 64, VMT 557F3FA4):
    $34 combat statistics (attack, damage, types, repeats, range, radius, targets);
    $3C damage mode, $3D padding. }
  TCombatSpell = class(TSpell)
  public
    FCombatInfo: TSpellCombatInfo; { $34 }
    FDamageMode: Byte; { $3C }
    F_CombatSpell_3D: array[0..2] of Byte;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure GetCombatInfo(Source: TAbstractUnit; var Info: TSpellCombatInfo); override;
    function GetCombatDamageValue(Source, Target: TCombatObject): Integer; override;
    procedure GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    procedure fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
  private FHashFit_h3MSNWZXJ: THashFit; public property HashFit: THashFit read FHashFit_h3MSNWZXJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TSolarFlare (instance size 64, VMT 557F40BC):
    inherited $34 combat statistics, $3C damage mode. }
  TSolarFlare = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TTurnUndeadSpellCA (instance size 32, VMT 557F41D0) }
  TTurnUndeadSpellCA = class(TCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TTurnUndead (instance size 64, VMT 557F42C8):
    inherited $34 combat statistics, $3C damage mode. }
  TTurnUndead = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
  end;

  { TFastCombatHighPrayerCA (instance size 32, VMT 557F43DC) }
  TFastCombatHighPrayerCA = class(TMultiTargetCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
    procedure Generate(Source: TCombatObject);
  end;

  { TTacticalCombatHighPrayerCA (instance size 28, VMT 557F44D0) }
  TTacticalCombatHighPrayerCA = class(TExclusiveCombatSpellCA)
  private
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { THighPrayer (instance size 64, VMT 557F45CC):
    inherited $34 combat statistics, $3C damage mode. }
  THighPrayer = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    procedure fcGetDamageValueEx(Source, ATarget: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
    procedure tcGetDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
  end;

  { TDeathRay (instance size 64, VMT 557F46E0):
    inherited $34 combat statistics, $3C damage mode. }
  TDeathRay = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TDiseaseCloud (instance size 64, VMT 557F47F0):
    inherited $34 combat statistics, $3C damage mode. }
  TDiseaseCloud = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TMindDecayCA (instance size 28, VMT 557F4908) }
  TMindDecayCA = class(TExclusiveCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TMindDecay (instance size 64, VMT 557F49E8):
    inherited $34 combat statistics, $3C damage mode. }
  TMindDecay = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

  { TChainLightning (instance size 64, VMT 557F4AFC):
    inherited $34 combat statistics, $3C damage mode. }
  TChainLightning = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TColdBreath (instance size 64, VMT 557F4C18):
    inherited $34 combat statistics, $3C damage mode. }
  TColdBreath = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TSlowCA (instance size 28, VMT 557F4D2C) }
  TSlowCA = class(TExclusiveCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TSlow (instance size 64, VMT 557F4E00):
    inherited $34 combat statistics, $3C damage mode. }
  TSlow = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
  end;

  { TEntangleSpellCA (instance size 28, VMT 557F4F08) }
  TEntangleSpellCA = class(TExclusiveCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TEntangle (instance size 64, VMT 557F4FF0):
    inherited $34 combat statistics, $3C damage mode. }
  TEntangle = class(TCombatSpell)
  protected
    procedure GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

  { TTremors (instance size 64, VMT 557F5100):
    inherited $34 combat statistics, $3C damage mode. }
  TTremors = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TCallFlames (instance size 64, VMT 557F5210):
    inherited $34 combat statistics, $3C damage mode. }
  TCallFlames = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFireBreath (instance size 64, VMT 557F5324):
    inherited $34 combat statistics, $3C damage mode. }
  TFireBreath = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TSwarm (instance size 64, VMT 557F5438):
    inherited $34 combat statistics, $3C damage mode. }
  TSwarm = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TGreatHail (instance size 64, VMT 557F5544):
    inherited $34 combat statistics, $3C damage mode. }
  TGreatHail = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFireBall (instance size 64, VMT 557F5658):
    inherited $34 combat statistics, $3C damage mode. }
  TFireBall = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TGeyser (instance size 64, VMT 557F5768):
    inherited $34 combat statistics, $3C damage mode. }
  TGeyser = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

  { TIceShards (instance size 64, VMT 557F5874):
    inherited $34 combat statistics, $3C damage mode. }
  TIceShards = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFrostBeams (instance size 64, VMT 557F5988):
    inherited $34 combat statistics, $3C damage mode. }
  TFrostBeams = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TVaporize (instance size 64, VMT 557F5A9C):
    inherited $34 combat statistics, $3C damage mode. }
  TVaporize = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFlamingArrow (instance size 64, VMT 557F5BAC):
    inherited $34 combat statistics, $3C damage mode. }
  TFlamingArrow = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TStoning (instance size 64, VMT 557F5CC4):
    inherited $34 combat statistics, $3C damage mode. }
  TStoning = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TOoze (instance size 64, VMT 557F5DD4):
    inherited $34 combat statistics, $3C damage mode. }
  TOoze = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
  end;

  { TSacredWrath (instance size 64, VMT 557F5EDC):
    inherited $34 combat statistics, $3C damage mode. }
  TSacredWrath = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TFastCombatTerrorCA (instance size 32, VMT 557F5FF4) }
  TFastCombatTerrorCA = class(TMultiTargetCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
    procedure Generate(Source: TCombatObject);
  end;

  { TTacticalCombatTerrorCA (instance size 24, VMT 557F60E0):
    $0C source ID, $0D target ID, $10 casting mana, $14 success. }
  TTacticalCombatTerrorCA = class(TCombatAction)
  public
    FSourceID: Byte; { $0C }
    FTargetID: Byte; { $0D }
    F_TacticalCombatTerrorCA_0E: array[0..1] of Byte;
    FManaCost: Integer; { $10 }
    FSucceeded: Boolean; { $14 }
    F_TacticalCombatTerrorCA_15: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure Generate(Source, Target: TCombatObject);
  private FHashFit_h3PMXUJJU: THashFit; public property HashFit: THashFit read FHashFit_h3PMXUJJU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TTerror (instance size 64, VMT 557F61D4):
    inherited $34 combat statistics, $3C damage mode. }
  TTerror = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure tcGetDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    procedure fcGetDamageValueEx(Source, ATarget: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
  private FHashFit_h7LNXTZMT: THashFit; public property HashFit: THashFit read FHashFit_h7LNXTZMT; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWindsOfFury (instance size 64, VMT 557F62E0): inherited $10 spell ID, $34 combat statistics, $3C damage mode. }
  TWindsOfFury = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

  { TShockwave (instance size 64, VMT 557F63F8): inherited $10 spell ID, $34 combat statistics, $3C damage mode. }
  TShockwave = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TSacrificialFlame (instance size 64, VMT 557F650C): inherited $10 spell ID, $34 combat statistics, $3C damage mode. }
  TSacrificialFlame = class(TCombatSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TRecallSpiritCA (instance size 28, VMT 557F662C): inherited $0C source ID, $0D target ID, $10 mana, $14 success, $18 spell ID. }
  TRecallSpiritCA = class(TExclusiveCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TRecallSpirit (instance size 64, VMT 557F6710): inherited $10 spell ID, $34 combat statistics, $3C damage mode. }
  TRecallSpirit = class(TCombatSpell)
  protected
    procedure fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

  { TAnimateDeadCA (instance size 28, VMT 557F6828): inherited $0C source ID, $0D target ID, $10 mana, $14 success, $18 spell ID. }
  TAnimateDeadCA = class(TExclusiveCombatSpellCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TAnimateDead (instance size 64, VMT 557F690C): inherited $10 spell ID, $34 combat statistics, $3C damage mode. }
  TAnimateDead = class(TCombatSpell)
  protected
    procedure fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
  end;

procedure RegisterCombatSpells(Engine: TAoWEngine);
procedure UnregisterCombatSpells(Engine: TAoWEngine);

implementation


class function TCombatSpellCA.ClassID: Integer;
begin
  Result := $202C2;
end;

procedure TCombatSpellCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FSpellID, 30);
  Stream.rwInteger(FManaCost, 31);
end;

procedure TCombatSpellCA.Execute(Combat: TCombat);
var
  Source: TCombatObject;
begin
  inherited Execute(Combat);
  if (FManaCost <> 0) and (cExecuting in Combat.FStatus) then
  begin
    Source := Combat.FCombatData.FindID(FSourceID);
    AoWHSSet.FSpellControl.GetSpell(FSpellID).CombatCastingDone(Source, FManaCost);
  end;
end;

function TCombatSpellCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastSounds.Play(0);
  if Viewer.FDelay = Viewer.FTime then Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;

procedure TCombatSpellCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if CombatObject.FID = FTargetID then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

procedure TCombatSpellCA.ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  { Original calls ShowObject here, bypassing inherited field markers. }
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if CombatObject.FID = FTargetID then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

procedure TExclusiveCombatSpellCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FSourceID, 20);
  Stream.rwByte(FTargetID, 21);
  Stream.rwInteger(FManaCost, 22);
  Stream.rwBool(FSucceeded, 23);
  Stream.rwInteger(FSpellID, 24);
end;

procedure TExclusiveCombatSpellCA.Execute(Combat: TCombat);

var
  Source: TCombatUnit;
begin
  if (FManaCost <> 0) and (cExecuting in Combat.FStatus) then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    AoWHSSet.FSpellControl.GetSpell(FSpellID).CombatCastingDone(Source, FManaCost);
  end;
end;

function TExclusiveCombatSpellCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastSounds.Play(0);
  if Viewer.FDelay = Viewer.FTime then Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 3 > Viewer.FTime;
end;

procedure TExclusiveCombatSpellCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if CombatObject.FID = FSourceID then
    CombatObject.ShowAttackAnimation(Viewer.FTime, Direction, X, Y, Surface)
  else inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if CombatObject.FID = FTargetID then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

procedure TExclusiveCombatSpellCA.ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  { Original calls ShowObject here, bypassing inherited field markers. }
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if CombatObject.FID = FTargetID then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

constructor TMultiTargetCombatSpellCA.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FTargetIDs := TByteList.Create;
end;

destructor TMultiTargetCombatSpellCA.Destroy;
begin
  FTargetIDs.Free;
  inherited Destroy;
end;

procedure TMultiTargetCombatSpellCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FSourceID, 20);
  Stream.rwStreamProc(21, FTargetIDs.LoadFromStream, FTargetIDs.SaveToStream);
  Stream.rwInteger(FManaCost, 22);
  Stream.rwBool(FSucceeded, 23);
  Stream.rwInteger(FSpellID, 24);
end;

procedure TMultiTargetCombatSpellCA.Execute(Combat: TCombat);
var
  Source: TCombatObject;
begin
  with Combat do
  if (FManaCost <> 0) and (cExecuting in FStatus) then
  begin
    Source := TCombatObject(FCombatData.FindID(FSourceID));
    AoWHSSet.FSpellControl.GetSpell(FSpellID).CombatCastingDone(Source, FManaCost);
  end;
end;

function TMultiTargetCombatSpellCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastSounds.Play(0);
  if Viewer.FDelay = Viewer.FTime then Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 5 > Viewer.FTime;
end;

procedure TMultiTargetCombatSpellCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if CombatObject.FID = FSourceID then
    CombatObject.ShowAttackAnimation(Viewer.FTime, Direction, X, Y, Surface)
  else inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if FTargetIDs.IndexOf(CombatObject.FID) <> -1 then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

procedure TMultiTargetCombatSpellCA.ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  { Original calls ShowObject here, bypassing inherited field markers. }
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWEngine.FCombatFont.SetTextCentered(X + 32, Y + 32 + 8,
      AoWHSSet.FSpellControl.GetSpell(FSpellID).FSpellName, Surface)
  else if FTargetIDs.IndexOf(CombatObject.FID) <> -1 then
    AoWHSSet.FSpellControl.GetSpell(FSpellID).FCastImages.Show(11,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

procedure TMultiTargetCombatSpellCA.ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc);
var
  Source: TCombatObject;
begin
  Source := Viewer.FCombat.FCombatData.FindID(FSourceID);
  Viewer.DefaultShowFightingObjects(nil, Source, Frame, X, Y, Surface);
end;

constructor TCombatSpell.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellType := stCombat;
  FSpellControlTypes := [sctCombat];
  FCombatInfo.Radius := 1;
  FCombatInfo.TargetTypes := [cttEnemy];
  FCastDuration := 5;
  FDamageMode := 0;
end;

procedure TCombatSpell.GetCombatInfo(Source: TAbstractUnit; var Info: TSpellCombatInfo);
begin
  Info := FCombatInfo;
end;

function TCombatSpell.GetCombatDamageValue(Source, Target: TCombatObject): Integer;
begin
  Result := StatisticsToLimitedDV(FCombatInfo.Attack, FCombatInfo.Damage,
    FCombatInfo.DamageTypes, Target.GetHitPoints, Target.GetDefense, Target.GetResistance,
    Target.GetImmunityTypes, Target.GetProtectionTypes) * FCombatInfo.RepeatCount;
end;

function TCombatSpell.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TCombatSpellCA;
begin
  Action := TCombatSpellCA.Create(nil);
  Action.FSpellID := FSpellID;
  Action.GenerateEx(Source, Target, FCombatInfo.Attack, FCombatInfo.Damage,
    FCombatInfo.DamageTypes, FDamageMode);
  if ChargeMana then
    Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Result := Action;
end;

procedure TCombatSpell.GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
var
  Protection, Immunity: TDamageTypes;
begin
  Protection := Target.GetProtectionTypes;
  Immunity := Target.GetImmunityTypes;
  Values.DamageTypes := FCombatInfo.DamageTypes;
  Values.SourceDamage := StatisticsToLimitedDV(FCombatInfo.Attack, FCombatInfo.Damage,
    FCombatInfo.DamageTypes, Target.GetHitPoints, Target.GetDefense, Target.GetResistance,
    Immunity, Protection) * FCombatInfo.RepeatCount;
  { Original recomputes the value, using resistance in place of defense for mode 1. }
  if FDamageMode = 1 then
    Values.SourceDamage := StatisticsToLimitedDV(FCombatInfo.Attack, FCombatInfo.Damage,
      FCombatInfo.DamageTypes, Target.GetHitPoints, Target.GetResistance, Target.GetResistance,
      Immunity, Protection) * FCombatInfo.RepeatCount
  else
    Values.SourceDamage := StatisticsToLimitedDV(FCombatInfo.Attack, FCombatInfo.Damage,
      FCombatInfo.DamageTypes, Target.GetHitPoints, Target.GetDefense, Target.GetResistance,
      Immunity, Protection) * FCombatInfo.RepeatCount;
  Values.SourceCost := StatisticsToMaxDamage(FCombatInfo.Damage, FCombatInfo.DamageTypes,
    Protection, Immunity) * FCombatInfo.RepeatCount;
  Values.TargetDamage := 0;
  Values.TargetCost := 0;
end;

procedure TCombatSpell.fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);

var
  Count, I, Distance: Integer;
  DamageTypes, Protection, Immunity: TDamageTypes;
  Other: TCombatObject;
  Combat: TFastCombat;
  Damage, Defense: Integer;
begin
  with Target do
  begin
    if (WallSituation = wsNone) or (FCombatInfo.Range = -1) or (FCombatInfo.Range >= 8) then
    begin
      Protection := GetProtectionTypes;
      Immunity := GetImmunityTypes;
      DamageTypes := FCombatInfo.DamageTypes;
      Damage := FCombatInfo.Damage;
      Defense := GetDefense;
      if (WallSituation = wsTarget) and ([dtMagic, dtDeath, dtHoly] * FCombatInfo.DamageTypes = []) then
        Inc(Defense, 2);
      Values.DamageTypes := DamageTypes;
      Values.SourceDamage := StatisticsToLimitedDV(FCombatInfo.Attack, Damage, DamageTypes,
        GetHitPoints, Defense, GetResistance, Immunity, Protection) * FCombatInfo.RepeatCount;
      if FCombatInfo.Radius > 1 then
        Values.SourceDamage := (Values.SourceDamage * FCombatInfo.Radius) shr 1;
      Values.SourceCost := StatisticsToMaxDamage(Damage, DamageTypes, Protection, Immunity) * FCombatInfo.RepeatCount;
      Values.TargetDamage := 0;
      Values.TargetCost := 0;
      if (Values.SourceDamage <> 0) and (FCombatInfo.Radius > 1) then
      begin
        Combat := TFastCombat(Source.FCombat);
        Count := 0;
        Distance := Combat.GetRoundDistance;
        if FCombatInfo.Range = -1 then Inc(Distance, 8)
        else if FCombatInfo.Range >= 12 then Inc(Distance, 4)
        else if FCombatInfo.Range >= 8 then Inc(Distance, 2);
        for I := Combat.FSides[GetSide].GetCount - 1 downto 0 do
        begin
          Other := Combat.FSides[GetSide].GetObjects(I);
          if (Target <> Other) and Other.GetEnabled then
            if (Other.FPosition shr 4 = FPosition shr 4) and
            (Other.fcRoundDistance <= Distance) and
            (DamageTypes - Other.GetImmunityTypes <> []) then Inc(Count);
        end;
        if Count <> 0 then
        begin
          if FCombatInfo.Radius < Count then Count := FCombatInfo.Radius;
          Inc(Values.SourceDamage, Round((Values.SourceDamage * Count) * 0.5));
        end;
      end;
    end
    else
    begin
      Values.SourceDamage := 0;
      Values.SourceCost := 0;
      Values.TargetDamage := 0;
      Values.TargetCost := 0;
      Values.DamageTypes := [];
    end;
  end;
end;

procedure TCombatSpell.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  Hero: TAbstractUnit;
  Distance, I: Integer;
  Reason: string;
  Target: TCombatObject;
  Command: TSpellCC;
  Values: TAbilityDamageValues;
begin
  Hero := TCombatUnit(Commands.FSource).FUnit;
  if (Hero is THero) and THero(Hero).CanCastSpellInstantly(FSpellID, FBaseManaCost, Reason) then
  begin
    Distance := TFastCombat(Commands.FCombat).GetRoundDistance;
    if FCombatInfo.Range = -1 then Inc(Distance, 8)
    else if FCombatInfo.Range >= 12 then Inc(Distance, 4)
    else if FCombatInfo.Range >= 8 then Inc(Distance, 2);
    for I := 0 to Commands.FTargetSide.GetCount - 1 do
    begin
      Target := Commands.FTargetSide.GetObjects(I);
      if Target.GetEnabled and (Target.fcRoundDistance <= Distance) then
      begin
        fcGetDamageValueEx(Commands.FSource, Target,
          TFastCombat(Commands.FSource.FCombat).GetWallSituation(Commands.FSource, Target), Values);
        if Values.SourceDamage <> 0 then
        begin
          Command := TSpellCC.Create(52);
          Command.FTarget := Commands.FTargetSide.GetObjects(I);
          Command.FMoveCost := 1;
          Command.SpellID := FSpellID;
          Command.FExpectedDV := DVtoDEV(Values.SourceDamage, Values.TargetDamage, Commands.FSource, Target);
          Commands.Add(Command);
        end;
      end;
    end;
  end;
end;

function TCombatSpell.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  I, J, Count: Integer;
  Action: TCombatAction;
  Other: TCombatObject;
  Distance: Integer;
  Target: TCombatObject;
  Targets: TList;
  Combat: TFastCombat;
begin
  Target := Command.FTarget;
  for I := 0 to FCombatInfo.RepeatCount - 1 do
    if not (csDestroyed in Target.FStatus) then
    begin
      Action := CreateCA(Source, Target, I = 0);
      Source.FCombat.ExecuteCombatAction(Action);
      Action.Release;
    end;
  if FCombatInfo.Radius > 1 then
  begin
    Combat := TFastCombat(Source.FCombat);
    Targets := TList.Create;
    Distance := Combat.GetRoundDistance;
    if FCombatInfo.Range = -1 then Inc(Distance, 8)
    else if FCombatInfo.Range >= 12 then Inc(Distance, 4)
    else if FCombatInfo.Range >= 8 then Inc(Distance, 2);
    for I := Combat.FSides[Target.GetSide].GetCount - 1 downto 0 do
    begin
      Other := Combat.FSides[Target.GetSide].GetObjects(I);
      if (Other <> Target) and Other.GetEnabled and
        (Other.FPosition shr 4 = Target.FPosition shr 4) and
        (Distance >= Other.fcRoundDistance) and
        (FCombatInfo.DamageTypes - Other.GetImmunityTypes <> []) then Targets.Add(Other);
    end;
    { Original shifts Random(4) by two, so this adds no random extra targets. }
    Count := (AoWHSMap.Random(4) shr 2) + FCombatInfo.Radius;
    while (Count <> 0) and (Targets.Count <> 0) do
    begin
      Other := Targets[AoWHSMap.Random(Targets.Count)];
      for J := 0 to FCombatInfo.RepeatCount - 1 do
        if not (csDestroyed in Other.FStatus) then
        begin
          Action := CreateCA(Source, Other, False);
          Source.FCombat.ExecuteCombatAction(Action);
          Action.Release;
        end;
      Targets.Remove(Other);
      Dec(Count);
    end;
    Targets.Free;
  end;
  Result := True;
end;

constructor TSolarFlare.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(SolarFlareRStr);
  FSpellID := 100;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 4;
    DamageTypes := [dtHoly];
    RepeatCount := 1;
    Range := 12;
  end;
end;


class function TTurnUndeadSpellCA.ClassID: Integer;
begin
  Result := $202CC;
end;


procedure TTurnUndeadSpellCA.Execute(Combat: TCombat);
var
  Source: TCombatObject;
  Target: TCombatUnit;
  Data: TUnitEnchantmentAbilityData;
begin
  inherited Execute(Combat);
  if FDamage <> 0 then
  begin
    Source := Combat.FCombatData.FindID(FSourceID);
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    if not (csDestroyed in Target.FStatus) then
    begin
      AoWHSSet.FAbilityControl.GetAbility(34).Expand(Target.FUnit);
      Data := TUnitEnchantmentAbilityData(Target.FUnit.GetAbilityData(34));
      if Data <> nil then Data.FEnchantmentPlayerIndex := Source.FCombatPlayer;
    end;
  end;
end;


constructor TTurnUndead.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(TurnUndeadRStr);
  FSpellID := 101;
  FDamageMode := 1;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 5;
    DamageTypes := [dtHoly];
    RepeatCount := 1;
    Range := 12;
  end;
end;


function TTurnUndead.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TTurnUndeadSpellCA;
begin
  Action := TTurnUndeadSpellCA.Create(nil);
  Action.FSpellID := FSpellID;
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  if (Target is TCombatUnit) and (TCombatUnit(Target).FUnit.GetUnitType in [utHumanoid, utCreature]) and
    ((TCombatUnit(Target).FUnit.GetRace = 11) or TCombatUnit(Target).FUnit.GetAbilityEnabled(129)) then
    Action.GenerateEx(Source, Target, FCombatInfo.Attack, FCombatInfo.Damage,
      FCombatInfo.DamageTypes, FDamageMode);
  Result := Action;
end;


procedure TTurnUndead.fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);
begin
  if (Target is TCombatUnit) and (TCombatUnit(Target).FUnit.GetUnitType in [utHumanoid, utCreature]) and
    ((TCombatUnit(Target).FUnit.GetRace = 11) or TCombatUnit(Target).FUnit.GetAbilityEnabled(129)) then
    inherited fcGetDamageValueEx(Source, Target, WallSituation, Values)
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;

class function TFastCombatHighPrayerCA.ClassID: Integer;
begin
  Result := $202C7;
end;


procedure TFastCombatHighPrayerCA.Execute(Combat: TCombat);
var
  I: Integer;
  Target: TCombatObject;
begin
  inherited Execute(Combat);
  for I := FTargetIDs.Count - 1 downto 0 do
  begin
    Target := Combat.FCombatData.FindID(FTargetIDs[I]);
    Target.SetHitPoints(Target.GetHitPoints + 5);
    AoWHSSet.FAbilityControl.GetAbility(100).Expand(TCombatUnit(Target).FUnit);
  end;
end;


procedure TFastCombatHighPrayerCA.Generate(Source: TCombatObject);
var
  I: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
begin
  FSpellID := 102;
  FSourceID := Source.FID;
  with Source.FCombat do Side := FSides[Source.GetSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if (Target is TCombatUnit) and not (csDestroyed in Target.FStatus) then
      FTargetIDs.Add(Target.FID);
  end;
end;


class function TTacticalCombatHighPrayerCA.ClassID: Integer;
begin
  Result := $202CA;
end;


procedure TTacticalCombatHighPrayerCA.Execute(Combat: TCombat);
var
  Target: TCombatObject;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Target := Combat.FCombatData.FindID(FTargetID);
    Target.SetHitPoints(Target.GetHitPoints + 5);
    AoWHSSet.FAbilityControl.GetAbility(100).Expand(TCombatUnit(Target).FUnit);
  end;
end;


constructor THighPrayer.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(HighPrayerRStr);
  FSpellID := 102;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 0;
    DamageTypes := [];
    RepeatCount := 1;
    Range := -1;
    TargetTypes := [cttFriend];
  end;
end;


function THighPrayer.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TTacticalCombatHighPrayerCA;
begin
  Action := TTacticalCombatHighPrayerCA.Create(nil);
  Action.FSucceeded := True;
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  Result := Action;
end;

procedure THighPrayer.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
  Value: Integer;
  Command: TSpellCC;
begin
  Value := 0;
  Side := Commands.FCombat.FSides[Commands.FSource.GetSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if (Target.FCombatValue <> 0) and (Target is TCombatUnit) then
      Inc(Value, DVtoDEV((Target.GetHits - Target.GetHitPoints) * 100, 0, Commands.FSource, Target));
  end;
  if Value <> 0 then
  begin
    Command := TSpellCC.Create(52);
    Command.FTarget := nil;
    Command.FMoveCost := 1;
    Command.SpellID := FSpellID;
    Command.FExpectedDV := Value;
    Commands.Add(Command);
  end;
end;


function THighPrayer.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Action: TFastCombatHighPrayerCA;
begin
  Action := TFastCombatHighPrayerCA.Create(nil);
  Action.Generate(Source);
  Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Source.FCombat.ExecuteCombatAction(Action);
  Action.Release;
  Result := True;
end;


procedure THighPrayer.fcGetDamageValueEx(Source, ATarget: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);
var
  I, Value, Healing: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
begin
  Value := 0;
  Side := Source.FCombat.FSides[Source.GetSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if (Target.FCombatValue <> 0) and (Target is TCombatUnit) then
    begin
      Healing := Target.GetHits - Target.GetHitPoints;
      if Healing > 5 then Healing := 5;
      Inc(Value, Healing * 100);
    end;
  end;
  if Value <> 0 then
  begin
    Values.SourceDamage := Value;
    Values.SourceCost := Value div 100;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [dtDeath];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;


procedure THighPrayer.tcGetDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
var
  Healing, Value: Integer;
begin
  Healing := Target.GetHits - Target.GetHitPoints;
  if Healing > 5 then Healing := 5;
  Value := Healing * 100;
  if Value <> 0 then
  begin
    Values.SourceDamage := Value;
    Values.SourceCost := Value div 100;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [dtDeath];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;


constructor TDeathRay.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(DeathRayRStr);
  FSpellID := 103;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 4;
    DamageTypes := [dtDeath];
    RepeatCount := 1;
    Range := 12;
  end;
end;


constructor TDiseaseCloud.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(DiseaseCloudRStr);
  FSpellID := 104;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 3;
    DamageTypes := [dtDeath];
    RepeatCount := 1;
    Range := 12;
  end;
end;


class function TMindDecayCA.ClassID: Integer;
begin
  Result := $202CB;
end;


procedure TMindDecayCA.Execute(Combat: TCombat);
var
  Source: TCombatObject;
  Target: TCombatUnit;
  I: Integer;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Source := Combat.FCombatData.FindID(FSourceID);
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    Source.SetExperience(Source.GetExperience + Target.GetLevel);
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).ResetCommandedUnits(Target);
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).Uncommand(Target);
    AoWHSSet.FAbilityControl.GetAbility(131).Expand(Target.FUnit);
    Target.SetCombatPlayer(Source.FCombatPlayer);
  end;
end;


constructor TMindDecay.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(MindDecayRStr);
  FSpellID := 106;
  with FCombatInfo do
  begin
    Attack := 5;
    Damage := 0;
    DamageTypes := [dtNone];
    RepeatCount := 1;
    Range := 12;
    Radius := 3;
  end;
end;


function TMindDecay.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TMindDecayCA;
begin
  Action := TMindDecayCA.Create(nil);
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  if (Target is TCombatUnit) and (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) and
    (TCombatUnit(Target).FUnit.GetRace <> 11) and not TCombatUnit(Target).FUnit.GetAbilityEnabled(129) and
    not (TCombatUnit(Target).FUnit is TLeader) then
    Action.FSucceeded := HitRole(FCombatInfo.Attack - Target.GetResistance);
  Result := Action;
end;


constructor TChainLightning.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(ChainLightningRStr);
  FSpellID := 107;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 4;
    DamageTypes := [dtLightning];
    RepeatCount := 1;
    Range := 12;
    Radius := 3;
  end;
end;


constructor TColdBreath.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(ColdBreathRStr);
  FSpellID := 108;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 5;
    DamageTypes := [dtCold];
    RepeatCount := 1;
    Range := 4;
  end;
end;


class function TSlowCA.ClassID: Integer;
begin
  Result := $202D0;
end;


procedure TSlowCA.Execute(Combat: TCombat);
var
  Target: TCombatUnit;
  Source: TCombatObject;
  Enchantment: TUnitEnchantment;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    Source := Combat.FCombatData.FindID(FSourceID);
    if Target.FUnit.ExpandAbility(132) then
    begin
      Enchantment := TUnitEnchantmentAbilityData(Target.FUnit.GetAbilityData(132)).FEnchantment;
      Enchantment.SetUpkeep(0);
      Enchantment.SetSource(Source.GetPlayer);
    end;
  end;
end;


constructor TSlow.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(SlowRStr);
  FSpellID := 110;
  with FCombatInfo do
  begin
    Attack := 9;
    Damage := 0;
    DamageTypes := [dtNone];
    RepeatCount := 1;
    Range := 12;
  end;
end;


procedure TSlow.GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
begin
  with Values do
  begin
    SourceDamage := 0;
    SourceCost := 0;
    TargetDamage := 0;
    TargetCost := 0;
    DamageTypes := [];
  end;
end;


function TSlow.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TSlowCA;
begin
  Action := TSlowCA.Create(nil);
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  if not Target.GetAbilityEnabled(132) then
    Action.FSucceeded := HitRole(FCombatInfo.Attack - Target.GetResistance);
  Result := Action;
end;


class function TEntangleSpellCA.ClassID: Integer;
begin
  Result := $202C8;
end;


procedure TEntangleSpellCA.Execute(Combat: TCombat);
var
  Source: TCombatObject;
  Target: TCombatUnit;
  Data: TUnitEnchantmentAbilityData;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Source := Combat.FCombatData.FindID(FSourceID);
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    AoWHSSet.FAbilityControl.GetAbility(94).Expand(Target.FUnit);
    Data := TUnitEnchantmentAbilityData(Target.FUnit.GetAbilityData(94));
    if Data <> nil then Data.FEnchantmentPlayerIndex := Source.FCombatPlayer;
  end;
end;


constructor TEntangle.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(EntangleRStr);
  FSpellID := 111;
  with FCombatInfo do
  begin
    Attack := 7;
    Damage := 0;
    DamageTypes := [dtNone];
    RepeatCount := 1;
    Range := 12;
  end;
end;


function TEntangle.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TEntangleSpellCA;
begin
  Action := TEntangleSpellCA.Create(nil);
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  if not Target.GetAbilityEnabled(1) and not Target.GetAbilityEnabled(94) then
    Action.FSucceeded := HitRole(FCombatInfo.Attack - Target.GetResistance);
  Result := Action;
end;


procedure TEntangle.GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
begin
  if not Target.GetAbilityEnabled(1) and not Target.GetAbilityEnabled(94) then
  begin
    Values.SourceDamage := Round((Target.GetHitPoints * 100) * HitRoleProbability(FCombatInfo.Attack - Target.GetResistance));
    Values.SourceCost := Target.GetHitPoints;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [dtNone];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;


constructor TTremors.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TremorsRStr; { Original leaves this spell name untranslated. }
  FSpellID := 112;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 5;
    DamageTypes := [dtPhysical, dtWall];
    RepeatCount := 1;
    Range := -1;
    Radius := 5;
  end;
end;


constructor TCallFlames.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(CallFlamesRStr);
  FSpellID := 113;
  with FCombatInfo do
  begin
    Attack := 9;
    Damage := 3;
    DamageTypes := [dtFire];
    RepeatCount := 1;
    Range := 8;
    Radius := 1;
  end;
end;


constructor TFireBreath.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(FireBreathRStr);
  FSpellID := 114;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 5;
    DamageTypes := [dtFire];
    RepeatCount := 1;
    Range := 4;
    Radius := 3;
  end;
end;


constructor TSwarm.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(SwarmRStr);
  FSpellID := 115;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 2;
    DamageTypes := [dtFire];
    RepeatCount := 1;
    Range := 12;
    Radius := 5;
  end;
end;


constructor TGreatHail.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(GreatHailRStr);
  FSpellID := 116;
  with FCombatInfo do
  begin
    Attack := 5;
    Damage := 5;
    DamageTypes := [dtPhysical, dtWall];
    RepeatCount := 3;
    Range := 12;
    Radius := 2;
  end;
end;


constructor TFireBall.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(FireBallRStr);
  FSpellID := 117;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 6;
    DamageTypes := [dtFire, dtWall];
    RepeatCount := 1;
    Range := 12;
  end;
end;


constructor TGeyser.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(GeyserRStr);
  FSpellID := 118;
  with FCombatInfo do
  begin
    Attack := 9;
    Damage := 5;
    DamageTypes := [dtPhysical];
    RepeatCount := 1;
    Range := 12;
    Radius := 1;
  end;
end;


function TGeyser.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TCombatSpellCA;
begin
  Action := TCombatSpellCA.Create(nil);
  Action.FSpellID := FSpellID;
  if Target.GetAbilityEnabled(1) or Target.GetAbilityEnabled(59) then
    Action.Generate(Source, Target, FCombatInfo.Attack, FCombatInfo.Damage div 2, FCombatInfo.DamageTypes)
  else
    Action.Generate(Source, Target, FCombatInfo.Attack, FCombatInfo.Damage, FCombatInfo.DamageTypes);
  if ChargeMana then Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Result := Action;
end;


constructor TIceShards.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(IceShardsRStr);
  FSpellID := 119;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 4;
    DamageTypes := [dtPhysical];
    RepeatCount := 3;
    Range := 12;
  end;
end;


constructor TFrostBeams.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(FrostBeamsRStr);
  FSpellID := 120;
  with FCombatInfo do
  begin
    Attack := 9;
    Damage := 3;
    DamageTypes := [dtCold];
    RepeatCount := 1;
    Range := 12;
    Radius := 3;
  end;
end;


constructor TVaporize.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(VaporizeRStr);
  FSpellID := 121;
  FDamageMode := 1;
  with FCombatInfo do
  begin
    Attack := 7;
    Damage := 5;
    DamageTypes := [dtPhysical];
    RepeatCount := 1;
    Range := 12;
  end;
end;


constructor TStoning.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(StoningRStr);
  FSpellID := 122;
  with FCombatInfo do
  begin
    Attack := 5;
    Damage := 2;
    DamageTypes := [dtPhysical];
    RepeatCount := 6;
    Range := 12;
  end;
end;


constructor TFlamingArrow.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(FlamingArrowRStr);
  FSpellID := 123;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 4;
    DamageTypes := [dtFire, dtPhysical];
    RepeatCount := 1;
    Range := 12;
  end;
end;


constructor TOoze.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(OozeRStr);
  FSpellID := 124;
  with FCombatInfo do
  begin
    Attack := 0;
    Damage := 0;
    DamageTypes := [];
    RepeatCount := 0;
    Range := 8;
  end;
end;


procedure TOoze.GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
var
  Protection, Immunity: TDamageTypes;
begin
  Protection := Target.GetProtectionTypes;
  Immunity := Target.GetImmunityTypes;
  Values.DamageTypes := FCombatInfo.DamageTypes;
  Values.SourceDamage := Round(HitRoleProbability(FCombatInfo.Attack - Target.GetResistance) * 200);
  Values.SourceCost := 200;
  Values.TargetDamage := 0;
  Values.TargetCost := 0;
end;


constructor TSacredWrath.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(SacredWrathRStr);
  FSpellID := 125;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 5;
    DamageTypes := [dtHoly];
    RepeatCount := 1;
    Range := 8;
    Radius := 3;
  end;
end;


class function TFastCombatTerrorCA.ClassID: Integer;
begin
  Result := $202C1;
end;


procedure TFastCombatTerrorCA.Execute(Combat: TCombat);
var
  I: Integer;
  Target: TCombatUnit;
begin
  inherited Execute(Combat);
  for I := FTargetIDs.Count - 1 downto 0 do
  begin
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetIDs[I]));
    AoWHSSet.FAbilityControl.GetAbility(108).Expand(Target.FUnit);
  end;
end;


procedure TFastCombatTerrorCA.Generate(Source: TCombatObject);
var
  I: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
begin
  FSpellID := 105;
  FSourceID := Source.FID;
  with Source.FCombat do Side := FSides[Source.GetOpponentSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if not (csDestroyed in Target.FStatus) and not Target.GetAbilityEnabled(108) and
      not Target.GetAbilityEnabled(67) and (Target is TCombatUnit) and
      not (dtDeath in Target.GetImmunityTypes) and
      (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) and
      HitRole(6 - Target.GetResistance) then FTargetIDs.Add(Target.FID);
  end;
end;


class function TTacticalCombatTerrorCA.ClassID: Integer;
begin
  Result := $202C9;
end;


procedure TTacticalCombatTerrorCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FSourceID, 20);
  Stream.rwByte(FTargetID, 21);
  Stream.rwInteger(FManaCost, 22);
  Stream.rwBool(FSucceeded, 23);
end;


procedure TTacticalCombatTerrorCA.Execute(Combat: TCombat);
var
  Target, Source: TCombatUnit;
begin
  if FSucceeded then
  begin
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    AoWHSSet.FAbilityControl.GetAbility(108).Expand(Target.FUnit);
  end;
  if (FManaCost <> 0) and (cExecuting in Combat.FStatus) then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    AoWHSSet.FSpellControl.GetSpell(105).CastingDone(Source.FUnit, FManaCost);
  end;
end;


function TTacticalCombatTerrorCA.Play(Viewer: TCombatViewer): Boolean;
begin
  Execute(Viewer.FCombat);
  Result := False;
end;


procedure TTacticalCombatTerrorCA.Generate(Source, Target: TCombatObject);
begin
  FSucceeded := False;
  FSourceID := Source.FID;
  FTargetID := Target.FID;
  if not Target.GetAbilityEnabled(108) and not Target.GetAbilityEnabled(67) and
    (Target is TCombatUnit) and not (dtDeath in Target.GetImmunityTypes) and
    (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) then
    FSucceeded := HitRole(6 - Target.GetResistance);
end;


constructor TTerror.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(TerrorRStr);
  FSpellID := 105;
  with FCombatInfo do
  begin
    Attack := 6;
    Damage := 0;
    DamageTypes := [dtDeath];
    RepeatCount := 1;
    Range := -1;
  end;
end;


function TTerror.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TTacticalCombatTerrorCA;
begin
  Action := TTacticalCombatTerrorCA.Create(nil);
  Action.Generate(Source, Target);
  if ChargeMana then Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Result := Action;
end;


procedure TTerror.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
  Value: Integer;
  Command: TSpellCC;
begin
  Value := 0;
  Side := Commands.FCombat.FSides[Commands.FSource.GetOpponentSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if not Target.GetAbilityEnabled(108) and (Target.FCombatValue <> 0) and
      (Target is TCombatUnit) and not (dtDeath in Target.GetImmunityTypes) then
      Inc(Value, Target.GetTargetPriority);
  end;
  if Value <> 0 then
  begin
    Command := TSpellCC.Create(52);
    Command.FTarget := nil;
    Command.FMoveCost := 1;
    Command.SpellID := FSpellID;
    Command.FExpectedDV := Value;
    Commands.Add(Command);
  end;
end;


function TTerror.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Action: TFastCombatTerrorCA;
begin
  Action := TFastCombatTerrorCA.Create(nil);
  Action.Generate(Source);
  Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Source.FCombat.ExecuteCombatAction(Action);
  Action.Release;
  Result := True;
end;


procedure TTerror.fcGetDamageValueEx(Source, ATarget: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);
var
  I, Value: Integer;
  Side: TCombatSide;
  Target: TCombatObject;
begin
  Value := 0;
  Side := Source.FCombat.FSides[Source.GetOpponentSide];
  for I := Side.GetCount - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if not Target.GetAbilityEnabled(108) and (Target.FCombatValue <> 0) and
      (Target is TCombatUnit) and not (dtDeath in Target.GetImmunityTypes) then
      Inc(Value, Round(HitRoleProbability(6 - Target.GetResistance) * 100));
  end;
  if Value <> 0 then
  begin
    Values.SourceDamage := Value;
    Values.SourceCost := Value div 100;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [dtDeath];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;


procedure TTerror.tcGetDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues);
var
  Value: Integer;
begin
  if not Target.GetAbilityEnabled(108) and (Target.FCombatValue <> 0) and
    (Target is TCombatUnit) and not (dtDeath in Target.GetImmunityTypes) then
    Value := Round(HitRoleProbability(6 - Target.GetResistance) * 100)
  else Value := 0;
  if Value <> 0 then
  begin
    Values.SourceDamage := Value;
    Values.SourceCost := Value div 100;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [dtDeath];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;


constructor TWindsOfFury.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(WindsOfFuryRStr);
  FSpellID := 126;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 5;
    DamageTypes := [dtPhysical];
    RepeatCount := 1;
    Range := 12;
  end;
end;

function TWindsOfFury.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TCombatSpellCA;
begin
  Action := TCombatSpellCA.Create(nil);
  Action.FSpellID := FSpellID;
  if Target.GetAbilityEnabled(1) or Target.GetAbilityEnabled(59) then
    Action.Generate(Source, Target, FCombatInfo.Attack + 2, FCombatInfo.Damage, FCombatInfo.DamageTypes)
  else
    Action.Generate(Source, Target, FCombatInfo.Attack, FCombatInfo.Damage, FCombatInfo.DamageTypes);
  if ChargeMana then
    Action.FManaCost := THero(TCombatUnit(Source).FUnit).CastingMana(Self);
  Result := Action;
end;

constructor TShockwave.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(ShockwaveRStr);
  FSpellID := 127;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 5;
    DamageTypes := [dtPhysical, dtWall];
    RepeatCount := 1;
    Range := 12;
  end;
end;

constructor TSacrificialFlame.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(SacrificialFlameRStr);
  FSpellID := 128;
  with FCombatInfo do
  begin
    Attack := 8;
    Damage := 5;
    DamageTypes := [dtFire];
    RepeatCount := 1;
    Range := 12;
    Radius := 3;
  end;
end;

class function TRecallSpiritCA.ClassID: Integer;
begin Result := 131781; end;

procedure TRecallSpiritCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  NewUnit: TUnit;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    NewUnit := TUnit.Create(nil);
    NewUnit.SetUnitResource(AoWHSSet.FUnitResources.UnitResource[130]);
    NewUnit.SetPlayer(Source.FUnit.FPlayer);
    NewUnit.ExpandAbility(130);
    NewUnit.Activate;
    Target.SetUnit(NewUnit);
    NewUnit.Release;
    Target.SetStatus(Target.FStatus - [csDestroyed]);
    Target.SetCombatPlayer(Source.FCombatPlayer);
  end;
end;

constructor TRecallSpirit.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(RecallSpiritRStr);
  FSpellID := 129;
  with FCombatInfo do
  begin
    Attack := 0;
    Damage := 0;
    DamageTypes := [];
    RepeatCount := 1;
    Range := -1;
  end;
end;

procedure TRecallSpirit.fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);
begin
  if csDestroyed in Target.FStatus then
  begin
    { Original leaves the other damage-value fields unchanged on success. }
    Values.SourceDamage := 200;
    Values.DamageTypes := [];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;

function TRecallSpirit.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TRecallSpiritCA;
begin
  Action := TRecallSpiritCA.Create(nil);
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSucceeded := csDestroyed in Target.FStatus;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  Result := Action;
end;

class function TAnimateDeadCA.ClassID: Integer;
begin Result := 131782; end;

procedure TAnimateDeadCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  NewUnit: TUnit;
begin
  inherited Execute(Combat);
  if FSucceeded then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    NewUnit := TUnit.Create(nil);
    NewUnit.SetUnitResource(AoWHSSet.FUnitResources.UnitResource[201]);
    NewUnit.SetPlayer(Source.FUnit.FPlayer);
    NewUnit.ExpandAbility(130);
    NewUnit.Activate;
    Target.SetUnit(NewUnit);
    NewUnit.Release;
    Target.SetStatus(Target.FStatus - [csDestroyed]);
    Target.SetCombatPlayer(Source.FCombatPlayer);
  end;
end;

constructor TAnimateDead.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AnimateDeadRStr);
  FSpellID := 130;
  with FCombatInfo do
  begin
    Attack := 0;
    Damage := 0;
    DamageTypes := [];
    RepeatCount := 1;
    Range := -1;
  end;
end;

procedure TAnimateDead.fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues);
begin
  if csDestroyed in Target.FStatus then
  begin
    { Original leaves the other damage-value fields unchanged on success. }
    Values.SourceDamage := 200;
    Values.DamageTypes := [];
  end
  else
  begin
    Values.SourceDamage := 0;
    Values.SourceCost := 0;
    Values.TargetDamage := 0;
    Values.TargetCost := 0;
    Values.DamageTypes := [];
  end;
end;

function TAnimateDead.CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction;
var
  Action: TAnimateDeadCA;
begin
  Action := TAnimateDeadCA.Create(nil);
  Action.FSourceID := Source.FID;
  Action.FTargetID := Target.FID;
  Action.FSucceeded := csDestroyed in Target.FStatus;
  Action.FSpellID := FSpellID;
  if ChargeMana then Action.FManaCost := FBaseManaCost;
  Result := Action;
end;

procedure RegisterCombatSpells(Engine: TAoWEngine);
var
  Control: TSpellControl;
begin
  Control := Engine.FGameSet.FSpellControl;
  Engine.RegisterEClasses([TCombatSpellCA, TFastCombatTerrorCA, TTacticalCombatTerrorCA, TRecallSpiritCA, TAnimateDeadCA, TFastCombatHighPrayerCA, TTacticalCombatHighPrayerCA, TEntangleSpellCA, TMindDecayCA, TTurnUndeadSpellCA, TSlowCA]);
  Control.RegisterSpell(TSolarFlare.Create(nil));
  Control.RegisterSpell(TTurnUndead.Create(nil));
  Control.RegisterSpell(THighPrayer.Create(nil));
  Control.RegisterSpell(TDeathRay.Create(nil));
  Control.RegisterSpell(TDiseaseCloud.Create(nil));
  Control.RegisterSpell(TTerror.Create(nil));
  Control.RegisterSpell(TMindDecay.Create(nil));
  Control.RegisterSpell(TChainLightning.Create(nil));
  Control.RegisterSpell(TColdBreath.Create(nil));
  Control.RegisterSpell(TSlow.Create(nil));
  Control.RegisterSpell(TEntangle.Create(nil));
  Control.RegisterSpell(TTremors.Create(nil));
  Control.RegisterSpell(TCallFlames.Create(nil));
  Control.RegisterSpell(TFireBreath.Create(nil));
  Control.RegisterSpell(TSwarm.Create(nil));
  Control.RegisterSpell(TGreatHail.Create(nil));
  Control.RegisterSpell(TFireBall.Create(nil));
  Control.RegisterSpell(TGeyser.Create(nil));
  Control.RegisterSpell(TIceShards.Create(nil));
  Control.RegisterSpell(TFrostBeams.Create(nil));
  Control.RegisterSpell(TVaporize.Create(nil));
  Control.RegisterSpell(TStoning.Create(nil));
  Control.RegisterSpell(TFlamingArrow.Create(nil));
  Control.RegisterSpell(TOoze.Create(nil));
  Control.RegisterSpell(TSacredWrath.Create(nil));
  Control.RegisterSpell(TAnimateDead.Create(nil));
  Control.RegisterSpell(TRecallSpirit.Create(nil));
  Control.RegisterSpell(TWindsOfFury.Create(nil));
  Control.RegisterSpell(TShockwave.Create(nil));
  Control.RegisterSpell(TSacrificialFlame.Create(nil));
end;

procedure UnregisterCombatSpells(Engine: TAoWEngine);
var
  Control: TSpellControl;
begin
  Control := Engine.FGameSet.FSpellControl;
  Engine.UnregisterEClasses([TCombatSpellCA, TFastCombatTerrorCA, TTacticalCombatTerrorCA, TRecallSpiritCA, TAnimateDeadCA, TFastCombatHighPrayerCA, TTacticalCombatHighPrayerCA, TEntangleSpellCA, TMindDecayCA, TTurnUndeadSpellCA, TSlowCA]);
  Control.UnregisterSpellID(100);
  Control.UnregisterSpellID(101);
  Control.UnregisterSpellID(102);
  Control.UnregisterSpellID(103);
  Control.UnregisterSpellID(104);
  Control.UnregisterSpellID(105);
  Control.UnregisterSpellID(106);
  Control.UnregisterSpellID(107);
  Control.UnregisterSpellID(108);
  Control.UnregisterSpellID(110);
  Control.UnregisterSpellID(111);
  Control.UnregisterSpellID(112);
  Control.UnregisterSpellID(113);
  Control.UnregisterSpellID(114);
  Control.UnregisterSpellID(115);
  Control.UnregisterSpellID(116);
  Control.UnregisterSpellID(117);
  Control.UnregisterSpellID(118);
  Control.UnregisterSpellID(119);
  Control.UnregisterSpellID(120);
  Control.UnregisterSpellID(121);
  Control.UnregisterSpellID(122);
  Control.UnregisterSpellID(123);
  Control.UnregisterSpellID(124);
  Control.UnregisterSpellID(125);
  Control.UnregisterSpellID(130);
  Control.UnregisterSpellID(129);
  Control.UnregisterSpellID(126);
  Control.UnregisterSpellID(127);
  Control.UnregisterSpellID(128);
end;


initialization
finalization

end.
