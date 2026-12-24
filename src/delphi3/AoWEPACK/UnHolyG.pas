unit UnHolyG;

{ UnHolyG, recovered from AoWEPACK.dpl at the original instance layouts. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, ILTer, EventLog, GlobalTargetSpells, Animation, AoWE;

type THashFit = record end;
  TUnHolyGround = class;
  TUnHolyGroundResource = class;
  TUnholyGroundSpellTE = class;
  TUnholyGroundSpell = class;


  TUnHolyGroundMode = set of (ugmHide);

  { TUnHolyGround (instance size 32, VMT 557C8B10): $1C FMode, $1D FPlayer,
    $1E FDuration, $1F FOriginalOverlay. }
  TUnHolyGround = class(TILTerrainMO)
  public
    FMode: TUnHolyGroundMode; { $1C }
    FPlayer: Shortint; { $1D }
    FDuration: Shortint; { $1E }
    FOriginalOverlay: Shortint; { $1F }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    function PlaceOnMap: Boolean; override;
    procedure RemoveFromMap; override;
    procedure MapFieldMsgProc(var Msg: HSEngine.TMapFieldMsg); override;
    function CanMoveOver(const Info: HSEngine.THSSenderInfo): Integer; override;
    procedure UpdateMapField(const Info: HSEngine.THSMapFieldInfo); override;
    procedure TriggerArmyDamage(Army: TArmyHS);
    procedure ArmyPlaced(Army: TArmyHS);
    procedure RestoreTerrain;
    procedure NewTurn(Player: Shortint);
    function CanDoDamage(Units: TUnitList): Boolean;
    procedure ShowSummonAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
    procedure NewFrameSummonAnimation(Anim: TAnimation; FrameCounter: Integer);
  private FHashFit_h8JKLNRMW: THashFit; public property HashFit: THashFit read FHashFit_h8JKLNRMW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnHolyGroundResource (instance size 68, VMT 557C8CC0) }
  TUnHolyGroundResource = class(TILTerrainMOR)
  public
    class function ResourceEditName: string; override;
    class function ClassID: Integer; override;
    function ResourceUserClassID: Integer; override;
  end;

  { TUnholyGroundSpellTE (instance size 36, VMT 557C8DC0) }
  TUnholyGroundSpellTE = class(TGlobalTargetSpellTE)
  protected
    procedure CreateUnholyGround(Source: TAbstractUnit);
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
  public
    class function ClassID: Integer; override;
  end;

  { TUnholyGroundSpell (instance size 60, VMT 557C8EA4) }
  TUnholyGroundSpell = class(TGlobalTargetSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl); override;
    function TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean; override;
    function ValidTargetSelectionMapF(Field: TMapField): Boolean; override;
    function ValidTargetMapF(Field: TMapField): Boolean; override;
  private FHashFit_h1PMNUNLY: THashFit; public property HashFit: THashFit read FHashFit_h1PMNUNLY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure RegisterUnHolyGround(AEngine: TEngine);
procedure UnRegisterUnholyGround(AEngine: TEngine);

implementation


type
  PAoWMap = ^TAoWHSMap;
  PAoWSet = ^TAoWHSSet;


class function TUnHolyGround.ClassID: Integer;
begin Result := $20391; end;

procedure TUnHolyGround.TriggerArmyDamage(Army: TArmyHS);
var
  Log: TArmyEventLog;
  I, Damage, Damaged: Integer;
  AUnit: TAbstractUnit;
