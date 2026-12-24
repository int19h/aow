class function TTacticalCombatUnitHS.ClassID: Integer;
begin Result := $220104; end;

procedure TTacticalCombatUnitHS.Initialize(CombatUnit: TTacticalCombatUnit);
begin
  FUnit := CombatUnit;
  FUnit.FUnitHS := Self;
end;

function TTacticalCombatUnitHS.GetMoveSteps: Integer;
begin
  case AoWEngine.FRegistry.GetMovementSpeed of
    mmsFast:
      begin
        Result := inherited GetMoveSteps;
        if Result > 8 then Result := Result - 4 else Result := 4;
      end;
    mmsTurbo: Result := 2;
  else Result := inherited GetMoveSteps;
  end;
end;





procedure TTacticalCombatUnitHS.CanMoveOn(const Info: HSEngine.THSMoveOnInfo; var MoveResult: HSEngine.THSMoveOnResult); { Combat-info locals have the original eight-byte storage. }
label Touch; var
  X, Y: Integer;
  Movement: TMovementHS;
  AbilityInfo, EnemyInfo: record case Integer of 0: (Data: TAbilityCombatInfo); 1: (Align: array[0..1] of Integer); end;
begin
  if Info.HN = 0 then begin
  MoveResult.Code := -1;
  MoveResult.Done := True;
  Movement := TMovementHS(AoWCombatMap.MapContainer.MapLevels[0].Field[GetXhx, GetYhx].FindOwnedChild($22010A));
  if (Movement <> nil) and Movement.FEnabled then
    if TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetSide = FUnit.GetSide then begin
      MoveResult.Code := 0; MoveResult.Done := False; Exit;
    end;
  if (GetXhx <> TCombatMoveControl(Info.Sender).FDestinationX) and
    (TCombatMoveControl(Info.Sender).FDestinationX <> -1) then Exit;
  if (GetYhx <> TCombatMoveControl(Info.Sender).FDestinationY) and
    (TCombatMoveControl(Info.Sender).FDestinationY <> -1) then Exit;
  if (not (mmaiMove in TCombatMoveControl(Info.Sender).FMoveFlags)) and
    (not (mmMoveRanged in TCombatMoveControl(Info.Sender).FMoveFlags)) and
    (AoWCombatMap.FUnitSelection.FMoveSettingsList.GetCount >= 2) then Exit;
  if (TCombatMoveControl(Info.Sender).FUnitHS.FSelectedAbility <= -1) and
    ((MeleeDamageTypes(TCombatMoveControl(Info.Sender).FUnitHS.FUnit) = []) or
      (FUnit.GetAbilityEnabled(1) and not TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetAbilityEnabled(1))) and
    (not (mmMoveRanged in TCombatMoveControl(Info.Sender).FMoveFlags)) and
    (not (mmaiMove in TCombatMoveControl(Info.Sender).FMoveFlags)) then Exit;
  if TCombatMoveControl(Info.Sender).FUnitHS.FSelectedAbility = -1 then begin
    if (not (mmaiMove in TCombatMoveControl(Info.Sender).FMoveFlags)) and
      (not (mmMoveRanged in TCombatMoveControl(Info.Sender).FMoveFlags)) then
      if FUnit.GetSide = TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetSide then Exit;
    MoveResult.Code := 0;
    Exit;
  end;
  AoWHSSet.FAbilityControl.GetAbility(TCombatMoveControl(Info.Sender).FUnitHS.FSelectedAbility).GetCombatInfo(
    TCombatMoveControl(Info.Sender).FUnitHS.FUnit.FUnit, AbilityInfo.Data);
  if (cttFriend in AbilityInfo.Data.TargetTypes) and (FUnit.GetSide = TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetSide) then goto Touch;
  AoWHSSet.FAbilityControl.GetAbility(TCombatMoveControl(Info.Sender).FUnitHS.FSelectedAbility).GetCombatInfo(
    TCombatMoveControl(Info.Sender).FUnitHS.FUnit.FUnit, EnemyInfo.Data);
  if not (cttEnemy in EnemyInfo.Data.TargetTypes) then Exit;
  if FUnit.GetSide = TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetSide then Exit;
