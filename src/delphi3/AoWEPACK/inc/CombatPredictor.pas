constructor TCombatPredictorUnit.Create;
begin inherited Create; FRoundTargets := TQuadItemList.Create; end;

destructor TCombatPredictorUnit.Destroy;
var Obj: TObject; U: TAbstractUnit;
begin
  TObject(FRoundTargets).Free;
  Obj := TObject(FTargets);
  if Obj <> nil then begin Obj.Free; FTargets := nil; end;
  Obj := TObject(FWallTargets);
  if Obj <> nil then begin Obj.Free; FWallTargets := nil; end;
  U := TAbstractUnit(FUnit);
  if U <> nil then begin U.Release; FUnit := nil; end;
  inherited Destroy;
end;

procedure TCombatPredictorUnit.Setup(AUnit: TAbstractUnit; APredictor: Integer; Side: Byte);
var Predictor: TCombatPredictor absolute APredictor; P: TCombatPredictor; U: TAbstractUnit;
begin
  U := TAbstractUnit(AUnit);
  FUnit := U;
  U.AddRef;
  P := Predictor;
  FPredictor := P;
  FCPUID := P.CreateUniqueCPUID;
  FSide := Side;

  FInitialHitPoints := TAbstractUnit(FUnit).GetHitPoints * 100;
  FEnabled := 1;
  FTargetsInvalid := 1;
  FWallTargetsInvalid := 1;
  if FSide = 0 then FOpponents := TCombatPredictor(FPredictor).FSides[1]
  else FOpponents := TCombatPredictor(FPredictor).FSides[0];
end;

procedure TCombatPredictorUnit.SetEnabled(Enabled: Byte);
begin
  if Enabled <> FEnabled then
  begin
    FEnabled := Enabled;
    TCombatPredictor(FPredictor).FInvalid := 1;
  end;
end;

procedure TCombatPredictorUnit.UpdateTargets;
var I, J, CombatValue: Integer; Opponent: TCombatPredictorUnit;
begin
  if FTargets = nil then FTargets := TQuadItemList.Create;
  for I := TQuadItemList(FTargets).Count - 1 downto 0 do
  begin
    J := TCombatPredictorUnitList(FOpponents).IndexOfCPUID(TQuadItemList(FTargets).List^[I].C);
    if J = -1 then
    begin
      TQuadItemList(FTargets).Delete(I);
      { Original reads the shifted entry after deletion. }
      Dec(FCombatValue, TQuadItemList(FTargets).List^[I].B);
    end;
  end;
  if TQuadItemList(FTargets).Count <> 0 then
    for I := TCombatPredictorUnitList(FOpponents).Count - 1 downto 0 do
    begin
      Opponent := TCombatPredictorUnitList(FOpponents).GetUnits(I);
      J := TQuadItemList(FTargets).IndexOfItemC(Opponent.FCPUID);
      if J = -1 then
      begin
        Inc(TCombatPredictor(FPredictor).FWork);
        CombatValue := TAbstractUnit(FUnit).GetCombatValue(TAbstractUnit(Opponent.FUnit), 0);
        if CombatValue < 0 then CombatValue := 0;
        TQuadItemList(FTargets).AddABCD(Integer(Opponent), CombatValue, Opponent.FCPUID, 0);
        Inc(FCombatValue, CombatValue);
      end;
    end
  else
  begin
    FCombatValue := 0;
    for I := TCombatPredictorUnitList(FOpponents).Count - 1 downto 0 do
    begin
      Inc(TCombatPredictor(FPredictor).FWork);
      Opponent := TCombatPredictorUnit(TCombatPredictorUnitList(FOpponents).List^[I]);
      CombatValue := TAbstractUnit(FUnit).GetCombatValue(TAbstractUnit(Opponent.FUnit), 0);
      if CombatValue < 0 then CombatValue := 0;
      TQuadItemList(FTargets).AddABCD(Integer(Opponent), CombatValue, Opponent.FCPUID, 0);
      Inc(FCombatValue, CombatValue);
    end;
  end;
  FTargetsInvalid := 0;
end;