begin
  Damaged := 0;
  System.RandSeed := AoWE.AoWHSMap.Random($FFFFFF);
  Log := TArmyEventLog.Create(nil);
  Log.FArmyText := TranslateRStr(UnholyGroundDamageRStr);
  Log.FArmyMessages.Add(TranslateRStr(UnholyGroundDamageRStr));
  Log.FArmyIcon := 2;
  with Army.FArmy do
  begin
    for I := 0 to Count - 1 do
    begin
      AUnit := GetUnit(I);
      if (AUnit.GetAlignment <> alNone) and
        (AUnit.GetAlignment in AoWE.alsPureGood) and not AUnit.GetAbilityEnabled(1) then
      begin
        Damage := AUnit.ExecuteDamageRole(4, 3, [dtDeath]);
        if Damage > AUnit.GetHitPoints then Damage := AUnit.GetHitPoints;
        if Damage <> 0 then
        begin
          AUnit.SetHitPoints(AUnit.GetHitPoints - Damage);
          Inc(Damaged);
        end;
        Log.FDamageValues.Add(Damage);
        Log.FDamageTypes.Add(Ord(dtDeath));
      end
      else
      begin
        Log.FDamageValues.Add(0);
        Log.FDamageTypes.Add(Ord(dtDeath));
      end;
    end;
    Log.FPlayer := FPlayer;
    Log.FArmyView.Setup(GetArmyHS.FArmy, $FF);
  end;
  Log.ValidateGameOver;
  if Damaged <> 0 then
    DistributeLocationEventLog(Log, Log.FPlayer, GetXhx, GetYhx, GetLhx, True);
  Log.Release;
  Army.FArmy.Validate;
end;

procedure TUnHolyGround.ArmyPlaced(Army: TArmyHS);
begin
  if not (msEditting in AoWE.AoWHSMap.Status) then TriggerArmyDamage(Army);
end;

procedure TUnHolyGround.RestoreTerrain;
var
  Field: TMapField;
  Overlay: Shortint;
begin
  Field := TMapField(Owner);
  Overlay := FOriginalOverlay;
  Destroy;
  if Overlay > 0 then
    AoWE.AoWHSMap.PlaceTerrain(Field.Xhx, Field.Yhx, Field.Lhx, Field.TerrainType, Overlay);
end;

procedure TUnHolyGround.NewTurn(Player: Shortint);
var Army: TArmyHS;
begin
  Army := TArmyHS(Owner.FindOwnedChild($20217));
  if (Army <> nil) and (Player = Army.FArmy.FPlayer) then TriggerArmyDamage(Army);
  if (Player = FPlayer) and (FDuration > 0) then
  begin
    Dec(FDuration);
    if FDuration = 0 then RestoreTerrain;
  end;
end;

function TUnHolyGround.CanDoDamage(Units: TUnitList): Boolean;
var I: Integer; AUnit: TAbstractUnit;
begin
  Result := False;
  I := Units.Count;
  while not Result and (I <> 0) do
  begin
    Dec(I);
    AUnit := Units.GetUnit(I);
    Result := not (dtDeath in AUnit.GetImmunityTypes) and
      (AUnit.GetAlignment <> alNone) and (AUnit.GetAlignment in AoWE.alsPureGood) and
      not AUnit.GetAbilityEnabled(1);
  end;
end;

procedure TUnHolyGround.UpdateMapField(const Info: THSMapFieldInfo);
begin
  if FResource.TerrainList.Terrain[Info.HN] >= 0 then
    TAoWMapField(Info.MapField).FFieldFlags := TAoWMapField(Info.MapField).FFieldFlags or $2000;
end;

function TUnHolyGround.PlaceOnMap: Boolean;
begin
  Result := inherited PlaceOnMap;
  if Result then UpdateMapFields(TMapLevel(Owner.Owner), GetXhx, GetYhx);
end;

procedure TUnHolyGround.RemoveFromMap;
var Level: TMapLevel;
begin
  Level := TMapLevel(Owner.Owner);
  inherited RemoveFromMap;
  UpdateMapFields(Level, FXhx, FYhx);
end;