Touch: if TTouchAbility(AoWHSSet.FAbilityControl.GetAbility(TCombatMoveControl(Info.Sender).FUnitHS.FSelectedAbility)).CanTouch(
    TCombatMoveControl(Info.Sender).FUnitHS.FUnit, FUnit) then MoveResult.Code := 0;
  end else begin
    CenterHNtoHX(GetXhx, GetYhx, Info.HN, X, Y);
    if MoveResult.Code < 30 then
      MoveResult.Code := TCombatMoveControl(Info.Sender).FMovePointTable[Info.MapField.TerrainType, Info.MapField.OverlayType];
    if MoveResult.Code <= -1 then Exit;
    if Info.HN >= 7 then Exit;
    if (GetXhx = TCombatMoveControl(Info.Sender).FDestinationX) and
      (GetYhx = TCombatMoveControl(Info.Sender).FDestinationY) then Exit;
    if FUnit.GetSide = TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetSide then Exit;
    if MeleeDamageTypes(FUnit) = [] then Exit;
    if FUnit.GetLocked then Exit;
    if FUnit.GetAbilityEnabled(1) <> TCombatMoveControl(Info.Sender).FUnitHS.FUnit.GetAbilityEnabled(1) then Exit;
    if (TCombatMoveControl(Info.Sender).FDestinationX >= 0) and
      (TCombatMoveControl(Info.Sender).FDestinationY >= 0) and
      (dHXtoRad(X, Y, TCombatMoveControl(Info.Sender).FDestinationX,
        TCombatMoveControl(Info.Sender).FDestinationY) <= 1) then
      if AoWCombatMap.MapContainer.MapLevels[0].Field[TCombatMoveControl(Info.Sender).FDestinationX,
        TCombatMoveControl(Info.Sender).FDestinationY].FindOwnedChild($220104) <> nil then Exit;
    if MoveResult.Code > 96 then begin MoveResult.Code := 127; Exit; end;
    Inc(MoveResult.Code, 30);
  end;
end;

procedure TTacticalCombatUnitHS.UpdateMapField(const Info: THSMapFieldInfo);
begin
  if Info.HN = 0 then
    TAoWMapField(Info.MapField).FFieldFlags := TAoWMapField(Info.MapField).FFieldFlags or $4000 or $2000 or $2000000
  else if Info.HN <= 6 then
    TAoWMapField(Info.MapField).FFieldFlags := TAoWMapField(Info.MapField).FFieldFlags or $4000;
end;

procedure TTacticalCombatUnitHS.Activate;
begin
  inherited Activate;
  SetUnitGFXResourceIndex(FUnit.FUnit.GetUnitGFXResourceIndex);
  FAbilities := TList.Create;
  CreateTCAbList;
  AoWCombatMap.NewFrameEvents.Add(NewFrame);
  if AoWCombatMap.FExplorationEnabled then
    AoWCombatMap.ExploreArea(GetXhx, GetYhx, 0, FUnit.GetPlayer, FUnit.GetVisibilityRange);
  FActionFrame := -1;
  FSelectedAbility := -1;
  FSelectedSpell := -1;
end;

procedure TTacticalCombatUnitHS.DeActivate;
var I: Integer;
begin
  if AoWCombatMap <> nil then AoWCombatMap.NewFrameEvents.Remove(NewFrame);
  for I := 0 to FAbilities.Count - 1 do TObject(FAbilities[I]).Free;
  FAbilities.Free;
  inherited Deactivate;
end;