procedure TCombatPredictorUnit.UpdateWallTargets;
var I, J, CombatValue: Integer; Opponent: TCombatPredictorUnit; Passing: Boolean; Mode: Byte;
begin
  Passing := wcWallPassing in TAbstractUnit(FUnit).GetWallCombatFeatures;
  if FWallTargets = nil then FWallTargets := TQuadItemList.Create;
  for I := TQuadItemList(FWallTargets).Count - 1 downto 0 do
  begin
    J := TCombatPredictorUnitList(FOpponents).IndexOfCPUID(TQuadItemList(FWallTargets).List^[I].C);
    if J = -1 then
    begin
      TQuadItemList(FWallTargets).Delete(I);
      { Original reads the shifted entry after deletion. }
      Dec(FWallCombatValue, TQuadItemList(FWallTargets).List^[I].B);
    end;
  end;
  if TQuadItemList(FWallTargets).Count <> 0 then
    for I := TCombatPredictorUnitList(FOpponents).Count - 1 downto 0 do
    begin
      Opponent := TCombatPredictorUnit(TCombatPredictorUnitList(FOpponents).List^[I]);
      J := TQuadItemList(FWallTargets).IndexOfItemC(Opponent.FCPUID);
      if J = -1 then
      begin
        if not Passing then
          if FBehindWall <> 0 then
            if Opponent.FBehindWall = 0 then Mode := 1 else Mode := 0
          else if Opponent.FBehindWall <> 0 then Mode := 2 else Mode := 0
        else Mode := 0;
        Inc(TCombatPredictor(FPredictor).FWork);
        CombatValue := TAbstractUnit(FUnit).GetCombatValue(TAbstractUnit(Opponent.FUnit), Mode);
        if CombatValue < 0 then CombatValue := 0;
        TQuadItemList(FWallTargets).AddABCD(Integer(Opponent), CombatValue, 0, 0);
        Inc(FWallCombatValue, CombatValue);
      end;
    end
  else
  begin
    FWallCombatValue := 0;
    for I := TCombatPredictorUnitList(FOpponents).Count - 1 downto 0 do
    begin
      Opponent := TCombatPredictorUnit(TCombatPredictorUnitList(FOpponents).List^[I]);
      if not Passing then
        if FBehindWall <> 0 then
          if Opponent.FBehindWall = 0 then Mode := 1 else Mode := 0
        else if Opponent.FBehindWall <> 0 then Mode := 2 else Mode := 0
      else Mode := 0;
      Inc(TCombatPredictor(FPredictor).FWork);
      CombatValue := TAbstractUnit(FUnit).GetCombatValue(TAbstractUnit(Opponent.FUnit), Mode);
      if CombatValue < 0 then CombatValue := 0;
      { Original initializes both C and D to zero in the wall cache. }
      TQuadItemList(FWallTargets).AddABCD(Integer(Opponent), CombatValue, 0, 0);
      Inc(FWallCombatValue, CombatValue);
    end;
  end;
  FWallTargetsInvalid := 0;
end;

procedure TCombatPredictorUnit.InvalidateTargets;
begin FTargetsInvalid := 1; FWallTargetsInvalid := 1; end;

procedure TCombatPredictorUnit.ResetCombat;
begin
  FHitPoints := FInitialHitPoints;
  FCombatRounds := 0;
  FStatus := [];
end;

procedure TCombatPredictorUnit.ResetRoundTargets;
begin
  TQuadItemList(FRoundTargets).Clear;
  FCombatValueTotal := 0;
  FIncomingCombatValue := 0;
  FIneffectiveAttackers := 0;
end;

procedure TCombatPredictorUnit.SetupRoundTargets(WallStanding: Byte);
var I, CombatValue: Integer; TargetUnit: TCombatPredictorUnit; Q: TQuadItemList;
begin
  if FEnabled <> 0 then
  begin
    if WallStanding <> 0 then
    begin
      if FWallTargetsInvalid <> 0 then UpdateWallTargets;
      TQuadItemList(FRoundTargets).Assign(TQuadItemList(FWallTargets));
    end
    else
    begin
      if FTargetsInvalid <> 0 then UpdateTargets;
      TQuadItemList(FRoundTargets).Assign(TQuadItemList(FTargets));
    end;
    for I := TQuadItemList(FRoundTargets).Count - 1 downto 0 do
    begin
      { Read the round list directly. }
      TargetUnit := TCombatPredictorUnit(TQuadItemList(FRoundTargets).List^[I].A);
      if TargetUnit.FEnabled <> 0 then
      begin
        CombatValue := TQuadItemList(FRoundTargets).List^[I].B;
        if CombatValue > 0 then
        begin
          Inc(TargetUnit.FIncomingCombatValue, CombatValue);
          Inc(FCombatValueTotal, CombatValue);
        end
        else
        begin
          Inc(TargetUnit.FIneffectiveAttackers);
          TQuadItemList(FRoundTargets).Delete(I);
        end;
      end
      else TQuadItemList(FRoundTargets).Delete(I);
    end;
  end;
end;

function CompareRoundTargets(const A, B: TQuadItem): Integer;
begin Result := A.D - B.D; end;

procedure TCombatPredictorUnit.UpdateRoundTargetPriority;
var I: Integer;
begin
  if FEnabled <> 0 then
  begin
    FTargetPriority := 0;
    for I := TQuadItemList(FRoundTargets).Count - 1 downto 0 do
      Inc(FTargetPriority, TCombatPredictorUnit(TQuadItemList(FRoundTargets).List^[I].A).FIneffectiveAttackers);
  end
  else FTargetPriority := 0;
end;