procedure TUnHolyGround.ReadWrite(Stream: TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwShortintEx(FPlayer, -1, 40);
  Stream.rwShortintEx(FDuration, -1, 41);
  Stream.rwShortintEx(FOriginalOverlay, -1, 42);
end;

function TUnHolyGround.CanMoveOver(const Info: THSSenderInfo): Integer;
begin
  if FResource.TerrainList.Terrain[Info.HN] >= 0 then
  begin
    if not CanDoDamage(TMoveControl(Info.Sender).FSettings.FUnits) then Result := 1
    else begin Result := 0; Exit; end;
  end
  else Result := 1;
end;

procedure TUnHolyGround.MapFieldMsgProc(var Msg: TMapFieldMsg);
begin
  inherited MapFieldMsgProc(Msg);
  if Msg.MsgID = $1142 then
  begin
    if FResource.TerrainList.Terrain[Msg.HN] >= 0 then
    begin
      ArmyPlaced(TArmyHS(Msg.Param[0]));
      Exit;
    end;
  end
  else if Msg.MsgID = $1120 then
  begin
    if FResource.TerrainList.Terrain[Msg.HN] >= 0 then
      if CanDoDamage(TArmyHS(Msg.Param[0]).FArmy) then Msg.Result := 1;
  end
  else if TMapFieldMsg(Pointer(@Msg)^).MsgID = $1132 then
    if (FResource.TerrainList.Terrain[Msg.HN] >= 0) and (FPlayer > 0) and
      (FDuration > 0) then RestoreTerrain;
end;

procedure TUnHolyGround.MsgProc(var Msg: TEMsg; Sender: TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020002 then NewTurn(Msg.Value);
end;

procedure TUnHolyGround.Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
begin
  if not (ugmHide in FMode) then inherited Show(XhpSurf, YhpSurf, SurfaceDesc);
end;

procedure TUnHolyGround.ShowSummonAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var Field: TMapField;
begin
  Field := AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx);
  if (Self = Field.FindOwnedChild($20391)) and (Ord(AoWE.AoWEngine.FAnimationDetail) <> 0) and
    (Anim.FFrameCounter = 0) then
    if (AoWE.AoWHSMap.FSeatedPlayer = Anim.FTag) or
      AoWE.AoWHSMap.WatchingTerrain(GetXhx, GetYhx, GetLhx, 0) then
      AoWE.AoWHSSet.FSpellControl.GetSpell(14).FCastSounds.Play(0);
end;

procedure TUnHolyGround.NewFrameSummonAnimation(Anim: TAnimation; FrameCounter: Integer);
var Field: TMapField;
begin
  Anim := TAnimation(AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx));
  if (Self = TMapField(Anim).FindOwnedChild($20391)) and (FrameCounter = 9) then
    FMode := FMode - [ugmHide];
end;

class function TUnHolyGroundResource.ResourceEditName: string;
begin
  Result := TranslateRStr(AoWE.UnholyGroundRStr);
end;

class function TUnHolyGroundResource.ClassID: Integer;
begin
  Result := $20392;
end;

function TUnHolyGroundResource.ResourceUserClassID: Integer;
begin
  Result := $20391;
end;

class function TUnholyGroundSpellTE.ClassID: Integer;
begin
  Result := $21307;
end;

procedure TUnholyGroundSpellTE.CreateUnholyGround(Source: TAbstractUnit);


var
  Level: TMapLevel;
  Walk: THNWalkData;
  Resource: TUnHolyGroundResource;
  MapF: TAoWMapField;
  Ground: TUnHolyGround;
  Anim: TImageSequenceAnimation;
begin
  Level := AoWE.AoWHSMap.MapContainer.MapLevels[FLocation.L];
  InitHNWalk(Walk, FLocation.X, FLocation.Y, 0);
  Resource := TUnHolyGroundResource(AoWE.AoWHSSet.MapObjectResourceList.FindChild($20392));
  while Walk.Radius <= 1 do
  begin
    if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
    begin
      MapF := TAoWMapField(Level.GetField(Walk.X, Walk.Y));
      if TGlobalTargetSpell(AoWE.AoWHSSet.FSpellControl.GetSpell(14)).ValidTargetMapF(MapF) then
        if MapF.GetArmyHS = nil then
      begin
        MapF.RestoreTerrain;
        Ground := TUnHolyGround(Resource.CreateResourceUser);
        Ground.FDuration := 3 + (AoWE.AoWHSMap.Random(11) - 5) div 5;
        Ground.FPlayer := Source.FPlayer;
        Ground.FOriginalOverlay := MapF.OverlayType;
        AoWE.AoWHSMap.ClearTerrain(Walk.X, Walk.Y, FLocation.L, 0, -1);
        if AoWE.AoWHSMap.PlaceHX(Ground, Walk.X, Walk.Y, FLocation.L) then
        begin
          Ground.FMode := [ugmHide];
          Anim := TImageSequenceAnimation.Create(nil);
          Anim.SetImageSequence(AoWE.AoWHSSet.FSpellControl.GetSpell(14).FCastImages.ImageSequences[0]);
          Anim.FOnShow := Ground.ShowSummonAnimation;
          Anim.FOnNewFrame := Ground.NewFrameSummonAnimation;
          Anim.FFrameCounter := -AoWE.AoWHSMap.Random(15);
          Anim.FTag := Source.FPlayer;
          AoWE.AoWHSMap.PlaceHX(Anim, Walk.X, Walk.Y, FLocation.L);
        end
        else Ground.Free;
      end;
    end;
    WalkToNextHN(Walk);
  end;