procedure TTacticalCombatUnitHS.MapFieldMsgProc(var Msg: HSEngine.TMapFieldMsg);
var SelfDestruct: TSelfDestructCA; SpellDamage: TDamageCA; RangedDamage: TRangedAttackCA;
begin
  inherited MapFieldMsgProc(Msg);
  if Msg.MsgID = $110C then begin
    if (Msg.HN = 0) and (not AoWCombatMap.FFogEnabled or (WordRec(LongRec(TAoWMapField(Owner).FFieldFlags).Hi).Lo <> 0)) then
      if FUnit.GetPlayer <> 0 then Msg.Param[0] := Msg.Param[0] or (AoWHSMap.FPlayers.GetPlayers(FUnit.GetPlayer).FPlayerRace + 1)
      else Msg.Param[0] := Msg.Param[0] or $D;
  end else if (Msg.MsgID = $1100) and (Msg.HN = 0) then Msg.Result := FUnit.GetPlayer
  else if (Msg.MsgID = $31000) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SelfDestruct := TSelfDestructCA(TSelfDestructAbility(AoWHSSet.FAbilityControl.GetAbility($41)).CreateSelfDestructCA(TCombatObject(Msg.Param[0]), FUnit));
    if SelfDestruct.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SelfDestruct);
    SelfDestruct.Release;
  end
  else if (Msg.MsgID = $31003) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($75).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100B) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($71).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100A) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    RangedDamage := TRangedAttackCA(TRangedAttackAbility(AoWHSSet.FAbilityControl.GetAbility($1F)).CreateRangedAttackCA(TCombatObject(Msg.Param[0]), FUnit, 0));
    if RangedDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(RangedDamage);
    RangedDamage.Release;
  end
  else if (Msg.MsgID = $31013) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell(Msg.Param[1]).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $31012) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    RangedDamage := TRangedAttackCA(TRangedAttackAbility(AoWHSSet.FAbilityControl.GetAbility(Msg.Param[1])).CreateRangedAttackCA(TCombatObject(Msg.Param[0]), FUnit, 0));
    if RangedDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(RangedDamage);
    RangedDamage.Release;
  end
  else if (Msg.MsgID = $31005) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($68).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100C) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($78).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $31006) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($74).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100D) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($7F).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100E) and (Msg.HN = 0) then begin
    RandSeed := AoWHSMap.Random($FFFFFF);
    SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($80).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
    if SpellDamage.FDamage > 0 then SetAction(caHit);
    AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
    SpellDamage.Release;
  end
  else if (Msg.MsgID = $3100F) and (Msg.HN = 0) then begin
    SetDirection(FDirection + 1);
    if FDirection > 6 then SetDirection(1);
  end else if (Msg.MsgID = $31010) and (Msg.HN = 0) then begin
    FOffsetX := Random(Msg.Param[0] * 2 + 1) - Msg.Param[0];
    FOffsetY := Random(Msg.Param[0] * 2 + 1) - Msg.Param[0];
  end else if (Msg.MsgID = $31011) and (Msg.HN = 0) then begin
    FOffsetX := 0;
    FOffsetY := 0;
  end else if (Msg.MsgID = $31004) and (Msg.HN = 0) then
    if not (mtFlying in FUnit.FUnit.GetMoveTypes) and (TMapField(Owner).TerrainType <> 0) and (TMapField(Owner).TerrainType <> 9) then begin
      RandSeed := AoWHSMap.Random($FFFFFF);
      SpellDamage := TDamageCA(AoWHSSet.FSpellControl.GetSpell($70).CreateCA(TCombatObject(Msg.Param[0]), FUnit, False));
      if SpellDamage.FDamage > 0 then SetAction(caHit);
      AoWCombatMap.FCombat.ExecuteCombatAction(SpellDamage);
      SpellDamage.Release;
    end;
end;

procedure TTacticalCombatUnitHS.MsgProc(var Msg: TEMsg; Sender: TEObject);
begin
  inherited MsgProc(Msg, Sender);
  if (Msg.MsgID <> $20010017) and (Msg.MsgID and $40000000 = 0) and (FUnit <> nil) then
    FUnit.MsgProc(Msg, Sender);
end;