procedure TCombatPredictorUnit.SortRoundTargets;
var I, CombatValue, Priority: Integer; TargetUnit: TCombatPredictorUnit;
begin
  for I := TQuadItemList(FRoundTargets).Count - 1 downto 0 do
  begin
    TargetUnit := TCombatPredictorUnit(TQuadItemList(FRoundTargets).List^[I].A);
    CombatValue := TQuadItemList(FRoundTargets).List^[I].B;
    if TargetUnit.FCombatValueTotal <> 0 then
      Priority := (CombatValue * 100 * 1000) div TargetUnit.FIncomingCombatValue + TargetUnit.FTargetPriority * 100 + CombatValue
    else Priority := 0;
    TQuadItemList(FRoundTargets).List^[I].D := Priority;
  end;
  TQuadItemList(FRoundTargets).Sort(CompareRoundTargets);
end;

function TCombatPredictorUnit.ExecuteRound: Boolean;
var I: Integer; TargetUnit: TCombatPredictorUnit;
begin
  I := TQuadItemList(FRoundTargets).Count;
  Result := False;
  if I <> 0 then Inc(FCombatRounds);
  while (I <> 0) and not Result do
  begin
    Dec(I);
    TargetUnit := TCombatPredictorUnit(TQuadItemList(FRoundTargets).List^[I].A);
    if TargetUnit.FHitPoints > 0 then
    begin
      Dec(TargetUnit.FHitPoints, TQuadItemList(FRoundTargets).List^[I].B);
      Result := True;
    end
    else TQuadItemList(FRoundTargets).Delete(I);
  end;
end;

procedure TCombatPredictorUnit.FinishCombat;
begin if FHitPoints <= 0 then FStatus := FStatus + [usDestroyed]; end;

function TCombatPredictorUnitList.GetUnits(Index: Integer): TCombatPredictorUnit;
begin Result := TCombatPredictorUnit(List^[Index]); end;

function TCombatPredictorUnitList.IndexOfUnit(AUnit: TAbstractUnit): Integer;
begin
  Result := Count;
  while Result <> 0 do
  begin
    Dec(Result);
    if TCombatPredictorUnit(List^[Result]).FUnit = AUnit then Exit;
  end;
  Result := -1;
end;

function TCombatPredictorUnitList.IndexOfCPUID(CPUID: Integer): Integer;
begin
  Result := Count;
  while Result <> 0 do
  begin
    Dec(Result);
    if TCombatPredictorUnit(List^[Result]).FCPUID = CPUID then Exit;
  end;
  Result := -1;
end;

procedure TCombatPredictorSide.Reset;
begin FillChar(FStrength, SizeOf(FStrength), 0); end;

function TCombatPredictorSide.GetStrength(DamageType: TDamageType): Integer;
begin Result := FStrength[DamageType]; end;

function TCombatPredictorSide.GetStrengthMax(DamageTypes: TDamageTypes): Integer;
var DamageType: TDamageType;
begin
  Result := 0;
  for DamageType := Low(TDamageType) to High(TDamageType) do
    if (DamageType in DamageTypes) and (Result < FStrength[DamageType]) then Result := FStrength[DamageType];
end;

constructor TCombatPredictor.Create;
begin
  inherited Create;
  FAllUnits := TCombatPredictorUnitList.Create;
  FActiveUnits := TCombatPredictorUnitList.Create;
  FSides[0] := TCombatPredictorSide.Create;
  FSides[1] := TCombatPredictorSide.Create;
end;

destructor TCombatPredictor.Destroy;
begin
  Reset;
  TObject(FAllUnits).Free;
  TObject(FActiveUnits).Free;
  TObject(FSides[0]).Free;
  TObject(FSides[1]).Free;
  inherited Destroy;
end;

procedure TCombatPredictor.Reset;
var I: Integer;
begin
  for I := TList(FAllUnits).Count - 1 downto 0 do TObject(TList(FAllUnits).List^[I]).Free;
  FWall := nil;
  TList(FAllUnits).Count := 0;
  TList(FActiveUnits).Count := 0;
  TList(FSides[0]).Count := 0;
  TList(FSides[1]).Count := 0;
  FSuperiority := -1;
  FEfficiency := -1;
  FNextCPUID := 0;
end;

function TCombatPredictor.CreateUniqueCPUID: Integer;
begin Result := FNextCPUID; Inc(FNextCPUID); end;

procedure TCombatPredictor.EnableAllUnits;
var I: Integer;
begin
  for I := TList(FAllUnits).Count - 1 downto 0 do
    with TCombatPredictorUnit(FAllUnits.List^[I]) do if not Boolean(FEnabled) then
    begin
      TCombatPredictorUnit(FAllUnits.List^[I]).FEnabled := 1;
      FInvalid := 1;
    end;
end;

procedure TCombatPredictor.Validate;
begin if FInvalid <> 0 then Execute; end;

procedure TCombatPredictor.ResetCombat;
var I: Integer;
begin
  FInvalid := 1;
  FSuperiority := -1;
  FEfficiency := -1;
  FRound := 0;
  for I := TList(FAllUnits).Count - 1 downto 0 do TCombatPredictorUnit(TList(FAllUnits).List^[I]).ResetCombat;
