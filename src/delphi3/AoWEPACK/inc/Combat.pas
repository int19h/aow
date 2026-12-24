








type
























































































  TAbilityKindBits = set of 0..15;
























































































































































































































































  { Damage-value record, five dwords at 5577F9FF..5577FA24. }





























































































































































































type PShortintValue = ^Shortint;





{ Rank and morale tables read at 557829DD..55782B75. }




































const
  ArmySelectionMasks: array[0..8] of Byte = (0, 1, 3, 7, 15, 31, 63, 127, 255);




















































const
  { One table per movement type; separate constants give the original's direct addressing. }
  WalkingMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, 3, 3, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, -1, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  SwimmingMovePoints: TMovePointTable = (
    (4, -1, -1, -1, 4, -1, -1, 4, 4, -1, 4, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, -1, -1, 4, 4, -1, 4, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, -1, -1, 4, 4, -1, 4, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  FlyingMovePoints: TMovePointTable = (
    (4, -1, -1, -1, 4, -1, 4, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, 8, 4, 4, 4, 4, -1, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, 8, 4, 4, 4, 4, -1, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, 8, 4, 4, 4, 4, -1, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, 8, 4, 4, 4, 4, -1, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, 8, 4, 4, 4, 4, -1, 4, 4, 4, 4, -1, 4, 4, -1, -1),
    (4, -1, -1, -1, -1, 4, 4, -1, 4, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, -1, 4, 4, 4, -1, 4, -1, 4, 4, -1, -1),
    (4, -1, -1, -1, 4, 4, 4, 4, 4, -1, 4, -1, 4, 4, -1, -1),
    (4, -1, -1, -1, 4, 4, -1, 4, 4, -1, 4, -1, 4, 4, -1, -1),
    (4, -1, 4, -1, 4, 4, -1, 4, 4, -1, 4, -1, 4, 4, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, 4, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, -1, 4, 4, 4, -1, 4, -1, 4, 4, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  ForestryMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, 4, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 4, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 4, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 4, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 4, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, 3, 3, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 4, -1, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  CaveCrawlingMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, 6, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, 3, 3, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, 3, -1, 6, 3, -1, 4, -1, 8, -1, -1, -1),
    (3, -1, 6, -1, 3, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  MountaineeringMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, 8, 6, 4, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, 8, 6, 4, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, 8, 6, 4, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, 8, 6, 4, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, 8, 6, 4, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, 3, 3, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, 6, -1, 4, 3, -1, 4, 3, -1, 4, -1, 8, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, 3, -1, -1, -1, 8, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  LavaCrossingMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (4, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, 3, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );
  TunnelingMovePoints: TMovePointTable = (
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (10, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1)
  );















var
  HitProbabilities: array[0..19] of Single;

















type


  TUnitControlCallView = class(TUnitControl)

  end;

  TMapUnitControlView = record
    Reserved: array[0..$FB] of Byte;
    UnitControl: TUnitControlCallView;
  end;
  PMapUnitControlView = ^TMapUnitControlView;










































































































































{ TMPDID is declared with the shared engine globals. }








































































var
  DefenseSortUnits: TUnitList; { $558FA0B0 }
  DefenseSortGroupID: Integer; { $558FA0B4 }


















function TranslateRStr(const S: string): string;
begin
  if AoWEngine <> nil then
  begin
    Result := AoWEngine.TranslateRStr(S);
    Exit;
  end;
  Result := S;
end;
  { CombatDID is declared with the shared engine globals. }

constructor TCombatUnit.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FControlMode := [cmConquerObject];
  FUnitGFXResourceIndex := -1;
end;

destructor TCombatUnit.Destroy;
begin
  SetUnit(nil);
  inherited Destroy;
end;

class function TCombatUnit.ClassID: Integer;
begin Result := $202A1; end;

procedure TCombatUnit.Setup(ID, Side: Byte; AUnit: TAbstractUnit; Position, CombatPlayerIndex: Byte);
begin
  FID := ID;
  FPosition := Position;
  SetCombatPlayer(CombatPlayerIndex);
  SetUnit(TAbstractUnit(AUnit));
end;

function TCombatUnit.GetVisibilityRange: Integer;
var
  Level: Integer;
  AUnit: TAbstractUnit;
begin
  AUnit := FUnit;
  if AUnit <> nil then
  begin
    Level := TAbstractUnit(AUnit).GetAbilityLevel($40);
    if Level <> 0 then
      Result := Level * 2 + 4
    else
      Result := 4;
    if (TCombat(FCombat).FExplorationSite = 1) and
       not TAbstractUnit(FUnit).GetAbilityEnabled($27) then
      Result := (Result + 1) div 2;
  end
  else Result := 0;
end;

procedure TCombatUnit.NewTurn(CombatPlayerIndex: Byte);
var
  AUnit: TAbstractUnit;
begin
  inherited NewTurn(CombatPlayerIndex);
  AUnit := FUnit;
  if AUnit <> nil then AUnit.TriggerNewCombatTurn(Self, CombatPlayerIndex);
end;

procedure TCombatUnit.NewRound;
begin inherited NewRound; end;

procedure TCombatUnit.CombatDone;
var
  AUnit: TAbstractUnit;
begin
  inherited CombatDone;
  AUnit := FUnit;
  if AUnit <> nil then AUnit.TriggerCombatDone(Self);
end;

function TCombatUnit.GetEnabled: Boolean;
begin
  Result := (FUnit <> nil) and ([csDestroyed, csFled] * FStatus = []) and
    not FDisabled;
end;

function TCombatUnit.GetLocked: Boolean;
begin
  Result := TAbstractUnit(FUnit).GetAbilityEnabled($5F) or
    TAbstractUnit(FUnit).GetAbilityEnabled($61) or
    TAbstractUnit(FUnit).GetAbilityEnabled($5C) or
    TAbstractUnit(FUnit).GetAbilityEnabled($5E) or
    TAbstractUnit(FUnit).GetAbilityEnabled($22);
end;

function TCombatUnit.WallCombatFeatures: TWallCombatFeatures;
begin Result := FWallCombatFeatures; end;

function TCombatUnit.ExecuteDamageEffects(DamageTypes: TDamageTypes): TDamageTypes;
begin
  Result := FUnit.ExecuteCombatDamageEffects(TCombat(FCombat), DamageTypes);
end;

function TCombatUnit.ExecuteDamageEffectsRole(DamageTypes: TDamageTypes): TDamageTypes;
begin
  Result := FUnit.ExecuteDamageEffectsRole(DamageTypes);
end;

procedure TCombatUnit.UpdateWallCombatFeatures;
var AUnit: TAbstractUnit;
begin
  AUnit := FUnit;
  if (AUnit <> nil) and not (csDestroyed in FStatus) then
  begin
    FWallCombatFeatures := AUnit.GetWallCombatFeatures;
    if FUnit.GetAbilityEnabled($34) and
      TSpellCastingAbility(AoWHSSet.FAbilityControl.GetAbility($34)).CanCastBreachWallSpell(FUnit) then
      FWallCombatFeatures := FWallCombatFeatures + [wcWallBreaching];
  end
  else FWallCombatFeatures := [];
end;

procedure TCombatUnit.Activate(Combat: Integer);
begin
  inherited Activate(Combat);
  UpdateParty;
  UpdateWallCombatFeatures;
  UpdateUnitGFXResource;
end;

procedure TCombatUnit.Deactivate;
begin
  inherited Deactivate;
  UpdateParty;
  ReleaseUnitGFXResource;
end;

procedure TCombatUnit.Initialize(Combat: Integer);
begin
  inherited Initialize(Combat);
  if FUnit is TLeader then
    TByteList(TCombatData(TCombat(Combat).FCombatData).FInvolvedLeaders).Add(FCombatPlayer);
end;

procedure TCombatUnit.Finalize(Mode: TFinalizeMode);
var Party: TCombatParty; Placed: TArmyHS;
begin
  Mode := Mode; { The self-assignment only sets the register use. }
  if not (csDestroyed in FStatus) and not FUnit.GetAbilityEnabled($82) and
    not FUnit.GetAbilityEnabled($83) then
  begin
    if Mode <> fmAll then
    begin
      if FPosition and $F <= 7 then
      begin
        Party := TCombatPartyList(TCombatData(TCombat(FCombat).FCombatData).FParties).GetParty(FPosition
          shr 4);
        if (Party <> nil) and (Shortint(Party.FPlayerIndex) = FCombatPlayer) then
        begin
          if AoWHSMap.FPlayers.GetPlayers(GetPlayer).FGameOverStatus = goLost then
          begin
            Placed := FUnit.Place(Party.FX, Party.FY, Party.FL,
              0, [pmNeglectEmptyPlayerLocation]);
          end
          else
            Placed := FUnit.Place(Party.FX, Party.FY, Party.FL,
              GetPlayer, [pmNeglectEmptyPlayerLocation]);
          if Placed <> nil then Destroy;
        end;
      end;
    end
    else
    begin
      if FPosition and $F <= 7 then
        Party := TCombatPartyList(TCombatData(TCombat(FCombat).FCombatData).FParties).GetParty(FPosition
          shr 4)
      else Party := nil;
      if (Party = nil) or (Party.FX <> -1) then
      begin
        if AoWHSMap.FPlayers.GetPlayers(GetPlayer).FGameOverStatus = goLost then
          FUnit.Place(TCombatData(TCombat(FCombat).FCombatData).FX,
            TCombatData(TCombat(FCombat).FCombatData).FY,
            TCombatData(TCombat(FCombat).FCombatData).FL, 0, [pmScanArea])
        else
          FUnit.Place(TCombatData(TCombat(FCombat).FCombatData).FX,
            TCombatData(TCombat(FCombat).FCombatData).FY,
            TCombatData(TCombat(FCombat).FCombatData).FL, GetPlayer, [pmScanArea]);
        Destroy;
      end
      else if (Party <> nil) and (Shortint(Party.FPlayerIndex) <> FCombatPlayer) then
        FUnit.Place(TCombatData(TCombat(FCombat).FCombatData).FX,
          TCombatData(TCombat(FCombat).FCombatData).FY,
          TCombatData(TCombat(FCombat).FCombatData).FL, GetPlayer, [pmScanArea]);
    end;
  end
  else Destroy;
end;

procedure TCombatUnit.PlaySFX(Sound: Byte);
begin
  case Sound of
    0: AoWHSSet.FUnitGFXResources.GetUnitGFXResource(FUnit.GetUnitGFXResourceIndex).FSFXLibraries[2].Play(0);
    1: AoWHSSet.FUnitGFXResources.GetUnitGFXResource(FUnit.GetUnitGFXResourceIndex).FSFXLibraries[2].Play(1);
    2: AoWHSSet.FUnitGFXResources.GetUnitGFXResource(FUnit.GetUnitGFXResourceIndex).FSFXLibraries[3].Play(0);
    3: AoWHSSet.FUnitGFXResources.GetUnitGFXResource(FUnit.GetUnitGFXResourceIndex).FSFXLibraries[4].Play(0);
  end;
end;

function TCombatUnit.GetMoves: Integer;
begin Result := TAbstractUnit(FUnit).GetMoves; end;

function TCombatUnit.GetAlignment: TAlignment;
begin Result := TAbstractUnit(FUnit).GetAlignment; end;

function TCombatUnit.GetAbilityOwner: TAbilityOwner;
begin Result := FUnit; end;

function TCombatUnit.GetAbilityEnabled(AbilityID: Integer): Boolean;
begin
  if FUnit <> nil then Result := TAbstractUnit(FUnit).GetAbilityEnabled(AbilityID) else Result := False;
end;

procedure TCombatUnit.SetAbilityEnabled(AbilityID: Integer; Enabled: Boolean);
begin FUnit.SetAbSet(AbilityID, Byte(Enabled)); end;

function TCombatUnit.GetAbilityLevel(AbilityID: Integer): Integer;
begin Result := TAbstractUnit(FUnit).GetAbilityLevel(AbilityID); end;

function TCombatUnit.GetAbilityCount: Integer;
begin
  if FUnit <> nil then Result := TAbstractUnit(FUnit).GetAbilityCount else Result := 0;
end;

function TCombatUnit.GetHits: Shortint;
{ Direct field test retains the receiver. }
begin
  { No cast temporary. }
  if FUnit <> nil then Result := FUnit.GetHits else Result := 0;
end;

function TCombatUnit.GetHitPoints: Shortint;
{ Direct field test retains the receiver. }
begin
  { No cast temporary. }
  if FUnit <> nil then Result := FUnit.GetHitPoints else Result := 0;
end;

procedure TCombatUnit.SetHitPoints(HitPoints: Byte);
{ Direct nil guard. }
begin
  { No cast temporary. }
  if FUnit <> nil then FUnit.SetHitPoints(HitPoints);
end;

procedure TCombatUnit.SetParty(Party: TCombatParty);
var CurrentParty: TCombatParty;
begin
  if Party <> FParty then
  begin
    if (FParty <> nil) and (FUnit <> nil) then FUnit.SetOwner(nil);
    Pointer(FParty) := Pointer(Party);
    CurrentParty := FParty;
    if (CurrentParty <> nil) and (FUnit <> nil) then
    begin
      FUnit.SetOwner(TArmy(CurrentParty.FArmy));
      TArmy(FParty.FArmy).UpdateFormation;
    end;
  end;
end;

procedure TCombatUnit.UpdateParty;
var Party: TCombatParty;
begin
  if csActivated in FStatus then
  begin
    Party := TCombatPartyList(TCombatData(TCombat(FCombat).FCombatData).FParties).GetParty(FPosition shr 4);
    if (Byte(FCombatPlayer) <> Party.FPlayerIndex) or (csDestroyed in FStatus) then Party := nil;
  end
  else Party := nil;
  SetParty(Party);
end;

procedure TCombatUnit.UpdateUnitGFXResource;
var Index: Integer; AUnit: TAbstractUnit;
begin
  AUnit := FUnit;
  if AUnit <> nil then Index := AUnit.GetUnitGFXResourceIndex else Index := -1;
  if Index <> FUnitGFXResourceIndex then
  begin
    ReleaseUnitGFXResource;
    if Index <> -1 then
    begin
      AoWHSSet.FUnitGFXResources.GetUnitGFXResource(Index).AddRef;
      FUnitGFXResourceIndex := Index;
    end;
  end;
end;

procedure TCombatUnit.ReleaseUnitGFXResource;
var Index: Integer;
begin
  Index := FUnitGFXResourceIndex;
  if Index <> -1 then
  begin
    AoWHSSet.FUnitGFXResources.GetUnitGFXResource(Index).Release;
    FUnitGFXResourceIndex := -1;
  end;
end;

procedure TCombatUnit.SetUnit(AUnit: TAbstractUnit);
var PreviousUnit: TAbstractUnit; Party: TCombatParty;
begin
  PreviousUnit := FUnit;
  if PreviousUnit <> AUnit then
  begin
    if PreviousUnit <> nil then
    begin
      Party := FParty;
      if (Party <> nil) and (FUnit.Owner = TArmy(Party.FArmy)) then FUnit.SetOwner(nil);
      FUnit.Release;
    end;
    FUnit := AUnit;
    PreviousUnit := FUnit;
    if PreviousUnit <> nil then
    begin
      PreviousUnit.AddRef;
      Party := FParty;
      if (Party <> nil) and not (csDestroyed in FStatus) then TArmy(Party.FArmy).AddUnit(FUnit);
    end;
  end;
  if csActivated in FStatus then UpdateUnitGFXResource;
end;

procedure TCombatUnit.ReadWrite(Stream: Engine.TEStorageStream);
var U: TAbstractUnit;
begin
  inherited ReadWrite(Stream);
  if Stream.StorageMode * [smRead, smCompare] = [smRead] then
  begin
    Stream.rwCreateEObject(U, nil, $14);
    SetUnit(U);
    if U <> nil then U.Release;
  end
  else Stream.rwCreateEObject(FUnit, nil, $14);
  Stream.rwBool(FDisabled, $15);
end;

procedure TCombatUnit.ObjectDestroyed(CombatObject: TCombatObject);
var AUnit: TAbstractUnit; C: TCombatUnit;
begin repeat { Runs once; it only sets the register use. }
  inherited ObjectDestroyed(CombatObject);
  if FDisabled and (CombatObject is TCombatUnit) then
  begin
    C := TCombatUnit(CombatObject);
    AUnit := C.FUnit;
    if (AUnit <> nil) and AUnit.GetTransporter and (C.FPosition shr 4 = FPosition shr 4) then DestroyObject;
  end;
until True; end;

procedure TCombatUnit.GetTargetCVDV(Target: TCombatObject; var CV, DV: Integer);
var AUnit: TAbstractUnit; Abilities: TAbilityTypeList; Values: TAbilityDamageValues;
  I, AbilityValue: Integer; Ability: TAbility;
begin
  if not (csDestroyed in FStatus) then
  begin
    AUnit := FUnit;
    CV := 0;
    DV := 0;
    Abilities := AoWHSSet.FAbilityControl.FAbilitiesByType[atCombat];
    for I := Abilities.Count - 1 downto 0 do
    begin
      Ability := Abilities.GetAbility(I);
      if AUnit.GetAbilityEnabled(Ability.FAbilityID) then
      begin
        Ability.tcGetDamageValueEx(Self, Target, Values);
        if Values.SourceDamage > 0 then
        begin
          AbilityValue := (Values.SourceDamage * Values.SourceDamage) div (Values.TargetDamage + Values.SourceDamage);
          if AbilityValue <= 0 then AbilityValue := 1;
          if AbilityValue > CV then CV := AbilityValue;
          if Values.SourceDamage > DV then DV := Values.SourceDamage;
        end;
      end;
    end;
    if AUnit.GetAbilityEnabled($34) then
    begin
      Ability := AoWHSSet.FAbilityControl.GetAbility($34);
      Ability.tcGetDamageValueEx(Self, Target, Values);
      if Values.SourceDamage > 0 then
      begin
        AbilityValue := (Values.SourceDamage * Values.SourceDamage) div (Values.TargetDamage + Values.SourceDamage);
        if AbilityValue <= 0 then AbilityValue := 1;
        if AbilityValue > CV then CV := AbilityValue;
        if Values.SourceDamage > DV then DV := Values.SourceDamage;
      end;
    end;
  end
  else
  begin CV := 0; DV := 0; end;
end;

function TCombatUnit.GetTargetWallCV(Target: TCombatObject): Integer;
begin
  if (Target is TCombatUnit) and not (csDestroyed in Target.FStatus) then
    if TCombatPlayerList(FCombat.FCombatData.FPlayers).GetPlayers(FCombatPlayer).FSideIndex = 1 then
      Result := FUnit.GetCombatValue(TCombatUnit(Target).FUnit, 1)
    else Result := FUnit.GetCombatValue(TCombatUnit(Target).FUnit, 2)
  else Result := 0;
end;

function TCombatUnit.GetAttack: Shortint;
begin Result := TAbstractUnit(FUnit).GetAttack; end;

function TCombatUnit.GetDefense: Shortint;
begin Result := TAbstractUnit(FUnit).GetDefense; end;

function TCombatUnit.GetResistance: Shortint;
begin Result := TAbstractUnit(FUnit).GetResistance; end;

function TCombatUnit.GetDamage: Shortint;
begin Result := TAbstractUnit(FUnit).GetDamage; end;

function TCombatUnit.GetImmunityTypes: TDamageTypes;
begin Result := TAbstractUnit(FUnit).GetImmunityTypes + TCombatData(TCombat(FCombat).FCombatData).FImmunityTypes; end;

function TCombatUnit.GetProtectionTypes: TDamageTypes;
begin Result := TAbstractUnit(FUnit).GetProtectionTypes; end;

function TCombatUnit.GetExperience: Integer;
begin Result := TAbstractUnit(FUnit).GetExperience; end;

procedure TCombatUnit.SetExperience(Experience: Integer);
begin FUnit.SetExperience(Experience); end;

function TCombatUnit.GetLevel: Byte;
begin Result := TAbstractUnit(FUnit).GetUnitLevel; end;

function TCombatUnit.IDStr: string;
begin
  if TCombatPlayerList(TCombatData(TCombat(FCombat).FCombatData).FPlayers).GetPlayers(Shortint(FCombatPlayer)).FSideIndex = 0 then Result := 'A'
  else Result := 'D';
  if FUnit <> nil then Result := Result + '(' + IntToStr(FPosition) + ')=' + FUnit.GetName
  else Result := Result + '(' + IntToStr(FPosition) + ')';
end;

function TCombatUnit.SupportCombatMode(Modes: TCombatModes): Boolean;
var AUnit: TAbstractUnit; I: Integer;
begin
  AUnit := FUnit;
  if (AUnit <> nil) and (AUnit.GetHitPoints > 0) then
  begin
    Result := False;
    I := FUnit.GetAbilityCount;
    while (I <> 0) and not Result do
    begin
      Dec(I);
      Result := FUnit.GetAbilityEnabled(I) and
        (AoWHSSet.FAbilityControl.GetAbility(I).GetCombatMode(FUnit) in Modes);
    end;
  end
  else Result := False;
end;

procedure TCombatUnit.SetStatus(Status: TCombatObjectStatus);
begin
  if (csFled in Status) and not (csFled in FStatus) then
  begin
    FStatus := Status;
    TCombat(FCombat).CheckTerminate;
  end
  else FStatus := Status;
end;

procedure TCombatUnit.KillUnit;
begin FUnit.Killed; end;

procedure TCombatUnit.DestroyObject;
var
  AUnit: TAbstractUnit;
  I: Integer;
begin
  if GetHitPoints <> 0 then SetHitPoints(0);
  FStatus := FStatus + [csDestroyed];
  AUnit := FUnit;
  if AUnit <> nil then
    for I := AUnit.GetAbilityCount - 1 downto 0 do
      if FUnit.GetAbilityEnabled(I) then
        AoWHSSet.FAbilityControl.GetAbility(I).CombatObjectDestroyed(Self);
  if csDestroyed in FStatus then
  begin
    ResetTargets;
    if FUnit is TLeader then
      TByteList(TCombatData(TCombat(FCombat).FCombatData).FDefeatedLeaders).Add(FCombatPlayer);
    TCombat(FCombat).ObjectDestroyed(Self);
    if FUnit <> nil then KillUnit;
  end;
end;

procedure TCombatUnit.Surrender;
begin
  if GetHitPoints <> 0 then SetHitPoints(0);
  FStatus := FStatus + [csDestroyed];
  ResetTargets;
  if FUnit is TLeader then
    TByteList(TCombatData(TCombat(FCombat).FCombatData).FDefeatedLeaders).Add(FCombatPlayer);
  TCombat(FCombat).ObjectDestroyed(Self);
  if FUnit <> nil then KillUnit;
end;

function TCombatUnit.GetTargetPriority: Integer;
begin
  if FTargetPriorityInvalid then
  begin
    inherited GetTargetPriority;
    Inc(FTargetPriority, CommandingTargetPriority);
    Result := FTargetPriority;
    Exit;
  end;
  Result := FTargetPriority;
end;

function TCombatUnit.GetTargetStrength: Integer;
begin
  if FTargetStrengthInvalid then
  begin
    inherited GetTargetStrength;
    Inc(FTargetStrength, CommandingTargetStrength);
    Result := FTargetStrength;
    Exit;
  end;
  Result := FTargetStrength;
end;

function TCombatUnit.CommandingTargetPriority: Integer;
var I: Integer; Data: TCommandAbilityData;
begin
  Result := 0;
  for I := 0 to 2 do
    if GetAbilityEnabled(CommandAbilityIDs[I]) then
    begin
      Data := TCommandAbilityData(FUnit.GetAbilityData(CommandAbilityIDs[I]));
      if Data <> nil then Inc(Result, Data.CommandingTargetPriority(TCombat(FCombat)));
    end;
end;

function TCombatUnit.CommandingTargetStrength: Integer;
var I: Integer; Data: TCommandAbilityData;

begin
  Result := 0;
  for I := 0 to 2 do
    if GetAbilityEnabled(CommandAbilityIDs[I]) then
    begin
      Data := TCommandAbilityData(FUnit.GetAbilityData(CommandAbilityIDs[I]));
      if Data <> nil then Inc(Result, Data.CommandingTargetStrength(TCombat(FCombat)));
    end;
end;


procedure TCombatUnit.Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc);
var AUnit: TAbstractUnit; Info: TP2UnitShowInfo;
begin
  AUnit := FUnit;
  if AUnit <> nil then
  begin
    Info.Direction := Byte(Direction);
    Info.Overlays := [uoHitPoints, uoRank, uoCombat];
    Info.Animation := uaStandStill;
    if [csDestroyed, csFled] * FStatus <> [] then
    begin
      Info.Frame := 0;
      Info.Looped := False;
    end
    else
    begin
      Info.Frame := Frame;
      Info.Looped := True;
    end;
    AUnit.ShowEx(X,Y,Surface,Info);
    if csFled in FStatus then AoWHSSet.FCombatImages[7].Show(X+18,Y+10,Surface);
  end;
end;

function TCombatUnit.ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
var
  Info: TP2UnitShowInfo;
begin
  { Direct field receiver. }
  if FUnit <> nil then
  begin
    Info.Direction := Byte(Direction);
    Info.Overlays := [uoHitPoints, uoRank, uoCombat];
    Info.Animation := uaAttack;
    Info.Frame := Frame;
    Info.Looped := False;
    Result := FUnit.ShowEx(X,Y,Surface,Info);
  end
  else Result := -1;
end;

function TCombatUnit.ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
var
  Info: TP2UnitShowInfo;
begin
  { Direct field receiver. }
  if FUnit <> nil then
  begin
    Info.Direction := Byte(Direction);
    Info.Overlays := [uoHitPoints, uoRank, uoCombat];
    Info.Animation := uaHit;
    Info.Frame := Frame;
    Info.Looped := False;
    Result := FUnit.ShowEx(X,Y,Surface,Info);
  end
  else Result := -1;
end;

constructor TCombatWall.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FPosition := $80;
  FControlMode := [];
end;

destructor TCombatWall.Destroy;
begin inherited Destroy; end;

class function TCombatWall.ClassID: Integer;
begin Result := $202AF; end;

function TCombatWall.GetTargetPriority: Integer;
var I, Count: Integer; Obj: TCombatObject;
begin
  if FTargetPriorityInvalid then
  begin
    Count := 0;
    for I := TQuadItemList(FTargetedBy).Count - 1 downto 0 do
      if TQuadItemList(FTargetedBy).List^[I].B = 0 then Inc(Count);
    FTargetPriority := 0;
    for I := TCombatSide(TCombat(FCombat).FSides[csDefender]).Count - 1 downto 0 do
    begin
      Obj := TCombatSide(TCombat(FCombat).FSides[csDefender]).GetObjects(I);
      Inc(FTargetPriority, Obj.FIncomingCombatValue - Obj.FIncomingWallCombatValue);
    end;
    FTargetPriority := (Count + 2) * FTargetPriority;
    FTargetPriorityInvalid := False;
  end;
  Result := FTargetPriority;
end;

function TCombatWall.GetTargetStrength: Integer;
begin
  if not FLocked then
    if not TCombatData(TCombat(FCombat).FCombatData).FWallBreached then Result := 10
    else Result := 1
  else Result := 0;
end;

function TCombatWall.fcRoundDistance: Integer;
begin Result := 0; end;

procedure TCombatWall.Setup(ID, WallType, CombatPlayerIndex: Byte);
begin
  FID := ID;
  FWallType := WallType;
  FHitPoints := GetHits;
  SetCombatPlayer(Byte(CombatPlayerIndex));
end;

procedure TCombatWall.Activate(Combat: Integer);
begin
  inherited Activate(Combat);
  TCombatData(TCombat(Combat).FCombatData).FWall := Self;
end;

procedure TCombatWall.Deactivate;
begin
  TCombatData(TCombat(FCombat).FCombatData).FWall := nil;
  inherited Deactivate;
end;

procedure TCombatWall.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FWallType, 1, $14);
  Stream.rwByte(FHitPoints, $15);
end;

function TCombatWall.GetDefense: Shortint;
begin Result := 0; end;

function TCombatWall.GetResistance: Shortint;
begin Result := 3; end;

function TCombatWall.IDStr: string;
begin Result := 'Wall'; end;

function TCombatWall.GetHits: Shortint;
begin if FWallType = 2 then Result := 10 else Result := 5; end;

function TCombatWall.GetHitPoints: Shortint;
begin Result := FHitPoints; end;

function TCombatWall.GetImmunityTypes: TDamageTypes;
begin
  Result := dtAll - [dtWall];

end;

function TCombatWall.GetLocked: Boolean;
begin Result := FLocked; end;

procedure TCombatWall.SetHitPoints(HitPoints: Byte);
begin FHitPoints := HitPoints; end;

procedure TCombatWall.DestroyObject;
begin
  inherited DestroyObject;
  TCombatData(TCombat(FCombat).FCombatData).FWallBreached := True;
end;

procedure TCombatWall.Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc);
begin
  case FWallType of
    1: AoWHSSet.FCombatImages[21].Show(X+15,Y+5,Surface);
    2: AoWHSSet.FCombatImages[22].Show(X+15,Y+5,Surface);
  end;
  ShowHitPcnt(X,Y-10,Surface,HitPointsToHitPcnt(FHitPoints,GetHits));
end;

function TCombatWall.ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
begin Show(Frame,Direction,X,Y,Surface); Result := 0; end;

function TCombatWall.ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
begin Show(Frame,Direction,X,Y,Surface); Result := 0; end;

procedure InitializeHitProbabilities;
var I: Integer;
begin
  for I := 0 to 19 do HitProbabilities[I] := (20 - I) * 0.05;
end;

function HitRole(AttackDefense: Integer): Boolean;
begin
  AttackDefense := AttackDefense * 10 + 50;
  if AttackDefense < 10 then AttackDefense := 10;
  if AttackDefense > 90 then AttackDefense := 90;
  Result := Random(100) < AttackDefense;
end;

function HitRoleProbability(AttackDefense: Integer): Single;
var
  Chance: Integer;
begin
  Chance := AttackDefense * 10 + 50;
  if Chance < 10 then Chance := 10;
  if Chance > 90 then Chance := 90;
  Result := Chance / 100;
end;

function DMmaxDCtoDV(Damage, AttackDefense, Maximum: Integer): Integer;
begin
  if Damage > 0 then
  begin
    Result := DMDCtoDV(Damage, AttackDefense);
    { Original updates only the unused Maximum parameter, leaving Result uncapped. }
    if Damage > Maximum then Maximum := Damage;
  end
  else Result := 0;
end;

function DMDCtoDV(Damage, AttackDefense: Integer): Integer;
var
  Threshold, Correction: Integer;
begin
  if Damage > 0 then
  begin
    Threshold := 10 - AttackDefense * 2;
    if Threshold > 18 then Result := Damage
    else if Threshold >= 0 then
    begin
      Result := ((Damage - 1) * (18 - Threshold) + 1) shr 1 +
        (Damage + (18 - Threshold));
      if Threshold <> 0 then Inc(Result);
    end
    else
    begin
      Result := Damage + 1 + (18 - Threshold) +
        (((Damage - 1) * (18 - Threshold) + 1) shr 1);
      Threshold := -Threshold;
      Correction := (((( Damage - 1) * Threshold * Threshold + (Threshold + 19)) div
        (Threshold + 19)) shr 1); Threshold := Correction + Threshold + 1;
      Result := Result - Threshold;
    end;
    Result := Result * 5;
  end
  else Result := 0;
end;

function ExecuteDamageRole(Damage, AttackDefense: Integer): Integer;
var
  Roll: Integer;
begin
  if Damage > 0 then
  begin
    Roll := Random(20);
    if Roll <= 1 then Result := 0
    else if Roll >= 18 then Result := Damage
    else
    begin
      AttackDefense := 10 - AttackDefense * 2;
      if (Roll >= AttackDefense) and (AttackDefense < 18) then
        Result := ((Damage - 1) * (Roll - AttackDefense) +
          ((18 - AttackDefense) shr 1)) div (18 - AttackDefense) + 1
      else Result := 0;
    end;
  end
  else Result := 0;
end;

function DVtoDEV(SourceDV, TargetDV: Integer; Source, Target: TCombatObject): Integer;
begin
  if Target.GetTargetPriority <> 0 then
  begin
    Result := Target.GetTargetPriority +
      Round(Target.GetTargetPriority * (SourceDV / (Target.GetHitPoints * 100)));
    if TargetDV <> 0 then
      Result := Result - (Source.GetTargetPriority +
        Round(Source.GetTargetPriority * (TargetDV / (Source.GetHitPoints * 100))));
  end
  else Result := SourceDV + (-99999) - Source.GetTargetPriority * TargetDV;
end;

function StatisticsToMaxDamage(Damage: Integer; DamageTypes, ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
begin
  DamageTypes := DamageTypes - ImmunityTypes;
  if DamageTypes <> [] then
  begin
    if DamageTypes - ProtectionTypes = [] then
      Result := (Damage + 1) shr 1
    else Result := Damage;
  end
  else Result := 0;
end;

function StatisticsToDV(Attack, Damage: Integer; DamageTypes: TDamageTypes; Defense, Resistance: Integer; ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
begin
  DamageTypes := DamageTypes - ImmunityTypes;
  if DamageTypes <> [] then
  begin
    Attack := Attack - Defense;
    if DamageTypes - ProtectionTypes = [] then Damage := (Damage + 1) shr 1;
    Result := DMDCtoDV(Damage, Attack);
  end
  else Result := 0;
end;

function StatisticsToLimitedDV(Attack, Damage: Integer; DamageTypes: TDamageTypes; Maximum, Defense, Resistance: Integer; ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
var
  Limit, Limit100: Integer;
begin
  Limit := Maximum; Damage := Damage; { The self-assignment only sets the register use. }
  DamageTypes := DamageTypes - ImmunityTypes;
  if DamageTypes <> [] then
  begin
    Attack := Attack - Defense;
    if DamageTypes - ProtectionTypes = [] then Damage := (Damage + 1) shr 1;
    Result := DMmaxDCtoDV(Damage, Attack, Limit);
    Limit100 := Limit * 100; if Result > Limit100 then Result := Limit100;
  end
  else Result := 0;
end;

function LimitedDamage(Attack, Defense, Damage: Integer): Integer;
begin
  if Defense > 10 then Defense := 10;
  Result := (Attack * Defense * Damage) div 2;
end;

constructor TCombatObject.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FTargets := TQuadItemList.Create;
  FTargetedBy := TQuadItemList.Create;
  FCombatPlayer := -1;
end;

destructor TCombatObject.Destroy;
begin
  if csActivated in FStatus then Deactivate;
  FTargets.Free;
  FTargetedBy.Free;
  inherited Destroy;
end;

procedure TCombatObject.TargetsChanged;
begin FTargetPriorityInvalid := True; FTargetStrengthInvalid := True; end;































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































































procedure TCombatObject.AddTarget(Target: TCombatObject; CV, WallCV, DV: Integer);
begin
  Assert(FTargets.IndexOfItemA(Integer(Target)) = -1, 'target already exists use update target');
  Inc(FCombatValue, CV);
  Inc(FWallCombatValue, WallCV);
  FTargets.AddABCD(Integer(Target), CV, WallCV, DV);
  Target.FTargetedBy.AddABCD(Integer(Self), CV, WallCV, DV);
  Inc(Target.FIncomingCombatValue, CV);
  Inc(Target.FIncomingWallCombatValue, WallCV);
  if CV > 0 then
  begin Inc(FTargetCount); Inc(Target.FAttackerCount); end;
  if WallCV > 0 then
  begin Inc(FWallTargetCount); Inc(Target.FWallAttackerCount); end;
  TargetsChanged;
  Target.TargetsChanged;
end;

procedure TCombatObject.DeleteTarget(Index: Integer);
var Target: TCombatObject; CV, DV: Integer;
begin
  if Index <> -1 then
  begin
    Target := TCombatObject(FTargets.List^[Index].A);
    CV := FTargets.List^[Index].B;
    DV := FTargets.List^[Index].C;
    Dec(FCombatValue, CV);
    Dec(FWallCombatValue, DV);
    FTargets.Delete(Index);
    if CV > 0 then Dec(FTargetCount);
    if DV > 0 then Dec(FWallTargetCount);
    TargetsChanged;
    Index := Target.FTargetedBy.IndexOfItemA(Integer(Self));
    if Index <> -1 then
    begin
      Dec(Target.FIncomingCombatValue, Target.FTargetedBy.List^[Index].B);
      { Original bug: FIncomingWallCombatValue is not decremented. }
      Target.FTargetedBy.Delete(Index);
      if CV > 0 then Dec(Target.FAttackerCount);
      if DV > 0 then Dec(Target.FWallAttackerCount);
      Target.TargetsChanged;
    end;
  end;
end;

procedure TCombatObject.RemoveTarget(Target: TCombatObject);
begin DeleteTarget(FTargets.IndexOfItemA(Integer(Target))); end;

procedure TCombatObject.ResetTargets;
var I: Integer;
begin
  for I := FTargets.Count - 1 downto 0 do DeleteTarget(I);
end;

procedure TCombatObject.GetTargetCVDV(Target: TCombatObject; var CV, DV: Integer);
begin CV := 0; DV := 0; end;

function TCombatObject.GetTargetWallCV(Target: TCombatObject): Integer;
begin Result := 0; end;

function TCombatObject.GetTargetPriority: Integer;
var I, CV: Integer; Target: TCombatObject; Count: Integer;
begin
  if FTargetPriorityInvalid then
  begin
    FTargetPriority := 0;
    Count := 0;
    for I := FTargetedBy.Count - 1 downto 0 do
      if FTargetedBy.List^[I].B = 0 then Inc(Count);
    for I := FTargets.Count - 1 downto 0 do
    begin
      CV := FTargets.List^[I].B;
      if CV <> 0 then
      begin
        Target := TCombatObject(FTargets.List^[I].A);
        CV := Round((CV * CV) / Target.FIncomingCombatValue);
        Inc(FTargetPriority, CV);
      end;
    end;
    FTargetPriority := (Count + 2) * FTargetPriority;
    I := FTargetedBy.Count;
    { Original bug: the normalized priority is stored in FTargetStrength. }
    if I <> 0 then FTargetStrength := FTargetPriority div I
    else FTargetStrength := 0;
    FTargetPriorityInvalid := False;
  end;
  Result := FTargetPriority;
end;

function TCombatObject.GetTargetStrength: Integer;
var I: Integer;
begin
  if FTargetStrengthInvalid then
  begin
    FTargetStrength := 0;
    for I := TQuadItemList(FTargets).Count - 1 downto 0 do
      Inc(FTargetStrength, TQuadItemList(FTargets).List^[I].D);
    if FTargetStrength <> 0 then FTargetStrength := FTargetStrength div TQuadItemList(FTargets).Count;
    FTargetStrengthInvalid := False;
    Result := FTargetStrength;
    Exit;
  end;
  Result := FTargetStrength;
end;

procedure TCombatObject.SetupTargets;
var I, CV, DV, WallCV: Integer; Target: TCombatObject; Side: TCombatSide;
begin
  Side := FCombat.FSides[GetOpponentSide];
  for I := Side.Count - 1 downto 0 do
  begin
    Target := Side.GetObjects(I);
    if not (csDestroyed in Target.FStatus) then
    begin
      GetTargetCVDV(Target, CV, DV);
      if TCombatData(FCombat.FCombatData).FWallType <> 0 then WallCV := GetTargetWallCV(Target)
      else WallCV := 0;
      AddTarget(Target, CV, WallCV, DV);
    end;
  end;
end;

procedure TCombatObject.ObjectSideChanged(CombatObject: TCombatObject);
var CV, DV, WallCV: Integer;
begin
  if CombatObject.GetSide <> GetSide then
  begin
    GetTargetCVDV(CombatObject, CV, DV);
    if FCombat.FCombatData.FWallType <> 0 then WallCV := GetTargetWallCV(CombatObject)
    else WallCV := 0;
    AddTarget(CombatObject, CV, WallCV, DV);
  end
  else RemoveTarget(CombatObject);
end;

function TCombatObject.fcExecute(MoveCost: Integer): Boolean;
begin Result := False; end;

function TCombatObject.fcBehindWall: Boolean;
begin Result := False; end;

function TCombatObject.fcWallInBetween(Target: Byte): Boolean;
begin Result := False; end;

function TCombatObject.fcRoundDistance: Integer;
begin Result := 0; end;

function TCombatObject.GetVisibilityRange: Integer;
begin Result := 0; end;

procedure TCombatObject.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FPosition, $A);
  Stream.rwByte(Byte(FCombatPlayer), $C);
  Stream.rwData(FStatus, 1, $D);
  Stream.rwData(FID, 1, $E);
  if smRead in Stream.StorageMode then FStatus := FStatus - [csActivated];
end;

function TCombatObject.WallCombatFeatures: TWallCombatFeatures;
begin Result := []; end;

function TCombatObject.GetEnabled: Boolean;
begin Result := [csDestroyed, csFled] * FStatus = []; end;

function TCombatObject.GetSide: TCombatSideIndex;
var Player: Shortint;
begin
  Player := Shortint(FCombatPlayer);
  if Player <> -1 then
    Result := TCombatSideIndex(TCombatPlayerList(TCombatData(TCombat(FCombat).FCombatData).FPlayers).GetPlayers(Player).FSideIndex)
  else Result := csNeutral;
end;

function TCombatObject.GetOpponentSide: TCombatSideIndex;
var Player: Shortint;
begin
  Player := Shortint(FCombatPlayer);
  if Player <> -1 then
    Result := TCombatSideIndex(TCombatPlayerList(TCombatData(TCombat(FCombat).FCombatData).FPlayers).GetPlayers(Player).FSideIndex xor 1)
  else Result := csNeutral;
end;

procedure TCombatObject.NewTurn(CombatPlayerIndex: Byte);
begin if CombatPlayerIndex = Byte(FCombatPlayer) then FStatus := FStatus - [csTurnDone]; end;

procedure TCombatObject.NewRound;
begin end;

procedure TCombatObject.CombatDone;
begin end;

procedure TCombatObject.TurnDone;
var Action: TCombatObjectTurnDoneCA;
begin
  Action := TCombatObjectTurnDoneCA.Create(nil);
  Action.FCombatObjectID := FID;
  TCombat(FCombat).ExecuteCombatAction(Action);
  Action.Release;
end;

procedure TCombatObject.Activate(ACombat: Integer);
var Player: Byte; Combat: TCombat;
begin
  FCombat := TCombat(ACombat);
  FStatus := FStatus + [csActivated];
  Player := FCombatPlayer;
  if Player <> $FF then
  begin
    Combat := FCombat; Combat := Combat; { This eliminated copy preserves the original saved registers. }
    Combat.FSides[TCombatSideIndex(TCombatPlayerList(TCombatData(Combat.FCombatData).FPlayers).GetPlayers(Player).FSideIndex)].AddChild(Self);
  end;
end;

procedure TCombatObject.Deactivate;
var Player: Byte; Combat: TCombat;
begin
  FStatus := FStatus - [csActivated];
  Player := FCombatPlayer;
  if Player <> $FF then
  begin
    Combat := FCombat; Combat := Combat; { This eliminated copy preserves the original saved registers. }
    Combat.FSides[TCombatSideIndex(TCombatPlayerList(TCombatData(Combat.FCombatData).FPlayers).GetPlayers(Player).FSideIndex)].RemoveChild(Self);
  end;
end;

procedure TCombatObject.Initialize(Combat: Integer);
begin FCombat := TCombat(Combat); end;

procedure TCombatObject.Finalize(Mode: TFinalizeMode);
begin Destroy; end;

procedure TCombatObject.PlaySFX(Sound: Byte);
begin end;

function TCombatObject.GetLocked: Boolean;
begin Result := False; end;

procedure TCombatObject.SetCombatPlayer(Player: Byte);
var ChangedSide: Boolean; Combat, NewCombat: TCombat;
begin
  if csActivated in FStatus then
  begin
    ChangedSide := (Player <> $FF) and
      (TCombatSideIndex(TCombatPlayerList(TCombatData(FCombat.FCombatData).FPlayers).GetPlayers(Player).FSideIndex) <> GetSide);
    if FCombatPlayer <> -1 then
    begin
      Combat := FCombat;
      Combat.FSides[TCombatSideIndex(TCombatPlayerList(TCombatData(Combat.FCombatData).FPlayers).GetPlayers(FCombatPlayer).FSideIndex)].RemoveChild(Self);
    end;
    FCombatPlayer := Player;
    if FCombatPlayer <> -1 then
    begin
      NewCombat := FCombat;
      NewCombat.FSides[TCombatSideIndex(TCombatPlayerList(TCombatData(NewCombat.FCombatData).FPlayers).GetPlayers(FCombatPlayer).FSideIndex)].AddChild(Self);
    end;
    if ChangedSide then
    begin
      ResetTargets;
      SetupTargets;
      FCombat.ObjectSideChanged(Self);
    end;
  end
  else FCombatPlayer := Player;
end;

function TCombatObject.GetAttack: Shortint;
begin Result := 0; end;

function TCombatObject.GetDefense: Shortint;
begin Result := 0; end;

function TCombatObject.GetResistance: Shortint;
begin Result := 0; end;

function TCombatObject.GetDamage: Shortint;
begin Result := 0; end;

function TCombatObject.GetImmunityTypes: TDamageTypes;
begin Result := []; end;

function TCombatObject.GetProtectionTypes: TDamageTypes;
begin Result := []; end;

function TCombatObject.GetMoves: Integer;
begin Result := 0; end;

function TCombatObject.GetHits: Shortint;
begin Result := 0; end;

procedure TCombatObject.SetHitPoints(HitPoints: Byte);
begin end;

function TCombatObject.GetHitPoints: Shortint;
begin Result := 0; end;

function TCombatObject.GetExperience: Integer;
begin Result := 0; end;

procedure TCombatObject.SetExperience(Experience: Integer);
begin end;

function TCombatObject.GetLevel: Byte;
begin Result := 0; end;

function TCombatObject.IDStr: string;
begin Result := 'TCombatObject'; end;

function TCombatObject.GetAlignment: TAlignment;
begin Result := alNone; end;

function TCombatObject.GetAbilityOwner: TAbilityOwner;
begin Result := nil; end;

function TCombatObject.GetAbilityEnabled(AbilityID: Integer): Boolean;
begin Result := False; end;

procedure TCombatObject.SetAbilityEnabled(AbilityID: Integer; Enabled: Boolean);
begin end;

function TCombatObject.GetAbilityLevel(AbilityID: Integer): Integer;
begin Result := 0; end;

function TCombatObject.GetAbilityCount: Integer;
begin Result := 0; end;

function TCombatObject.GetPlayer: Shortint;
var Player: Byte;
begin
  Player := FCombatPlayer;
  if Player <> $FF then Result := Shortint(TCombatPlayerList(TCombatData(FCombat.FCombatData).FPlayers).GetPlayers(Player).FPlayer)
  else Result := -1;
end;

function TCombatObject.GetPlayerIR: Shortint;
var Player: Byte;
begin
  Player := FCombatPlayer;
  if Player <> $FF then Result := Shortint(TCombatPlayerList(TCombatData(FCombat.FCombatData).FPlayers).GetPlayers(Player).FIndependentRelation)
  else Result := -1;
end;

procedure TCombatObject.ObjectDestroyed(CombatObject: TCombatObject);
begin
  if CombatObject.GetSide <> GetSide then RemoveTarget(CombatObject);
end;

function TCombatObject.SupportCombatMode(Modes: TCombatModes): Boolean;
begin Result := False; end;

function TCombatObject.GetOptimalDamageType(Types: TDamageTypes): TDamageType;
var Available, Protection: TDamageTypes;
begin
  Result := dtNone;
  Available := Types - GetImmunityTypes;
  if Available <> [] then
  begin
    Protection := GetProtectionTypes;
    if (Protection = []) or (Available - Protection = []) then
      while not (Result in Available) do Dec(Result)
    else
      while not (Result in Available) or (Result in Protection) do Dec(Result);
  end;
end;

function TCombatObject.ExecuteDamageRole(AAttack, Damage: Integer; DamageTypes: TDamageTypes): Integer;
var Types: TDamageTypes; Attack: Integer;
begin
  Result := 0;
  Types := DamageTypes - GetImmunityTypes;
  if Types <> [] then
  begin
    Attack := AAttack - GetDefense;
    Result := AoWE.ExecuteDamageRole(Damage, Attack);
    if Types - GetProtectionTypes = [] then Result := (Result + 1) div 2;
  end;
end;

function TCombatObject.ExecuteDamageRoleEx(AAttack, Damage: Integer; DamageTypes: TDamageTypes; DamageMode: Byte): Integer;
var Types: TDamageTypes; Attack: Integer;
begin
  Result := 0;
  Types := DamageTypes - GetImmunityTypes;
  if Types <> [] then
  begin
    if DamageMode = 1 then Attack := AAttack - GetResistance else Attack := AAttack - GetDefense;
    Result := AoWE.ExecuteDamageRole(Damage, Attack);
    if Types - GetProtectionTypes = [] then Result := (Result + 1) div 2;
  end;
end;

function TCombatObject.ExecuteDamageEffects(DamageTypes: TDamageTypes): TDamageTypes;
begin Result := []; end;

function TCombatObject.ExecuteDamageEffectsRole(DamageTypes: TDamageTypes): TDamageTypes;
begin Result := []; end;

function TCombatObject.DoDamage(Target: TCombatObject; Damage: Integer): Integer;
begin Damage := Damage; { The self-assignment only sets the register use. }
  if (Damage <> 0) and Target.GetEnabled then
  begin
    Result := Target.ExecuteDamage(Damage);
    if (csDestroyed in Target.FStatus) and
      not Target.GetAbilityEnabled($81) and
      not Target.GetAbilityEnabled($80) then
      begin Damage := GetExperience; Inc(Damage, Target.GetLevel); SetExperience(Damage); end;
  end
  else Result := 0;
end;

procedure TCombatObject.DestroyObject;
var I: Integer;
begin
  SetHitPoints(0);
  FStatus := FStatus + [csDestroyed];
  for I := GetAbilityCount - 1 downto 0 do
    if GetAbilityEnabled(I) then AoWHSSet.FAbilityControl.GetAbility(I).CombatObjectDestroyed(Self);
  if csDestroyed in FStatus then
  begin
    ResetTargets;
    FCombat.ObjectDestroyed(Self);
  end;
end;

procedure TCombatObject.Surrender;
begin
  SetHitPoints(0);
  FStatus := FStatus + [csDestroyed];
  ResetTargets;
  FCombat.ObjectDestroyed(Self);
end;













































































function TCombatObject.ExecuteDamage(Damage: Integer): Integer;
var Hits: Integer;
begin
  Assert((Damage >= 0) and (Damage < 50), 'Invalid Damage Value (TCombatUnit.ExecuteDamage)');
  Hits := GetHitPoints;
  if Hits < Damage then Result := Hits else Result := Damage;
  SetHitPoints(Hits - Result);
  if Damage <> 0 then FStatus := FStatus + [csDamaged];
  if (Result <> 0) and (GetHitPoints = 0) then DestroyObject;
end;

procedure TCombatObject.Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc);
begin end;

function TCombatObject.ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
begin Result := 0; end;

function TCombatObject.ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer;
begin Result := 0; end;

constructor TCombatSide.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); end;

procedure TCombatSide.ReadWrite(Stream: Engine.TEStorageStream);
begin inherited ReadWrite(Stream); end;

destructor TCombatSide.Destroy;
begin inherited Destroy; end;

function TCombatSide.GetObjects(Index: Integer): TCombatObject;
begin Result := TCombatObject(FChildren.List^[Index]); end;

function TCombatSide.IndexOfID(ID: Integer): Integer;
begin
  for Result := Count - 1 downto 0 do
    if TCombatObject(FChildren.List^[Result]).FID = ID then Exit;
  Result := -1;
end;

function TCombatSide.GetDestroyedObjects: Integer;
var I: Integer;
begin
  Result := 0;
  for I := Count - 1 downto 0 do
    if csDestroyed in TCombatObject(FChildren.List^[I]).FStatus then Inc(Result);
end;

function TCombatSide.GetUndestroyedConquerObjects: Integer;
var I: Integer; Obj: TCombatObject;
begin
  Result := 0;
  for I := Count - 1 downto 0 do
  begin
    Obj := TCombatObject(FChildren.List^[I]);
    if ([csDestroyed, csFled] * Obj.FStatus = []) and
      (cmConquerObject in Obj.FControlMode) then Inc(Result);
  end;
end;

procedure TCombatSide.OutputDebugInfo;
var I: Integer; S: string;
begin
  if FSideIndex = 0 then AoWEngine.OutputDebugMessage(CombatDID, '--- Combat Side Attacker ---')
  else AoWEngine.OutputDebugMessage(CombatDID, '--- Combat Side Defender ---');
  for I := 0 to FChildren.Count - 1 do
  begin
    S := '(' + IntToStr(I) + '):' + GetObjects(I).IDStr + ' (Priority:' +
      IntToStr(GetObjects(I).GetTargetPriority) + '/Strength:' +
      IntToStr(GetObjects(I).GetTargetStrength) + ')';
    AoWEngine.OutputDebugMessage(CombatDID, S);
  end;
end;

procedure TCombatSide.UpdateSettings;
var I, TargetCount: Integer; Obj: TCombatObject;
begin
  FStrength := 0;
  FConquerCount := 0;
  for I := FChildren.Count - 1 downto 0 do
  begin
    Obj := TCombatObject(FChildren.List^[I]);
    TargetCount := TQuadItemList(Obj.FTargets).Count;
    if TargetCount > 0 then Inc(FStrength, Obj.FCombatValue div TargetCount);
    if (TQuadItemList(Obj.FTargetedBy).Count > 0) and
      (Obj.FAttackerCount = 0) then Inc(FConquerCount);
  end;
end;

constructor TCombat.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FExecutedEvents := TEventList.Create;
  FSides[csAttacker] := TCombatSide.Create(nil);
  FSides[csDefender] := TCombatSide.Create(nil);
  TCombatSide(FSides[csAttacker]).FSideIndex := 0;
  TCombatSide(FSides[csDefender]).FSideIndex := 1;
  TCombatSide(FSides[csAttacker]).FOpponent := TCombatSide(FSides[csDefender]);
  TCombatSide(FSides[csDefender]).FOpponent := TCombatSide(FSides[csAttacker]);
  FCombatData := TCombatData.Create(nil);
  FLogbook := TCombatLogbook.Create(nil);
  Clear;
end;

destructor TCombat.Destroy;
begin
  if cActivated in FStatus then Deactivate;
  if cExecuting in FStatus then Finalize;
  TObject(FExecutedEvents).Free;
  TObject(FSides[csAttacker]).Free;
  TObject(FSides[csDefender]).Free;
  TObject(FCombatData).Free;
  TCombatLogbook(FLogbook).Release;
  inherited Destroy;
end;

function TCombat.GetLogCombatActions: Boolean;
begin Result := cLogCombatActions in FStatus; end;

procedure TCombat.SetLogCombatActions(LogCombatActions: Byte);
begin
  if LogCombatActions <> 0 then FStatus := FStatus + [cLogCombatActions]
  else FStatus := FStatus - [cLogCombatActions];
end;

procedure TCombat.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwEObject(TEObject(FSides[csAttacker]), $0A);
  Stream.rwEObject(TEObject(FSides[csDefender]), $0B);
  Stream.rwCreateEObject(FLogbook, nil, $0C);
  Stream.rwEObject(TEObject(FCombatData), $0D);
end;

function TCombat.GetRound: Integer;
begin Result := TCombatData(FCombatData).FRound; end;

procedure TCombat.ExecuteCombatAction(Action: TCombatAction);
begin
  if cLogCombatActions in FStatus then TCombatActionList(TCombatLogbook(FLogbook).FActions).AddChild(TCombatAction(Action));
  TCombatAction(Action).Execute(Self);
end;

function TCombat.PlayerTypeInvolved(Types: TPlayerTypes): Boolean;
var I: Integer;
begin
  Result := False;
  for I := 0 to TCombatPartyList(TCombatData(FCombatData).FParties).Count - 1 do
    if TCombatPartyList(TCombatData(FCombatData).FParties).GetParty(I) <> nil then
      if AoWHSMap.FPlayers.GetPlayers(Shortint(TCombatPlayerList(TCombatData(FCombatData).FPlayers).GetPlayers(
        Shortint(TCombatPartyList(TCombatData(FCombatData).FParties).GetParty(I).FPlayerIndex)).FPlayer)).FPlayerType in Types then Result := True;
end;

function TCombat.CreateUniqueCOID: Byte;
begin Result := FNextCOID; Inc(FNextCOID); end;

procedure TCombat.Clear;
begin
  inherited Clear;
  TCombatLogbook(FLogbook).Clear;
  FNextCOID := 1;
  TCombatData(FCombatData).Clear;
  FStatus := [];
end;

function TCombat.Setup(AttackerPlayerNumber, AttackerRelation: Byte; AttackerX, AttackerY, AttackerL: Integer; DefenderPlayerNumber, DefenderRelation: Byte; X, Y, L: Integer; LogActions: Boolean): Boolean;
var Data: TCombatData;
begin
  Clear;
  if LogActions then FStatus := FStatus + [cLogCombatActions]
  else FStatus := FStatus - [cLogCombatActions];
  Data := FCombatData;
  Data.FX := X;
  Data.FY := Y;
  Data.FL := L;
  Data.FAttackerX := AttackerX;
  Data.FAttackerY := AttackerY;
  Data.FAttackerL := AttackerL;
  Data.FAttackerPlayer := AddCombatPlayer(AttackerPlayerNumber, AttackerRelation, csAttacker);
  Data.FDefenderPlayer := AddCombatPlayer(DefenderPlayerNumber, DefenderRelation, csDefender);
  Data.FTerrainAndOverlayTypes[0] := AoWHSMap.MapContainer.GetField(Data.FX, Data.FY, Data.FL).TerrainType;
  Data.FTerrainAndOverlayTypes[1] := AoWHSMap.MapContainer.GetField(Data.FX, Data.FY, Data.FL).OverlayType;
  Result := True;
end;

function TCombat.CreateCombatUnit: TCombatUnit;
begin
  Result := TFastCombatUnit.Create(nil);
  TCombatUnit(Result).FID := CreateUniqueCOID;
end;

procedure TCombat.NewRound;
var Action: TNewCombatRoundCA;
begin
  Action := TNewCombatRoundCA.Create(nil);
  ExecuteCombatAction(Action);
  Action.Release;
end;

procedure TCombat.UpdateSidesSettings;
begin TCombatSide(FSides[csAttacker]).UpdateSettings; TCombatSide(FSides[csDefender]).UpdateSettings; end;

procedure TCombat.NewTurn(CombatPlayerIndex: Byte);
var Action: TNewCombatTurnCA;
begin
  Action := TNewCombatTurnCA.Create(nil);
  Action.FCombatPlayer := CombatPlayerIndex;
  ExecuteCombatAction(Action);
  Action.Release;
  UpdateSidesSettings;
end;

procedure TCombat.NextTurn;
var I: Integer;
begin
  if TByteList(TCombatData(FCombatData).FTurnOrder).Count <> 0 then
  begin
    I := TByteList(TCombatData(FCombatData).FTurnOrder).IndexOf(TCombatData(FCombatData).FCurrentPlayer) + 1;
    if I >= TByteList(TCombatData(FCombatData).FTurnOrder).Count then I := 0;
    NewTurn(TByteList(TCombatData(FCombatData).FTurnOrder)[I]);
  end;
end;

procedure TCombat.Terminate;
begin
  if not FTerminated then
  begin
    FTerminated := True;
    if Assigned(FOnTerminated) then FOnTerminated(Self);
  end;
end;

procedure TCombat.CheckTerminate;
begin
  if not FTerminated then
    if (TCombatSide(FSides[csAttacker]).GetUndestroyedConquerObjects = 0) or
      (TCombatSide(FSides[csDefender]).GetUndestroyedConquerObjects = 0) or
      (TByteList(TCombatData(FCombatData).FDefeatedLeaders).Count <> 0) then Terminate;
end;

procedure TCombat.ObjectSideChanged(CombatObject: TCombatObject);
var I: Integer;
begin
  for I := TCombatData(FCombatData).GetCount - 1 downto 0 do
    if not (csDestroyed in CombatObject.FStatus) then
      TCombatData(FCombatData).GetObjects(I).ObjectSideChanged(CombatObject);
  CheckTerminate;
end;

procedure TCombat.ObjectDestroyed(CombatObject: TCombatObject);
var I: Integer;
begin
  for I := TCombatData(FCombatData).GetCount - 1 downto 0 do
    TCombatData(FCombatData).GetObjects(I).ObjectDestroyed(CombatObject);
  TEventList(FExecutedEvents).TriggerNotifyEvents(Self);
  CheckTerminate;
end;

procedure TCombat.SetLogbookHeader(Header: string);
var Action: TUpdateHeaderCA;
begin
  Action := TUpdateHeaderCA.Create(nil);
  Action.FHeader := Header;
  ExecuteCombatAction(Action);
  Action.Release;
end;

procedure TCombat.AddAdjacentArmies;
var Data: TCombatData; Level: TMapLevel; Walk: THNWalkData;
    ArmyHS: TArmyHS; Side: TCombatSideIndex;
begin
  Data := FCombatData;
  Level := AoWHSMap.MapContainer.GetMapLevel(Data.FL);
  InitHNWalk(Walk, Data.FX, Data.FY, 0);
  while Walk.Radius <= 1 do
  begin
    if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
    begin
      ArmyHS := TArmyHS(Level.GetField(Walk.X, Walk.Y).FindOwnedChild($20217));
      if ArmyHS <> nil then
      begin
        if Walk.HN <> 0 then
          Side := GetCombatSide(
            TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer,
            TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FIndependentRelation,
            TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer,
            TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FIndependentRelation,
            ArmyHS.FArmy.FPlayer, ArmyHS.FArmy.FIndependentRelation)
        else Side := csDefender;
        if Side <> csNeutral then
          AddArmy(ArmyHS.FArmy, Side, Walk.X, Walk.Y, Data.FL);
      end
      else if Walk.HN = 0 then
        AddEmptyArmy(
          TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer,
          TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FIndependentRelation,
          Walk.X, Walk.Y, Data.FL);
    end;
    WalkToNextHN(Walk);
  end;
end;

function TCombat.GetPartyPosition(X, Y, Layer: Integer): Byte;
var Data: TCombatData;
begin
  Data := TCombatData(FCombatData);
  if (Layer = Data.FL) and (dHXtoRad(Data.FX,Data.FY,X,Y) <= 1) then
    Result := dHXtoHNfast(Data.FX,Data.FY,X,Y)
  else Result := 7;
end;

function TCombat.CreateCombatPlayer: TCombatPlayer;
begin Result := TCombatPlayer.Create(nil); end;

function TCombat.AddCombatPlayer(PlayerNumber, IndependentRelation: Byte; Side: TCombatSideIndex): Byte;
var Player: TCombatPlayer;
begin
  Player := TCombatPlayer(CreateCombatPlayer);
  Player.SetOwner(TCombatPlayerList(FCombatData.FPlayers));
  Player.FPlayer := PlayerNumber;
  Player.FIndependentRelation := IndependentRelation;
  Player.FSideIndex := Ord(Side);
  Result := TCombatPlayerList(FCombatData.FPlayers).Count - 1;
end;

function TCombat.AddArmy(Army: TArmy; Side: TCombatSideIndex; X, Y, L: Integer): TCombatParty;
var
  Party: TCombatParty;
  Valid, Transport: Boolean;
  Player, Position: Byte;
    Index, I: Integer;
  UnitObj: TCombatUnit;
  Msg: TMapFieldMsg;
    Transporter: TAbstractUnit;
begin
  Army.BeginUpdate;
  Player := TCombatPlayerList(FCombatData.FPlayers).IndexOf(Army.FPlayer, Army.FIndependentRelation);
  if Player = $FF then Player := AddCombatPlayer(Army.FPlayer, Army.FIndependentRelation, Side);
  Position := GetPartyPosition(X, Y, L);
  Party := TCombatPartyList(FCombatData.FParties).CreateParty(Integer(Self), Position, Player, X, Y, L,
    Integer(Army));
  Transporter := Army.Transporter($FF);
  Transport := (Transporter <> nil) and
    Transporter.ValidTerrain(FCombatData.FTerrainAndOverlayTypes[0], FCombatData.FTerrainAndOverlayTypes[1]);
  Index := 0;
  for I := Army.Count - 1 downto 0 do
  begin
    Valid := Army.GetUnit(I).ValidTerrain(FCombatData.FTerrainAndOverlayTypes[0], FCombatData.FTerrainAndOverlayTypes[1]);
    if Valid or Transport then
    begin
      UnitObj := TCombatUnit(CreateCombatUnit);
      UnitObj.Setup(CreateUniqueCOID, Ord(Side), Army.GetUnit(I), (Position shl 4) + Index, Player);
      if not Valid then
      begin
        UnitObj.FDisabled := True;
        UnitObj.FControlMode := UnitObj.FControlMode - [cmConquerObject];
      end;
      FCombatData.AddObject(UnitObj);
      Inc(Index);
    end;
  end;
  if X <> -1 then
  begin
    Msg.MsgID := $1123;
    Msg.Param[0] := Integer(AoWHSMap.MapContainer.GetField(X, Y, L));
    Msg.Result := 0;
    AoWHSMap.MapContainer.GetField(FCombatData.FX, FCombatData.FY, FCombatData.FL).SendMapFieldMsg(Msg);
    if Msg.Result <> 0 then Party.FWall := Msg.Result;
  end;
  Army.EndUpdate;
  Result := Party;
end;

function TCombat.AddArmyEx(Army: TArmy; Side: TCombatSideIndex; X, Y, L: Integer; Position: Byte): TCombatParty;
var
  Party: TCombatParty;
  Player: Byte;
  Index, I: Integer;
  UnitObj: TCombatUnit;
begin
  Army.BeginUpdate;
  Player := TCombatPlayerList(FCombatData.FPlayers).IndexOf(Army.FPlayer, Army.FIndependentRelation);
  if Player = $FF then Player := AddCombatPlayer(Army.FPlayer, Army.FIndependentRelation, Side);
  Party := TCombatPartyList(FCombatData.FParties).CreateParty(Integer(Self), Ord(Position), Player, X, Y, L,
    Integer(Army));
  Index := 0;
  for I := Army.Count - 1 downto 0 do
  begin
    UnitObj := TCombatUnit(CreateCombatUnit);
    UnitObj.Setup(CreateUniqueCOID, Ord(Side), Army.GetUnit(I), (Position shl 4) + Index, Player);
    FCombatData.AddObject(UnitObj);
    Inc(Index);
  end;
  Army.EndUpdate;
  Result := Party;
end;

procedure TCombat.AddEmptyArmy(PlayerNumber, IndependentRelation: Byte; X, Y, L: Integer);
var Data: TCombatData; Position, Player: Byte; Side: TCombatSideIndex; Party: TCombatParty; Msg: TMapFieldMsg;
begin
  Data := FCombatData;
  Position := GetPartyPosition(X, Y, L);
  Side := GetCombatSide(
    TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer,
    TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FIndependentRelation,
    TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer,
    TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FIndependentRelation,
    PlayerNumber, IndependentRelation);
  Player := TCombatPlayerList(FCombatData.FPlayers).IndexOf(PlayerNumber, IndependentRelation);
  if Player = $FF then Player := AddCombatPlayer(PlayerNumber, IndependentRelation, Side);
  Party := TCombatPartyList(FCombatData.FParties).CreateParty(Integer(Self), Position, Player, X, Y, L, 0);
  Msg.MsgID := $1123;
  Msg.Param[0] := Integer(AoWHSMap.MapContainer.GetField(X, Y, L));
  Msg.Result := 0;
  AoWHSMap.MapContainer.GetField(X, Y, L).SendMapFieldMsg(Msg);
  if Msg.Result <> 0 then Party.FWall := Msg.Result;
end;

procedure TCombat.InitDefaultArmies(Army: TArmy; X, Y, L: Integer);
var Data: TCombatData; ArmyHS: TArmyHS;
begin
  Data := FCombatData;
  if GetPartyPosition(X, Y, L) = 7 then
  begin
    FExplorationSite := 2;
    AddArmy(Army, csAttacker, X, Y, L);
    ArmyHS := TArmyHS(AoWHSMap.MapContainer.GetField(Data.FX, Data.FY, Data.FL).FindOwnedChild($20217));
    if ArmyHS <> nil then
      AddArmy(ArmyHS.FArmy, csDefender, Data.FX, Data.FY, Data.FL)
    else
      AddEmptyArmy(
        TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer,
        TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FIndependentRelation,
        Data.FX, Data.FY, Data.FL);
  end
  else AddAdjacentArmies;
end;

procedure TCombat.Initialize;
var
  I: Integer; Wall: TCombatWall;
  WallType: Byte;
begin
  LockExecuted;
  FStatus := FStatus + [cExecuting];
  WallType := 0;
  I := 0;
  while (WallType = 0) and (I <> FCombatData.FParties.Count) do
  begin
    if FCombatData.FParties.GetParty(I) <> nil then
      WallType := FCombatData.FParties.GetParty(I).FWall;
    Inc(I);
  end;
  if WallType <> 0 then
  begin
    Wall := TCombatWall.Create(nil);
    Wall.Setup(CreateUniqueCOID, WallType, FCombatData.FDefenderPlayer);
    FCombatData.AddObject(Wall);
  end;
  if FCombatData.FParties.GetParty(0) <> nil then
    FCombatData.FWallType := FCombatData.FParties.GetParty(0).FWall;
  FCombatData.FTurnOrder.Add(FCombatData.FDefenderPlayer);
  for I := 0 to FCombatData.FPlayers.Count - 1 do
  begin
    if (FCombatData.FTurnOrder.IndexOf(I) = -1) and
      (FCombatData.FPlayers.GetPlayers(I).FSideIndex = 1) then
      FCombatData.FTurnOrder.Add(I);
  end;
  FCombatData.FTurnOrder.Add(FCombatData.FAttackerPlayer);
  for I := 0 to FCombatData.FPlayers.Count - 1 do
  begin
    if (FCombatData.FTurnOrder.IndexOf(I) = -1) and
      (FCombatData.FPlayers.GetPlayers(I).FSideIndex = 0) then
      FCombatData.FTurnOrder.Add(I);
  end;
  for I := FCombatData.GetCount - 1 downto 0 do FCombatData.GetObjects(I).Initialize(Integer(Self));
  FLogbook.SetInitialData(FCombatData);
end;































































procedure TCombat.Finalize;
var I, PlayerIndex, ArmyIndex, UnitIndex: Integer; Player: TPlayer;
    Alive: Boolean; Mode: TFinalizeMode; Data, FinalData: TCombatData; Msg: TMapFieldMsg;
begin
  Assert(FStatus * [cExecuting, cActivated] = [cExecuting], 'Combat Finalize Failure');
  for I := 0 to TByteList(FCombatData.FDefeatedLeaders).Count - 1 do
  begin
    Data := FCombatData;
    AoWHSMap.GameOver(TCombatPlayerList(Data.FPlayers).GetPlayers(TByteList(Data.FDefeatedLeaders)[I]).FPlayer, goLost);
    TCombatLogbook(FLogbook).FPlayerEliminated := True;
  end;
  TCombatLogbook(FLogbook).SetFinalData(FCombatData);
  FStatus := FStatus - [cExecuting];
  Data := FCombatData;
  for I := Data.GetCount - 1 downto 0 do FCombatData.GetObjects(I).CombatDone;
  for Mode := fmOriginal to fmAll do
    for I := Data.GetCount - 1 downto 0 do FCombatData.GetObjects(I).Finalize(Mode);
  TCombatLogbook(FLogbook).FFinalData.FHeader := GetCombatResultText;
  TCombatLogbook(FLogbook).FFinalData.FCombatResult := Ord(FCombatResult);
  PlayerIndex := TCombatPlayerList(FCombatData.FPlayers).Count;
  while (PlayerIndex <> 0) and not TCombatLogbook(FLogbook).FPlayerEliminated do
  begin
    Dec(PlayerIndex);
    Player := AoWHSMap.FPlayers.GetPlayers(Shortint(TCombatPlayerList(FCombatData.FPlayers).GetPlayers(PlayerIndex).FPlayer));
    ArmyIndex := Player.FArmies.Count;
    Alive := False;
    while (ArmyIndex <> 0) and not Alive do
    begin
      Dec(ArmyIndex);
      UnitIndex := Player.FArmies.GetArmy(ArmyIndex).Count;
      while not Alive and (UnitIndex <> 0) do
      begin
        Dec(UnitIndex);
        Alive := Player.FArmies.GetArmy(ArmyIndex).GetUnit(UnitIndex).GetHitPoints <> 0;
      end;
    end;
    TCombatLogbook(FLogbook).FPlayerEliminated := not Alive;
  end;
  FinalData := FCombatData;
  if FinalData.FX <> -1 then
  begin
    Msg.MsgID := $1110;
    Msg.Param[0] := Integer(Self);
    Msg.Result := 0;
    AoWHSMap.MapContainer.GetField(FinalData.FX, FinalData.FY, FinalData.FL).SendMapFieldMsg(Msg);
  end;
  UnlockExecuted;
end;

procedure TCombat.LockExecuted;
begin Inc(FExecutedLock); end;

procedure TCombat.UnlockExecuted;
begin
  Dec(FExecutedLock);
  if (FExecutedLock = 0) and Assigned(FOnExecuted) then FOnExecuted(Self);
end;
















procedure TCombat.Activate;
var I: Integer;
begin
  Assert(not (cActivated in FStatus), 'Combat already activated');
  FStatus := FStatus + [cActivated];
  TCombatPartyList(TCombatData(FCombatData).FParties).Activate(Integer(Self));
  for I := TCombatData(FCombatData).GetCount - 1 downto 0 do
    TCombatData(FCombatData).GetObjects(I).Activate(Integer(Self));
  if cExecuting in FStatus then
  begin
    for I := TCombatData(FCombatData).GetCount - 1 downto 0 do
      TCombatData(FCombatData).GetObjects(I).SetupTargets;
    UpdateSidesSettings;
  end;
end;


procedure TCombat.Deactivate;
var I: Integer;
begin
  Assert(cActivated in FStatus, 'Combat Failure during Deactivating');
  FStatus := FStatus - [cActivated];
  for I := TCombatData(FCombatData).GetCount - 1 downto 0 do
    TCombatData(FCombatData).GetObjects(I).Deactivate;
  TCombatPartyList(TCombatData(FCombatData).FParties).Deactivate(Integer(Self));
end;

function TCombat.Execute: TCombatResult;
begin
  RandSeed := AoWHSMap.Random($FFFFFF);
  Result := crIdle;
end;

procedure TCombat.UpdateStatus;
var Attackers, Defenders, I: Integer;
begin
  Attackers := FSides[csAttacker].GetUndestroyedConquerObjects;
  Defenders := FSides[csDefender].GetUndestroyedConquerObjects;
  if (Attackers <> 0) and (Defenders = 0) then FCombatResult := crVictory
  else if (Attackers = 0) and (Defenders <> 0) then FCombatResult := crDefeat
  else if (Attackers = 0) and (Defenders = 0) then FCombatResult := crBothDefeated
  else if (Attackers <> 0) and (Defenders <> 0) and (FCombatResult <> crUndecided) then
    FCombatResult := crCannotInflictDamage;
  case Ord(FCombatResult) of
    4..5:
      for I := FCombatData.GetCount - 1 downto 0 do
        if csFled in FCombatData.GetObjects(I).FStatus then FCombatResult := crFled;
  end;
end;

function TCombat.GetCombatResultText: string;
var Data: TCombatData; Msg: TMapFieldMsg;
begin
  Result := '';
  Msg.MsgID := $1109;
  Msg.Result := Integer(@Result);
  Msg.Param[0] := Integer(Self);
  { direct combat data }
  AoWHSMap.MapContainer.GetField(FCombatData.FX, FCombatData.FY, FCombatData.FL).SendMapFieldMsg(Msg);
  if Result = '' then
    if FCombatResult = crVictory then Result := TranslateRStr(BattleWonRStr)
    else if FCombatResult = crDefeat then Result := TranslateRStr(BattleLostRStr)
    else if FCombatResult = crCannotBreachWall then Result := TranslateRStr(CannotBreachWallRStr)
    else if FCombatResult = crCannotInflictDamage then Result := TranslateRStr(CannotInflictDamageRStr)
    else Result := TranslateRStr(BattleDrawnRStr);
end;

function TCombat.DefendersAvailable: Boolean;
var I: Integer; Obj: TCombatObject;
begin
  Result := False;
  I := 0;
  while not Result and (I <> TCombatData(FCombatData).GetCount) do
  begin
    Obj := TCombatData(FCombatData).GetObjects(I);
    Result := (Obj.FCombatPlayer <> -1) and
      (TCombatPlayerList(TCombatData(FCombatData).FPlayers).GetPlayers(Shortint(Obj.FCombatPlayer)).FSideIndex = 1) and
      not (csDestroyed in Obj.FStatus);
    Inc(I);
  end;
end;