procedure TTacticalCombatUnitHS.NewFrame(Sender: TObject);
var Sequence: TImageSequence;
begin
  if FActionDone then SetAction(caMove);
  if FMoveIndicator = 0 then begin FMoveIndicator := Random(5) + 1; FIndicatorStep := 1; end
  else begin
    FMoveIndicator := FMoveIndicator + FIndicatorStep;
    if FMoveIndicator = 1 then FIndicatorStep := 1
    else if FMoveIndicator = 6 then FIndicatorStep := -1;
  end;
  case FAction of
    caStepUp:
      if FActionFrame <= GetMoveSteps then begin
        HNtoHP(FDirection, FOffsetX, FOffsetY);
        FOffsetX := FActionFrame * FOffsetX div (GetMoveSteps * 2);
        FOffsetY := FActionFrame * FOffsetY div (GetMoveSteps * 2);
        Inc(FActionFrame, 2);
      end else begin
        HNtoHP(FDirection, FOffsetX, FOffsetY);
        FOffsetX := FOffsetX div 2; FOffsetY := FOffsetY div 2; FActionDone := True;
      end;
    caStepBack:
      if FActionFrame <= GetMoveSteps then begin
        HNtoHP(FDirection, FOffsetX, FOffsetY);
        FOffsetX := (GetMoveSteps - FActionFrame) * FOffsetX div (GetMoveSteps * 2);
        FOffsetY := (GetMoveSteps - FActionFrame) * FOffsetY div (GetMoveSteps * 2);
        Inc(FActionFrame, 2);
      end else begin FOffsetX := 0; FOffsetY := 0; FActionDone := True; end;

    caMeleeHit, caMeleeMiss, caAbility: begin
      Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 11];
      if Sequence <> nil then begin
        Inc(FActionFrame);
        if FActionFrame >= Sequence.GetTotalSequenceFrames - 1 then begin
          FActionFrame := Sequence.GetTotalSequenceFrames - 1; FActionDone := True;
        end;
      end;
    end;
    caBreathAttack: begin
      Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 11];
      if Sequence <> nil then
        if FActionFrame < Sequence.GetTotalSequenceFrames - 1 then Inc(FActionFrame)
        else FActionDone := True;
    end;
    caHit: begin
      Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 17];
      if Sequence <> nil then begin
        Inc(FActionFrame);
        if FActionFrame >= Sequence.GetTotalSequenceFrames - 1 then begin
          FActionFrame := Sequence.GetTotalSequenceFrames - 1; FActionDone := True;
        end;
      end;
    end;
    caRoundAttack, caRoundAttackHit: begin
      Sequence := AoWHSSet.FImageSequences.ImageSequences[FDirection + 16];
      if Sequence <> nil then begin
        Inc(FActionFrame);
        if FActionFrame >= Sequence.GetTotalSequenceFrames - 1 then begin
          FActionFrame := Sequence.GetTotalSequenceFrames - 1; FActionDone := True;
        end;
      end;
    end;
  else FActionFrame := -1;
  end;
  case FAction of
    caMove, caStepUp, caStepBack:
      if FMoveStep <> -1 then begin
        Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 5];
        if (Sequence <> nil) and (Sequence.SpeedCount = Sequence.SequenceSpeed) and AoWCombatMap.FPlaySounds then
          FUnitGFXResource.FSFXLibraries[1].Play(Sequence.GetFrameIndex(AoWHSMap.Frame,
            (Integer(Self) shr 2) and $FFFF) mod 100);
      end;
    caMeleeHit, caMeleeMiss, caAbility, caBreathAttack:
      if (FActionFrame = 0) and AoWCombatMap.FPlaySounds then
        if FSelectedAbility > -1 then
          if FSelectedAbility = $34 then begin
            if (FSelectedSpell <> $70) and (FSelectedSpell <> $7A) and (FSelectedSpell <> $77) then
              AoWHSSet.FSpellControl.GetSpell(FSelectedSpell).FCastSounds.Play(0);
          end else AoWHSSet.FAbilityControl.GetAbility(FSelectedAbility).FSFXLibrary.Play(0)
        else if FAction = caMeleeMiss then FUnitGFXResource.FSFXLibraries[2].Play(1)
        else FUnitGFXResource.FSFXLibraries[2].Play(0);
    caHit, caKilled:
      if (FActionFrame = 0) and AoWCombatMap.FPlaySounds then
        if FAction = caHit then FUnitGFXResource.FSFXLibraries[3].Play(0)
        else FUnitGFXResource.FSFXLibraries[4].Play(0);
    caRoundAttack, caRoundAttackHit:
      if (FActionFrame < 18) and AoWCombatMap.FPlaySounds and (raDir[FActionFrame] > 0) then
        if FAction = caRoundAttack then FUnitGFXResource.FSFXLibraries[2].Play(1)
        else FUnitGFXResource.FSFXLibraries[2].Play(0);
  end;
end;
procedure TTacticalCombatUnitHS.Show(XhpSurf: Integer; YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc);
var
  Sequence: TImageSequence;
  Index, X, Y, DX, DY: Integer;
  Progress: Real;
  NX, NY, FlyingOffset, Race: Integer;
  Wall, NextWall: TCityWall;
  SD: TSurfaceDesc;