end;

procedure TCombatPredictor.SetupCombat(WallPhase: Byte);
var I: Integer; PredictorUnit: TCombatPredictorUnit;
begin
  TList(FActiveUnits).Clear;
  if TCombatPredictorSide(FSides[0]).FUnitsChanged then
  begin
    for I := TList(FSides[1]).Count - 1 downto 0 do TCombatPredictorUnit(TList(FSides[1]).List^[I]).InvalidateTargets;
    TCombatPredictorSide(FSides[0]).FUnitsChanged := False;
  end;
  if TCombatPredictorSide(FSides[1]).FUnitsChanged then
  begin
    for I := TList(FSides[0]).Count - 1 downto 0 do TCombatPredictorUnit(TList(FSides[0]).List^[I]).InvalidateTargets;
    TCombatPredictorSide(FSides[1]).FUnitsChanged := False;
  end;
  for I := TList(FAllUnits).Count - 1 downto 0 do TCombatPredictorUnit(TList(FAllUnits).List^[I]).ResetRoundTargets;
  for I := TList(FAllUnits).Count - 1 downto 0 do TCombatPredictorUnit(TList(FAllUnits).List^[I]).SetupRoundTargets(Byte(WallPhase));
  for I := TList(FAllUnits).Count - 1 downto 0 do TCombatPredictorUnit(TList(FAllUnits).List^[I]).UpdateRoundTargetPriority;
  for I := TList(FAllUnits).Count - 1 downto 0 do
  begin
    PredictorUnit := TCombatPredictorUnit(TList(FAllUnits).List^[I]);
    if (PredictorUnit.FEnabled <> 0) and (TQuadItemList(PredictorUnit.FRoundTargets).Count <> 0) then
    begin
      PredictorUnit.SortRoundTargets;
      TList(FActiveUnits).Add(PredictorUnit);
    end;
  end;
end;

function TCombatPredictor.ExecuteCombatRound: Boolean;
var PredictorUnit: TCombatPredictorUnit; I: Integer;
begin
  Result := False;
  for I := TList(FActiveUnits).Count - 1 downto 0 do
  begin
    PredictorUnit := TCombatPredictorUnit(TList(FActiveUnits).List^[I]);
    if not PredictorUnit.ExecuteRound then TList(FActiveUnits).Delete(I)
    else Result := True;
  end;
  for I := TList(FActiveUnits).Count - 1 downto 0 do
  begin
    PredictorUnit := TCombatPredictorUnit(TList(FActiveUnits).List^[I]);
    if PredictorUnit.FHitPoints <= 0 then TList(FActiveUnits).Delete(I);
  end;
  if Result then Inc(FRound);
end;

function TCombatPredictor.CanPassWall: Boolean;
var I: Integer;
begin
  try
    Result := False;
    I := TList(FAllUnits).Count;
    while not Result and (I <> 0) do
    begin
      Dec(I);
      if TCombatPredictorUnitList(FAllUnits).GetUnits(I).FUnit <> nil then
        Result := wcWallPassing in TAbstractUnit(TCombatPredictorUnitList(FAllUnits).GetUnits(I).FUnit).GetWallCombatFeatures;
    end;
  except
    Result := False;
  end;
end;

procedure TCombatPredictor.FinishCombat;
var Wall: TCombatPredictorUnit; I: Integer; Surviving, Hits: array[0..1] of Integer; PredictorUnit: TCombatPredictorUnit;
begin
  FillChar(Surviving, SizeOf(Surviving), 0);
  FillChar(Hits, SizeOf(Hits), 0);
  for I := TList(FAllUnits).Count - 1 downto 0 do
  begin
    PredictorUnit := TCombatPredictorUnit(TList(FAllUnits).List^[I]);
    PredictorUnit.FinishCombat;
    if not (usDestroyed in PredictorUnit.FStatus) then Inc(Surviving[PredictorUnit.FSide]);
    Inc(Hits[PredictorUnit.FSide], PredictorUnit.FHitPoints);
  end;
  if (Surviving[1] = 0) and (Surviving[0] = 0) then
    if Hits[0] >= Hits[1] then FResult := 3 else FResult := 4
  else if Surviving[1] = 0 then FResult := 3
  else
  begin
    Wall := TCombatPredictorUnit(FWall);
    if (Wall <> nil) and (Wall.FHitPoints > 0) then
      if (Surviving[1] = 1) and CanPassWall then FResult := 3 else FResult := 8
    else if Surviving[0] = 0 then FResult := 4 else FResult := 2;
  end;
  TList(FActiveUnits).Clear;
end;

