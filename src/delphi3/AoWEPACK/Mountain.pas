unit Mountain;

{ Mountain, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json.
  Mountain terrain and raised terrain bodies recovered from the original code. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, ILTer, Terrain, AoWTer, GlobalTargetSpells, Animation, AoWE;

type THashFit = record end;
  TMountainMO = class;
  TMountainMOR = class;
  TRaisedMountain = class;
  TRaisedMountainResource = class;
  TRaiseTerrainTE = class;
  TRaiseTerrain = class;


  { TMountainMO (instance size 20, VMT 557A266C) }
  TMountainMO = class(TAoWTerrain)
  public
    class function ClassID: Integer; override;
    function GetOverlay(Index: Integer): Shortint; override;
    function CanChangeTerrain(const Info: HSEngine.THSSenderInfo): Boolean; override;
    function CanPlace(MapContainer: HSEngine.TMapContainer; Xhx, Yhx, Lhx: Shortint): Boolean; override;
    function ValidMountainOverlap(MapField: TMapField; Overlay: Shortint): Boolean;
  private FHashFit_h5WJTKOTK: THashFit; public property HashFit: THashFit read FHashFit_h5WJTKOTK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TMountainMOR (instance size 76, VMT 557A2814) }
  TMountainMOR = class(TAoWTerrainResource)
  public
    class function ClassID: Integer; override;
    class function ResourceEditName: string; override;
    function ResourceUserClassID: Integer; override;
  end;

  TRaisedMountainMode = set of (mmHide);

  { TRaisedMountain (instance size 32, VMT 557A2940): $1C FMode,
    $1D FPlayer, $1E FDuration, $1F FOriginalOverlay. }
  TRaisedMountain = class(TILTerrainMO)
  public
    FMode: TRaisedMountainMode; { $1C }
    FPlayer: Shortint; { $1D }
    FDuration: Shortint; { $1E }
    FOriginalOverlay: Shortint; { $1F }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    procedure MapFieldMsgProc(var Msg: HSEngine.TMapFieldMsg); override;
    procedure RestoreTerrain;
    procedure NewTurn(Player: Shortint);
    procedure ShowRaiseTerrainAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
    procedure NewFrameRaiseTerrainAnimation(Anim: TAnimation; FrameCounter: Integer);
  private FHashFit_h7WQSXNVZ: THashFit; public property HashFit: THashFit read FHashFit_h7WQSXNVZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TRaisedMountainResource (instance size 68, VMT 557A2AF4) }
  TRaisedMountainResource = class(TILTerrainMOR)
  public
    class function ClassID: Integer; override;
    class function ResourceEditName: string; override;
    function ResourceUserClassID: Integer; override;
  end;

  { TRaiseTerrainTE (instance size 36, VMT 557A2BF8) }
  TRaiseTerrainTE = class(TGlobalTargetSpellTE)
  protected
    procedure RaiseTerrain(Caster: TAbstractUnit);
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
  public
    class function ClassID: Integer; override;
  end;

  { TRaiseTerrain (instance size 60, VMT 557A2CD0) }
  TRaiseTerrain = class(TGlobalTargetSpell)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl); override;
    function TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean; override;
    function ValidTargetSelectionMapF(Field: TMapField): Boolean; override;
    function ValidTargetMapF(Field: TMapField): Boolean; override;
  private FHashFit_h5WJSTKUO: THashFit; public property HashFit: THashFit read FHashFit_h5WJSTKUO; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure RegisterMountain(AEngine: TEngine);
procedure UnRegisterMountain(AEngine: TEngine);

implementation

type
  PAoWMap = ^TAoWHSMap;
  PAoWSet = ^TAoWHSSet;
  TLocation = packed record X, Y, Layer, Reserved: Shortint end;


class function TMountainMO.ClassID: Integer;
begin Result := $20168; end;

function TMountainMO.GetOverlay(Index: Integer): Shortint;
begin
  Result := FResource.TerrainList.Overlay[Index];
  if Result >= 0 then Result := 0;
end;

function TMountainMO.CanChangeTerrain(const Info: THSSenderInfo): Boolean;
begin Result := True; end;