begin
  try
    Assert(FDirection < FUnitGFXResource.FSequences.Count, 'Invalid Unit Index');
    HXtoHP(TMapField(Owner).Xhx, TMapField(Owner).Yhx, X, Y);
    XhpSurf := X - XhpSurf + FOffsetX;
    YhpSurf := Y - YhpSurf - 8 + FOffsetY;
    if FUnit.GetPlayer > 0 then Race := AoWHSMap.FPlayers.GetPlayers(FUnit.GetPlayer).FPlayerRace else Race := 32;
    if FUnit.GetAbilityEnabled(1) then FlyingOffset := -8 else FlyingOffset := 0;
    if FUnit.GetAbilityEnabled($24) then begin
      Wall := TCityWall(Owner.FindOwnedChild($220504));
      if Wall = nil then Wall := TCityWall(Owner.FindOwnedChild($220506));
      if FMoveStep = -1 then begin
        if (Wall <> nil) and (Wall.FHitPoints > 0) then Dec(YhpSurf, 32);
      end else begin
        CenterHNtoHX(GetXhx, GetYhx, FDirection, NX, NY);
        NextWall := TCityWall(AoWCombatMap.MapContainer.MapLevels[0].Field[NX, NY].FindOwnedChild($220504));
        if NextWall = nil then NextWall := TCityWall(AoWCombatMap.MapContainer.MapLevels[0].Field[NX, NY].FindOwnedChild($220506));
        if FMoveStep < GetMoveSteps div 2 then begin
          if (Wall <> nil) and (Wall.FHitPoints > 0) then
            if (NextWall <> nil) and (NextWall.FHitPoints > 0) then Dec(YhpSurf, 32)
            else Dec(YhpSurf, (GetMoveSteps - FMoveStep) * 32 div GetMoveSteps);
        end else if (NextWall <> nil) and (NextWall.FHitPoints > 0) then
          if (Wall <> nil) and (Wall.FHitPoints > 0) then Dec(YhpSurf, 32)
          else Dec(YhpSurf, FMoveStep * 32 div GetMoveSteps);
      end;
    end;
    case FAction of
      caMove, caBusy, caFreeStruck: begin
        if (FAction = caMove) and (FMoveStep <> -1) then begin
          HNtoHP(FDirection, DX, DY);
          Progress := FMoveStep / GetMoveSteps;
          Inc(XhpSurf, Round(DX * Progress));
          Inc(YhpSurf, Round(DY * Progress));
          Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 5];
        end else Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection - 1];
        while Sequence <> nil do begin
          Index := Sequence.GetFrameIndex(AoWHSMap.Frame, (Integer(Self) shr 2) and $FFFF);
          if Index <> -1 then Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift, YhpSurf + Sequence.dYshift + FlyingOffset, SurfaceDesc);
          Sequence := Sequence.Next;
        end;
      end;
      caMeleeHit, caMeleeMiss, caAbility, caBreathAttack: begin
        Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 11];
        if Sequence <> nil then
          while Sequence <> nil do begin
          Index := Sequence.GetUnloopedFrameIndex(FActionFrame);
            if Index <> -1 then Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift, YhpSurf + Sequence.dYshift + FlyingOffset, SurfaceDesc);
            Sequence := Sequence.Next;
          end;
      end;
      caHit: begin
        Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 17];
        if Sequence <> nil then
          while Sequence <> nil do begin
          Index := Sequence.GetUnloopedFrameIndex(FActionFrame);
            if Index <> -1 then Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift, YhpSurf + Sequence.dYshift + FlyingOffset, SurfaceDesc);
            Sequence := Sequence.Next;
          end;
      end;
      caStepUp, caStepBack: begin
        Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 5];
        if Sequence <> nil then
          while Sequence <> nil do begin
          Index := Sequence.GetFrameIndex(AoWHSMap.Frame + FActionFrame, (Integer(Self) shr 2) and $FFFF);
            if Index <> -1 then Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift, YhpSurf + Sequence.dYshift + FlyingOffset, SurfaceDesc);
            Sequence := Sequence.Next;
          end;
      end;
      caRoundAttack, caRoundAttackHit: begin
        Sequence := AoWHSSet.FImageSequences.ImageSequences[FDirection + 15];
        if Sequence <> nil then
          while Sequence <> nil do begin
            Index := Sequence.GetUnloopedFrameIndex(FActionFrame);
            if Index <> -1 then
              if Sequence.Layer = 0 then begin
                while not FUnitGFXResource.FSequences.ImageSequences[FDirection + 11].ImageLibrary.ImageExist(Index) do Dec(Index);
                FUnitGFXResource.FSequences.ImageSequences[FDirection + 11].ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift + 16,
                  YhpSurf + FlyingOffset + Sequence.dYshift + 16, SurfaceDesc);
              end else Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift + 16, YhpSurf + Sequence.dYshift + FlyingOffset + 16, SurfaceDesc);
            Sequence := Sequence.Next;
          end;
      end;
    end;
    if usEnchanted in FUnit.FUnit.FUnitStatus then
      AoWHSSet.FImageSequences.ShowLooped(70, XhpSurf + 16, YhpSurf + 18 + FlyingOffset, AoWHSMap.Frame, SurfaceDesc);
    for NX := 0 to 13 do
      if FUnit.GetAbilityEnabled(StatusAbils[NX]) then begin
        Sequence := AoWHSSet.FAbilityControl.GetAbility(StatusAbils[NX]).FImageSequences.ImageSequences[0];
        while Sequence <> nil do begin
          Index := Sequence.GetFrameIndex(AoWHSMap.Frame, (Integer(Self) shr 2) and $FFFF);
          if Index <> -1 then Sequence.ImageLibrary[Index].Show(XhpSurf + Sequence.dXshift + 15, YhpSurf + Sequence.dYshift + 10 + FlyingOffset, SurfaceDesc);
          Sequence := Sequence.Next;
        end;
      end;
    if not GetSelected or (AoWCombatMap.Frame and 6 <> 6) then begin
      if Race = 32 then
        if (FUnit.FMovePoints = 0) or (FUnit.FCombatPlayer <> AoWCombatMap.FSeatedCombatPlayer) then
          AoWHSSet.FFlagControl.FFlags[70].Show(XhpSurf - 5, YhpSurf - 12, SurfaceDesc)
        else AoWHSSet.FFlagControl.FFlags[FMoveIndicator + 69].Show(XhpSurf - 5, YhpSurf - 12, SurfaceDesc)
      else if (FUnit.FMovePoints = 0) or (FUnit.FCombatPlayer <> AoWCombatMap.FSeatedCombatPlayer) then
        AoWHSSet.FRaceResources.RaceResource[Race].FImageLibrary[70].Show(XhpSurf - 5, YhpSurf - 12, SurfaceDesc)
      else AoWHSSet.FRaceResources.RaceResource[Race].FImageLibrary[FMoveIndicator + 69].Show(XhpSurf - 5, YhpSurf - 12, SurfaceDesc);
      SD := SurfaceDesc;
      NX := FUnit.GetHitPoints * 10 div FUnit.GetHits;
      if NX = 0 then NX := 1;
      if XhpSurf - 4 + NX < SD.ClipRect.Right then SD.ClipRect.Right := XhpSurf - 4 + NX;
      AoWHSSet.FCombatImages[1].ShowClipped(XhpSurf - 4, YhpSurf - 4, SD);
    end;
  except MessageBox(0, 'Error during ShowUnit', PChar(Pointer('Error - ' + FUnit.FUnit.GetName)), 0); end;