function TCombatPredictor.Execute: TCombatResult;
begin
  if FWall <> nil then
  begin
    ResetCombat;
    SetupCombat(1);
    while (TCombatPredictorUnit(FWall).FHitPoints > 0) and ExecuteCombatRound do;
    if TCombatPredictorUnit(FWall).FHitPoints <= 0 then
    begin
      SetupCombat(0);
      while ExecuteCombatRound do;
    end;
    FinishCombat;
  end
  else
  begin
    ResetCombat;
    SetupCombat(0);
    while ExecuteCombatRound do;
    FinishCombat;
  end;
  AoWHSMap.FAIExecuter.UseProcessTime(FWork * 58);
  Result := TCombatResult(FResult);
  FInvalid := 0;
end;

procedure TCombatPredictor.DeleteUnit(AUnit: TAbstractUnit);
var I, J: Integer; PredictorUnit: TCombatPredictorUnit; DamageType: TDamageType;
begin
  I := TCombatPredictorUnitList(FAllUnits).IndexOfUnit(AUnit);
  if I <> -1 then
  begin
    PredictorUnit := TCombatPredictorUnitList(FAllUnits).GetUnits(I);
    J := TCombatPredictorUnitList(FSides[PredictorUnit.FSide]).IndexOfUnit(AUnit);
    if J <> -1 then
    begin
      if TCombatPredictorUnitList(FSides[PredictorUnit.FSide]).GetUnits(J) = FWall then FWall := nil;
      TList(FSides[PredictorUnit.FSide]).Delete(J);
      TCombatPredictorSide(FSides[PredictorUnit.FSide]).FUnitsChanged := True;
      { Original adds strength when deleting a unit. }
      for DamageType := Low(TDamageType) to High(TDamageType) do
        Inc(TCombatPredictorSide(FSides[PredictorUnit.FSide]).FStrength[DamageType], TAbstractUnit(AUnit).GetStrength(DamageType));
    end;
    FInvalid := 1;
    TList(FAllUnits).Delete(I);
    PredictorUnit.Free;
  end;
end;

function TCombatPredictor.AddUnitEx(AUnit: TAbstractUnit; Side, BehindWall: Byte): TCombatPredictorUnit;
var U: TCombatPredictorUnit; D: TDamageType;
begin
  U := TCombatPredictorUnit.Create;
  U.Setup(AUnit, Integer(Self), Side);
  U.FBehindWall := BehindWall;
  TList(FAllUnits).Add(U);
  TList(FSides[Side]).Add(U);
  TCombatPredictorSide(FSides[Side]).FUnitsChanged := True;
  for D := Low(TDamageType) to High(TDamageType) do
    Inc(TCombatPredictorSide(FSides[Side]).FStrength[D], TAbstractUnit(AUnit).GetStrength(D));
  FInvalid := 1;
  Result := U;
end;

procedure TCombatPredictor.AddUnit(AUnit: TAbstractUnit);
begin AddUnitEx(AUnit, 0, 0); end;

procedure TCombatPredictor.AddUnits(Units: TUnitList);
var I: Integer;
begin
  for I := 0 to TUnitList(Units).Count - 1 do
    AddUnit(TUnitList(Units).GetUnit(I));
end;

procedure TCombatPredictor.AddOpponent(AUnit: TAbstractUnit; BehindWall: Byte);
begin AddUnitEx(AUnit, 1, Byte(BehindWall)); end;

procedure TCombatPredictor.AddOpponents(Units: Integer; BehindWall: Byte);
var I: Integer;
begin
  for I := 0 to TUnitList(Units).Count - 1 do
    AddOpponent(TUnitList(Units).GetUnit(I), BehindWall);
end;













































































































































































procedure TCombatPredictor.AddWall(WallType: TWallType);
var
  Wall: TWallUnit;
begin
  Assert(wtNone <> WallType, 'Use DeleteWall instead!');
  if TCombatPredictorUnit(FWall) = nil then
  begin
    Wall := TWallUnit.Create(nil);
    Wall.SetWallType(WallType);
    Inc(Wall.FHits, 5);
    Inc(Wall.FHitPoints, 5);
    FWall := AddUnitEx(Wall, 1, 0);
    Wall.Release;
  end
  else TWallUnit(FWall.FUnit).SetWallType(WallType);
end;

procedure TCombatPredictor.DeleteWall;
var Wall: TCombatPredictorUnit;
begin
  Wall := TCombatPredictorUnit(FWall);
  if Wall <> nil then
  begin
    DeleteUnit(Wall.FUnit);
    FWall := nil;
  end;
end;

procedure TCombatPredictor.DeleteUnits;
var I: Integer;
begin
  for I := TList(FSides[0]).Count - 1 downto 0 do
    DeleteUnit(TCombatPredictorUnitList(FSides[0]).GetUnits(I).FUnit);
end;

procedure TCombatPredictor.DeleteOpponents;
var I: Integer;
begin
  for I := TList(FSides[1]).Count - 1 downto 0 do
    DeleteUnit(TCombatPredictorUnitList(FSides[1]).GetUnits(I).FUnit);
end;