function TMountainMO.ValidMountainOverlap(MapField: TMapField; Overlay: Shortint): Boolean;
var
  Valid: Boolean;
  I: Integer;
  HS: TMapObject;
  OtherOverlay: Shortint;
begin
  Valid := True;
  I := 0;
  while (I <> MapField.Count) and Valid do
  begin
    HS := TMapObject(MapField.HSList^[I]);
    if HS.ClassID = $20168 then
    begin
      OtherOverlay := HS.Resource.TerrainList.Overlay[MapField.GetHNofHS(HS)];
      Valid := not (((OtherOverlay = 0) and (Overlay = 0)) or
        ((Smallint(OtherOverlay) = 1) and (Smallint(Overlay) = 1)));
    end;
    Inc(I);
  end;
  Result := Valid;
end;

function TMountainMO.CanPlace(MapContainer: TMapContainer; Xhx, Yhx, Lhx: Shortint): Boolean;
var
  I: Integer;
  Valid: Boolean;
  List: TTerrainList;
  MapField: TMapField;
  X, Y: Integer;
  HS: THexagonSprite;
begin
  I := 0;
  Valid := True;
  List := FResource.TerrainList;
  while Valid and (I < List.Count) do
  begin
    if (List.Terrain[I] >= 0) or (List.Overlay[I] >= 0) then
    begin
      CenterHNtoHX(Xhx, Yhx, I, X, Y);
      if (X >= 0) and (Y >= 0) and (X < MapContainer.Width) and (Y < MapContainer.Height) then
      begin
        MapField := MapContainer.GetField(X, Y, Lhx);
        HS := MapField.GetMaxLevelNoneTransparentHS;
        if (HS <> nil) and (HS.ClassID = $20168) then
          Valid := ValidMountainOverlap(MapField, List.Overlay[I])
        else
          Valid := (HS = nil) or (HS.GetLevel < 10);
      end;
    end;
    Inc(I);
  end;
  Valid := Valid and MapContainer.Map.CanChangeTerrain(Self, Xhx, Yhx, Lhx, FResource.TerrainList);
  Result := Valid;
end;

class function TMountainMOR.ClassID: Integer;
begin Result := $20169; end;

class function TMountainMOR.ResourceEditName: string;
begin Result := TranslateRStr(AoWE.MountainRStr); end;

function TMountainMOR.ResourceUserClassID: Integer;
begin Result := $20168; end;

class function TRaisedMountain.ClassID: Integer;
begin Result := $2016A; end;

