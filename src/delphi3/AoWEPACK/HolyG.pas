unit HolyG;

{ HolyG, from AoWEPACK.dpl. Recovered holy terrain, damage, summoning and
  spell bodies at the original instance layouts and VMT order. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, ILTer, EventLog, GlobalTargetSpells, Animation, AoWE;

type THashFit = record end;
  THolyGround = class;
  THolyGroundResource = class;
  THolyGroundSpellTE = class;
  THolyGroundSpell = class;


  THolyGroundMode = set of (hgmHide);

  { THolyGround (instance size 32, VMT 557C79A0): $1C FMode, $1D FPlayer,
    $1E FDuration, $1F FOriginalOverlay. }
  THolyGround = class(TILTerrainMO)
  public
    FMode: THolyGroundMode; { $1C }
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
  private FHashFit_h0ITUVRMV: THashFit; public property HashFit: THashFit read FHashFit_h0ITUVRMV; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { THolyGroundResource (instance size 68, VMT 557C7B48) }
  THolyGroundResource = class(TILTerrainMOR)
  public
    class function ResourceEditName: string; override;
    class function ClassID: Integer; override;
    function ResourceUserClassID: Integer; override;
  end;

  { THolyGroundSpellTE (instance size 36, VMT 557C7C40) }
  THolyGroundSpellTE = class(TGlobalTargetSpellTE)
  protected
    procedure CreateHolyGround(Caster: TAbstractUnit);
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
  public
    class function ClassID: Integer; override;
  end;

  { THolyGroundSpell (instance size 60, VMT 557C7D1C) }
  THolyGroundSpell = class(TGlobalTargetSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl); override;
    function TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean; override;
    function ValidTargetSelectionMapF(Field: TMapField): Boolean; override;
    function ValidTargetMapF(Field: TMapField): Boolean; override;
  private FHashFit_h7KMMJUPQ: THashFit; public property HashFit: THashFit read FHashFit_h7KMMJUPQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure RegisterHolyGround(Engine: TEngine);
procedure UnRegisterHolyGround(Engine: TEngine);

implementation


type
  PAoWMap = ^TAoWHSMap;
  PAoWSet = ^TAoWHSSet;


class function THolyGround.ClassID: Integer;
begin Result := $20393; end;

procedure THolyGround.TriggerArmyDamage(Army: TArmyHS);
var
  Log: TArmyEventLog;
  I, Damage, Damaged: Integer;
  AUnit: TAbstractUnit;
begin
  Damaged := 0;
  System.RandSeed := AoWE.AoWHSMap.Random($FFFFFF);
  Log := TArmyEventLog.Create(nil);
  Log.FArmyText := TranslateRStr(HolyGroundDamageRStr);
  Log.FArmyMessages.Add(TranslateRStr(HolyGroundDamageRStr));
  Log.FArmyIcon := 2;
  Log.FPlayer := Army.FArmy.FPlayer;
  Log.FArmyView.Setup(Army.FArmy, $FF);
  with Army.FArmy do
    for I := 0 to Count - 1 do
    begin
      AUnit := GetUnit(I);
      if (AUnit.GetAlignment <> alNone) and
        (AUnit.GetAlignment in AoWE.alsPureEvil) and not AUnit.GetAbilityEnabled(1) then
      begin
        Damage := AUnit.ExecuteDamageRole(3, 4, [dtHoly]);
        if Damage > AUnit.GetHitPoints then Damage := AUnit.GetHitPoints;
        if Damage <> 0 then
        begin
          AUnit.SetHitPoints(AUnit.GetHitPoints - Damage);
          Inc(Damaged);
        end;
        Log.FDamageValues.Add(Damage);
        Log.FDamageTypes.Add(Ord(dtHoly));
      end
      else
      begin
        Log.FDamageValues.Add(0);
        Log.FDamageTypes.Add(Ord(dtNone));
      end;
    end;
  Log.ValidateGameOver;
  if Damaged <> 0 then
    DistributeLocationEventLog(Log, Log.FPlayer, GetXhx, GetYhx, GetLhx, True);
  Log.Release;
  Army.FArmy.Validate;
end;

procedure THolyGround.ArmyPlaced(Army: TArmyHS);
begin
  if not (msEditting in AoWE.AoWHSMap.Status) then TriggerArmyDamage(Army);
end;

procedure THolyGround.RestoreTerrain;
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

procedure THolyGround.NewTurn(Player: Shortint);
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

function THolyGround.CanDoDamage(Units: TUnitList): Boolean;
var I: Integer; AUnit: TAbstractUnit;
begin
  Result := False;
  I := Units.Count;
  while not Result and (I <> 0) do
  begin
    Dec(I);
    AUnit := Units.GetUnit(I);
    Result := not (dtHoly in AUnit.GetImmunityTypes) and
      (AUnit.GetAlignment <> alNone) and (AUnit.GetAlignment in AoWE.alsPureEvil) and
      not AUnit.GetAbilityEnabled(1);
  end;
end;

procedure THolyGround.UpdateMapField(const Info: THSMapFieldInfo);
begin
  if FResource.TerrainList.Terrain[Info.HN] >= 0 then
    TAoWMapField(Info.MapField).FFieldFlags := TAoWMapField(Info.MapField).FFieldFlags or $2000;
end;

function THolyGround.PlaceOnMap: Boolean;
begin
  Result := inherited PlaceOnMap;
  if Result then UpdateMapFields(TMapLevel(Owner.Owner), GetXhx, GetYhx);
end;

procedure THolyGround.RemoveFromMap;
var Level: TMapLevel;
begin
  Level := TMapLevel(Owner.Owner);
  inherited RemoveFromMap;
  UpdateMapFields(Level, FXhx, FYhx);
end;

procedure THolyGround.ReadWrite(Stream: TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwShortintEx(FPlayer, -1, 40);
  Stream.rwShortintEx(FDuration, -1, 41);
  Stream.rwShortintEx(FOriginalOverlay, -1, 42);
end;

function THolyGround.CanMoveOver(const Info: THSSenderInfo): Integer;
begin
  if FResource.TerrainList.Terrain[Info.HN] >= 0 then
  begin
    if not CanDoDamage(TMoveControl(Info.Sender).FSettings.FUnits) then Result := 1
    else begin Result := 0; Exit; end;
  end
  else Result := 1;
end;

procedure THolyGround.MapFieldMsgProc(var Msg: TMapFieldMsg);
begin
  inherited MapFieldMsgProc(Msg);
  if Msg.MsgID = $1142 then
  begin
    if (FResource.TerrainList.Terrain[Msg.HN] >= 0) and
      not (msEditting in AoWE.AoWHSMap.Status) then
    begin
      ArmyPlaced(TArmyHS(Msg.Param[0]));
      Exit;
    end;
    Exit;
  end;
  if Integer(Msg.MsgID) = $1120 then
  begin
    if FResource.TerrainList.Terrain[Msg.HN] >= 0 then
      if CanDoDamage(TArmyHS(Msg.Param[0]).FArmy) then Msg.Result := 1;
  end
  else
  if TMapFieldMsg(Pointer(@Msg)^).MsgID = $1132 then
    if (FResource.TerrainList.Terrain[Msg.HN] >= 0) and (FPlayer > 0) and
      (FDuration > 0) then RestoreTerrain;
end;

procedure THolyGround.MsgProc(var Msg: TEMsg; Sender: TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020002 then NewTurn(Msg.Value);
end;

procedure THolyGround.Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
begin
  if not (hgmHide in FMode) then inherited Show(XhpSurf, YhpSurf, SurfaceDesc);
end;

procedure THolyGround.ShowSummonAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var Field: TMapField;
begin
  Field := AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx);
  if (Self = Field.FindOwnedChild($20393)) and (Ord(AoWE.AoWEngine.FAnimationDetail) <> 0) and
    (Anim.FFrameCounter = 0) then
    if (AoWE.AoWHSMap.FSeatedPlayer = Anim.FTag) or
      AoWE.AoWHSMap.WatchingTerrain(GetXhx, GetYhx, GetLhx, 0) then
      AoWE.AoWHSSet.FSpellControl.GetSpell(13).FCastSounds.Play(0);
end;

procedure THolyGround.NewFrameSummonAnimation(Anim: TAnimation; FrameCounter: Integer);
var Field: TMapField;
begin
  Anim := TAnimation(AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx));
  if (Self = TMapField(Anim).FindOwnedChild($20393)) and (FrameCounter = 9) then
    FMode := FMode - [hgmHide];
end;

class function THolyGroundResource.ResourceEditName: string;
begin Result := TranslateRStr(HolyGroundRStr); end;

class function THolyGroundResource.ClassID: Integer;
begin Result := $20394; end;

function THolyGroundResource.ResourceUserClassID: Integer;
begin Result := $20393; end;

class function THolyGroundSpellTE.ClassID: Integer;
begin Result := $21306; end;

procedure THolyGroundSpellTE.CreateHolyGround(Caster: TAbstractUnit);
var
  Level: TMapLevel;
  Walk: THNWalkData;
  Resource: THolyGroundResource;
  Field: TAoWMapField;
  Ground: THolyGround;
  Anim: TImageSequenceAnimation;
begin
  Level := AoWE.AoWHSMap.MapContainer.GetMapLevel(TXYL(FLocation).L);
  InitHNWalk(Walk, TXYL(FLocation).X, TXYL(FLocation).Y, 0);
  Resource := THolyGroundResource(AoWE.AoWHSSet.MapObjectResourceList.FindChild($20394));
  while Walk.Radius <= 1 do
  begin
    if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
    begin
      Field := TAoWMapField(Level.Field[Walk.X, Walk.Y]);
      if THolyGroundSpell(AoWE.AoWHSSet.FSpellControl.GetSpell(13)).ValidTargetMapF(Field) then
        if Field.GetArmyHS = nil then
        begin
          Field.RestoreTerrain;
          Ground := THolyGround(Resource.CreateResourceUser);
          Ground.FDuration := (AoWE.AoWHSMap.Random(11) - 5) div 5 + 3;
          Ground.FPlayer := Caster.FPlayer;
          Ground.FOriginalOverlay := Field.OverlayType;
          AoWE.AoWHSMap.ClearTerrain(Walk.X, Walk.Y, TXYL(FLocation).L, 0, -1);
          if AoWE.AoWHSMap.PlaceHX(Ground, Walk.X, Walk.Y, TXYL(FLocation).L) then
          begin
            Ground.FMode := [hgmHide];
            Anim := TImageSequenceAnimation.Create(nil);
            Anim.SetImageSequence(AoWE.AoWHSSet.FSpellControl.GetSpell(13).FCastImages.ImageSequences[0]);
            Anim.FOnShow := Ground.ShowSummonAnimation;
            Anim.FOnNewFrame := Ground.NewFrameSummonAnimation;
            Anim.FFrameCounter := -AoWE.AoWHSMap.Random(15);
            Anim.FTag := Caster.FPlayer;
            AoWE.AoWHSMap.PlaceHX(Anim, Walk.X, Walk.Y, TXYL(FLocation).L);
          end
          else Ground.Free;
        end;
    end;
    WalkToNextHN(Walk);
  end;
end;

function THolyGroundSpellTE.Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
begin
  inherited Process(Source, ExecuteCount);
  CreateHolyGround(Source);
  AoWE.AoWHSMap.ValidateTerrainObservation(Source.FPlayer,
    TXYL(FLocation).X, TXYL(FLocation).Y, TXYL(FLocation).L, 1);
  AoWE.AoWHSSet.FSpellControl.GetSpell(FEventSpellID).CastingDone(Source, FEventMana);
  Result := False;
end;

constructor THolyGroundSpell.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(HolyGroundsRStr);
  FSpellID := 13;
  FBaseManaCost := 5;
  FSpellLevel := 2;
  FMagicSphere := msLife;
  FAboveGroundOnly := False;
end;

function THolyGroundSpell.ValidTargetMapF(Field: TMapField): Boolean;
begin
  Result := inherited ValidTargetMapF(Field) and (TAoWMapField(Field).TerrainType in [1..5, 12]);
  { Original overlay test allows these overlays even when the terrain check failed. }
  Result := Result and (TAoWMapField(Field).OverlayType = -1) or
    (TAoWMapField(Field).OverlayType in [1..4, 9]);
  Result := Result and (TAoWMapField(Field).FindNoneTransparentHS(TStructure) = nil) and
    (TAoWMapField(Field).GetArmyHS = nil);
end;

function THolyGroundSpell.ValidTargetSelectionMapF(Field: TMapField): Boolean;
var Army: TArmyHS;
begin
  Result := inherited ValidTargetMapF(Field) and (TAoWMapField(Field).TerrainType in [1..5, 12]);
  { Original overlay test allows these overlays even when the terrain check failed. }
  Result := Result and (TAoWMapField(Field).OverlayType = -1) or
    (TAoWMapField(Field).OverlayType in [1..4, 9]);
  Result := Result and (TAoWMapField(Field).FindNoneTransparentHS(TStructure) = nil);
  if Result then
  begin
    Army := TAoWMapField(Field).GetArmyHS;
    if Army <> nil then Result := not Army.VisibleForSeatedPlayer;
  end;
end;

procedure THolyGroundSpell.SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl);
var I: Integer;
begin
  inherited SetupTargetSelection(Source, TargetSelection);
  TargetSelection.FHNs.Clear;
  for I := 0 to RadToHN(2) - 1 do
    TargetSelection.FHNs.Add(0);
end;

function THolyGroundSpell.TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean;
var Event: THolyGroundSpellTE;
begin
  Event := THolyGroundSpellTE.Create(nil);
  Event.Initialize(FSpellID, TAbstractUnit(Source).FPlayer, TAbstractUnit(Source).FUnitID, FBaseManaCost);
  Event.SetLocation(X, Y, L);
  AoWE.AoWHSMap.FTokenManager.GetTokenControl(TAbstractUnit(Source).FPlayer).AddEvent(Event);
  Event.Release;
  Result := True;
end;

procedure RegisterHolyGround(Engine: TEngine);
begin
  Engine.RegisterEClasses([THolyGround, THolyGroundResource, THolyGroundSpellTE]);
  TAoWEngine(Engine).FGameSet.FSpellControl.RegisterSpell(THolyGroundSpell.Create(nil));
end;

procedure UnRegisterHolyGround(Engine: TEngine);
begin
  Engine.UnregisterEClasses([THolyGround, THolyGroundResource, THolyGroundSpellTE]);
  TAoWEngine(Engine).FGameSet.FSpellControl.UnregisterSpellID(13);
end;

initialization


finalization

end.