end;

function TUnholyGroundSpellTE.Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
begin
  inherited Process(Source, ExecuteCount);
  CreateUnholyGround(Source);
  AoWE.AoWHSMap.ValidateTerrainObservation(Source.FPlayer, FLocation.X, FLocation.Y, FLocation.L, 1);
  AoWE.AoWHSSet.FSpellControl.GetSpell(FEventSpellID).CastingDone(Source, FEventMana);
  Result := False;
end;

constructor TUnholyGroundSpell.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(AoWE.UnholyGroundsRStr);
  FSpellID := 14;
  FBaseManaCost := 5;
  FSpellLevel := 2;
  FMagicSphere := msDeath;
  FAboveGroundOnly := False;
end;

function TUnholyGroundSpell.ValidTargetMapF(Field: TMapField): Boolean;
begin
  Result := inherited ValidTargetMapF(Field) and (Field.TerrainType in [1..5, 12]);
  { Original precedence accepts these overlays without the terrain test. }
  Result := Result and (Field.OverlayType = -1) or (Field.OverlayType in [1..4, 9]);
  Result := Result and (Field.FindNoneTransparentHS(TStructure) = nil) and (TAoWMapField(Field).GetArmyHS = nil);
end;

function TUnholyGroundSpell.ValidTargetSelectionMapF(Field: TMapField): Boolean;
var
  Army: TArmyHS;
begin
  Result := inherited ValidTargetMapF(Field) and (Field.TerrainType in [1..5, 12]);
  { Original precedence accepts these overlays without the terrain test. }
  Result := Result and (Field.OverlayType = -1) or (Field.OverlayType in [1..4, 9]);
  Result := Result and (Field.FindNoneTransparentHS(TStructure) = nil);
  if Result then
  begin
    Army := TAoWMapField(Field).GetArmyHS;
    if Army <> nil then Result := not Army.VisibleForSeatedPlayer;
  end;
end;

procedure TUnholyGroundSpell.SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl);
var
  I: Integer;
begin
  inherited SetupTargetSelection(Source, TargetSelection);
  TargetSelection.FHNs.Clear;
  for I := 0 to RadToHN(2) - 1 do TargetSelection.FHNs.Add(0);
end;

function TUnholyGroundSpell.TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean;
var
  Event: TUnholyGroundSpellTE;
begin
  Event := TUnholyGroundSpellTE.Create(nil);
  Event.Initialize(FSpellID, Source.FPlayer, Source.FUnitID, FBaseManaCost);
  Event.SetLocation(X, Y, L);
  AoWE.AoWHSMap.FTokenManager.GetTokenControl(Source.FPlayer).AddEvent(Event);
  Event.Release;
  Result := True;
end;

procedure RegisterUnHolyGround(AEngine: TEngine);
begin
  AEngine.RegisterEClasses([TUnHolyGround, TUnHolyGroundResource, TUnholyGroundSpellTE]);
  TAoWEngine(AEngine).FGameSet.FSpellControl.RegisterSpell(TUnholyGroundSpell.Create(nil));
end;

procedure UnRegisterUnholyGround(AEngine: TEngine);
begin
  AEngine.UnRegisterEClasses([TUnHolyGround, TUnHolyGroundResource, TUnholyGroundSpellTE]);
  TAoWEngine(AEngine).FGameSet.FSpellControl.UnregisterSpellID(14);
end;

initialization


finalization

end.