procedure TCombatPredictor.InitAdjacentArmies(OwnArmyHS: TArmyHS; X, Y, L: Shortint);
var Level: TMapLevel; ArmyHS: TArmyHS; AUnit: TAbstractUnit;
    Defender, Player, Relation, DefenderRelation: Byte; Side: TCombatSideIndex;
    Field: TMapField; I: Integer; Msg: TMapFieldMsg; Walk: THNWalkData;
begin
  AddUnits(OwnArmyHS.FArmy);
  Level := AoWHSMap.MapContainer.GetMapLevel(L);
  with OwnArmyHS.FArmy do
  begin
    Player := FPlayer;
    Relation := FIndependentRelation;
  end;
  Defender := TAoWMapField(Level.GetField(X, Y)).GetPlayer;
  DefenderRelation := TAoWMapField(Level.GetField(X, Y)).GetIndependentRelation;
  if Defender <> $FF then
  begin
    Msg.MsgID := $1123;
    Msg.Param[0] := Integer(Level.GetField(X, Y));
    Msg.Result := 0;
    Level.GetField(X, Y).SendMapFieldMsg(Msg);
    if TWallType(Msg.Result) <> wtNone then AddWall(TWallType(Msg.Result));
    InitHNWalk(Walk, X, Y, 0);
    while Walk.Radius <= 1 do
    begin
      if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
      begin
        ArmyHS := TArmyHS(Level.GetField(Walk.X, Walk.Y).FindOwnedChild($20217));
        if (ArmyHS <> nil) and (ArmyHS <> OwnArmyHS) then
        begin
          Side := GetCombatSide(Player, Relation, Defender, DefenderRelation, ArmyHS.FArmy.FPlayer, ArmyHS.FArmy.FIndependentRelation);
          if Side <> csNeutral then
          begin
            Field := Level.GetField(X, Y);
            Msg.MsgID := $1123;
            Msg.Param[0] := Integer(Level.GetField(Walk.X, Walk.Y));
            Msg.Result := 0;
            Field.SendMapFieldMsg(Msg);
            for I := 0 to ArmyHS.FArmy.Count - 1 do
            begin
              AUnit := ArmyHS.FArmy.GetUnit(I);
              if AUnit.ValidTerrain(Field.TerrainType, Field.OverlayType) then
                AddUnitEx(AUnit, Ord(Side), Ord(TWallType(Msg.Result) <> wtNone));
            end;
          end;
        end;
      end;
      WalkToNextHN(Walk);
    end;
  end;
end;

procedure TCombatPredictor.InitAdjacentOpponents(PlayerNumber, Relation: Byte; X, Y, L: Shortint);
var Level: TMapLevel; ArmyHS: TArmyHS; AUnit: TAbstractUnit;
    DefenderRelation, Defender: Byte; Side: TCombatSideIndex;
    Field: TMapField; I: Integer; Msg: TMapFieldMsg; Walk: THNWalkData;
begin
  Level := AoWHSMap.MapContainer.GetMapLevel(L);
  Defender := TAoWMapField(Level.GetField(X, Y)).GetPlayer;
  DefenderRelation := TAoWMapField(Level.GetField(X, Y)).GetIndependentRelation;
  if Defender <> $FF then
  begin
    Msg.MsgID := $1123;
    Msg.Param[0] := Integer(Level.GetField(X, Y));
    Msg.Result := 0;
    Level.GetField(X, Y).SendMapFieldMsg(Msg);
    if TWallType(Msg.Result) <> wtNone then AddWall(TWallType(Msg.Result));
    InitHNWalk(Walk, X, Y, 0);
    while Walk.Radius <= 1 do
    begin
      if (Walk.X >= 0) and (Walk.Y >= 0) and (Walk.X < Level.Width) and (Walk.Y < Level.Height) then
      begin
        ArmyHS := TArmyHS(Level.GetField(Walk.X, Walk.Y).FindOwnedChild($20217));
        if ArmyHS <> nil then
        begin
          Side := GetCombatSide(PlayerNumber, Relation, Defender, DefenderRelation, ArmyHS.FArmy.FPlayer, ArmyHS.FArmy.FIndependentRelation);
          if Side = csDefender then
          begin
            Field := Level.GetField(X, Y);
            Msg.MsgID := $1123;
            Msg.Param[0] := Integer(Level.GetField(Walk.X, Walk.Y));
            Msg.Result := 0;
            Field.SendMapFieldMsg(Msg);
            for I := 0 to ArmyHS.FArmy.Count - 1 do
            begin
              AUnit := ArmyHS.FArmy.GetUnit(I);
              if AUnit.ValidTerrain(Field.TerrainType, Field.OverlayType) then
                AddUnitEx(AUnit, Ord(Side), Ord(TWallType(Msg.Result) <> wtNone));
            end;
          end;
        end;
      end;
      WalkToNextHN(Walk);
    end;
  end;
end;