end;

procedure TTacticalCombatUnitHS.Select;
begin
  inherited Select;
  CreateTCAbList;
  FSelectedAbility := -1;
  if AoWCombatMap.FUnitSelection.GetTCUnitHS <> Self then
    AoWCombatMap.FUnitSelection.SetTCUnitHS(Self);
  FUnitGFXResource.FSFXLibraries[0].Play(0);
  if AoWCombatMap.FSeatedCombatPlayer = FUnit.FCombatPlayer then
    AoWCombatMap.FPlayers.GetPlayers(AoWCombatMap.FSeatedCombatPlayer).FLastUnit := FUnit;
end;

procedure TTacticalCombatUnitHS.Unselect;
begin
  inherited Unselect;
  if AoWCombatMap <> nil then
    if AoWCombatMap.FUnitSelection.GetTCUnitHS = Self then
      AoWCombatMap.FUnitSelection.Unselect;
end;

function TTacticalCombatUnitHS.MeleeMoveTC(Path: TMovepath): Boolean;
var TE: TCMeleeMoveTE;
begin
  Result := False;
  if AoWHSMap.FTokenManager.PlayerReady(FUnit.GetPlayer) and (Path.Count > 1) then begin
    TE := CreateTCMeleeMoveTE(FUnit, Path);
    if TE <> nil then begin
      AoWHSMap.FTokenManager.GetTokenControl(FUnit.GetPlayer).AddEvent(TE);
      TE.Release;
      Result := True;
    end;
  end;
end;

procedure TTacticalCombatUnitHS.ShowShadow(X, Y: Integer; const SurfaceDesc: GFXE.TSurfaceDesc);
var Sequence: TImageSequence; Progress: Single; PX, PY, Index, DX, DY: Integer;
begin
  HXtoHP(TMapField(Owner).Xhx, TMapField(Owner).Yhx, PX, PY);
  X := PX - X + FOffsetX;
  if FBusy then Y := PY - Y - 8 else Y := PY - Y - 8 + FOffsetY;
  if FMoveStep <> -1 then begin
    HNtoHP(FDirection, DX, DY); Progress := FMoveStep / GetMoveSteps;
    Inc(X, Round(DX * Progress)); Inc(Y, Round(DY * Progress));
  end;
  Sequence := FUnitGFXResource.FSequences.ImageSequences[FDirection + 23];
  while Sequence <> nil do begin
    Index := Sequence.GetFrameIndex(AoWHSMap.Frame, (Integer(Self) shr 2) and $FFFF);
    if Index <> -1 then Sequence.ImageLibrary[Index].Show(X + Sequence.dXshift, Y + Sequence.dYshift, SurfaceDesc);
    Sequence := Sequence.Next;
  end;