procedure TRaisedMountain.ReadWrite(Stream: TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwShortintEx(FPlayer, -1, 40);
  Stream.rwShortintEx(FDuration, -1, 41);
  Stream.rwShortintEx(FOriginalOverlay, -1, 42);
end;

procedure TRaisedMountain.RestoreTerrain;
var
  Field: TMapField;
  Overlay: Shortint;
begin
  Field := TMapField(Owner);
  Overlay := FOriginalOverlay;
  Self.Destroy;
  if Overlay > 0 then
    AoWE.AoWHSMap.PlaceTerrain(Field.Xhx, Field.Yhx, Field.Lhx, Field.TerrainType, Overlay);
end;

procedure TRaisedMountain.NewTurn(Player: Shortint);
begin
  if (Player = FPlayer) and (FDuration > 0) then
  begin
    Dec(FDuration);
    if FDuration = 0 then RestoreTerrain;
  end;
end;

procedure TRaisedMountain.MsgProc(var Msg: TEMsg; Sender: TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if Msg.MsgID = $20020002 then NewTurn(Msg.Value);
end;

procedure TRaisedMountain.MapFieldMsgProc(var Msg: TMapFieldMsg);
begin
  inherited MapFieldMsgProc(Msg);
  if Msg.MsgID = $1132 then
    if FResource.TerrainList.Terrain[Msg.HN] >= 0 then RestoreTerrain;
end;

procedure TRaisedMountain.Show(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
begin
  if not (mmHide in FMode) then inherited Show(XhpSurf, YhpSurf, SurfaceDesc);
end;

procedure TRaisedMountain.ShowRaiseTerrainAnimation(Anim: TAnimation; XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
var
  Field: TMapField;
begin
  Field := AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx);
  { Original tests the base mountain ID, although this object is raised terrain. }
  if (Self = Field.FindOwnedChild($20168)) and (Anim.FFrameCounter = 0) then
    if (AoWE.AoWHSMap.FSeatedPlayer = Anim.FTag) or
      AoWE.AoWHSMap.WatchingTerrain(GetXhx, GetYhx, GetLhx, 0) then
      AoWE.AoWHSSet.FSpellControl.GetSpell(19).FCastSounds.Play(0);
end;

procedure TRaisedMountain.NewFrameRaiseTerrainAnimation(Anim: TAnimation; FrameCounter: Integer);
var
  Field: TMapField;
begin
  Anim := TAnimation(AoWE.AoWHSMap.MapContainer.GetField(Anim.GetXhx, Anim.GetYhx, Anim.GetLhx));
  if (TMapField(Anim).FindOwnedChild($2016A) = Self) and (FrameCounter = 9) then
    FMode := FMode - [mmHide];
end;

class function TRaisedMountainResource.ClassID: Integer;
begin Result := $2016B; end;

class function TRaisedMountainResource.ResourceEditName: string;
begin Result := TranslateRStr(RaisedMountainRStr); end;

function TRaisedMountainResource.ResourceUserClassID: Integer;
begin Result := $2016A; end;

class function TRaiseTerrainTE.ClassID: Integer;
begin Result := $2130A; end;

procedure TRaiseTerrainTE.RaiseTerrain(Caster: TAbstractUnit);
var
  Resources: TList;
  Level: TMapLevel;
  Walk: THNWalkData;
  Field: TAoWMapField;
  Mountain: TRaisedMountain;
  Resource: TMapObjectResource;
  I: Integer;
  Found: Boolean;
  Anim: TImageSequenceAnimation;
begin
  Resources := AoWE.AoWHSSet.MapObjectResourceList.FChildren;
  Level := AoWE.AoWHSMap.MapContainer.MapLevels[TLocation(FLocation).Layer];
  InitHNWalk(Walk, TLocation(FLocation).X, TLocation(FLocation).Y, 0);
  while Walk.Radius <= 1 do
  begin
    if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
    begin
      Field := TAoWMapField(Level.Field[Walk.X, Walk.Y]);
      Resource := nil;
      if TRaiseTerrain(AoWE.AoWHSSet.FSpellControl.GetSpell(19)).ValidTargetMapF(Field) then
      begin
        Found := False;
        I := Resources.Count;
        while not Found and (I <> 0) do
        begin
          Dec(I);
          Resource := TMapObjectResource(Resources.List^[I]);
          Found := (Resource.ClassID = $2016B) and (Resource.TerrainList.UsedTerrain = 1);
        end;
        if Found then
        begin
          Field.RestoreTerrain;
          Mountain := TRaisedMountain(Resource.CreateResourceUser);
          Mountain.FDuration := (AoWE.AoWHSMap.Random(11) - 5) div 5 + 3;
          Mountain.FPlayer := Caster.FPlayer;
          Mountain.FOriginalOverlay := Field.OverlayType;
          AoWE.AoWHSMap.ClearTerrain(Walk.X, Walk.Y, TLocation(FLocation).Layer, 0, -1);
          if AoWE.AoWHSMap.PlaceHX(Mountain, Walk.X, Walk.Y, TLocation(FLocation).Layer) then
          begin
            Mountain.FMode := Mountain.FMode + [mmHide];
            Anim := TImageSequenceAnimation.Create(nil);
            Anim.SetImageSequence(AoWE.AoWHSSet.FSpellControl.GetSpell(19).FCastImages.ImageSequences[0]);
            Anim.FOnShow := Mountain.ShowRaiseTerrainAnimation;
            Anim.FOnNewFrame := Mountain.NewFrameRaiseTerrainAnimation;
            Anim.FFrameCounter := -AoWE.AoWHSMap.Random(15);
            AoWE.AoWHSMap.PlaceHX(Anim, Walk.X, Walk.Y, TLocation(FLocation).Layer);
          end;
        end;
      end;
    end;
    WalkToNextHN(Walk);
  end;
end;

function TRaiseTerrainTE.Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean;
begin
  inherited Process(Source, ExecuteCount);
  RaiseTerrain(Source);
  AoWE.AoWHSMap.ValidateTerrainObservation(Source.FPlayer,
    TLocation(FLocation).X, TLocation(FLocation).Y, TLocation(FLocation).Layer, 1);
  AoWE.AoWHSSet.FSpellControl.GetSpell(FEventSpellID).CastingDone(Source, FEventMana);
  Result := False;
end;

constructor TRaiseTerrain.Create(AOwner: TECustomNode);
begin
  inherited Create(AOwner);
  FSpellName := TranslateRStr(RaiseTerrainRStr);
  FSpellID := 19;
  FBaseManaCost := 5;
  FSpellLevel := 4;
  FMagicSphere := msEarth;
  FAboveGroundOnly := True;
end;

function TRaiseTerrain.ValidTargetMapF(Field: TMapField): Boolean;
begin
  Result := inherited ValidTargetMapF(Field) and
    not (TAoWMapField(Field).TerrainType in [0, 6, 10, 13]) and
    not (TAoWMapField(Field).OverlayType in [0]) and
    (TAoWMapField(Field).FindNoneTransparentHS(TStructure) = nil);
  if Result then Result := TAoWMapField(Field).GetArmyHS = nil;
end;

function TRaiseTerrain.ValidTargetSelectionMapF(Field: TMapField): Boolean;
var
  Valid: Boolean;
  Army: TArmyHS;
begin
  Valid := inherited ValidTargetSelectionMapF(Field) and
    not (TAoWMapField(Field).TerrainType in [0, 6, 10, 13]) and
    not (TAoWMapField(Field).OverlayType in [0]) and
    (TAoWMapField(Field).FindNoneTransparentHS(TStructure) = nil);
  if Valid then
  begin
    Army := TAoWMapField(Field).GetArmyHS;
    if Army <> nil then Valid := not Army.VisibleForSeatedPlayer;
  end;
  Result := Valid;
end;

procedure TRaiseTerrain.SetupTargetSelection(Source: TAbstractUnit; TargetSelection: TTargetSelectionControl);
var I: Integer;
begin
  inherited SetupTargetSelection(Source, TargetSelection);
  TargetSelection.FHNs.Clear;
  for I := 0 to RadToHN(2) - 1 do
    TargetSelection.FHNs.Add(0);
end;

function TRaiseTerrain.TargetSelected(Source: TAbstractUnit; X, Y, L: Integer): Boolean;
var Event: TRaiseTerrainTE;
begin
  Event := TRaiseTerrainTE.Create(nil);
  Event.Initialize(FSpellID, TAbstractUnit(Source).FPlayer, TAbstractUnit(Source).FUnitID, FBaseManaCost);
  Event.SetLocation(X, Y, L);
  AoWE.AoWHSMap.FTokenManager.GetTokenControl(TAbstractUnit(Source).FPlayer).AddEvent(Event);
  Event.Release;
  Result := True;
end;

procedure RegisterMountain(AEngine: TEngine);
begin
  AEngine.RegisterEClasses([TMountainMO, TMountainMOR, TRaiseTerrainTE, TRaisedMountain, TRaisedMountainResource]);
  TAoWEngine(AEngine).FGameSet.FSpellControl.RegisterSpell(TRaiseTerrain.Create(nil));
end;

procedure UnRegisterMountain(AEngine: TEngine);
begin
  AEngine.UnregisterEClasses([TMountainMO, TMountainMOR, TRaiseTerrainTE, TRaisedMountain, TRaisedMountainResource]);
  { Original unregisters spell 12, although Raise Terrain registers as spell 19. }
  TAoWEngine(AEngine).FGameSet.FSpellControl.UnregisterSpellID(12);
end;


initialization
finalization

end.