function TCombatPredictor.GetSuperiority: Integer;
var PredictorUnit: TCombatPredictorUnit; I, Total, Left, Value: Integer;
begin
  if FSuperiority = -1 then
    if FResult = 3 then
    begin
      Total := 0; Left := 0;
      for I := TList(FSides[0]).Count - 1 downto 0 do
      begin
        PredictorUnit := TCombatPredictorUnit(TList(FSides[0]).List^[I]);
        Value := PredictorUnit.FCombatValueTotal;
        Inc(Total, Value);
        if PredictorUnit.FHitPoints > 0 then Inc(Left, PredictorUnit.FHitPoints * Value div PredictorUnit.FInitialHitPoints);
      end;
      if Total = Left then FSuperiority := 999
      else if Left > 0 then FSuperiority := Total * 100 div (Total - Left)
      else FSuperiority := 100;
    end
    else if FResult in [2, 4, 8] then
    begin
      Total := 0; Left := 0;
      for I := TList(FSides[1]).Count - 1 downto 0 do
      begin
        PredictorUnit := TCombatPredictorUnit(TList(FSides[1]).List^[I]);
        Value := PredictorUnit.FCombatValueTotal;
        Inc(Total, Value);
        if PredictorUnit.FHitPoints > 0 then Inc(Left, PredictorUnit.FHitPoints * Value div PredictorUnit.FInitialHitPoints);
      end;
      if Total = 0 then FSuperiority := 0
      else if Left > 0 then FSuperiority := (Total - Left) * 100 div Total
      else FSuperiority := 100;
    end
    else if FResult = 6 then FSuperiority := 200
    else FSuperiority := 0;
  Result := FSuperiority;
end;

function TCombatPredictor.GetEfficiency: Integer;
var Lost: array[0..1] of Integer; Side: Byte; I: Integer; PredictorUnit: TCombatPredictorUnit;
begin
  if FEfficiency = -1 then
  begin
    for Side := 0 to 1 do
    begin
      Lost[Side] := 0;
      for I := TList(FSides[Side]).Count - 1 downto 0 do
      begin
        PredictorUnit := TCombatPredictorUnit(TList(FSides[Side]).List^[I]);
        if usDestroyed in PredictorUnit.FStatus then
          Inc(Lost[Side], TAbstractUnit(PredictorUnit.FUnit).GetObtainValue)
        else if PredictorUnit.FHitPoints < PredictorUnit.FInitialHitPoints then
          Inc(Lost[Side], Round((TAbstractUnit(PredictorUnit.FUnit).GetObtainValue * PredictorUnit.FHitPoints) / (PredictorUnit.FInitialHitPoints * 2)));
      end;
    end;
    if Lost[0] <> 0 then FEfficiency := Lost[1] * 100 div Lost[0]
    else if (Lost[1] <> 0) or (TList(FSides[1]).Count = 0) then FEfficiency := 999
    else FEfficiency := 100;
  end;
  Result := FEfficiency;
end;

function CompareRequiredUnits(const A, B: TDoubleItem): Integer;
begin Result := B.B - A.B; end;

procedure TCombatPredictor.ListRequiredUnitsEx(Required, Optional, Useless: TUnitList; Superiority: Integer);
var List: TDoubleItemList; I, Total, Score, Budget: Integer; U: TCombatPredictorUnit;
    Maximum, Minimum, Count, Previous: Integer; Done: Boolean;