end;

function TTacticalCombatUnitHS.SelectAbility(AbilityID: Integer): Integer;
var I, Index: Integer; Reason: string;
begin
  AoWCombatMap.FUnitSelection.DeactivateRangedPath;
  FSelectedAbility := -1;
  Result := -1; Index := -1;
  if AoWCombatMap.FCurrentCombatPlayer = AoWCombatMap.FSeatedCombatPlayer then begin
    for I := 0 to FAbilities.Count - 1 do if TTCAbility(FAbilities[I]).Ability = AbilityID then Index := I;
    if not FUnit.GetLocked and (FUnit.FMovePoints > 0) and
      (FUnit.FCombatPlayer = AoWCombatMap.FCurrentCombatPlayer) and (Index < FCombatAbilityCount) and (Index > -1) then
      if AbilityID = $34 then begin
        if FUnit.FUnit.GetMoves = FUnit.FMovePoints then begin
          AoWHSSet.FAbilityControl.GetAbility(AbilityID).ActivateCombat(FUnit.FUnit, Reason);
          FSelectedSpell := -1; FSelectedAbility := AbilityID; Result := Index;
        end;
      end else
        if AoWHSSet.FAbilityControl.GetAbility(AbilityID).GetCombatMode(FUnit.FUnit) in [cmShortRange, cmMediumRange, cmLongRange] then begin
          if FUnit.FUnit.GetMoves = FUnit.FMovePoints then begin
            if AoWHSSet.FAbilityControl.GetAbility(AbilityID).GetCombatMode(FUnit.FUnit) = cmShortRange then AoWCombatMap.FUnitSelection.FRangedPathHS.FRange := 4
            else if AoWHSSet.FAbilityControl.GetAbility(AbilityID).GetCombatMode(FUnit.FUnit) = cmMediumRange then AoWCombatMap.FUnitSelection.FRangedPathHS.FRange := 8
            else AoWCombatMap.FUnitSelection.FRangedPathHS.FRange := 12;
            AoWCombatMap.FUnitSelection.FRangedPathHS.FSelection := AoWCombatMap.FUnitSelection;
            AoWCombatMap.DynamicFixedVisibleHS.AddChild(AoWCombatMap.FUnitSelection.FRangedPathHS);
            FSelectedAbility := AbilityID; Result := Index;
          end;
        end else begin FSelectedAbility := AbilityID; Result := Index; end;
  end;
  for I := 0 to AoWCombatMap.FUnitSelection.FMoveSettingsList.GetCount - 1 do
    with AoWCombatMap.FUnitSelection.FMoveSettingsList.GetMoveSettings(I) do FPath.Clear;
  AoWCombatMap.FUnitSelection.FRangedPath.Clear;
  AoWCombatMap.FUnitSelection.UpdateMoveCursor;
  AoWCombatMap.FUnitChangedEvents.TriggerNotifyEvents(Self);
end;

function TTacticalCombatUnitHS.SelectSpell(SpellID: Integer): Integer;
var I: Integer; Info: TSpellCombatInfo;
begin
  AoWCombatMap.FUnitSelection.DeactivateRangedPath;
  FSelectedSpell := SpellID;
  AoWHSSet.FSpellControl.GetSpell(FSelectedSpell).GetCombatInfo(FUnit.FUnit, Info);
  if Info.Range <> 0 then begin
    if Info.Range = -1 then AoWCombatMap.FUnitSelection.FRangedPathHS.FRange := 100
    else AoWCombatMap.FUnitSelection.FRangedPathHS.FRange := Info.Range;
    AoWCombatMap.FUnitSelection.FRangedPathHS.FSelection := AoWCombatMap.FUnitSelection;
    AoWCombatMap.DynamicFixedVisibleHS.AddChild(AoWCombatMap.FUnitSelection.FRangedPathHS);
  end;
  Result := SpellID;
  for I := 0 to AoWCombatMap.FUnitSelection.FMoveSettingsList.GetCount - 1 do
    with AoWCombatMap.FUnitSelection.FMoveSettingsList.GetMoveSettings(I) do FPath.Clear;
  AoWCombatMap.FUnitSelection.FRangedPath.Clear;
  case SpellTypes[SpellID] of
    fxScreenNESW, fxSacredWrath, fxTremors, fxHighPrayer, fxShockWave: begin
      AbRangedTC(0, 0); Result := -1; Unselect;
    end;
  end;
  AoWCombatMap.FUnitSelection.UpdateMoveCursor;
  AoWCombatMap.FUnitChangedEvents.TriggerNotifyEvents(Self);
end;

procedure TTacticalCombatUnitHS.CreateTCAbList;
var I: Integer; Ability: TTCAbility;
begin
  for I := 0 to FAbilities.Count - 1 do TObject(FAbilities[I]).Free;
  FAbilities.Clear; FCombatAbilityCount := 0;
  for I := 1 to 169 do
    if FUnit.GetAbilityEnabled(I) then begin
      Ability := TTCAbility.Create; Ability.Ability := I;
      if (acCombatAction in AoWHSSet.FAbilityControl.GetAbility(I).GetControlType(FUnit.FUnit)) and
        (AoWHSSet.FAbilityControl.GetAbility(I).GetCombatMode(FUnit.FUnit) <> cmMelee) then begin
        FAbilities.Insert(FCombatAbilityCount, Ability); Inc(FCombatAbilityCount);
      end else FAbilities.Add(Ability);
    end;
end;

procedure TTacticalCombatUnitHS.ListAbilities(Names, Types, Sources: TStrings);
var I: Integer;
begin
  Names.Clear;
  if Types <> nil then Types.Clear;
  if Sources <> nil then Sources.Clear;
  for I := 0 to FAbilities.Count - 1 do begin
    Names.AddObject(AoWHSSet.FAbilityControl.GetAbility(TTCAbility(FAbilities[I]).Ability).GetName(FUnit.FUnit), TObject(TTCAbility(FAbilities[I]).Ability));
    if Types <> nil then Types.Add(TranslateRStr(TAbilityTypeRStr[AoWHSSet.FAbilityControl.GetAbility(TTCAbility(FAbilities[I]).Ability).GetAbilityType]));
    if Sources <> nil then Sources.Add(AoWHSSet.FAbilityControl.GetAbility(TTCAbility(FAbilities[I]).Ability).GetSourceName(FUnit.FUnit));
  end;
end;

procedure TTacticalCombatUnitHS.SetAction(Action: TTCAction);
begin
  FActionDone := False;
  case Action of
    caStepUp, caStepBack: FActionFrame := 0;
    caRoundAttack, caRoundAttackHit:
      if (FAction <> caRoundAttack) and (FAction <> caRoundAttackHit) then FActionFrame := -1;
  else FActionFrame := -1;
  end;
  FAction := Action;
end;

function TTacticalCombatUnitHS.AbTouchMoveTC(Path: TMovepath): Boolean;
var TE: TTokenEvent; Buffer: record case Integer of 0: (Info: TAbilityCombatInfo); 1: (Storage: array[0..1] of Integer) end;
begin
  Result := False;
  if AoWHSMap.FTokenManager.PlayerReady(FUnit.GetPlayer) and (Path.Count > 0) then
    if Path.Count > 1 then begin
      TE := CreateTCAbTouchMoveTE(FUnit, Path, FSelectedAbility);
      if TE <> nil then begin
        AoWHSMap.FTokenManager.GetTokenControl(FUnit.GetPlayer).AddEvent(TE);
        TE.Release;
        Result := True;
      end;
    end else begin
      AoWHSSet.FAbilityControl.GetAbility(FSelectedAbility).GetCombatInfo(FUnit.FUnit, Buffer.Info);
      if cttFriend in Buffer.Info.TargetTypes then AbRangedTC(Path[0].X, Path[0].Y);
    end;
end;
function TTacticalCombatUnitHS.AbRangedTC(X, Y: Word): Boolean;
var TE: TCAbRangedTE;
begin
  Result := False;
  if AoWHSMap.FTokenManager.PlayerReady(FUnit.GetPlayer) then begin
    TE := CreateTCAbRangedTE(FUnit, X, Y, FSelectedAbility, FSelectedSpell);
    if TE <> nil then begin
      AoWHSMap.FTokenManager.GetTokenControl(FUnit.GetPlayer).AddEvent(TE);
      TE.Release;
      Result := True;
    end;
  end;
end;