begin
  EnableAllUnits;
  Validate;
  if (GetSuperiority > Superiority) and (TList(FSides[0]).Count <> 0) then
  begin
    List := TDoubleItemList.Create;
    Total := 0;
    for I := TList(FSides[0]).Count - 1 downto 0 do
    begin
      U := TCombatPredictorUnit(TList(FSides[0]).List^[I]);
      if U.FIncomingCombatValue <> 0 then
        Score := U.FCombatValueTotal * 100 div U.FIncomingCombatValue
      else Score := 9999;
      Inc(Total, U.FCombatValueTotal);
      List.AddAB(Integer(U), Score);
    end;
    List.Sort(CompareRequiredUnits);
    Minimum := 1;
    Maximum := List.Count;
    if (Superiority <> 0) and (GetSuperiority <> 0) then
    begin
      Budget := Round((100 / Superiority - 100 / GetSuperiority) * (Total * 0.65));
      Count := List.Count;
      while (Count > 1) and (Budget > 0) do
      begin
        Dec(Count);
        Dec(Budget, TCombatPredictorUnit(List[Count].A).FCombatValueTotal);
      end;
      if Count < Minimum then Count := Minimum;
      if Count >= Maximum then Count := Maximum - 1;
    end
    else Count := Maximum - 1;
    Previous := Maximum;
    Done := List.Count <= 1;
    while not Done do
    begin
      for I := Count - 1 downto 0 do TCombatPredictorUnit(List.List^[I].A).SetEnabled(1);
      for I := List.Count - 1 downto Count do TCombatPredictorUnit(List.List^[I].A).SetEnabled(0);
      Execute;
      if GetSuperiority >= Superiority then
      begin
        Previous := Count;
        Done := Minimum = Previous;
        if not Done then
        begin
          Dec(Count);
          if (Count > Minimum) and (GetSuperiority - Superiority > 300 div List.Count) then Dec(Count);
          if (Count > Minimum) and (GetSuperiority - Superiority > 600 div List.Count) then Dec(Count);
        end;
      end
      else if GetSuperiority < Superiority then
      begin
        Minimum := Count + 1;
        Done := Previous = Minimum;
        if not Done then
        begin
          Inc(Count);
          if (Count + 1 <> Previous) and (Superiority - GetSuperiority > 300 div List.Count) then Inc(Count);
          if (Count + 1 <> Previous) and (Superiority - GetSuperiority > 600 div List.Count) then Inc(Count);
        end;
      end;
    end;
    if Required <> nil then
      for I := 0 to Minimum - 1 do Required.AddUnit(TAbstractUnit(TCombatPredictorUnit(List.List^[I].A).FUnit));
    if Optional <> nil then
      for I := List.Count - 1 downto Minimum do Optional.AddUnit(TAbstractUnit(TCombatPredictorUnit(List.List^[I].A).FUnit));
    if Useless <> nil then
      for I := List.Count - 1 downto Minimum do
      begin
        U := TCombatPredictorUnit(List.List^[I].A);
        if U.FCombatValueTotal <= 0 then Useless.AddUnit(TAbstractUnit(U.FUnit));
      end;
    List.Free;
  end
  else
    for I := TList(FSides[0]).Count - 1 downto 0 do
    begin
      U := TCombatPredictorUnit(TList(FSides[0]).List^[I]);
      if U.FCombatValueTotal = 0 then
      begin
        if Useless <> nil then Useless.AddUnit(TAbstractUnit(U.FUnit));
      end
      else if Required <> nil then Required.AddUnit(TAbstractUnit(U.FUnit));
    end;
end;

procedure TCombatPredictor.ListRequiredUnits(Required: TUnitList; Superiority: Integer);
begin ListRequiredUnitsEx(TUnitList(Required), nil, nil, Superiority); end;

procedure TCombatPredictor.ListOptionalUnits(Optional, Superiority: Integer);
begin ListRequiredUnitsEx(nil, TUnitList(Optional), nil, Superiority); end;

procedure TCombatPredictor.ListUselessUnits(Useless: Integer);
var I: Integer; PredictorUnit: TCombatPredictorUnit;
begin
  for I := TList(FSides[0]).Count - 1 downto 0 do
  begin
    PredictorUnit := TCombatPredictorUnit(TList(FSides[0]).List^[I]);
    if PredictorUnit.FCombatValueTotal <= 0 then TUnitList(Useless).AddUnit(TAbstractUnit(PredictorUnit.FUnit));
  end;
end;

function TCombatPredictor.Usefullness(AUnit: TAbstractUnit): Integer;
var Wall, PredictorUnit, Target: TCombatPredictorUnit; I: Integer; AllDead, Useful: Boolean;
begin
  EnableAllUnits;
  Validate;
  PredictorUnit := TCombatPredictorUnit.Create;
  PredictorUnit.Setup(AUnit, Integer(Self), 0);
  Wall := TCombatPredictorUnit(FWall);
  if (Wall <> nil) and (Wall.FHitPoints > 0) then
  begin
    PredictorUnit.UpdateWallTargets;
    Result := PredictorUnit.FWallCombatValue;
    Useful := False;
    I := TQuadItemList(PredictorUnit.FWallTargets).Count;
    while (I <> 0) and not Useful do
    begin
      Dec(I);
      if TQuadItemList(PredictorUnit.FWallTargets).List^[I].B > 0 then
      begin
        Target := TCombatPredictorUnit(TQuadItemList(PredictorUnit.FWallTargets).List^[I].A);
        Useful := (Target = TCombatPredictorUnit(FWall)) and (Target.FHitPoints > 0);
      end;
    end;
    if Useful then Result := Result or $800000;
  end
  else
  begin
    PredictorUnit.UpdateTargets;
    Result := PredictorUnit.FCombatValue;
    I := TList(FSides[0]).Count;
    AllDead := True;
    while (I <> 0) and AllDead do
    begin
      Dec(I);
      AllDead := usDestroyed in TCombatPredictorUnitList(FSides[0]).GetUnits(I).FStatus;
    end;
    Useful := False;
    I := TQuadItemList(PredictorUnit.FTargets).Count;
    while (I <> 0) and not Useful do
    begin
      Dec(I);
      if TQuadItemList(PredictorUnit.FTargets).List^[I].B > 0 then
      begin
        Target := TCombatPredictorUnit(TQuadItemList(PredictorUnit.FTargets).List^[I].A);
        Useful := (Target <> TCombatPredictorUnit(FWall)) and
          ((Target.FHitPoints > 0) or (FResult = 3) or AllDead);
      end;
    end;
    if Useful then Result := Result or $800000;
  end;
  PredictorUnit.Free;
end;









