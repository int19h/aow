function TAdjustableAbility.GetAbilityType: TAbilityType;
begin Result := FAbilityType; end;
class function TDurationAbilityData.ClassID: Integer;
begin Result := $22002; end;
function TDurationAbilityData.GetAbilityID: Integer;
begin Result := FAbilityID; end;
procedure TDurationAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FDuration, 11);
  Stream.rwWord(FAbilityID, 12);
  Stream.rwByte(FPlayerIndex, 13);
  Stream.rwInteger(FSource, 14);
end;
constructor TDurationAbility.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); end;
class function TDurationAbility.AbilityDataClass: TEObjectClass;
begin Result := TDurationAbilityData; end;
function TDurationAbility.GetTotalDuration: Integer;
begin Result := 3; end;
procedure TDurationAbility.NewDay(Owner: TAbilityOwner);
begin
  if AoWHSMap.FDay = 1 then
    TAbilityOwner(Owner).RemoveAbility(FAbilityID);
end;
procedure TDurationAbility.NewTurn(Owner: TAbilityOwner; Player: Shortint);
var Data: TDurationAbilityData;
begin
  if FDurationMode = dmDay then
  begin
    Data := TDurationAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
    begin
      if (Data.FDuration <> 0) and (Data.FPlayerIndex = Player) then
      begin
        Dec(Data.FDuration);
        if Data.FDuration = 0 then
          Owner.RemoveAbility(FAbilityID);
      end;
    end
    else
      Owner.RemoveAbility(FAbilityID);
  end;
end;
procedure TDurationAbility.NewCombatTurn(CombatObject: TCombatObject; Player: Shortint);
var Data: TDurationAbilityData;
begin
  if FDurationMode = dmCombatTurn then
  begin
    Data := TDurationAbilityData(CombatObject.GetAbilityOwner.GetAbilityData(FAbilityID));
    if Data <> nil then
    begin
      if (Data.FDuration <> 0) and (Data.FPlayerIndex = Player) then
      begin
        Dec(Data.FDuration);
        if Data.FDuration = 0 then
          CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
      end;
    end
    else
      CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
  end;
end;
procedure TDurationAbility.CombatDone(CombatObject: TCombatObject);
begin
  case FDurationMode of
    dmCombatTurn, dmEntireCombat:
      CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
  end;
end;
function TDurationAbility.GetName(Owner: TAbilityOwner): string;
begin
  if Owner <> nil then
    case FDurationMode of
      dmDay:
        begin
          Result := inherited GetName(Owner);
          if GetDuration(Owner) <> 0 then
            Result := Result + ' ' +
              Format(TranslateRStr(DurationDaysRStr),
                [IntToStr(GetDuration(Owner)), IntToStr(GetTotalDuration)]);
        end;
      dmCombatTurn:
        Result := inherited GetName(Owner) + ' ' +
          Format(TranslateRStr(DurationCombatTurnRStr),
            [IntToStr(GetDuration(Owner)), IntToStr(GetTotalDuration)]);
      dmEntireCombat:
        Result := inherited GetName(Owner) + ' ' + TranslateRStr(DurationEntireCombatRStr);
      { Original leaves the string untouched for dmNone and a nonnil owner. }
    end
  else
    Result := inherited GetName(Owner);
end;
function TDurationAbility.GetDuration(AbilityOwner: TAbilityOwner): Byte;
var Data: TDurationAbilityData;
begin
  Data := TDurationAbilityData(AbilityOwner.GetAbilityData(FAbilityID));
  if Data <> nil then
    Result := Data.FDuration
  else
    Result := 0;
end;
function TDurationAbility.Expand(Owner: TAbilityOwner): Boolean;
var Data: TDurationAbilityData;
begin
  Result := False;
  Data := TDurationAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TDurationAbilityData.Create(nil);
    Data.FAbilityID := FAbilityID;
    Data.FDuration := GetTotalDuration;
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end
  else if GetTotalDuration > Data.FDuration then
  begin
    Result := True;
    Data.FDuration := GetTotalDuration;
  end;
end;
function TDurationAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TAbilityData;
begin
  Result := True;
  Data := Owner.GetAbilityData(FAbilityID);
  if Data <> nil then
  begin
    SetAb(Owner, FAbilityID, 0);
    Owner.RemoveAbilityData(Data);
  end
  else
  begin
    SetAb(Owner, FAbilityID, 0);
    Result := False;
  end;
end;
procedure TMultiLevelAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin inherited ReadWrite(Stream); Stream.rwByte(FLevel, 10); Stream.rwWord(FLevelAbilityID, 11); end;
class function TMultiLevelAbilityData.ClassID: Integer;
begin Result := $22001; end;
function TMultiLevelAbilityData.GetAbilityID: Integer;
begin Result := FLevelAbilityID; end;
constructor TMultiLevelAbility.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FLevelCosts := TIntegerList.Create; FMaxLevel := 4; end;
destructor TMultiLevelAbility.Destroy;
begin FLevelCosts.Free; inherited Destroy; end;
function TMultiLevelAbility.GetLevel(Owner: TAbilityOwner): Integer;
var
  Data: TMultiLevelAbilityData;
begin
  if Owner <> nil then
  begin
    Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then Result := Data.FLevel else Result := 0;
  end
  else Result := 0;
end;
function TMultiLevelAbility.GetInherentLevel(Owner: TAbilityOwner): Integer;
var
  Data: TMultiLevelAbilityData;
begin
  if Owner <> nil then
  begin
    Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then Result := Data.FLevel else Result := 0;
  end
  else Result := 0;
end;
class function TMultiLevelAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TMultiLevelAbilityData;
end;
function TMultiLevelAbility.GetLevelName(Level: Integer): string;
begin Result := 'Unknown ' + IntToStr(Level); end;
function TMultiLevelAbility.GetName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner));
end;
function TMultiLevelAbility.ExpandName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner) + 1);
end;
{ Engine's private list accessor is reached through its public property. }
function LevelCost(Costs: TIntegerList; Level: Integer): Integer;
begin Result := Costs[Level]; end;
function TMultiLevelAbility.ExpandCost(Owner: TAbilityOwner): Integer;
var
  Level: Integer;
begin
  Level := GetInherentLevel(Owner);
  if Level < FMaxLevel then Result := FLevelCosts[Level + 1] else Result := 0;
end;
function TMultiLevelAbility.CanExpand(Owner: TAbilityOwner): Boolean;
begin
  Result := (Owner.GetAbilitySelectionTypes * FSelectionTypes <> []) and
    (GetInherentLevel(Owner) < FMaxLevel);
end;

























function TMultiLevelAbility.GetSkillPoints(Owner: TAbilityOwner): Integer;
var
  I, Level: Integer;
begin { Original bug: adds the current level's cost for every level. }
  Level := GetInherentLevel(Owner);
  Result := 0;
  for I := 1 to Level do Inc(Result, FLevelCosts[Level]);
end;
function TMultiLevelAbility.Expand(Owner: TAbilityOwner): Boolean;
var
  Data: TMultiLevelAbilityData;
begin
  Result := False;
  Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TMultiLevelAbilityData(AbilityDataClass.Create(nil));
    Data.FLevelAbilityID := FAbilityID;
    Data.FLevel := 1;
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end
  else if Data.FLevel <> FMaxLevel then
  begin
    Result := True;
    Inc(Data.FLevel);
  end;
end;
function TMultiLevelAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TMultiLevelAbilityData;
begin
  Result := True;
  Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
  begin
    if Data.FLevel = 1 then
    begin
      SetAb(Owner, FAbilityID, 0);
      Owner.RemoveAbilityData(Data);
    end
    else Dec(Data.FLevel);
  end
  else
  begin
    SetAb(Owner, FAbilityID, 0);
    Result := False;
  end;
end;
constructor TUnitEnchantmentAbilityData.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FEnchantmentPlayerIndex := -1; FEnchantmentDuration := -1; end;
class function TUnitEnchantmentAbilityData.ClassID: Integer;
begin Result := $202AC; end;
destructor TUnitEnchantmentAbilityData.Destroy;
var Enchantment: TUnitEnchantment;
begin
  Enchantment := FEnchantment;
  if Enchantment <> nil then
    Enchantment.Free;
  inherited Destroy;
end;
function TUnitEnchantmentAbilityData.GetAbilityID: Integer;
begin Result := FEnchantmentAbilityID; end;
procedure TUnitEnchantmentAbilityData.SetEnchantment(Enchantment: TUnitEnchantment);
var OldEnchantment: TUnitEnchantment;
begin
  OldEnchantment := FEnchantment;
  if OldEnchantment <> nil then
    OldEnchantment.Free;
  FEnchantment := Enchantment;
end;
procedure TUnitEnchantmentAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwWord(FEnchantmentAbilityID, 15);
  Stream.rwCreateEObject(FEnchantment, nil, 16);
  Stream.rwShortintEx(FEnchantmentPlayerIndex, -1, 17);
  Stream.rwShortintEx(FEnchantmentDuration, -1, 18);
end;
constructor TUnitEnchantmentAbility.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FAbilityType := atEnchantment; FSelectionTypes := []; end;
function TUnitEnchantmentAbility.GetAIUpkeepPriority(Owner: TAbstractUnit): Integer;
begin Result := 0; end;
function TUnitEnchantmentAbility.GetName(Owner: TAbilityOwner): string;
begin
  if Owner <> nil then
    case GetDurationMode of
      dmDay:
        begin
          Result := inherited GetName(Owner);
          if GetDuration(Owner) <> 0 then
            Result := Result + ' ' +
              Format(TranslateRStr(DurationDaysRStr),
                [IntToStr(GetDuration(Owner)), IntToStr(GetTotalDuration)]);
        end;
      dmCombatTurn:
        Result := inherited GetName(Owner) + ' ' +
          Format(TranslateRStr(DurationCombatTurnRStr),
            [IntToStr(GetDuration(Owner)), IntToStr(GetTotalDuration)]);
      dmEntireCombat:
        Result := inherited GetName(Owner) + ' ' + TranslateRStr(DurationEntireCombatRStr);
      else Result := inherited GetName(Owner);
    end
  else
    Result := inherited GetName(Owner);
end;
function TUnitEnchantmentAbility.GetSourceName(Owner: TAbilityOwner): string;
var
  Data: TUnitEnchantmentAbilityData;
  Source: TAbstractUnit;
begin
  if AoWHSMap <> nil then
  begin
    Data := TUnitEnchantmentAbilityData(Owner.GetAbilityData(FAbilityID));
    Source := AoWHSMap.FUnitControl.FindUnit(Data.FEnchantment.FUnitID);
    { Original also reports player zero as unknown. }
    if Data.FEnchantment.FSource <= 0 then
      Result := TranslateRStr(UnknownRStr)
    else if (Source <> nil) and (Source.FPlayer = Data.FEnchantment.FSource) then
      Result := TranslateRStr(ManaRStr)
    else
      Result := AoWHSMap.FPlayers.GetPlayers(Data.FEnchantment.FSource).FLeader.FHeroName;
  end
  else
    Result := TranslateRStr(UnknownRStr);
end;
class function TUnitEnchantmentAbility.AbilityDataClass: TEObjectClass;
begin Result := TUnitEnchantmentAbilityData; end;
function TUnitEnchantmentAbility.CreateEnchantment: TUnitEnchantment;
begin Result := TUnitEnchantment.Create(nil); end;















































































































































































function TUnitEnchantmentAbility.Expand(Owner: TAbilityOwner): Boolean;

var
  Data: TUnitEnchantmentAbilityData;
begin
  Assert(Owner is TAbstractUnit);

  Result := False;
  Data := TUnitEnchantmentAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Assert(TAbstractUnit(Owner).FUnitID > 0);
    Data := TUnitEnchantmentAbilityData.Create(nil);
    Data.FEnchantmentAbilityID := FAbilityID;
    Data.FEnchantmentDuration := GetTotalDuration;

    Data.FEnchantment := CreateEnchantment;
    Data.FEnchantment.FEnchantmentAbilityID := FAbilityID;
    Data.FEnchantment.FUnitID := TAbstractUnit(Owner).FUnitID;
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end
  else
    Data.FEnchantmentDuration := GetTotalDuration;
end;

{ The original had 350 more lines here and 350 fewer before the Asserts of Expand (their line numbers and those of AoWHSMap.PAS tell). Their layout is unknown: the routines from TStructureControl.Register on are written compactly, and the blank lines below keep the Assert line numbers identical. }













































































































































































































































































































































function TUnitEnchantmentAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TUnitEnchantmentAbilityData;
begin
  Result := True;
  Data := TUnitEnchantmentAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
  begin
    if (AoWHSMap <> nil) and (Data.FEnchantment.FSource > -1) then
      AoWHSMap.FPlayers.GetPlayers(Data.FEnchantment.FSource).FMagicControl.UnregisterEnchantment(Data.FEnchantment);
    SetAb(Owner, FAbilityID, 0);
    Owner.RemoveAbilityData(Data);
  end
  else
  begin
    SetAb(Owner, FAbilityID, 0);
    Result := False;
  end;
end;

function TUnitEnchantmentAbility.GetDurationMode: TDurationMode;
begin
  Result := dmNone;
end;

function TUnitEnchantmentAbility.GetDuration(Owner: TAbilityOwner): Byte;
var
  Data: TUnitEnchantmentAbilityData;
begin
  Data := TUnitEnchantmentAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
    Result := Data.FEnchantmentDuration
  else
    Result := 0;
end;

function TUnitEnchantmentAbility.GetTotalDuration: Shortint;
begin
  Result := -1;
end;

procedure TUnitEnchantmentAbility.NewTurn(Owner: TAbilityOwner; Player: Shortint);
var
  Data: TUnitEnchantmentAbilityData;
begin
  if GetDurationMode = dmDay then
  begin
    Data := TUnitEnchantmentAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
    begin
      if (Data.FEnchantmentDuration > 0) and (Player = Data.FEnchantmentPlayerIndex) then
      begin
        Dec(Data.FEnchantmentDuration);
        if Data.FEnchantmentDuration = 0 then
          Owner.RemoveAbility(FAbilityID);
      end;
    end
    else
      Owner.RemoveAbility(FAbilityID);
  end;
end;

procedure TUnitEnchantmentAbility.NewCombatTurn(CombatObject: TCombatObject; Player: Shortint);
var
  Data: TUnitEnchantmentAbilityData;
begin
  if GetDurationMode = dmCombatTurn then
  begin
    Data := TUnitEnchantmentAbilityData(CombatObject.GetAbilityOwner.GetAbilityData(FAbilityID));
    if Data <> nil then
    begin
      if (Data.FEnchantmentDuration > 0) and (Player = Data.FEnchantmentPlayerIndex) then
      begin
        Dec(Data.FEnchantmentDuration);
        if Data.FEnchantmentDuration = 0 then
          CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
      end;
    end
    else
      CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
  end;
end;

procedure TUnitEnchantmentAbility.CombatDone(CombatObject: TCombatObject);
begin
  case GetDurationMode of
    dmCombatTurn, dmEntireCombat:
      CombatObject.GetAbilityOwner.RemoveAbility(FAbilityID);
  end;
end;

constructor TUnitEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  { Original ignores the supplied owner. }
  inherited Create(nil);
  FSource := -1;
end;

class function TUnitEnchantment.ClassID: Integer;
begin
  Result := $2130F;
end;

procedure TUnitEnchantment.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FEnchantmentAbilityID, 20);
  Stream.rwInteger(FUnitID, 21);
end;

function TUnitEnchantment.GetName: string;
var
  Source: TAbstractUnit;
begin
  if AoWHSMap <> nil then
  begin
    Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
    if Source <> nil then
      Result := AoWHSSet.FAbilityControl.GetAbility(FEnchantmentAbilityID).GetName(Source)
    else
      Result := AoWHSSet.FAbilityControl.GetAbility(FEnchantmentAbilityID).GetName(nil);
  end
  else
    Result := AoWHSSet.FAbilityControl.GetAbility(FEnchantmentAbilityID).GetName(nil);
end;

function TUnitEnchantment.GetAIUpkeepPriority: Integer;
var
  Source: TAbstractUnit;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
  if Source <> nil then
    Result := TUnitEnchantmentAbility(AoWHSSet.FAbilityControl.GetAbility(FEnchantmentAbilityID)).GetAIUpkeepPriority(Source)
  else
    Result := 0;
end;

function TUnitEnchantment.GetBinding: string;
var
  Source: TAbstractUnit;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
  if Source <> nil then
    Result := Source.GetName
  else
    Result := '';
end;

procedure TUnitEnchantment.Select;
var
  Xhx, Yhx, Lhx: Shortint;
  ArmyHS: TArmyHS;
begin
  GetLocation(Xhx, Yhx, Lhx);
  if Xhx <> -1 then
    if AoWHSMap.Visible(Xhx, Yhx, Lhx, 0) then
    begin
      ArmyHS := TAoWMapField(AoWHSMap.MapContainer.GetField(Xhx, Yhx, Lhx)).GetArmyHS;
      if ArmyHS <> nil then
        AoWHSMap.Select(ArmyHS, True);
    end
    else
      AoWHSMap.ShowMessage(Format(TranslateRStr(XIsOutOfSightRStr), [GetBinding]));
end;

procedure TUnitEnchantment.GetLocation(var X, Y, L: Shortint);
var
  Source: TAbstractUnit;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
  if Source <> nil then
    Source.GetLocation(X, Y, L)
  else
  begin
    X := -1;
    Y := -1;
    L := -1;
  end;
end;

function TUnitEnchantment.Dispel: Boolean;
var
  Source: TAbstractUnit;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
  if Source <> nil then
    Result := Source.RemoveAbility(FEnchantmentAbilityID)
  else
    Result := False;
end;

constructor TCosmeticSurgeryEnchantment.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
end;

class function TCosmeticSurgeryEnchantment.ClassID: Integer;
begin
  Result := $2131C;
end;

procedure TCosmeticSurgeryEnchantment.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FFaceIndex, 25);
end;

function TCosmeticSurgeryEnchantment.GetName: string;
var
  Source: TAbstractUnit;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FUnitID);
  { Original supplies an argument to the unformatted 'Cosmagic Surgery' text. }
  Result := Format(TranslateRStr(CosmeticSurgeryRStr), [Source.GetName]);
end;

constructor TCosmeticSurgeryAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityName := TranslateRStr(CosmeticSurgeryRStr);
  FAbilityID := 126;
end;

function TCosmeticSurgeryAbility.CreateEnchantment: TUnitEnchantment;
begin
  Result := TCosmeticSurgeryEnchantment.Create(nil);
end;

constructor TEnhancementAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityType := atEnhancement;
  FSelectionTypes := [astUnit];
end;

function CreateEnhancementAbility(ID: Integer; const Name: string; SelectionTypes: TAbilitySelectionTypes): TEnhancementAbility;
var Ability: TEnhancementAbility;
begin
  Ability := TEnhancementAbility.Create(nil);
  Ability.FAbilityID := ID;
  Ability.FAbilityName := Name;
  Ability.FSelectionTypes := SelectionTypes;
  Result := Ability;
end;

constructor TTransportAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := [astUnit];
  FMaxLevel := 7;
  FAbilityID := 50;
end;

function TTransportAbility.GetLevelName(Level: Integer): string;
begin
  Result := Format(TranslateRStr(TransportXUnitsRStr), [IntToStr(Level)]);
end;

class function TLeadershipAbilityData.ClassID: Integer;
begin
  Result := $202CE;
end;

procedure TLeadershipAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FExternalLevel, 25);
  if not (smTextOnly in Stream.StorageMode) then
    Stream.rwString(FExternalSource, 26);
end;

constructor TLeadershipAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FMaxLevel := 1;
  FAbilityID := 46;
  FLevelCosts[1] := 10;
end;

class function TLeadershipAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TLeadershipAbilityData;
end;

function TLeadershipAbility.GetLevel(Owner: TAbilityOwner): Integer;
var
  Data: TLeadershipAbilityData;
begin
  if Owner <> nil then
  begin
    Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
    begin
      if Data.FExternalLevel > Data.FLevel then
        Result := Data.FExternalLevel
      else
        Result := Data.FLevel;
    end
    else
    begin
      Result := 0;
      Exit;
    end;
  end
  else
    Result := 0;
end;

function TLeadershipAbility.GetAttack(Owner: TAbilityOwner): Shortint;
var
  Level: Integer;
begin
  Level := GetLevel(Owner);
  if Level <> 0 then
    Result := LeadershipAttackProgression[Level]
  else
    Result := 0;
end;

function TLeadershipAbility.GetDefense(Owner: TAbilityOwner): Shortint;
var
  Level: Integer;
begin
  Level := GetLevel(Owner);
  if Level <> 0 then
    Result := LeadershipDefenseProgression[Level]
  else
    Result := 0;
end;

procedure TLeadershipAbility.SetExternalSource(Owner: TAbilityOwner; Level: Byte; SourceName: string);
var
  Data: TLeadershipAbilityData;
begin
  Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    SetAb(Owner, FAbilityID, 1);
    Data := TLeadershipAbilityData.Create(nil);
    Data.FLevelAbilityID := FAbilityID;
    Data.FLevel := 0;
    Owner.AddAbilityData(Data);
  end;
  { Original compares with the inherent level, even if an external level is higher. }
  if Data.FLevel < Level then
  begin
    Data.FExternalSource := SourceName;
    Data.FExternalLevel := Level;
  end;
  if Owner is TAbstractUnit then
    Owner.Changed;
end;

procedure TLeadershipAbility.ResetExternalSource(Owner: TAbilityOwner);
var
  Data: TLeadershipAbilityData;
begin
  Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
    if Data.FLevel <> 0 then
    begin
      Data.FExternalSource := '';
      Data.FExternalLevel := 0;
    end
    else
    begin
      SetAb(Owner, FAbilityID, 0);
      Owner.RemoveAbilityData(Data);
    end;
  if Owner is TAbstractUnit then
    Owner.Changed;
end;

function TLeadershipAbility.GetSourceName(Owner: TAbilityOwner): string;
var
  Data: TLeadershipAbilityData;
begin
  Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
  if (Data <> nil) and (Data.FExternalLevel > Data.FLevel) then
    Result := Data.FExternalSource
  else
    Result := Owner.GetOwnerName;
end;

function TLeadershipAbility.GetInherent(Owner: TAbilityOwner): Boolean;
var
  Data: TLeadershipAbilityData;
begin
  Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
  Result := (Data <> nil) and (Data.FLevel > 0);
end;

function TLeadershipAbility.CanExpand(Owner: TAbilityOwner): Boolean;
var
  Data: TLeadershipAbilityData;
begin
  Data := TLeadershipAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
    Result := Data.FLevel < FMaxLevel
  else
    Result := True;
end;

function TLeadershipAbility.GetLevelName(Level: Integer): string;
begin
  Result := TranslateRStr(LeadershipRStr);
end;

function MeleeDamageTypes(Source: TCombatObject): TDamageTypes;
begin
  if Source is TCombatUnit then
    Result := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(TCombatUnit(Source).FUnit)
  else Result := [];
end;

{ Anonymous unit-strike damage helper at $55766468. }
function UnitStrikeDV(Source, Target: TAbstractUnit): Integer;
begin
  TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).FMeleeRound.CalculateFreeUnitSwing(Source, Target);
  Result := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).FMeleeRound.GetAttackerDV;
end;

function StrikeDV(Source, Target: TCombatObject): Integer;
var Attack, Damage: Shortint; Types: TDamageTypes;
begin
  if Source.GetAbilityEnabled(21) then
  begin
    Attack := Source.GetAttack; Damage := Source.GetDamage; Types := MeleeDamageTypes(Source);
    if (Source.GetAbilityEnabled(146) or Source.GetAbilityEnabled(160)) and (Target.GetAlignment in [alEvil, alPureEvil]) then
    begin Inc(Attack, 2); Inc(Damage, 2); end;
    if (Source.GetAbilityEnabled(147) or Source.GetAbilityEnabled(161)) and (Target.GetAlignment in [alPureGood, alGood]) then
    begin Inc(Attack, 2); Inc(Damage, 2); end;
    if Source.GetAbilityEnabled(112) and Target.GetAbilityEnabled(63) then
    begin Inc(Attack, 3); Inc(Damage, 3); end;
    Result := StatisticsToLimitedDV(Attack, Damage, Types, Target.GetHitPoints, Target.GetDefense, Target.GetResistance, Target.GetImmunityTypes, Target.GetProtectionTypes);
  end
  else Result := 0;
end;

function CreateStrikeCA(Source, Target: TCombatObject; Defensive: Boolean): TStrikeCA;
var Attack: Shortint; Types: TDamageTypes; Damage: Shortint;
begin
  if Source.GetAbilityEnabled(21) then
  begin
    Attack := Source.GetAttack; Damage := Source.GetDamage; Types := MeleeDamageTypes(Source);
    if (Source.GetAbilityEnabled(146) or Source.GetAbilityEnabled(160)) and (Target.GetAlignment in [alEvil, alPureEvil]) then
    begin Inc(Attack, 2); Inc(Damage, 2); end;
    if (Source.GetAbilityEnabled(147) or Source.GetAbilityEnabled(161)) and (Target.GetAlignment in [alPureGood, alGood]) then
    begin Inc(Attack, 2); Inc(Damage, 2); end;
    if Source.GetAbilityEnabled(112) and Target.GetAbilityEnabled(63) then
    begin Inc(Attack, 3); Inc(Damage, 3); end;
    Result := TStrikeCA.Create(nil);
    Result.Generate(Source, Target, Attack, Damage, Types);
    Result.SetDefensive(Defensive);
  end
  else Result := nil;
end;

class function TStrikeCA.ClassID: Integer;
begin
  Result := $202AA;
end;

procedure TStrikeCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FStrikeMode, 1, 20);
end;

procedure TStrikeCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatObject;
  Data: TUnitEnchantmentAbilityData;
begin
  Source := Combat.FCombatData.FindID(FSourceID);
  Target := Combat.FCombatData.FindID(FTargetID);
  FDamageDone := Source.DoDamage(Target, FDamage);
  if FEffects.Value <> [] then
    Target.ExecuteDamageEffects(FEffects.Value);
  if (FDamageDone <> 0) and (smLifeStealing in FStrikeMode) and
    (Target is TCombatUnit) and (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) then
      Source.SetHitPoints(Source.GetHitPoints + 1);
  if (smCausedFear in FStrikeMode) and (Target is TCombatUnit) then
    AoWHSSet.FAbilityControl.GetAbility(108).Expand(TCombatUnit(Target).FUnit);
  if (smEntangled in FStrikeMode) and (Target is TCombatUnit) then
  begin
    AoWHSSet.FAbilityControl.GetAbility(94).Expand(TCombatUnit(Target).FUnit);
    Data := TUnitEnchantmentAbilityData(TCombatUnit(Target).FUnit.GetAbilityData(94));
    if Data <> nil then
      Data.FEnchantmentPlayerIndex := Source.FCombatPlayer;
  end;
end;

function TStrikeCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 1 then
    if FDamage = 0 then
      Viewer.FCombat.FCombatData.FindID(FSourceID).PlaySFX(1)
    else
      Viewer.FCombat.FCombatData.FindID(FSourceID).PlaySFX(0);
  Result := inherited Play(Viewer);
end;

procedure TStrikeCA.Generate(Source, Target: TCombatObject; Attack, Damage: Shortint; DamageTypes: TDamageTypes);
begin
  inherited Generate(Source, Target, Attack, Damage, DamageTypes);
  if FDamage <> 0 then
  begin
    if Source.GetAbilityEnabled(51) and not Target.GetAbilityEnabled(67) and
      HitRole(3 - Target.GetResistance) then
        FStrikeMode := FStrikeMode + [smCausedFear];
    if Source.GetAbilityEnabled(119) and HitRole(7 - Target.GetResistance) then
      FStrikeMode := FStrikeMode + [smEntangled];
  end;
end;

constructor TStrikeAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := [astUnit, astAttackItem];
  FAbilityType := atCombat;
  FAbilityID := 21;
  FAbilityName := TranslateRStr(StrikeRStr);
  FMeleeRound := TMeleeRound.Create;
end;

destructor TStrikeAbility.Destroy;
begin
  FMeleeRound.Free;
  inherited Destroy;
end;

function TStrikeAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin
  Result := [];
end;

function TStrikeAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  I: Integer; AbilitySet: ^TAoWHSSet;
begin
  AbilitySet := @AoWHSSet; if Owner.GetAbEnabled(21) then
  begin
    inherited Remove(Owner);
    for I := Owner.GetAbCount - 1 downto 0 do
      if Owner.GetAbEnabled(I) then
        if AbilitySet^.FAbilityControl.GetAbility(I) is TStrikeEnhancementAbility then
          while AbilitySet^.FAbilityControl.GetAbility(I).Remove(Owner) do;
    Result := True;
  end
  else
    Result := False;
end;

function TStrikeAbility.CanExecuteMelee(Source, Target: TCombatObject): Boolean;
var
  CanAttack: Boolean;
begin
  if Source.GetSide = csDefender then
  begin
    if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) then
      Result := wcWallPassing in Target.WallCombatFeatures
    else
      Result := True;
  end
  else
    if Target.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
      not (wcWallPassing in Source.WallCombatFeatures) then
        Result := False
    else
      Result := True;
  Result := Result and (not Target.GetAbilityEnabled(1) or Source.GetAbilityEnabled(1));
end;
{ Anonymous arithmetic helper at 55726100. }
function OffensiveStrength(Attack, Damage, Repeats: Integer): Integer;
begin
  if Damage > 10 then Damage := 10;
  Result := Attack * Damage * Repeats div 2;
end;

procedure TStrikeAbility.GetOffensiveStrength(AOwner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
var
  Attack, Damage, Repeats: Integer;
begin
  if AOwner <> nil then
  begin
    Repeats := 2;
    with TAbstractUnit(AOwner) do
    begin
      Attack := GetAttack;
      Damage := GetDamage;
      if GetAbilityEnabled(115) then Inc(Repeats);
      Strength := LimitedDamage(Attack, Damage, Repeats);
      Types := GetDamageTypes(TAbstractUnit(AOwner));
    end;
  end
  else
  begin
    Strength := 0;
    Types := [];
  end;
end;

function TStrikeAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  if not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1) then
  begin
    FMeleeRound.CalculateUnit(Attacker, Defender);
    Result := FMeleeRound.GetAttackerDV;
  end
  else
    Result := 0;
end;

procedure TStrikeAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) then
  begin
    FMeleeRound.CalculateUnit(Attacker, Defender);
    DamageValues.SourceDamage := FMeleeRound.GetAttackerDV;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := FMeleeRound.GetDefenderDV;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := FMeleeRound.FAttackerDamageTypes - Defender.GetImmunityTypes;
  end
  else
  begin
    { Original leaves the cost fields untouched on this path. }
    DamageValues.SourceDamage := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TStrikeAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) then
  begin
    FMeleeRound.Calculate(Attacker, Defender);
    DamageValues.SourceDamage := FMeleeRound.GetAttackerDV;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := FMeleeRound.GetDefenderDV;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := FMeleeRound.FAttackerDamageTypes - Defender.GetImmunityTypes;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

function TStrikeAbility.GetCombatMode(Owner: TAbilityOwner): TCombatMode;
begin
  Result := cmMelee;
end;

function TStrikeAbility.GetDamageTypes(Owner: TAbilityOwner): TDamageTypes;
begin
  if (Owner is TAbstractUnit) and TAbstractUnit(Owner).GetAbilityEnabled(21) then
  begin
    Result := [dtPhysical];
    with TAbstractUnit(Owner) do
    begin
      if GetAbilityEnabled(14) or GetAbilityEnabled(163) then Result := Result + [dtFire];
      if GetAbilityEnabled(15) then Result := Result + [dtCold];
      if GetAbilityEnabled(16) then Result := Result + [dtLightning];
      if GetAbilityEnabled(17) then Result := Result + [dtPoison];
    end;
    with TAbstractUnit(Owner) do
    begin
      if GetAbilityEnabled(18) or GetAbilityEnabled(169) then Result := Result + [dtDeath];
      if GetAbilityEnabled(19) then Result := Result + [dtHoly];
    end;
    with TAbstractUnit(Owner) do
      if GetAbilityEnabled(20) or GetAbilityEnabled(154) then Result := Result + [dtMagic];
  end
  else
    Result := [];
end;

procedure TStrikeAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin
  if Owner is TAbstractUnit then
  begin
    with TAbstractUnit(Owner) do
    begin
      Info.Attack := GetAttack;
      Info.Damage := GetDamage;
    end;
    Info.DamageTypes := GetDamageTypes(Owner);
    Info.RepeatCount := 2;
  end
  else
  begin
    Info.Attack := -1;
    Info.Damage := -1;
    Info.DamageTypes := [dtPhysical];
    Info.RepeatCount := 2;
  end;
end;

function TStrikeAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Round: TMeleeRound;
  I: Integer;
  Stop: Boolean;
  Target: TCombatObject;
  Action: TCombatAction; MoveCA: TMoveWallCA;
  Strike: TMeleeStrike;
begin
  Target := Command.FTarget;
  Round := TMeleeRound.Create;
  Round.Calculate(Source, Target);
  Stop := False;
  I := 0;
  if Source is TFastCombatUnit then
  begin
    TFastCombatUnit(Source).FState := TFastCombatUnit(Source).FState + [fsVulnerable];
    if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
      not (wcWallPassing in Target.WallCombatFeatures) then
    begin
      MoveCA := TMoveWallCA.Create(nil);
      with MoveCA do FCombatObjectID := Source.FID;
      with MoveCA do FInsideWall := 0;
      Source.FCombat.ExecuteCombatAction(MoveCA);
      MoveCA.Release;
    end;
  end;
  while (I < Round.FCount) and not Stop do
  begin
    Action := Round.CreateStrikeCA(I);
    if Action <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Action);
      Round.GetMeleeStrike(I, Strike);
      case Strike.Side of
        csAttacker: Stop := not Target.GetEnabled;
        csDefender: Stop := not Source.GetEnabled;
      end;
      Action.Release;
    end;
    Inc(I);
  end;
  Result := Round.FCount <> 0;
  Round.Free;
end;

procedure TStrikeAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Target: TCombatObject;
  Command: TFastCombatCommand;
  Values: TAbilityDamageValues;
begin
  for I := 0 to Commands.FTargetSide.GetCount - 1 do
  begin
    Target := Commands.FTargetSide.GetObjects(I);
    if Target.GetEnabled and fcValidRoundDistance(Commands.FSource, Target) and
      CanExecuteMelee(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, wsNone, Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Target;
        Command.FSourceDV := Values.SourceDamage;
        Command.FTargetDV := Values.TargetDamage;
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, Values.TargetDamage, Commands.FSource, Target);
        { Both original branches assign the same move cost. }
        if Values.TargetDamage = 0 then Command.FMoveCost := 2
        else Command.FMoveCost := 2;
        Commands.Add(Command);
      end;
    end;
  end;
end;

constructor TStrikeEnhancementAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityType := atEnhancement;
end;

function TStrikeEnhancementAbility.CanExpand(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited CanExpand(Owner);
  Result := Result and (Owner.GetAbSet(21) or (Owner is TItem));
end;

function CreateStrikeEnhancement(ID: Integer; const Name: string; Selection: TAbilitySelectionTypes): TStrikeEnhancementAbility; var Ability: TStrikeEnhancementAbility; begin Ability := TStrikeEnhancementAbility.Create(nil); Ability.FSelectionTypes := Selection; Ability.FAbilityID := ID; Ability.FAbilityName := Name; Result := Ability; end;
procedure RegisterTouches(Control: TAbilityControl); begin { Original strike registration at 557672B4. } Control.RegisterAbility(TStrikeAbility.Create(nil)); Control.RegisterAbility(CreateStrikeEnhancement(118, TranslateRStr(LifeStealingRStr), [astUnit,astAttackItem,astEditor])); Control.RegisterAbility(CreateStrikeEnhancement(111, TranslateRStr(ChargeRStr), [astUnit,astEditor])); Control.RegisterAbility(CreateStrikeEnhancement(112, TranslateRStr(DragonSlayingRStr), [astUnit,astAttackItem,astEditor])); Control.RegisterAbility(CreateStrikeEnhancement(113, TranslateRStr(ParryRStr), [astUnit,astEditor])); Control.RegisterAbility(CreateStrikeEnhancement(115, TranslateRStr(ExtraStrikeRStr), [astUnit,astAttackItem,astEditor])); Control.RegisterAbility(CreateStrikeEnhancement(116, TranslateRStr(FirstStrikeRStr), [astUnit,astAttackItem,astEditor]));
  Control.RegisterAbility(CreateStrikeEnhancement(119, TranslateRStr(EntangleStrikeRStr), [astUnit])); Control.RegisterAbility(CreateStrikeEnhancement(14, TranslateRStr(FireStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(15, TranslateRStr(ColdStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(16, TranslateRStr(LightningStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(17, TranslateRStr(PoisonStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(18, TranslateRStr(DeathStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(19, TranslateRStr(HolyStrikeRStr), [astUnit,astAttackItem])); Control.RegisterAbility(CreateStrikeEnhancement(20, TranslateRStr(MagicStrikeRStr), [astUnit,astAttackItem])); end;
procedure UnregisterTouchAbilities(Control:TAbilityControl);begin with Control do begin UnregisterAbilityID(21);UnregisterAbilityID(118);UnregisterAbilityID(111);UnregisterAbilityID(112);UnregisterAbilityID(113);UnregisterAbilityID(115);UnregisterAbilityID(116);UnregisterAbilityID(119);UnregisterAbilityID(14);UnregisterAbilityID(15);UnregisterAbilityID(16);UnregisterAbilityID(17);UnregisterAbilityID(18);UnregisterAbilityID(19);UnregisterAbilityID(20);end;end; { $55767600 }
constructor TMeleeRound.Create;
begin
  inherited Create;
end;

destructor TMeleeRound.Destroy;
begin
  SetCapacity(0);
  inherited Destroy;
end;

procedure TMeleeRound.SetCapacity(NewCapacity: Integer);
begin
  FCapacity := NewCapacity;
  if FCapacity < FCount then FCount := FCapacity;
  ReallocMem(FStrikes, NewCapacity * SizeOf(TMeleeStrike));
end;

procedure TMeleeRound.SetCount(NewCount: Integer);
begin
  if NewCount > FCapacity then SetCapacity(NewCount);
  if NewCount > FCount then
    FillChar(FStrikes^[FCount], (NewCount - FCount) * SizeOf(TMeleeStrike), 0);
  FCount := NewCount;
end;

procedure TMeleeRound.GetMeleeStrike(Index: Integer; var Strike: TMeleeStrike);
begin
  Strike := FStrikes^[Index];
end;

procedure TMeleeRound.Reset;
begin
  SetCount(0);
  FAttacker := nil;
  FDefender := nil;
  FAttackerUnit := nil;
  FDefenderUnit := nil;
  FAttackerDV := -1;
  FDefenderDV := -1;
  FAttackerStrikes := 0;
  FDefenderStrikes := 0;
end;

procedure TMeleeRound.CalculateUnitStrikes(FirstSide: TCombatSideIndex);
var
  I, AttackerCount, DefenderCount: Integer;
  Side: TCombatSideIndex;
  Strike: ^TMeleeStrike;
  Source, Target: TAbstractUnit;
begin
  Side := FirstSide;
  AttackerCount := 0;
  DefenderCount := 0;
  SetCount(FAttackerStrikes + FDefenderStrikes);
  for I := 0 to FCount - 1 do
  begin
    if Side = csAttacker then
    begin
      Source := FAttackerUnit;
      Target := FDefenderUnit;
    end
    else
    begin
      Source := FDefenderUnit;
      Target := FAttackerUnit;
    end;
    Strike := @FStrikes^[I];
    Strike^.Side := Side;
    if (I = 0) or ((I = 1) and (Side <> FirstSide)) then
    begin
      if (Side = csAttacker) and (I = 0) and Source.GetAbilityEnabled(111) then
        Inc(Strike^.DamageBonus, 2);
      if Target.GetAbilityEnabled(113) then
        Dec(Strike^.AttackBonus, 2);
    end;
    if (Source.GetAbilityEnabled(146) or Source.GetAbilityEnabled(160)) and
      (Target.GetAlignment in [alEvil, alPureEvil]) then
    begin
        Inc(Strike^.DamageBonus, 2);
        Inc(Strike^.AttackBonus, 2);
    end;
    if (Source.GetAbilityEnabled(147) or Source.GetAbilityEnabled(161)) and
      (Target.GetAlignment in [alPureGood, alGood]) then
    begin
        Inc(Strike^.DamageBonus, 2);
        Inc(Strike^.AttackBonus, 2);
    end;
    if Source.GetAbilityEnabled(112) and Target.GetAbilityEnabled(63) then
    begin
      Inc(Strike^.AttackBonus, 3);
      Inc(Strike^.DamageBonus, 3);
    end;
    { Original uses the attacker's damage types for both sides. }
    Strike^.DamageValue := StatisticsToDV(Source.GetAttack + Strike^.AttackBonus,
      Source.GetDamage + Strike^.DamageBonus, FAttackerDamageTypes,
      Target.GetDefense, Target.GetResistance, Target.GetImmunityTypes,
      Target.GetProtectionTypes);
    case Side of
      csAttacker:
        begin
          Inc(AttackerCount);
          if FDefenderStrikes <> DefenderCount then Side := csDefender;
        end;
      csDefender:
        begin
          Inc(DefenderCount);
          if FAttackerStrikes <> AttackerCount then Side := csAttacker;
        end;
    end;
  end;
end;

procedure TMeleeRound.CalculateFreeUnitSwing(Attacker, Defender: TAbstractUnit);
begin
  Reset;
  FAttackerUnit := Attacker;
  FDefenderUnit := Defender;
  FAttackerDamageTypes := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Attacker);
  FDefenderDamageTypes := [];
  if FAttackerDamageTypes <> [] then
  begin
    FAttackerStrikes := 1;
    CalculateUnitStrikes(csAttacker);
  end;
end;

procedure TMeleeRound.CalculateUnit(Attacker, Defender: TAbstractUnit);
var
  Side: TCombatSideIndex;
begin
  Reset;
  FAttackerUnit := Attacker;
  FDefenderUnit := Defender;
  FAttackerDamageTypes := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Attacker);
  if FAttackerDamageTypes <> [] then
  begin
    FAttackerStrikes := 2;
    if FAttackerUnit.GetAbilityEnabled(115) then Inc(FAttackerStrikes);
  end
  else
    FAttackerStrikes := 0;
  FDefenderDamageTypes := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Defender);
  if FDefenderDamageTypes <> [] then
    FDefenderStrikes := 2
  else
    FDefenderStrikes := 0;
  if FDefenderUnit.GetAbilityEnabled(116) and
    not FAttackerUnit.GetAbilityEnabled(116) and (FDefenderStrikes <> 0) then
    Side := csDefender
  else
    Side := csAttacker;
  CalculateUnitStrikes(Side);
end;

procedure TMeleeRound.CalculateStrikes(FirstSide: TCombatSideIndex);
var
  I, AttackerCount, DefenderCount: Integer;
  Side: TCombatSideIndex;
  Strike: ^TMeleeStrike;
  Source, Target: TCombatObject;
begin
  Side := FirstSide;
  AttackerCount := 0;
  DefenderCount := 0;
  SetCount(FAttackerStrikes + FDefenderStrikes);
  for I := 0 to FCount - 1 do
  begin
    if Side = csAttacker then
    begin
      Source := FAttacker;
      Target := FDefender;
    end
    else
    begin
      Source := FDefender;
      Target := FAttacker;
    end;
    Strike := @FStrikes^[I];
    Strike^.Side := Side;
    if (I = 0) or ((I = 1) and (Side <> FirstSide)) then
    begin
      if (Side = csAttacker) and (I = 0) and Source.GetAbilityEnabled(111) then
        Inc(Strike^.DamageBonus, 2);
      if Target.GetAbilityEnabled(113) then
        Dec(Strike^.AttackBonus, 2);
    end;
    if (Source.GetAbilityEnabled(146) or Source.GetAbilityEnabled(160)) and
      (Target.GetAlignment in [alEvil, alPureEvil]) then
    begin
        Inc(Strike^.AttackBonus, 2);
        Inc(Strike^.DamageBonus, 2);
    end;
    if (Source.GetAbilityEnabled(147) or Source.GetAbilityEnabled(161)) and
      (Target.GetAlignment in [alPureGood, alGood]) then
    begin
        Inc(Strike^.AttackBonus, 2);
        Inc(Strike^.DamageBonus, 2);
    end;
    if Source.GetAbilityEnabled(112) and Target.GetAbilityEnabled(63) then
    begin
      Inc(Strike^.AttackBonus, 3);
      Inc(Strike^.DamageBonus, 3);
    end;
    { Original uses the attacker's damage types for both sides. }
    Strike^.DamageValue := StatisticsToDV(Source.GetAttack + Strike^.AttackBonus,
      Source.GetDamage + Strike^.DamageBonus, FAttackerDamageTypes,
      Target.GetDefense, Target.GetResistance, Target.GetImmunityTypes,
      Target.GetProtectionTypes);
    case Side of
      csAttacker:
        begin
          Inc(AttackerCount);
          if FDefenderStrikes <> DefenderCount then Side := csDefender;
        end;
      csDefender:
        begin
          Inc(DefenderCount);
          if FAttackerStrikes <> AttackerCount then Side := csAttacker;
        end;
    end;
  end;
end;

procedure TMeleeRound.Calculate(Attacker, Defender: TCombatObject);
var
  Side: TCombatSideIndex;
begin
  Reset;
  FAttacker := Attacker;
  FDefender := Defender;
  FAttackerDamageTypes := MeleeDamageTypes(Attacker);
  if (FAttackerDamageTypes <> []) and not Attacker.GetLocked then
  begin
    FAttackerStrikes := 2;
    if FAttacker.GetAbilityEnabled(115) then Inc(FAttackerStrikes);
  end
  else
    FAttackerStrikes := 0;
  FDefenderDamageTypes := MeleeDamageTypes(Defender);
  if (FDefenderDamageTypes <> []) and not Defender.GetLocked then
    FDefenderStrikes := 2
  else
    FDefenderStrikes := 0;
  if Defender.GetAbilityEnabled(116) and
    not Attacker.GetAbilityEnabled(116) and (FDefenderStrikes <> 0) then
    Side := csDefender
  else
    Side := csAttacker;
  CalculateStrikes(Side);
end;

procedure TMeleeRound.CalculateSingleSide(Attacker, Defender: TCombatObject);
begin
  Reset;
  FAttacker := Attacker;
  FDefender := Defender;
  FAttackerDamageTypes := MeleeDamageTypes(Attacker);
  FDefenderDamageTypes := [];
  if (FAttackerDamageTypes <> []) and not FAttacker.GetLocked then
  begin
    FAttackerStrikes := 2;
    if FAttacker.GetAbilityEnabled(115) then Inc(FAttackerStrikes);
  end;
  CalculateStrikes(csAttacker);
end;

function TMeleeRound.CreateStrikeCA(Index: Integer): TStrikeCA;
var
  Strike: ^TMeleeStrike;
begin
  Result := nil;
  if Index < FCount then
  begin
    Strike := @FStrikes^[Index];
    case Strike^.Side of
      csAttacker:
        if not FAttacker.GetLocked then
        begin
          Result := TStrikeCA.Create(nil);
          Result.Generate(FAttacker, FDefender,
            FAttacker.GetAttack + Strike^.AttackBonus,
            FAttacker.GetDamage + Strike^.DamageBonus, FAttackerDamageTypes);
          if FAttacker.GetAbilityEnabled(118) then
            Result.FStrikeMode := Result.FStrikeMode + [smLifeStealing];
        end;
      csDefender:
        if not FDefender.GetLocked then
        begin
          Result := TStrikeCA.Create(nil);
          Result.SetDefensive(True);
          Result.Generate(FDefender, FAttacker,
            FDefender.GetAttack + Strike^.AttackBonus,
            FDefender.GetDamage + Strike^.DamageBonus, FDefenderDamageTypes);
        end;
    end;
  end;
end;

procedure TMeleeRound.CalculateDV;
var
  I, LifeStealingDV: Integer;
  LifeStealing: Boolean;
  Source: TCombatObject;
begin
  FAttackerDV := 0;
  FDefenderDV := 0;
  I := 0;
  LifeStealingDV := 0;
  Source := FAttacker;
  if Source <> nil then
  begin
    LifeStealing := Source.GetAbilityEnabled(118);
    if LifeStealing and (FDefender is TCombatUnit) and
      (TCombatUnit(FDefender).FUnit.GetUnitType = utMachine) then
      LifeStealing := False;
  end
  else
  begin
    LifeStealing := FAttackerUnit.GetAbilityEnabled(118);
    if LifeStealing and (FDefenderUnit.GetUnitType = utMachine) then
      LifeStealing := False;
  end;
  while I <> FCount do
  begin
    if FStrikes^[I].Side = csAttacker then
    begin
      Inc(FAttackerDV, FStrikes^[I].DamageValue);
      if FStrikes^[I].DamageValue > 100 then
        Inc(LifeStealingDV, 100)
      else
        Inc(LifeStealingDV, FStrikes^[I].DamageValue);
    end
    else
      Inc(FDefenderDV, FStrikes^[I].DamageValue);
    Inc(I);
  end;
  if LifeStealing and (FDefenderDV > 0) then
  begin
    Dec(FDefenderDV, LifeStealingDV);
    if FDefenderDV <= 0 then FDefenderDV := 1;
  end;
end;

function TMeleeRound.GetAttackerDV: Integer;
begin
  if FAttackerDV = -1 then CalculateDV;
  Result := FAttackerDV;
end;

function TMeleeRound.GetDefenderDV: Integer;
begin
  if FDefenderDV = -1 then CalculateDV;
  Result := FDefenderDV;
end;

constructor TTouchAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := FSelectionTypes + [astUseItem];
  FAbilityType := atCombat;
end;

function TTouchAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin
  Result := [acCombatAction];
end;

function TTouchAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := -10;
end;

procedure TTouchAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
var
  Level: Integer;
begin
  Level := GetLevel(Owner);
  Info.Attack := GetTouchAttack(Level);
  if Info.Attack < 0 then Info.Attack := 0;
  Info.Damage := -1;
  Info.DamageTypes := [];
  Info.RepeatCount := 1;
  Info.TargetTypes := [cttEnemy];
end;


function TTouchAbility.GetCombatMode(Owner: TAbilityOwner): TCombatMode;
begin
  Result := cmTouch;
end;
function TTouchAbility.TouchRoleProbability(Source, Target: TAbstractUnit): Single;
var
  Attack: Integer;
begin
  Result := HitRoleProbability(Source.GetAttack - Target.GetDefense);
  Attack := GetTouchAttack(GetLevel(Source));
  if Attack <> -10 then
    Result := Result * HitRoleProbability(Attack - Target.GetResistance)
  else
    Result := 0;
end;
function TTouchAbility.CombatTouchRole(Source: TCombatUnit; Target: TCombatObject): Boolean;
var
  Attack: Integer;
begin
  Result := HitRole(Source.GetAttack - Target.GetDefense);
  Attack := GetTouchAttack(GetLevel(Source.FUnit));
  if Result and (Attack <> -10) then
    Result := Result and HitRole(Attack - Target.GetResistance)
  else
    Result := False;
end;
function TTouchAbility.CombatTouchRoleProbability(Source: TCombatUnit; Target: TCombatObject): Single;
var
  Attack: Integer;
begin
  Result := HitRoleProbability(Source.GetAttack - Target.GetDefense);
  Attack := GetTouchAttack(GetLevel(Source.FUnit));
  if Attack <> -10 then
    Result := Result * HitRoleProbability(Attack - Target.GetResistance)
  else
    Result := 0;
end;

function TTouchAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  if Source.GetSide = csDefender then
  begin
    if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) then
      Result := wcWallPassing in Target.WallCombatFeatures
    else
      Result := True;
  end
  else
  begin
    if Target.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
      not (wcWallPassing in Source.WallCombatFeatures) then
      Result := False
    else
      Result := True;
  end;
  if Source.GetSide <> Target.GetSide then
    Result := Result and (not Target.GetAbilityEnabled(1) or Source.GetAbilityEnabled(1));
end;

function TTouchAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  if Target.GetAbilityEnabled(1) and not Source.GetAbilityEnabled(1) then
  begin
    Result := False;
    Exit;
  end;
  Result := True;
end;

procedure TTouchAbility.fcValidateMoveOutsideWall(Source, Target: TCombatObject);
var
  Action: TMoveWallCA;
begin
  if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
    not (wcWallPassing in Target.WallCombatFeatures) then
  begin
    Action := TMoveWallCA.Create(nil);
    Action.FCombatObjectID := Source.FID;
    Action.FInsideWall := 0;
    Source.FCombat.ExecuteCombatAction(Action);
    Action.Release;
  end;
end;

procedure TTouchAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Target: TCombatObject;
  Command: TFastCombatCommand;
  Values: TAbilityDamageValues;
begin
  for I := 0 to Commands.FTargetSide.GetCount - 1 do
  begin
    Target := Commands.FTargetSide.GetObjects(I);
    if Target.GetEnabled and CanTouch(Commands.FSource, Target) and
      fcValidRoundDistance(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, wsNone, Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Commands.FTargetSide.GetObjects(I);
        Command.FSourceDV := Values.SourceDamage;
        Command.FTargetDV := Values.TargetDamage;
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, Values.TargetDamage, Commands.FSource, Target);
        if Values.TargetDamage = 0 then Command.FMoveCost := 1
        else Command.FMoveCost := 2;
        Commands.Add(Command);
      end;
    end;
  end;
end;

constructor TWallCrushingAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 117;
  FAbilityType := atCombat;
  FAbilityName := TranslateRStr(WallCrushingRStr);
  FSelectionTypes := [astUnit, astAttackItem, astUseItem];
end;

function TWallCrushingAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  Result := StatisticsToLimitedDV(6, 6, [dtFire, dtWall], Defender.GetHitPoints,
    Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
end;

procedure TWallCrushingAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) then
  begin
    { Original leaves DamageTypes untouched on this successful path. }
    DamageValues.SourceDamage := StatisticsToLimitedDV(6, 6, [dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.SourceCost := StatisticsToMaxDamage(6, [dtWall], Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TWallCrushingAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if CanTouch(Attacker, Defender) then
  begin
    DamageValues.SourceDamage := StatisticsToLimitedDV(6, 6, [dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.SourceCost := StatisticsToMaxDamage(6, [dtWall], Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TWallCrushingAbility.tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues);
begin
  if CanTouch(Attacker, Defender) then
  begin
    DamageValues.SourceDamage := StatisticsToLimitedDV(6, 6, [dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.SourceCost := StatisticsToMaxDamage(6, [dtWall], Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TWallCrushingAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin
  Info.Attack := 6;
  Info.Damage := 6;
  Info.DamageTypes := [dtWall];
  Info.RepeatCount := 1;
  Info.TargetTypes := [];
end;

function TWallCrushingAbility.GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures;
begin
  Result := [wcWallBreaching, wcParticipate];
end;

function TWallCrushingAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TDamageCA;
begin
  Target := Command.FTarget;
  if Target.GetEnabled then
  begin
    Action := CreateDamageCA(Source, Target, 6, 6, [dtWall]);
    Source.FCombat.ExecuteCombatAction(Action);
    Action.Release;
  end;
  Result := True;
end;

procedure TWallCrushingAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := LimitedDamage(TAbstractUnit(Owner).GetAttack, 6, 1);
    Types := [dtWall];
  end;
end;

function TWallCrushingAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  Result := Result and not (Target is TCombatUnit);
end;

class function TSelfDestructCA.ClassID: Integer;
begin
  Result := $202B4;
end;

procedure TSelfDestructCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatObject;
begin
  Source := Combat.FCombatData.FindID(FSourceID);
  Target := Combat.FCombatData.FindID(FTargetID);
  FDamageDone := Source.DoDamage(Target, FDamage);
  if FEffects.Value <> [] then Target.ExecuteDamageEffects(FEffects.Value);
  Source.ExecuteDamage(Source.GetHitPoints);
end;

procedure TSelfDestructCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
var
  T: Integer;
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if ((CombatObject.FID = FTargetID) or (CombatObject.FID = FSourceID)) then
  begin
    T := Viewer.FTime;
    if T >= Viewer.FDelay - 2 then
      AoWHSSet.FAbilityControl.GetAbility(65).FImageSequences.Show(40,
        X + 32, Y + 32, Viewer.FTime, Surface);
  end;
end;

constructor TSelfDestructAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 65;
  FAbilityType := atCombat;
  FAbilityName := TranslateRStr(SelfDestructRStr);
  FSelectionTypes := [astUnit];
end;

function TSelfDestructAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  if CanTouchUnit(Attacker, Defender) then
    Result := StatisticsToLimitedDV(8, 6, [dtFire, dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes)
  else
    Result := 0;
end;

procedure TSelfDestructAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and CanTouchUnit(Attacker, Defender) then
  begin
    DamageValues.DamageTypes := [dtFire, dtWall];
    DamageValues.SourceDamage := StatisticsToLimitedDV(8, 6, [dtFire, dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.SourceCost := StatisticsToMaxDamage(6, [dtFire, dtWall], Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.TargetDamage := Attacker.GetHitPoints * 100;
    DamageValues.TargetCost := Attacker.GetHitPoints;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TSelfDestructAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    DamageValues.DamageTypes := [dtFire, dtWall];
    DamageValues.SourceDamage := StatisticsToLimitedDV(8, 6, [dtFire, dtWall], Defender.GetHitPoints,
      Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.SourceCost := StatisticsToMaxDamage(6, [dtFire, dtWall], Defender.GetImmunityTypes, Defender.GetProtectionTypes);
    DamageValues.TargetDamage := Attacker.GetHitPoints * 100;
    DamageValues.TargetCost := Attacker.GetHitPoints;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TSelfDestructAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin
  Info.Attack := 8;
  Info.Damage := 6;
  Info.DamageTypes := [dtFire, dtWall];
  Info.RepeatCount := -1;
  Info.TargetTypes := [cttEnemy];
end;

procedure TSelfDestructAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  Strength := LimitedDamage(8, 6, 1);
  Types := [dtFire, dtWall];
end;

function TSelfDestructAbility.GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures;
begin
  Result := [wcWallBreaching, wcParticipate];
end;

function TSelfDestructAbility.CreateSelfDestructCA(Source, Target: TCombatObject): TSelfDestructCA;
begin
  Result := TSelfDestructCA.Create(nil);
  Result.Generate(Source, Target, 8, 6, [dtFire, dtWall]);
end;

function TSelfDestructAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TSelfDestructCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateSelfDestructCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  Action.Release;
  Result := True;
end;

function TSelfDestructAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  if Source.GetSide = csDefender then
  begin
    if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) then
      Result := wcWallPassing in Target.WallCombatFeatures
    else
    begin
      Result := True;
      Exit;
    end;
  end
  else
  begin
    if Target.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
      not (wcWallPassing in Source.WallCombatFeatures) then
      Result := False
    else
      Result := True;
  end;
end;

function TSelfDestructAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := True;
end;

constructor TRoundAttackAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 114;
  FAbilityType := atCombat;
  FAbilityName := TranslateRStr(RoundAttackRStr);
end;

procedure TRoundAttackAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
var
  Attack, Damage: Integer;
begin
  if Owner <> nil then
  begin
    with TAbstractUnit(Owner) do
    begin
      Attack := GetAttack;
      Damage := GetDamage;
    end;
    Strength := LimitedDamage(Attack, Damage, 1) * 3;
    Types := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Owner);
  end;
end;

function TRoundAttackAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  if CanTouchUnit(Attacker, Defender) then
    Result := UnitStrikeDV(Attacker, Defender) * 2
  else
    Result := 0;
end;

procedure TRoundAttackAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
var
  Source: TAbstractUnit;
begin
  if Owner is TAbstractUnit then
  begin
    Source := TAbstractUnit(Owner);
    Info.Attack := Source.GetAttack;
    Info.Damage := Source.GetDamage;
    Info.DamageTypes := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Source);
    Info.RepeatCount := 2;
    Info.TargetTypes := [cttEnemy];
    Exit;
  end
  else
  begin
    Info.Attack := -1;
    Info.Damage := -1;
    Info.DamageTypes := [dtPhysical];
    Info.RepeatCount := 2;
    Info.TargetTypes := [cttEnemy];
  end;
end;

procedure TRoundAttackAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and CanTouchUnit(Attacker, Defender) then
  begin
    DamageValues.SourceDamage := UnitStrikeDV(Attacker, Defender) * 2;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := UnitStrikeDV(Attacker, Defender);
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Attacker) - Defender.GetImmunityTypes;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TRoundAttackAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Count, I: Integer;
  DamageTypes: TDamageTypes;
  Combat: TFastCombat;
  Target: TCombatObject;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    DamageTypes := MeleeDamageTypes(Attacker);
    DamageValues.SourceDamage := StrikeDV(Attacker, Defender);
    DamageValues.SourceCost := Attacker.GetDamage;
    DamageValues.TargetDamage := StrikeDV(Defender, Attacker);
    DamageValues.TargetCost := Defender.GetDamage;
    DamageValues.DamageTypes := DamageTypes - Defender.GetImmunityTypes;
    Combat := TFastCombat(Attacker.FCombat);
    Count := 0;
    for I := Combat.FSides[Defender.GetSide].GetCount - 1 downto 0 do
    begin
      Target := Combat.FSides[Defender.GetSide].GetObjects(I);
      { Original tests Defender's flying ability here, rather than Target's. }
      if Target <> Defender then
        if Target.GetEnabled and
          (Target.FPosition shr 4 = Defender.FPosition shr 4) and
          (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and
          not Attacker.fcWallInBetween(Target.FPosition) and
          (Target.fcRoundDistance <= Combat.GetRoundDistance) and
          (DamageTypes - Target.GetImmunityTypes <> []) then
          Inc(Count);
    end;
    if Count <> 0 then
    begin
      if Count > 3 then Count := 3;
      Inc(DamageValues.SourceDamage, Round(DamageValues.SourceDamage * Count / 3));
    end;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

procedure TRoundAttackAbility.tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues);
begin
  if CanTouch(Attacker, Defender) then
  begin
    DamageValues.SourceDamage := StrikeDV(Attacker, Defender) * 2;
    DamageValues.SourceCost := Attacker.GetDamage * 2;
    { Original repeats the forward strike instead of reversing the arguments. }
    DamageValues.TargetDamage := StrikeDV(Attacker, Defender);
    DamageValues.TargetCost := Defender.GetDamage;
    DamageValues.DamageTypes := MeleeDamageTypes(Attacker) - Defender.GetImmunityTypes;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;

function TRoundAttackAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  DamageTypes: TDamageTypes;
  I, Count: Integer;
  Action: TStrikeCA;
  Combat: TCombat;
  Targets: TList;
  Target, Other: TCombatObject;
  MoveAction: TMoveWallCA;
begin
  Combat := Source.FCombat;
  Targets := TList.Create;
  DamageTypes := MeleeDamageTypes(Source);
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  if Source is TFastCombatUnit then
  begin
    TFastCombatUnit(Source).FRoundDistance := 0;
    if Source.fcBehindWall and Source.fcWallInBetween(Target.FPosition) and
      not (wcWallPassing in Target.WallCombatFeatures) then
    begin
      MoveAction := TMoveWallCA.Create(nil);
      MoveAction.FCombatObjectID := Source.FID;
      MoveAction.FInsideWall := 0;
      Source.FCombat.ExecuteCombatAction(MoveAction);
      MoveAction.Release;
    end;
  end;
  Action := AoWE.CreateStrikeCA(Source, Target, False);
  if Action <> nil then
  begin
    Combat.ExecuteCombatAction(Action);
    Action.Release;
  end;
  for I := Combat.FSides[Target.GetSide].GetCount - 1 downto 0 do
  begin
    Other := Combat.FSides[Target.GetSide].GetObjects(I);
    if (Other <> Target) and Other.GetEnabled and
      (Other.FPosition shr 4 = Target.FPosition shr 4) and
      (not Other.GetAbilityEnabled(1) or Source.GetAbilityEnabled(1)) and
      not Source.fcWallInBetween(Other.FPosition) and
      (Other.fcRoundDistance <= Combat.GetRound - 1) and
      (DamageTypes - Other.GetImmunityTypes <> []) then
      Targets.Add(Other);
  end;
  Count := AoWHSMap.Random(2) + 1;
  while (Count <> 0) and (Targets.Count <> 0) do
  begin
    Other := Targets[AoWHSMap.Random(Targets.Count)];
    Action := AoWE.CreateStrikeCA(Source, Other, False);
    if Action <> nil then
    begin
      Combat.ExecuteCombatAction(Action);
      Action.Release;
    end;
    Targets.Remove(Other);
    Dec(Count);
  end;
  Targets.Free;
  Result := True;
end;

class function TPossessCA.ClassID: Integer;
begin
  Result := $202B5;
end;

procedure TPossessCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FSuccessful, 20);
end;

procedure TPossessCA.Initialize(SourceID, TargetID: Byte; Successful: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FSuccessful := Successful;
end;

procedure TPossessCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  NewUnit, OldUnit: TAbstractUnit;
  Data: TPossessedAbilityData;
  Experience, I: Integer;
begin
  if FSuccessful then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).ResetCommandedUnits(Target);
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).Uncommand(Target);
    NewUnit := Target.FUnit;
    NewUnit.AddRef;
    Target.SetUnit(nil);
    Target.DestroyObject;
    OldUnit := Source.FUnit;
    OldUnit.AddRef;
    OldUnit.Killed;
    OldUnit.SetOwner(nil);
    Source.SetUnit(NewUnit);
    if usMoving in OldUnit.FUnitStatus then
      Source.FUnit.FUnitStatus := Source.FUnit.FUnitStatus + [usMoving];
    AoWHSSet.FAbilityControl.GetAbility(107).Expand(Source.FUnit);
    if OldUnit.GetAbilityEnabled(107) then
    begin
      Data := TPossessedAbilityData(OldUnit.GetAbilityData(107));
      if Data <> nil then
        Experience := Data.FSourceExperience
      else
        Experience := 0;
    end
    else
      Experience := OldUnit.GetExperience;
    Data := TPossessedAbilityData(Source.FUnit.GetAbilityData(107));
    if Data <> nil then
      Data.FSourceExperience := Source.FUnit.GetUnitLevel + Experience;
    NewUnit.Release;
    OldUnit.Release;
  end;
end;

procedure TPossessCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if (CombatObject.FID = FSourceID) or (CombatObject.FID = FTargetID) then
    AoWHSSet.FAbilityControl.GetAbility(106).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;

function TPossessCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(106).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;

class function TPossessedAbilityData.ClassID: Integer;
begin
  Result := $202D5;
end;

function TPossessedAbilityData.GetAbilityID: Integer;
begin
  Result := 107;
end;

procedure TPossessedAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FSourceExperience, 30);
end;

constructor TPossessedAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 107;
  FAbilityName := TranslateRStr(PossessedRStr);
  FAbilityType := atEnchantment;
  FSelectionTypes := [];
end;

procedure TPossessedAbility.CombatObjectDestroyed(CombatObject: TCombatObject);
var
  NewUnit: TUnit;
  Data: TPossessedAbilityData;
begin
  with TCombatUnit(CombatObject) do
  begin
    SetStatus(FStatus - [csDestroyed]);
    NewUnit := TUnit.Create(nil);
    NewUnit.SetUnitResource(AoWHSSet.FUnitResources.GetUnitResource(152));
    Data := TPossessedAbilityData(FUnit.GetAbilityData(107));
    if Data <> nil then
      NewUnit.SetExperience(Data.FSourceExperience);
    if usMoving in FUnit.FUnitStatus then
      NewUnit.FUnitStatus := [usMoving] + NewUnit.FUnitStatus;
    FUnit.Killed;
    SetUnit(NewUnit);
    NewUnit.Release;
  end;
end;

class function TPossessedAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TPossessedAbilityData;
end;

function TPossessedAbility.Expand(Owner: TAbilityOwner): Boolean;
var
  Data: TPossessedAbilityData;
begin
  Result := False;
  Data := TPossessedAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TPossessedAbilityData.Create(nil);
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end;
end;

function TPossessedAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TPossessedAbilityData;
begin
  Result := True;
  Data := TPossessedAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
  begin
    SetAb(Owner, FAbilityID, 0);
    Owner.RemoveAbilityData(Data);
  end
  else
    SetAb(Owner, FAbilityID, 0);
end;

constructor TPossessAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 106;
  FAbilityName := TranslateRStr(PossessRStr);
  FSelectionTypes := [astUnit];
end;

function TPossessAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 5;
end;

function TPossessAbility.CreatePossessCA(Source, Target: TCombatObject): TPossessCA;
begin
  Result := TPossessCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID, CombatTouchRole(TCombatUnit(Source), Target));
end;

function TPossessAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      not Target.GetAbilityEnabled(106) and
      (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) and
      not (TCombatUnit(Target).FUnit is TLeader);
end;

function TPossessAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  { Original excludes humanoids here, but machines in CanTouch. }
  Result := Result and not Target.GetAbilityEnabled(106) and
    (Target.GetUnitType <> utHumanoid) and not (Target is TLeader);
end;
procedure TPossessAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := Round(TAbstractUnit(Owner).GetAttack * 25 * 0.1);
    Types := [dtNone];
  end;
end;
function TPossessAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if CanTouchUnit(Attacker, Defender) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * Probability * 200);
  end
  else
    Result := 0;
end;
procedure TPossessAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and CanTouchUnit(Attacker, Defender) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 200);
    if Attacker.GetAbilityEnabled(106) then
      DamageValues.TargetDamage := 0
    else
      DamageValues.TargetDamage := Round(Attacker.GetHitPoints * Probability * 100);
    { Original leaves both cost fields untouched on success. }
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TPossessAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 200);
    DamageValues.SourceCost := Defender.GetHitPoints * 2;
    if Attacker.GetAbilityEnabled(106) then
      DamageValues.TargetDamage := 0
    else
      DamageValues.TargetDamage := Round(Attacker.GetHitPoints * Probability * 100);
    DamageValues.TargetCost := Defender.GetDamage;
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TPossessAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TPossessCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreatePossessCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  if not Action.FSuccessful then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
class function TWebCA.ClassID: Integer;
begin
  Result := $202B8;
end;
procedure TWebCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FSuccessful, 20);
end;
procedure TWebCA.Initialize(SourceID, TargetID: Byte; Successful: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FSuccessful := Successful;
end;
procedure TWebCA.Execute(Combat: TCombat);
var
  Target: TCombatUnit;
begin
  if FSuccessful then
  begin
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    AoWHSSet.FAbilityControl.GetAbility(97).Expand(Target.FUnit);
  end;
end;
procedure TWebCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(27).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TWebCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(27).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
constructor TWebAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 27;
  FAbilityName := TranslateRStr(WebRStr);
  FSelectionTypes := [astUnit, astUseItem];
end;
function TWebAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 4;
end;
function TWebAbility.CreateWebCA(Source, Target: TCombatObject): TWebCA;
begin
  Result := TWebCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID, CombatTouchRole(TCombatUnit(Source), Target));
end;
function TWebAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      not Target.GetAbilityEnabled(97);
end;
procedure TWebAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := Round(TAbstractUnit(Owner).GetAttack * 4 * 4 * 0.1);
    Types := [dtNone];
  end;
end;
function TWebAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and
    not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * Probability * 100);
  end
  else
    Result := 0;
end;
procedure TWebAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and
    not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 100);
    DamageValues.SourceCost := Defender.GetHitPoints;
    DamageValues.TargetDamage := Round(UnitStrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := Defender.GetDamage;
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TWebAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 100);
    DamageValues.SourceCost := Defender.GetHitPoints;
    DamageValues.TargetDamage := Round(StrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage, MeleeDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TWebAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TWebCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateWebCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  if not Action.FSuccessful then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
class function TEntangleCA.ClassID: Integer;
begin
  Result := $202BE;
end;
procedure TEntangleCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FSuccessful, 20);
end;
procedure TEntangleCA.Initialize(SourceID, TargetID: Byte; Successful: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FSuccessful := Successful;
end;
procedure TEntangleCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  Data: TUnitEnchantmentAbilityData;
begin
  if FSuccessful then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    AoWHSSet.FAbilityControl.GetAbility(94).Expand(Target.FUnit);
    Data := TUnitEnchantmentAbilityData(Target.FUnit.GetAbilityData(94));
    if Data <> nil then
      Data.FEnchantmentPlayerIndex := Source.FCombatPlayer;
  end;
end;
procedure TEntangleCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(40).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TEntangleCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(40).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
constructor TEntangleAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 40;
  FAbilityName := TranslateRStr(EntangleRStr);
  FSelectionTypes := [astUnit, astUseItem];
end;
function TEntangleAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 7;
end;
function TEntangleAbility.CreateEntangleCA(Source, Target: TCombatObject): TEntangleCA;
begin
  Result := TEntangleCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID, CombatTouchRole(TCombatUnit(Source), Target));
end;
function TEntangleAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      not Target.GetAbilityEnabled(94);
end;
procedure TEntangleAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := Round(TAbstractUnit(Owner).GetAttack * 7 * 5 * 0.1);
    Types := [dtNone];
  end;
end;
function TEntangleAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if CanTouchUnit(Attacker, Defender) and
    not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * Probability * 100);
  end
  else
    Result := 0;
end;
procedure TEntangleAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and CanTouchUnit(Attacker, Defender) and
    not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 100);
    DamageValues.SourceCost := Defender.GetHitPoints;
    DamageValues.TargetDamage := Round(UnitStrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := Defender.GetDamage;
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TEntangleAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * Probability * 100);
    DamageValues.SourceCost := Defender.GetHitPoints;
    DamageValues.TargetDamage := Round(StrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage, MeleeDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TEntangleAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TEntangleCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateEntangleCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  if not Action.FSuccessful then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
class function TTurnUndeadCA.ClassID: Integer;
begin
  Result := $202B9;
end;
function TTurnUndeadCA.GetSuccessfull: Boolean;
begin
  Result := FDamage <> 0;
end;
procedure TTurnUndeadCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  Data: TUnitEnchantmentAbilityData;
begin
  inherited Execute(Combat);
  if FDamage <> 0 then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    if not (csDestroyed in Target.FStatus) then
    begin
      AoWHSSet.FAbilityControl.GetAbility(34).Expand(Target.FUnit);
      with Target do
        Data := TUnitEnchantmentAbilityData(FUnit.GetAbilityData(34));
      if Data <> nil then
        Data.FEnchantmentPlayerIndex := Source.FCombatPlayer;
    end;
  end;
end;
procedure TTurnUndeadCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(38).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TTurnUndeadCA.Play(Viewer: TCombatViewer): Boolean;
begin
  Result := inherited Play(Viewer);
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(38).FSFXLibrary.Play(0);
end;
constructor TTurnUndeadAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 38;
  FSelectionTypes := [astUnit, astHeadItem, astTorsoItem, astDefenseItem,
    astRingItem, astUseItem, astEditor];
  FAbilityName := TranslateRStr(TurnUndeadRStr);
  FAbilityType := atCombat;
end;
function TTurnUndeadAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then
    Result := (Target.GetUnitType in [utHumanoid, utCreature]) and
      ((Word(Target.GetRace) = 11) or Target.GetAbilityEnabled(129));
end;
function TTurnUndeadAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      (TCombatUnit(Target).FUnit.GetUnitType in [utHumanoid, utCreature]) and
      ((Word(TCombatUnit(Target).FUnit.GetRace) = 11) or
        TCombatUnit(Target).FUnit.GetAbilityEnabled(129));
end;
function TTurnUndeadAbility.GetLevel(Owner: TAbilityOwner): Integer;
var
  Data: TMultiLevelAbilityData;
begin
  if Owner <> nil then
  begin
    Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
      Result := Data.FLevel
    else
    begin
      Result := 0;
      Exit;
    end;
  end
  else
    Result := 0;
end;
class function TTurnUndeadAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TMultiLevelAbilityData;
end;
procedure TTurnUndeadAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
var
  Damage: Integer;
begin
  if Owner <> nil then
  begin
    Damage := GetTurnUndeadDamage(GetLevel(Owner));
    if Damage > 5 then Damage := 5;
    Strength := Round(TAbstractUnit(Owner).GetAttack * 4 * Damage * 0.1);
    { Original reports death damage here, although the attack deals holy damage. }
    Types := [dtDeath];
  end;
end;
function TTurnUndeadAbility.GetLevelName(Level: Integer): string;
begin
  case Level of
    0: Result := TranslateRStr(TurnUndeadRStr);
    1: Result := TranslateRStr(TurnUndeadRStr) + ' I';
    2: Result := TranslateRStr(TurnUndeadRStr) + ' II';
    3: Result := TranslateRStr(TurnUndeadRStr) + ' III';
    4: Result := TranslateRStr(TurnUndeadRStr) + ' IV';
  end;
end;
function TTurnUndeadAbility.GetName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner));
end;
function TTurnUndeadAbility.ExpandName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner) + 1);
end;
function TTurnUndeadAbility.ExpandCost(Owner: TAbilityOwner): Integer;
begin
  Result := GetLevel(Owner); if Result < 4 then Result := 5
  else Result := 0;
end;
function TTurnUndeadAbility.CanExpand(Owner: TAbilityOwner): Boolean;
begin
  if (Owner.GetAbilitySelectionTypes * FSelectionTypes = []) or (GetLevel(Owner) >= 4) then
  begin
    Result := False;
    Exit;
  end;
  Result := True;
end;
function TTurnUndeadAbility.GetSkillPoints(Owner: TAbilityOwner): Integer;
begin
  Result := GetLevel(Owner); Result := Result * 5;
end;
function TTurnUndeadAbility.Expand(Owner: TAbilityOwner): Boolean;
var
  Data: TMultiLevelAbilityData;
begin
  Result := False;
  Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TMultiLevelAbilityData.Create(nil);
    Data.FLevelAbilityID := FAbilityID;
    Data.FLevel := 1;
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end
  else if Data.FLevel <> 4 then
  begin
    Result := True;
    Inc(Data.FLevel);
  end;
end;
function TTurnUndeadAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TMultiLevelAbilityData;
begin
  Result := True;
  Data := TMultiLevelAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
  begin
    if Data.FLevel = 1 then
    begin
      SetAb(Owner, FAbilityID, 0);
      Owner.RemoveAbilityData(Data);
    end
    else
      Dec(Data.FLevel);
  end
  else
  begin
    SetAb(Owner, FAbilityID, 0);
    Result := False;
  end;
end;
function TTurnUndeadAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  case Level of
    1: Result := 4;
    2: Result := 5;
    3: Result := 6;
    4: Result := 7;
  else
    Result := 4;
  end;
end;
function TTurnUndeadAbility.GetTurnUndeadDamage(Level: Integer): Shortint;
begin
  case Level of
    1: Result := 4;
    2: Result := 5;
    3: Result := 6;
    4: Result := 7;
  else
    Result := 0;
  end;
end;
procedure TTurnUndeadAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
var
  Level: Integer;
begin
  Level := GetLevel(Owner);
  Info.Attack := GetTouchAttack(Level);
  Info.Damage := GetTurnUndeadDamage(Level);
  Info.DamageTypes := [dtHoly];
  Info.RepeatCount := 1;
  Info.TargetTypes := [cttEnemy];
end;
function TTurnUndeadAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if CanTouchUnit(Attacker, Defender) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * Probability * 100);
  end
  else
    Result := 0;
end;
procedure TTurnUndeadAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
  HitPoints: Integer;
begin
  if (WallSituation = wsNone) and CanTouchUnit(Attacker, Defender) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    HitPoints := Defender.GetHitPoints;
    DamageValues.SourceCost := HitPoints;
    DamageValues.SourceDamage := Round(HitPoints * Probability * 100);
    DamageValues.TargetDamage := Round(UnitStrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage,
      TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [dtHoly];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TTurnUndeadAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
  HitPoints: Integer;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    HitPoints := Defender.GetHitPoints;
    DamageValues.SourceCost := HitPoints;
    DamageValues.SourceDamage := Round(HitPoints * Probability * 100);
    DamageValues.TargetDamage := Round(StrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage, MeleeDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [dtHoly];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TTurnUndeadAbility.CreateTurnUndeadCA(Source, Target: TCombatObject): TTurnUndeadCA;
var
  Action: TTurnUndeadCA;
  Level: Integer;
begin Self := Self; Source := Source; { These eliminated copies preserve the original saved registers. }
  Action := TTurnUndeadCA.Create(nil);
  if HitRole(Source.GetAttack - Target.GetDefense) then
  begin
    Level := Source.GetAbilityLevel(FAbilityID);
    Action.GenerateEx(Source, Target, GetTouchAttack(Level), GetTurnUndeadDamage(Level), [dtHoly], 1);
  end
  else
  begin
    Action.FSourceID := Source.FID;
    Action.FTargetID := Target.FID;
  end;
  Result := Action;
end;
function TTurnUndeadAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TTurnUndeadCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateTurnUndeadCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  if Target.GetEnabled then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
class function TInvokeDeathCA.ClassID: Integer;
begin
  Result := $202C4;
end;
procedure TInvokeDeathCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FSuccessful, 20);
end;
procedure TInvokeDeathCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(35).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TInvokeDeathCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(35).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
procedure TInvokeDeathCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatObject;
begin
  if FSuccessful then
  begin
    Source := Combat.FCombatData.FindID(FSourceID);
    Target := Combat.FCombatData.FindID(FTargetID);
    Source.DoDamage(Target, Target.GetHitPoints);
  end;
end;
procedure TInvokeDeathCA.Initialize(SourceID, TargetID: Byte; Successful: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FSuccessful := Successful;
end;
constructor TInvokeDeathAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 35;
  FAbilityName := TranslateRStr(InvokeDeathRStr);
  FSelectionTypes := [astUnit, astUseItem];
end;
procedure TInvokeDeathAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin
  Info.Attack := GetTouchAttack(1);
  Info.Damage := -1;
  Info.DamageTypes := [dtDeath];
  Info.RepeatCount := 1;
  Info.TargetTypes := [cttEnemy];
end;
function TInvokeDeathAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 6;
end;
procedure TInvokeDeathAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := Round(TAbstractUnit(Owner).GetAttack * 6 * 5 * 0.1);
    Types := [dtDeath];
  end;
end;
function TInvokeDeathAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * Probability * 100);
  end
  else
    Result := 0;
end;
procedure TInvokeDeathAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
  HitPoints: Integer;
begin
  if (WallSituation = wsNone) and (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    HitPoints := Defender.GetHitPoints;
    DamageValues.SourceCost := HitPoints;
    DamageValues.SourceDamage := Round(HitPoints * Probability * 100);
    DamageValues.TargetDamage := Round(UnitStrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage,
      TStrikeAbility(AoWHSSet.FAbilityControl.GetAbility(21)).GetDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [dtDeath];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TInvokeDeathAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
  HitPoints: Integer;
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    HitPoints := Defender.GetHitPoints;
    DamageValues.SourceCost := HitPoints;
    DamageValues.SourceDamage := Round(HitPoints * Probability * 100);
    DamageValues.TargetDamage := Round(StrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := StatisticsToMaxDamage(Defender.GetDamage, MeleeDamageTypes(Defender),
      Attacker.GetImmunityTypes, Attacker.GetProtectionTypes);
    DamageValues.DamageTypes := [dtDeath];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TInvokeDeathAbility.CreateCA(Source, Target: TCombatObject): TInvokeDeathCA;
begin
  Result := TInvokeDeathCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID, CombatTouchRole(TCombatUnit(Source), Target));
end;
function TInvokeDeathAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TInvokeDeathCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  if Target.GetEnabled then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
function TInvokeDeathAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then
    Result := (Target.GetUnitType in [utHumanoid, utCreature]) and
      (Word(Target.GetRace) <> 11) and not Target.GetAbilityEnabled(129);
end;
function TInvokeDeathAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Target is TCombatUnit) and
      (TCombatUnit(Target).FUnit.GetUnitType in [utHumanoid, utCreature]) and
      (Word(TCombatUnit(Target).FUnit.GetRace) <> 11) and
      not TCombatUnit(Target).FUnit.GetAbilityEnabled(129);
end;
class function THealingCA.ClassID: Integer;
begin
  Result := $202BD;
end;
procedure THealingCA.Initialize(SourceID, TargetID: Byte);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
end;
procedure THealingCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
begin
  Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
  Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
  THealingAbility(AoWHSSet.FAbilityControl.GetAbility(47)).SetEnabled(Source.FUnit, False);
  THealingAbility(AoWHSSet.FAbilityControl.GetAbility(47)).HealUnit(Target.FUnit);
end;
procedure THealingCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(47).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function THealingCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(47).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
class function THealingAbilityData.ClassID: Integer;
begin
  Result := $202AE;
end;
function THealingAbilityData.GetAbilityID: Integer;
begin
  Result := 47;
end;
procedure THealingAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FEnabled, 10);
end;
constructor THealingAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 47;
  FAbilityName := TranslateRStr(HealingRStr);
  FSelectionTypes := [astUnit, astUseItem, astEditor];
  FAbilityType := atEnhancement;
end;
function THealingAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin
  Result := [acAction, acCombatAction];
end;
procedure THealingAbility.SetEnabled(Owner: TAbilityOwner; Enabled: Boolean);
var
  Data: THealingAbilityData;
begin
  Data := THealingAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := THealingAbilityData.Create(nil);
    Owner.AddAbilityData(Data);
  end;
  Data.FEnabled := Enabled;
end;
function THealingAbility.GetEnabled(Owner: TAbilityOwner): Boolean;
var
  Data: THealingAbilityData;
begin
  Result := Owner.GetAbSet(FAbilityID);
  if Result then
  begin
    Data := THealingAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
      Result := Data.FEnabled
    else
      Result := True;
  end;
end;
procedure THealingAbility.NewTurn(Owner: TAbilityOwner; Player: Shortint);
begin
  if (Owner is TAbstractUnit) and (TAbstractUnit(Owner).FPlayer = Player) then
    SetEnabled(Owner, True);
end;
class function THealingAbility.AbilityDataClass: TEObjectClass;
begin
  Result := THealingAbilityData;
end;
function THealingAbility.GetName(Owner: TAbilityOwner): string;
begin
  if (Owner = nil) or GetEnabled(Owner) then
    Result := FAbilityName
  else
    Result := FAbilityName + ' (' + LowerCase(TranslateRStr(UsedRStr)) + ')';
end;
function THealingAbility.Remove(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited Remove(Owner);
  if Result then Owner.RemoveAbilityDataID(FAbilityID);
end;
function THealingAbility.GetHealHitPoints(Target: TCombatObject): Integer;
begin
  Result := Shortint(Target.GetHits) - Target.GetHitPoints;
  if Result > 5 then Result := 5;
end;
function THealingAbility.CreateHealingCA(Source, Target: TCombatObject): THealingCA;
begin
  Result := THealingCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID);
end;
function THealingAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then
    Result := (Target.GetUnitType in [utHumanoid, utCreature]) and
      ((Target.GetHits <> Target.GetHitPoints) or Target.GetAbilityEnabled(96) or
        Target.GetAbilityEnabled(53) or Target.GetAbilityEnabled(108));
end;
function THealingAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      (TCombatUnit(Target).FUnit.GetUnitType in [utHumanoid, utCreature]) and
      ((Target.GetHits <> Target.GetHitPoints) or Target.GetAbilityEnabled(96) or
        Target.GetAbilityEnabled(53) or Target.GetAbilityEnabled(108));
end;
procedure THealingAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin repeat Self := Self; { Runs once; it only sets the register use. }
  inherited GetCombatInfo(Owner, Info);
  Info.TargetTypes := [cttFriend];
until True; end;
function THealingAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  if not (dtNone in Defender.GetImmunityTypes) then
  begin
    Result := Defender.GetHits - Defender.GetHitPoints;
    if Result > 5 then Result := 5;
    Result := Result * 100;
    Exit;
  end;
  Result := 0;
end;
procedure THealingAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    DamageValues.SourceCost := Defender.GetHits - Defender.GetHitPoints;
    if DamageValues.SourceCost > 5 then DamageValues.SourceCost := 5;
    DamageValues.SourceDamage := DamageValues.SourceCost * 100;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [dtNone];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure THealingAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);

begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    DamageValues.SourceCost := GetHealHitPoints(Defender);
    DamageValues.SourceDamage := DamageValues.SourceCost * 100;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [dtNone];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function THealingAbility.HealUnit(AUnit: TAbstractUnit): Boolean;
var
  HitPoints: Integer;
begin
  Result := False;
  if AUnit.GetHits <> AUnit.GetHitPoints then
  begin
    HitPoints := AUnit.GetHits - AUnit.GetHitPoints;
    if HitPoints > 5 then HitPoints := 5;
    AUnit.SetHitPoints(AUnit.GetHitPoints + Shortint(HitPoints));
    Result := True;
  end;
  if AUnit.GetAbilityEnabled(96) then
  begin
    AUnit.RemoveAbility(96);
    Result := True;
  end;
  if AUnit.GetAbilityEnabled(53) then
  begin
    AUnit.RemoveAbility(53);
    Result := True;
  end;
  if AUnit.GetAbilityEnabled(108) then
  begin
    AUnit.RemoveAbility(108);
    Result := True;
  end;
  AUnit.Changed;
end;
function THealingAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: THealingCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateHealingCA(Source, Target);
  Source.FCombat.ExecuteCombatAction(Action);
  Action.Release;
  Result := True;
end;
procedure THealingAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Target: TCombatObject;
  Command: TFastCombatCommand;
  Values: TAbilityDamageValues;
begin
  for I := 0 to Commands.FSourceSide.GetCount - 1 do
  begin
    Target := Commands.FSourceSide.GetObjects(I);
    if Target.GetEnabled and CanTouch(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, wsNone, Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Target;
        Command.FSourceDV := Values.SourceDamage;
        Command.FTargetDV := 0;
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, 0, Commands.FSource, Target);
        Command.FMoveCost := 0;
        Commands.Add(Command);
      end;
    end;
  end;
end;
function THealingAbility.Activate(Owner: TAbilityOwner; var Reason: string): Boolean;
var
  Info: TUnitSelectorAAI;
  Selector: THealingUnitSelector;
begin
  if CanActivate(Owner, Reason) then
  begin
    Info := TUnitSelectorAAI.Create(nil);
    Info.FAbilityID := FAbilityID;
    if Owner is TAbstractUnit then Info.FUnitID := TAbstractUnit(Owner).FUnitID
    else Info.FUnitID := 0;
    Selector := THealingUnitSelector.Create;
    Selector.FCaption := Format(TranslateRStr(SelectUnitForXRStr), [TranslateRStr(HealingRStr)]);
    Selector.Setup(TAbstractUnit(Owner), TUnitList(Owner.Owner));
    Info.SetUnitSelector(Selector);
    { Original omits Selector.Release here. }
    AoWHSMap.FOnActivateAbility.TriggerNotifyEvents(Info);
    Info.Release;
    Result := True;
  end
  else Result := False;
end;
class function THealingTE.ClassID: Integer;
begin
  Result := $202F2;
end;
procedure THealingTE.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FSourceID, 25);
  Stream.rwByte(FSourcePlayer, 26);
  Stream.rwInteger(FTargetID, 27);
  Stream.rwByte(FTargetPlayer, 28);
end;
function THealingTE.Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult;
var
  Source, Target: TAbstractUnit;
  Ability: THealingAbility;
  Anim: TImageSequenceAnimation;
  X, Y, L: Shortint;
begin
  inherited Execute(TE);
  Source := AoWHSMap.FUnitControl.FindUnit(FSourceID);
  Target := AoWHSMap.FUnitControl.FindUnit(FTargetID);
  if (Source <> nil) and (Byte(Source.FPlayer) = FSourcePlayer) and
    (Target <> nil) and (Byte(Target.FPlayer) = FTargetPlayer) then
  begin
    Ability := THealingAbility(AoWHSSet.FAbilityControl.GetAbility(47));
    if Ability.GetEnabled(Source) then
    begin
      Ability.SetEnabled(Source, False);
      Ability.HealUnit(Target);
      Target.GetLocation(X, Y, L);
      AoWHSMap.ValidateObservation(FSourcePlayer, X, Y, L, 0);
      if AoWHSMap.Visible(X, Y, L, 0) then
      begin
        Anim := TImageSequenceAnimation.Create(nil);
        Anim.SetImageSequence(Ability.FImageSequences.GetImageSequence(0));
        AoWHSMap.PlaceHX(Anim, X, Y, L);
      end;
      if (Byte(AoWHSMap.FSeatedPlayer) = FSourcePlayer) or AoWHSMap.Watching(X, Y, L, 0) then
        Ability.FSFXLibrary.Play(0);
    end;
    Result := erDone;
  end
  else Result := erDoneHalt;
end;
function THealingUnitSelector.CanSelectUnit(AUnit: TAbstractUnit): Boolean;
begin
  if not ((AUnit.GetUnitType in [utHumanoid, utCreature]) and
    (AUnit.GetHits <> AUnit.GetHitPoints)) then
  begin
    Result := False;
    Exit;
  end;
  Result := True;
end;
function THealingUnitSelector.Select: Boolean;
var
  Source, Target: TAbstractUnit;
  Error: string;
  I: Integer;
  Event: THealingTE;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FSourceUnitID);
  if CanSelect(Error) and not AoWHSMap.FPlayers.GetPlayers(Source.FPlayer).GetBusy then
  begin
    I := 0;
    Target := nil;
    while (Target = nil) and (I <> FUnits.GetCount) do
    begin
      if (FSelection and (1 shl I)) <> 0 then Target := FUnits.GetUnit(I);
      Inc(I);
    end;
    if Target <> nil then
    begin
      Event := THealingTE.Create(nil);
      Event.FSourceID := Source.FUnitID;
      Event.FSourcePlayer := Source.FPlayer;
      Event.FTargetID := Target.FUnitID;
      Event.FTargetPlayer := Target.FPlayer;
      AoWHSMap.FTokenManager.GetTokenControl(Source.FPlayer).AddEvent(Event);
      Event.Release;
      Result := True;
    end
    else Result := False;
  end
  else Result := False;
end;
constructor TDispelMagicCA.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FEnchantmentIDs := TIntegerList.Create;
end;
destructor TDispelMagicCA.Destroy;
begin
  FEnchantmentIDs.Free;
  inherited Destroy;
end;
procedure TDispelMagicCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStreamProc(50, FEnchantmentIDs.LoadFromStream, FEnchantmentIDs.SaveToStream);
end;
procedure TDispelMagicCA.Execute(Combat: TCombat);
var
  Enchantments: TEnchantmentList;
  Source, Target: TCombatObject;
  I: Integer;
  Enchantment: TEnchantment;
  WasSummoned: Boolean;
begin
  Source := Combat.FCombatData.FindID(FSourceID);
  Target := Combat.FCombatData.FindID(FTargetID);
  if (Source is TCombatUnit) and (Target is TCombatUnit) then
  begin
    Enchantments := TEnchantmentList.Create(nil);
    with TCombatUnit(Target) do
    begin
      FUnit.ListEnchantments(Enchantments);
      WasSummoned := FUnit.GetAbilityEnabled(155);
    end;
    for I := FEnchantmentIDs.Count - 1 downto 0 do
    begin
      Enchantment := Enchantments.FindID(FEnchantmentIDs[I]);
      if Enchantment <> nil then Enchantment.Dispel;
    end;
    if WasSummoned and not TCombatUnit(Target).FUnit.GetAbilityEnabled(155) then
      Source.DoDamage(Target, Target.GetHitPoints);
    Enchantments.Free;
  end;
end;
procedure TDispelMagicCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FTargetID then
    AoWHSSet.FAbilityControl.GetAbility(60).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TDispelMagicCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(60).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then
    Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
procedure TDispelMagicCA.Generate(Source, Target: TCombatObject; DispelMana: Integer);
var
  Enchantments: TEnchantmentList;
  I, Chance: Integer;
begin
  FSourceID := Source.FID;
  FTargetID := Target.FID;
  if (Source is TCombatUnit) and (Target is TCombatUnit) then
  begin
    Enchantments := TEnchantmentList.Create(nil);
    TCombatUnit(Target).FUnit.ListEnchantments(Enchantments);
    for I := Enchantments.GetCount - 1 downto 0 do
    begin
      Chance := Enchantments.GetEnchantments(I).DispelChance(DispelMana);
      if Chance > AoWHSMap.Random(100) then
        FEnchantmentIDs.Add(Enchantments.GetEnchantments(I).FEnchantmentID);
    end;
    Enchantments.Free;
  end;
end;
class function TDispelMagicAbilityCA.ClassID: Integer;
begin
  Result := $202BF;
end;
procedure TDispelMagicAbilityCA.Execute(Combat: TCombat);
var
  Source: TCombatUnit;
begin
  inherited Execute(Combat);
  Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
  TDispelMagicAbility(AoWHSSet.FAbilityControl.GetAbility(60)).SetEnabled(Source.FUnit, False);
end;
class function TDispelMagicAbilityData.ClassID: Integer;
begin
  Result := $202CD;
end;
function TDispelMagicAbilityData.GetAbilityID: Integer;
begin
  Result := 60;
end;
procedure TDispelMagicAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwBool(FEnabled, 10);
  Stream.rwByte(FLevel, 11);
end;
constructor TDispelMagicAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 60;
  FAbilityName := TranslateRStr(DispelMagicRStr);
  FSelectionTypes := [astUnit, astUseItem, astEditor];
  FAbilityType := atEnhancement;
end;
function TDispelMagicAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin
  Result := [acAction, acCombatAction];
end;
procedure TDispelMagicAbility.SetEnabled(Owner: TAbilityOwner; Enabled: Boolean);
var
  Data: TDispelMagicAbilityData;
begin
  Data := TDispelMagicAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TDispelMagicAbilityData.Create(nil);
    Owner.AddAbilityData(Data);
  end;
  Data.FEnabled := Enabled;
end;
function TDispelMagicAbility.GetEnabled(Owner: TAbilityOwner): Boolean;
var
  Data: TDispelMagicAbilityData;
begin
  Result := Owner.GetAbSet(FAbilityID);
  if Result then
  begin
    Data := TDispelMagicAbilityData(Owner.GetAbilityData(FAbilityID));
    if Data <> nil then
      Result := Data.FEnabled
    else
      Result := True;
  end;
end;
procedure TDispelMagicAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin repeat Self := Self; { Runs once; it only sets the register use. }
  inherited;
  Info.TargetTypes := [cttFriend, cttEnemy];
until True; end;
function TDispelMagicAbility.GetDispelMana(Owner: TAbilityOwner): Integer;
begin
  Result := GetLevel(Owner) * 10 + 20;
end;
procedure TDispelMagicAbility.NewTurn(Owner: TAbilityOwner; Player: Shortint);
begin
  if (Owner is TAbstractUnit) and (TAbstractUnit(Owner).FPlayer = Player) then
    SetEnabled(Owner, True);
end;
class function TDispelMagicAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TDispelMagicAbilityData;
end;
function TDispelMagicAbility.GetLevel(Owner: TAbilityOwner): Integer;
var
  Data: TDispelMagicAbilityData;
begin
  if Owner <> nil then
  begin
    if Owner.GetAbSet(60) then
    begin
      Data := TDispelMagicAbilityData(Owner.GetAbilityData(FAbilityID));
      if Data <> nil then Result := Data.FLevel
      else Result := 1;
    end
    else
    begin
      Result := 0;
      Exit;
    end;
  end
  else Result := 0;
end;
function TDispelMagicAbility.GetLevelName(Level: Integer): string;
begin
  case Level of
    0: Result := TranslateRStr(DispelMagicRStr);
    1: Result := TranslateRStr(DispelMagicRStr) + ' I';
    2: Result := TranslateRStr(DispelMagicRStr) + ' II';
    3: Result := TranslateRStr(DispelMagicRStr) + ' III';
  end;
end;
function TDispelMagicAbility.ExpandName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner) + 1);
end;
function TDispelMagicAbility.GetName(Owner: TAbilityOwner): string;
begin
  Result := GetLevelName(GetLevel(Owner));
  if (Owner <> nil) and not GetEnabled(Owner) then
    Result := Result + ' (' + LowerCase(TranslateRStr(UsedRStr)) + ')';
end;
function TDispelMagicAbility.ExpandCost(Owner: TAbilityOwner): Integer;
begin
  Result := 5;
end;
function TDispelMagicAbility.CanExpand(Owner: TAbilityOwner): Boolean;
begin
  if (Owner.GetAbilitySelectionTypes * FSelectionTypes = []) or (GetLevel(Owner) >= 3) then
  begin
    Result := False;
    Exit;
  end;
  Result := True;
end;
function TDispelMagicAbility.GetSkillPoints(Owner: TAbilityOwner): Integer;
begin
  Result := GetLevel(Owner); Result := Result * 5;
end;
function TDispelMagicAbility.Expand(Owner: TAbilityOwner): Boolean;
var
  Data: TDispelMagicAbilityData;
begin
  Result := False;
  Data := TDispelMagicAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data = nil then
  begin
    Data := TDispelMagicAbilityData.Create(nil);
    Data.FLevel := 1;
    Data.FEnabled := True;
    SetAb(Owner, FAbilityID, 1);
    Owner.AddAbilityData(Data);
    Result := True;
  end
  else if Data.FLevel <> 3 then
  begin
    Result := True;
    Inc(Data.FLevel);
    { Original skips level one when upgrading data created by SetEnabled. }
    if Data.FLevel = 1 then Data.FLevel := 2;
  end;
end;
function TDispelMagicAbility.Remove(Owner: TAbilityOwner): Boolean;
var
  Data: TDispelMagicAbilityData;
begin
  Result := True;
  Data := TDispelMagicAbilityData(Owner.GetAbilityData(FAbilityID));
  if Data <> nil then
  begin
    if Data.FLevel = 1 then
    begin
      SetAb(Owner, FAbilityID, 0);
      Owner.RemoveAbilityData(Data);
    end
    else
      Dec(Data.FLevel);
  end
  else
  begin
    SetAb(Owner, FAbilityID, 0);
    Result := False;
  end;
end;
function TDispelMagicAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then Result := Target.CanDispelEnchantment(Source.FPlayer);
end;
function TDispelMagicAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target);
  if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      TCombatUnit(Target).FUnit.CanDispelEnchantment(Source.GetPlayer);
end;
function TDispelMagicAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
begin
  { Original evaluates dispelling with the healing hit-point formula. }
  if not (dtNone in Defender.GetImmunityTypes) then
  begin
    Result := Defender.GetHits - Defender.GetHitPoints;
    if Result > 5 then Result := 5;
    Result := Result * 100;
    Exit;
  end;
  Result := 0;
end;
procedure TDispelMagicAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  { Original evaluates dispelling with the healing hit-point formula. }
  if (WallSituation = wsNone) and not (dtNone in Defender.GetImmunityTypes) then
  begin
    DamageValues.SourceCost := Defender.GetHits - Defender.GetHitPoints;
    if DamageValues.SourceCost > 5 then DamageValues.SourceCost := 5;
    DamageValues.SourceDamage := DamageValues.SourceCost * 100;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [dtNone];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TDispelMagicAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
begin
  if (WallSituation = wsNone) and CanTouch(Attacker, Defender) then
  begin
    { Original assigns zero benefit, so its prefetch loop emits no commands. }
    DamageValues.SourceCost := 0;
    DamageValues.SourceDamage := DamageValues.SourceCost * 100;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [dtNone];
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TDispelMagicAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TDispelMagicAbilityCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := TDispelMagicAbilityCA.Create(nil);
  Action.Generate(Source, Target, GetDispelMana(TCombatUnit(Source).FUnit));
  Source.FCombat.ExecuteCombatAction(Action);
  Action.Release;
  Result := True;
end;
procedure TDispelMagicAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Target: TCombatObject;
  Command: TFastCombatCommand;
  Values: TAbilityDamageValues;
begin
  for I := 0 to Commands.FSourceSide.GetCount - 1 do
  begin
    Target := Commands.FSourceSide.GetObjects(I);
    if Target.GetEnabled and CanTouch(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, wsNone, Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Target;
        Command.FSourceDV := Values.SourceDamage;
        Command.FTargetDV := 0;
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, 0, Commands.FSource, Target);
        Command.FMoveCost := 0;
        Commands.Add(Command);
      end;
    end;
  end;
end;
function TDispelMagicAbility.CreateCA(ASource: TCombatUnit; Target: TCombatObject): TDispelMagicAbilityCA;
var
  Successful: Boolean; Source: TCombatUnit;
begin
  Result := TDispelMagicAbilityCA.Create(nil);
  Result.Generate(ASource, Target, GetDispelMana(ASource.FUnit));
  if ASource.GetSide = Target.GetSide then Successful := True
  else Successful := CombatTouchRole(ASource, Target);
  if not Successful then Result.FEnchantmentIDs.Clear;
end;
function TDispelMagicAbility.Activate(Owner: TAbilityOwner; var Reason: string): Boolean;
var
  Info: TUnitSelectorAAI;
  Selector: TDispelMagicAbilityUnitSelector;
begin
  if CanActivate(Owner, Reason) then
  begin
    Info := TUnitSelectorAAI.Create(nil);
    Info.FAbilityID := FAbilityID;
    if Owner is TAbstractUnit then Info.FUnitID := TAbstractUnit(Owner).FUnitID
    else Info.FUnitID := 0;
    Selector := TDispelMagicAbilityUnitSelector.Create;
    Selector.FCaption := Format(TranslateRStr(SelectUnitForXRStr), [TranslateRStr(DispelMagicRStr)]);
    Selector.Setup(TAbstractUnit(Owner), TUnitList(Owner.Owner));
    Info.SetUnitSelector(Selector);
    Selector.Release;
    AoWHSMap.FOnActivateAbility.TriggerNotifyEvents(Info);
    Info.Release;
    Result := True;
  end
  else Result := False;
end;
class function TDispelMagicAbilityTE.ClassID: Integer;
begin
  Result := $202F3;
end;
procedure TDispelMagicAbilityTE.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FSourceID, 25);
  Stream.rwByte(FSourcePlayer, 26);
  Stream.rwInteger(FTargetID, 27);
  Stream.rwByte(FTargetPlayer, 28);
end;
function TDispelMagicAbilityTE.Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult;
var
  Count, Mana: Integer;
  Ability: TDispelMagicAbility;
  Enchantments: TEnchantmentList;
  Source, Target: TAbstractUnit;
  X, Y, L: Shortint;
  Success: Boolean;
  I, Chance: Integer;
  Anim: TImageSequenceAnimation;
begin
  inherited Execute(TE);
  Enchantments := TEnchantmentList.Create(nil);
  Source := AoWHSMap.FUnitControl.FindUnit(FSourceID);
  Target := AoWHSMap.FUnitControl.FindUnit(FTargetID);
  Ability := TDispelMagicAbility(AoWHSSet.FAbilityControl.GetAbility(60));
  Success := (Source <> nil) and (Byte(Source.FPlayer) = FSourcePlayer) and
    (Target <> nil) and (Byte(Target.FPlayer) = FTargetPlayer);
  Success := Success and Ability.GetEnabled(Source);
  if Success then
  begin
    Target.ListEnchantments(Enchantments);
    Success := Enchantments.GetCount > 0;
  end;
  if Success then
  begin
    Count := 0;
    Mana := TDispelMagicAbility(AoWHSSet.FAbilityControl.GetAbility(60)).GetDispelMana(Source);
    for I := Enchantments.GetCount - 1 downto 0 do
    begin
      Chance := Enchantments.GetEnchantments(I).DispelChance(Mana);
      if Chance > AoWHSMap.Random(100) then
      begin
        Inc(Count);
        Enchantments.GetEnchantments(I).Dispel;
      end;
    end;
    if Source.FPlayer = AoWHSMap.FSeatedPlayer then
      if Count > 0 then
        AoWHSMap.ShowMessage(Format(TranslateRStr(XSpellsSuccessfullyDispelledRStr), [IntToStr(Count)]))
      else
        AoWHSMap.ShowMessage(TranslateRStr(DispelMagicFailedRStr));
    Ability.SetEnabled(Source, False);
    Target.GetLocation(X, Y, L);
    AoWHSMap.ValidateObservation(FSourcePlayer, X, Y, L, 0);
    if AoWHSMap.Visible(X, Y, L, 0) then
    begin
      Anim := TImageSequenceAnimation.Create(nil);
      Anim.SetImageSequence(Ability.FImageSequences.GetImageSequence(0));
      AoWHSMap.PlaceHX(Anim, X, Y, L);
    end;
    if (Byte(AoWHSMap.FSeatedPlayer) = FSourcePlayer) or AoWHSMap.Watching(X, Y, L, 0) then
      Ability.FSFXLibrary.Play(0);
    Result := erDone;
  end
  else Result := erDoneHalt;
  Enchantments.Free;
end;
function TDispelMagicAbilityUnitSelector.CanSelectUnit(AUnit: TAbstractUnit): Boolean;
begin
  Result := AUnit.CanDispelEnchantment(FPlayer);
end;
function TDispelMagicAbilityUnitSelector.Select: Boolean;
var
  Source, Target: TAbstractUnit;
  Error: string;
  I: Integer;
  Event: TDispelMagicAbilityTE;
begin
  Source := AoWHSMap.FUnitControl.FindUnit(FSourceUnitID);
  if CanSelect(Error) and not AoWHSMap.FPlayers.GetPlayers(Source.FPlayer).GetBusy then
  begin
    I := 0;
    Target := nil;
    while (Target = nil) and (I <> FUnits.GetCount) do
    begin
      if (FSelection and (1 shl I)) <> 0 then Target := FUnits.GetUnit(I);
      Inc(I);
    end;
    if Target <> nil then
    begin
      Event := TDispelMagicAbilityTE.Create(nil);
      Event.FSourceID := Source.FUnitID;
      Event.FSourcePlayer := Source.FPlayer;
      Event.FTargetID := Target.FUnitID;
      Event.FTargetPlayer := Target.FPlayer;
      AoWHSMap.FTokenManager.GetTokenControl(Source.FPlayer).AddEvent(Event);
      Event.Release;
      Result := True;
    end
    else Result := False;
  end
  else Result := False;
end;
constructor TSpellCastingAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 52;
  FAbilityName := TranslateRStr(SpellCastingRStr);
  FAbilityType := atEnhancement;
  FMaxLevel := 5;
  FLevelCosts[1] := 20;
  FLevelCosts[2] := 20;
  FLevelCosts[3] := 20;
  FLevelCosts[4] := 20;
  FLevelCosts[5] := 20;
end;
function TSpellCastingAbility.GetLevelName(Level: Integer): string;
begin
  case Level of
    0: Result := TranslateRStr(SpellCastingRStr);
    1: Result := TranslateRStr(SpellCastingRStr) + ' I';
    2: Result := TranslateRStr(SpellCastingRStr) + ' II';
    3: Result := TranslateRStr(SpellCastingRStr) + ' III';
    4: Result := TranslateRStr(SpellCastingRStr) + ' IV';
    5: Result := TranslateRStr(SpellCastingRStr) + ' V';
  end;
end;
function TSpellCastingAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin Result := [acAction, acCombatAction]; end;
function TSpellCastingAbility.Expand(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited Expand(Owner);
  if Result then
    if (Owner is TAbstractUnit) and (AoWHSMap <> nil) then
      AoWHSMap.FPlayers.GetPlayers(TAbstractUnit(Owner).FPlayer).FMagicControl.Update;
end;
function TSpellCastingAbility.Remove(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited Remove(Owner);
  if Result then
    if (Owner is TAbstractUnit) and (AoWHSMap <> nil) then
      AoWHSMap.FPlayers.GetPlayers(TAbstractUnit(Owner).FPlayer).FMagicControl.Update;
end;
function TSpellCastingAbility.CanActivate(Owner: TAbilityOwner; var Reason: string): Boolean;
begin
  if Owner is THero then Result := True
  else Result := False;
end;
function TSpellCastingAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
begin
  Result := AoWHSSet.FSpellControl.GetSpell(TSpellCC(Command).FSpellID).fcExecuteCombatCommand(Source, Command);
end;
function TSpellCastingAbility.CanCastBreachWallSpell(AUnit: TAbstractUnit): Boolean;
var
  I: Integer;
  Spell: TSpell;
  Info: TSpellCombatInfo;
  Error: string;
  Magic: TPlayerMagicControl;
begin
  if AUnit is THero then
  begin
    Magic := AoWHSMap.FPlayers.GetPlayers(AUnit.FPlayer).FMagicControl;
    Result := Magic.GetCheatEnabled;
    I := Magic.FSpells.Count;
    while not Result and (I <> 0) do
    begin
      Dec(I);
      Spell := AoWHSSet.FSpellControl.GetSpell(Magic.FSpells[I]);
      if (Spell <> nil) and (Spell.FSpellType = stCombat) then
      begin
        Spell.GetCombatInfo(AUnit, Info);
        Result := (dtWall in Info.DamageTypes) and
          THero(AUnit).CanCastCombatSpell(Magic.FSpells[I], Error);
      end;
    end;
  end
  else Result := False;
end;
function TSpellCastingAbility.AICanCastCombatSpell(Source: TCombatUnit): Boolean;
var
  Hero: THero;
  SourceStrength, TargetStrength: Integer;
  Ratio: Single;
begin
  Hero := THero(Source.FUnit);
  Result := (AoWHSMap.FPlayers.GetPlayers(Hero.FPlayer).FPlayerType <> ptHuman) or
    (Hero.FCastingSpellID = 0);
  if Result then
  begin
    SourceStrength := Source.FCombat.FSides[Source.GetSide].FStrength;
    if SourceStrength <= 0 then SourceStrength := 0;
    TargetStrength := Source.FCombat.FSides[Source.GetOpponentSide].FStrength;
    if TargetStrength <= 0 then TargetStrength := 0;
    { Original divides by zero when the opponent strength is zero. }
    Ratio := SourceStrength / TargetStrength;
    if ((Ratio >= 1.5) or (Hero.FCastingSpellID <> 0)) and
      (Ratio >= 1) and (Source.GetHitPoints * Ratio >= 7) then
      Result := False
    else Result := True;
  end;
end;
procedure TSpellCastingAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  I: Integer;
  Spell: TSpell;
  Source: TAbstractUnit;
  Magic: TPlayerMagicControl;
  Values: TAbilityDamageValues;
begin
  FillChar(DamageValues, 20, 0);
  if Attacker is TCombatUnit then
  begin
    Magic := AoWHSMap.FPlayers.GetPlayers(Attacker.GetPlayer).FMagicControl;
    Source := TCombatUnit(Attacker).FUnit;
    for I := Magic.FSpells.Count - 1 downto 0 do
    begin
      Spell := AoWHSSet.FSpellControl.GetSpell(Magic.FSpells[I]);
      if (Spell <> nil) and (sctCombat in Spell.FSpellControlTypes) and
        (Source.GetCastingPointsMax >= Spell.FBaseManaCost) then
      begin
        Spell.fcGetDamageValueEx(Attacker, Defender, WallSituation, Values);
        if DamageValues.SourceDamage < Values.SourceDamage then DamageValues := Values;
      end;
    end;
  end;
end;
procedure TSpellCastingAbility.tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues);
var
  I: Integer;
  Spell: TSpell;
  Source: TAbstractUnit;
  Magic: TPlayerMagicControl;
  Values: TAbilityDamageValues;
begin
  FillChar(DamageValues, 20, 0);
  if Attacker is TCombatUnit then
  begin
    Magic := AoWHSMap.FPlayers.GetPlayers(Attacker.GetPlayer).FMagicControl;
    Source := TCombatUnit(Attacker).FUnit;
    for I := Magic.FSpells.Count - 1 downto 0 do
    begin
      Spell := AoWHSSet.FSpellControl.GetSpell(Magic.FSpells[I]);
      if (Spell <> nil) and (sctCombat in Spell.FSpellControlTypes) and
        (Source.GetCastingPoints >= Spell.FBaseManaCost) then
      begin
        Spell.fcGetDamageValueEx(Attacker, Defender, wsNone, Values);
        if DamageValues.SourceDamage < Values.SourceDamage then DamageValues := Values;
      end;
    end;
  end;
end;
procedure TSpellCastingAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  Combat: TFastCombat;
  Source: TCombatObject;
  Error: string;
  Magic: TPlayerMagicControl;
  I: Integer;
  Spell: TSpell;
begin
  Combat := TFastCombat(Commands.FCombat);
  Source := Commands.FSource;
  if Source is TCombatUnit then
    if (AoWHSMap.FPlayers.GetPlayers(Combat.FCombatData.FPlayers.GetPlayers(Source.FCombatPlayer).FPlayer).FPlayerType <> ptHuman) or
      (THero(TCombatUnit(Source).FUnit).FCastingSpellID = 0) then
      if (Combat.FSides[Source.GetSide].FStrength < Combat.FSides[Source.GetOpponentSide].FStrength * 2) or
        (Source.GetHitPoints < 10) or
        ((Combat.FCombatData.FWallType <> 0) and not Combat.FCombatData.FWallBreached and CanCastBreachWallSpell(TCombatUnit(Source).FUnit)) then
      begin
        Magic := AoWHSMap.FPlayers.GetPlayers(Commands.FSource.GetPlayer).FMagicControl;
        if not Magic.GetCheatEnabled then
        begin
          for I := Magic.FSpells.Count - 1 downto 0 do
          begin
            Spell := AoWHSSet.FSpellControl.GetSpell(Magic.FSpells[I]);
            if (Spell <> nil) and (sctCombat in Spell.FSpellControlTypes) then
              if TCombatUnit(Commands.FSource).FUnit is THero then
                if THero(TCombatUnit(Commands.FSource).FUnit).CanCastSpellInstantly(Spell.FSpellID, Spell.FBaseManaCost, Error) then
                  Spell.fcPrefetchCombatCommands(Commands);
          end;
        end
        else
          for I := 0 to AoWHSSet.FSpellControl.GetCount - 1 do
          begin
            Spell := AoWHSSet.FSpellControl.GetSpell(I);
            if (Spell <> nil) and (sctCombat in Spell.FSpellControlTypes) then
              Spell.fcPrefetchCombatCommands(Commands);
          end;
      end;
end;
class function TRangedAttackCA.ClassID: Integer;
begin
  Result := $202A9;
end;
procedure TRangedAttackCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FAbilityID, 4, 20);
end;
procedure TRangedAttackCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if (CombatObject.FID = FTargetID) and (Viewer.FTime <> 0) then
    AoWHSSet.FAbilityControl.GetAbility(FAbilityID).FImageSequences.ShowLooped(40,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
function TRangedAttackCA.GetName: string;
begin
  Result := AoWHSSet.FAbilityControl.GetAbility(FAbilityID).GetName(nil);
end;
function TRangedAttackCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 1 then
    AoWHSSet.FAbilityControl.GetAbility(FAbilityID).FSFXLibrary.Play(0);
  Result := inherited Play(Viewer);
end;
constructor TRangedAttackAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := [astUnit, astUseItem];
  FAbilityType := atCombat;
end;
function TRangedAttackAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin Result := [acCombatAction]; end;
function TRangedAttackAbility.GetRangeRA(Owner: TAbilityOwner): TCombatRange;
begin
  Result := FRangeRA;
end;
function TRangedAttackAbility.GetDamageRA(Owner: TAbilityOwner): Shortint;
begin
  Result := FDamageRA;
  if (Owner <> nil) and Owner.GetAbEnabled(32) then
    case Owner.GetAbLevel(32) of
      2: Inc(Result);
      3: Inc(Result);
      4: Inc(Result, 2);
    end;
end;
function TRangedAttackAbility.GetAttackRA(Owner: TAbilityOwner): Shortint;
begin
  Result := FAttackRA;
  if (Owner <> nil) and Owner.GetAbEnabled(32) then
    case Owner.GetAbLevel(32) of
      1: Inc(Result);
      2: Inc(Result);
      3: Inc(Result, 2);
      4: Inc(Result, 2);
    end;
end;
function TRangedAttackAbility.GetAttackRepeatRA(Owner: TAbilityOwner): Shortint;
begin
  Result := FAttackRepeatRA;
end;
function TRangedAttackAbility.GetDamageTypesRA(Owner: TAbilityOwner): TDamageTypes;
begin
  Result := FDamageTypesRA.Value;
end;
function TRangedAttackAbility.GetCombatMode(Owner: TAbilityOwner): TCombatMode;
begin
  Result := CombatRangeToCombatMode(GetRangeRA(Owner));
end;
function TRangedAttackAbility.GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures;
begin
  if dtWall in GetDamageTypesRA(Owner) then Result := [wcWallBreaching, wcParticipate]
  else Result := [wcParticipate];
end;
procedure TRangedAttackAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  Strength := LimitedDamage(GetAttackRA(Owner), GetDamageRA(Owner), GetAttackRepeatRA(Owner));
  Types := GetDamageTypesRA(Owner);
end;
function TRangedAttackAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Repeats: Integer;
begin
  Result := StatisticsToLimitedDV(GetAttackRA(Attacker), GetDamageRA(Attacker), GetDamageTypesRA(Attacker),
    Defender.GetHitPoints, Defender.GetDefense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
  Repeats := GetAttackRepeatRA(Attacker);
  Result := Result * Repeats;
end;
procedure TRangedAttackAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Defense, Damage, Repeats: Integer;
begin
  Defense := Defender.GetDefense;
  if WallSituation = wsTarget then Inc(Defense, 2);
  Damage := StatisticsToLimitedDV(GetAttackRA(Attacker), GetDamageRA(Attacker), GetDamageTypesRA(Attacker),
    Defender.GetHitPoints, Defense, Defender.GetResistance, Defender.GetImmunityTypes, Defender.GetProtectionTypes);
  Repeats := GetAttackRepeatRA(Attacker);
  Damage := Damage * Repeats;
  DamageValues.SourceDamage := Damage;
  DamageValues.TargetDamage := 0;
  DamageValues.DamageTypes := GetDamageTypesRA(Attacker);
  { Original leaves both cost fields untouched. }
end;
procedure TRangedAttackAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  DamageTypes, ProtectionTypes, ImmunityTypes: TDamageTypes;
  Damage, Defense, Value, Repeats: Integer;
  Range: TCombatRange;
begin
  Range := GetRangeRA(Attacker.GetAbilityOwner);
  if (WallSituation = wsNone) or (Range in [crMedium, crLong]) or Attacker.GetAbilityEnabled(1) then
  begin
    ProtectionTypes := Defender.GetProtectionTypes;
    ImmunityTypes := Defender.GetImmunityTypes;
    DamageTypes := GetDamageTypesRA(Attacker.GetAbilityOwner);
    Damage := GetDamageRA(Attacker.GetAbilityOwner);
    Defense := Defender.GetDefense;
    if WallSituation = wsTarget then Inc(Defense, 2);
    DamageValues.DamageTypes := GetDamageTypesRA(Attacker.GetAbilityOwner);
    Value := StatisticsToLimitedDV(GetAttackRA(Attacker.GetAbilityOwner), Damage, DamageTypes,
      Defender.GetHitPoints, Defense, Defender.GetResistance, ImmunityTypes, ProtectionTypes);
    Repeats := GetAttackRepeatRA(Attacker.GetAbilityOwner);
    Value := Value * Repeats;
    DamageValues.SourceDamage := Value;
    Value := StatisticsToMaxDamage(Damage, DamageTypes, ProtectionTypes, ImmunityTypes); { Original swaps protection and immunity for maximum damage. }
    Repeats := GetAttackRepeatRA(Attacker.GetAbilityOwner);
    Value := Value * Repeats;
    DamageValues.SourceCost := Value;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TRangedAttackAbility.GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo);
begin
  Info.Attack := GetAttackRA(Owner);
  Info.Damage := GetDamageRA(Owner);
  Info.DamageTypes := GetDamageTypesRA(Owner);
  Info.RepeatCount := GetAttackRepeatRA(Owner);
  Info.TargetTypes := [cttEnemy];
end;
function TRangedAttackAbility.CreateRangedAttackCA(Source, Target: TCombatObject; AttackPenalty: Integer): TRangedAttackCA;
var
  Action: TRangedAttackCA;
begin
  Action := TRangedAttackCA.Create(nil);
  Action.Generate(Source, Target, GetAttackRA(Source.GetAbilityOwner) - AttackPenalty,
    GetDamageRA(Source.GetAbilityOwner), GetDamageTypesRA(Source.GetAbilityOwner));
  Action.FAbilityID := FAbilityID;
  Result := Action;
end;
function TRangedAttackAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Penalty, I: Integer;
  Action: TRangedAttackCA;
begin
  Target := Command.FTarget;
  if TFastCombat(Source.FCombat).GetWallSituation(Source, Target) = wsTarget then Penalty := 2
  else Penalty := 0;
  if Target.GetEnabled then
  begin
    for I := GetAttackRepeatRA(Source.GetAbilityOwner) - 1 downto 0 do
    begin
      Action := CreateRangedAttackCA(Source, Target, Penalty);
      Source.FCombat.ExecuteCombatAction(Action);
      Action.Release;
    end;
    TFastCombatUnit(Source).FState := TFastCombatUnit(Source).FState + [fsVulnerable];
  end;
  Result := True;
end;
procedure TRangedAttackAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  I: Integer;
  Target: TCombatObject;
  Values: TAbilityDamageValues;
  Command: TFastCombatCommand;
begin
  for I := 0 to Commands.FTargetSide.GetCount - 1 do
  begin
    Target := Commands.FTargetSide.GetObjects(I);
    if Target.GetEnabled and fcValidRoundDistance(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, TFastCombat(Commands.FSource.FCombat).GetWallSituation(Commands.FSource, Target), Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Commands.FTargetSide.GetObjects(I);
        Command.FMoveCost := 1;
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, Values.TargetDamage, Commands.FSource, Target);
        Commands.Add(Command);
      end;
    end;
  end;
end;
function TRangedAttackAbility.fcValidRoundDistance(Source, Target: TCombatObject): Boolean;
var
  Distance: Integer;
  Range: TCombatRange;
begin
  Distance := TFastCombat(Source.FCombat).GetRoundDistance;
  Range := GetRangeRA(Source.GetAbilityOwner);
  if Range = crLong then Inc(Distance, 4)
  else if Range = crMedium then Inc(Distance, 2)
  else if Range = crShort then Inc(Distance);
  Result := Distance >= Target.fcRoundDistance;
end;
function CreateRangedAttack(ID: Integer; const Name: string; Attack, Damage, Repeats: Shortint; Range: TCombatRange; DamageTypes: TDamageTypes; Enchantment: Integer): TRangedAttackAbility; var Ability: TRangedAttackAbility; begin Ability := TRangedAttackAbility.Create(nil); Ability.FAbilityID := ID; Ability.FAbilityName := Name; Ability.FRangeRA := Range; Ability.FDamageTypesRA.Value := DamageTypes; Ability.FAttackRA := Attack; Ability.FDamageRA := Damage; Ability.FAttackRepeatRA := Repeats; Result := Ability; end; { Original ignores Enchantment. }
constructor TBoltsAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := [astUnit, astUseItem];
  FAbilityType := atCombat;
  FRangeRA := crMedium;
  FAttackRepeatRA := 1;
end;
function CreateBolts(ID: Integer; const Name: string; Attack: Integer; Damage: Shortint; DamageType: TDamageType; Enchantment: Integer): TBoltsAbility; var Ability: TBoltsAbility; begin Ability := TBoltsAbility.Create(nil); Ability.FAbilityID := ID; Ability.FAbilityName := Name; Ability.FDamageTypesRA.Value := [DamageType]; Ability.FDamageRA := Damage; Ability.FAttackRA := Attack; Result := Ability; end; { Original ignores Enchantment. }
constructor TBreathAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FRangeRA := crShort;
  FAttackRepeatRA := 1;
  FAttackRA := 7;
  FDamageRA := 5;
end;
function CreateBreath(ID: Integer; const Name: string; DamageType: TDamageType; Enchantment: Integer): TBreathAbility; var Ability: TBreathAbility; begin Ability := TBreathAbility.Create(nil); Ability.FAbilityID := ID; Ability.FAbilityName := Name; Ability.FDamageTypesRA.Value := [DamageType]; Result := Ability; end; { Original ignores Enchantment. }
procedure TBreathAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  Strength := LimitedDamage(GetAttackRA(Owner), GetDamageRA(Owner), GetAttackRepeatRA(Owner));
  Strength := Strength * 2;
  Types := GetDamageTypesRA(Owner);
end;
procedure TBreathAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Count: Integer;
  Combat: TFastCombat;
  I: Integer;
  Target: TCombatObject;
begin
  inherited fcGetDamageValueEx(Attacker, Defender, WallSituation, DamageValues);
  if DamageValues.SourceDamage <> 0 then
  begin
    Combat := TFastCombat(Attacker.FCombat);
    Count := 0;
    for I := Combat.FSides[Defender.GetSide].GetCount - 1 downto 0 do
    begin
      Target := Combat.FSides[Defender.GetSide].GetObjects(I);
      if (Target <> Defender) and Target.GetEnabled and
        (Target.FPosition shr 4 = Defender.FPosition shr 4) and
        (Target.fcRoundDistance <= Combat.GetRoundDistance) and
        (FDamageTypesRA.Value - Target.GetImmunityTypes <> []) then
        Inc(Count);
    end;
    if Count <> 0 then
    begin
      if Count > 3 then Count := 3;
      Inc(DamageValues.SourceDamage, Round(DamageValues.SourceDamage * Count / 3));
    end;
  end;
end;
function TBreathAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Combat: TFastCombat;
  Targets: TList;
  Target, Other: TCombatObject;
  I, Count: Integer;
  Action: TRangedAttackCA;
begin
  Result := inherited fcExecuteCombatCommand(Source, Command);
  if Result then
  begin
    Combat := TFastCombat(Source.FCombat);
    Targets := TList.Create;
    Target := Command.FTarget;
    for I := Combat.FSides[Target.GetSide].GetCount - 1 downto 0 do
    begin
      Other := Combat.FSides[Target.GetSide].GetObjects(I);
      if (Other <> Target) and Other.GetEnabled and
        (Other.FPosition shr 4 = Target.FPosition shr 4) and
        (Other.fcRoundDistance <= Combat.GetRoundDistance) and
        (FDamageTypesRA.Value - Other.GetImmunityTypes <> []) then
        Targets.Add(Other);
    end;
    Count := AoWHSMap.Random(2) + 1;
    while (Count <> 0) and (Targets.Count <> 0) do
    begin
      Other := Targets[AoWHSMap.Random(Targets.Count)];
      Action := CreateRangedAttackCA(Source, Other, 2);
      Source.FCombat.ExecuteCombatAction(Action);
      Action.Release;
      Targets.Remove(Other);
      Dec(Count);
    end;
    Targets.Free;
  end;
end;
procedure TBreathAbility.tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues);
begin
  inherited fcGetDamageValueEx(Attacker, Defender, wsNone, DamageValues);
end;
constructor TFlameThrowingAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 30;
  FAbilityName := TranslateRStr(FlameThrowingRStr);
  FAttackRA := 4;
  FDamageRA := 3;
  FDamageTypesRA.Value := [dtFire];
end;
procedure TFlameThrowingAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  Strength := LimitedDamage(GetAttackRA(Owner), GetDamageRA(Owner), GetAttackRepeatRA(Owner));
  Strength := Strength * 2;
  Types := GetDamageTypesRA(Owner);
end;
procedure RegisterEnhancements(Control: TAbilityControl); begin { Original ranged-attack registration at 5576F2EC. } Control.RegisterAbility(CreateBolts(120, TranslateRStr(BlackBoltsRStr), 6, 3, dtDeath, 126)); Control.RegisterAbility(CreateBolts(121, TranslateRStr(MagicBoltsRStr), 7, 3, dtMagic, 124)); Control.RegisterAbility(CreateBolts(122, TranslateRStr(FrostBoltsRStr), 6, 3, dtCold, 125)); Control.RegisterAbility(CreateBolts(123, TranslateRStr(LightningBoltsRStr), 6, 3, dtLightning, -1)); Control.RegisterAbility(CreateBolts(124, TranslateRStr(HolyBoltsRStr), 6, 3, dtHoly, 125)); Control.RegisterAbility(CreateBreath(86, TranslateRStr(FireBreathRStr), dtFire, -1)); Control.RegisterAbility(CreateBreath(87, TranslateRStr(ColdBreathRStr), dtCold, -1)); Control.RegisterAbility(CreateBreath(88, TranslateRStr(BlackBreathRStr), dtDeath, -1));
  Control.RegisterAbility(CreateBreath(89, TranslateRStr(DivineBreathRStr), dtHoly, -1)); Control.RegisterAbility(CreateBreath(90, TranslateRStr(GasBreathRStr), dtPoison, -1)); Control.RegisterAbility(TFlameThrowingAbility.Create(nil)); Control.RegisterAbility(CreateRangedAttack(57, TranslateRStr(ShootJavelinRStr), 5, 5, 2, crLong, [dtPhysical], 122)); Control.RegisterAbility(CreateRangedAttack(58, TranslateRStr(ShootBlackJavelinRStr), 5, 5, 2, crLong, [dtDeath,dtPhysical], 123)); Control.RegisterAbility(CreateRangedAttack(25, TranslateRStr(HurlStonesRStr), 3, 1, 4, crMedium, [dtPhysical], 111)); Control.RegisterAbility(CreateRangedAttack(45, TranslateRStr(FireMusketRStr), 5, 7, 1, crLong, [dtPhysical], 113)); Control.RegisterAbility(CreateRangedAttack(44, TranslateRStr(FireCannonRStr), 5, 8, 1, crLong, [dtPhysical,dtWall], 112));
  Control.RegisterAbility(CreateRangedAttack(24, TranslateRStr(HurlBoulderRStr), 3, 7, 1, crLong, [dtPhysical,dtWall], 110)); Control.RegisterAbility(CreateRangedAttack(62, TranslateRStr(VenomousSpitRStr), 5, 4, 1, crShort, [dtPoison], -1)); Control.RegisterAbility(CreateRangedAttack(31, TranslateRStr(CallFlamesRStr), 5, 4, 1, crMedium, [dtFire], -1)); Control.RegisterAbility(CreateRangedAttack(22, TranslateRStr(ArcheryRStr), 4, 2, 2, crMedium, [dtPhysical], -1)); Control.RegisterAbility(CreateRangedAttack(61, TranslateRStr(PoisonDartsRStr), 4, 1, 3, crMedium, [dtPoison,dtPhysical], 114)); Control.RegisterAbility(CreateRangedAttack(55, TranslateRStr(DoomGazeRStr), 6, 5, 1, crLong, [dtDeath], -1)); end;
procedure UnregisterEnhancementAbilities(Control:TAbilityControl);begin with Control do begin UnregisterAbilityID(120);UnregisterAbilityID(121);UnregisterAbilityID(122);UnregisterAbilityID(123);UnregisterAbilityID(124);UnregisterAbilityID(86);UnregisterAbilityID(87);UnregisterAbilityID(88);UnregisterAbilityID(89);UnregisterAbilityID(90);UnregisterAbilityID(24);UnregisterAbilityID(25);UnregisterAbilityID(30);UnregisterAbilityID(31);UnregisterAbilityID(44);UnregisterAbilityID(45);UnregisterAbilityID(55);UnregisterAbilityID(57);UnregisterAbilityID(58);UnregisterAbilityID(61);UnregisterAbilityID(62);end;end; { $5576F82C }
constructor TCommandAbilityData.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FCommandedUnits := TByteList.Create;
end;
destructor TCommandAbilityData.Destroy;
begin
  FCommandedUnits.Free;
  inherited Destroy;
end;
class function TCommandAbilityData.ClassID: Integer;
begin
  Result := $202AB;
end;
function TCommandAbilityData.GetAbilityID: Integer;
begin
  Result := FAbilityID;
end;
procedure TCommandAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FAbilityID, 20);
  Stream.rwStreamProc(21, FCommandedUnits.LoadFromStream, FCommandedUnits.SaveToStream);
end;
function TCommandAbilityData.CommandingTargetPriority(Combat: TCombat): Integer;
var
  I: Integer;
  Target: TCombatObject;
begin
  Result := 0;
  for I := FCommandedUnits.Count - 1 downto 0 do
  begin
    Target := Combat.FCombatData.FindID(FCommandedUnits.List^[I]);
    if Target <> nil then Inc(Result, Target.GetTargetPriority);
  end;
end;
function TCommandAbilityData.CommandingTargetStrength(Combat: TCombat): Integer;
var
  I: Integer;
  Target: TCombatObject;
begin
  Result := 0;
  for I := FCommandedUnits.Count - 1 downto 0 do
  begin
    Target := Combat.FCombatData.FindID(FCommandedUnits.List^[I]);
    if Target <> nil then Inc(Result, Target.GetTargetStrength);
  end;
end;
class function TCommandedAbilityData.ClassID: Integer;
begin
  Result := $202AD;
end;
function TCommandedAbilityData.GetAbilityID: Integer;
begin
  Result := FAbilityID;
end;
procedure TCommandedAbilityData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FAbilityID, 20);
  Stream.rwInteger(FCommandAbilityID, 21);
  Stream.rwByte(FSourceID, 22);
  Stream.rwByte(FOriginalCombatPlayer, 23);
end;
constructor TCommandedAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityType := atHandicap;
  FSelectionTypes := [];
end;
class function TCommandedAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TCommandedAbilityData;
end;
function TCommandedAbility.Remove(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited Remove(Owner);
  if Result then Owner.RemoveAbilityDataID(FAbilityID);
end;
procedure TCommandedAbility.CombatDone(CombatObject: TCombatObject);
begin
  Remove(CombatObject.GetAbilityOwner);
end;
procedure TCommandedAbility.CombatObjectDestroyed(CombatObject: TCombatObject);
var
  Data: TCommandedAbilityData;
begin
  Data := TCommandedAbilityData(CombatObject.GetAbilityOwner.GetAbilityData(FAbilityID));
  if Data <> nil then
    TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(Data.FCommandAbilityID)).Uncommand(TCombatUnit(CombatObject));
end;
class function TCommandCA.ClassID: Integer;
begin
  Result := $202B3;
end;
procedure TCommandCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FAbilityID, 20);
  Stream.rwBool(FSuccessful, 21);
end;
procedure TCommandCA.Initialize(SourceID, TargetID: Byte; Successful: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FSuccessful := Successful;
end;
procedure TCommandCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  inherited ShowObject(Viewer, CombatObject, Frame, Direction, X, Y, Surface);
  if CombatObject.FID = FSourceID then
    AoWHSSet.FAbilityControl.GetAbility(FAbilityID).FImageSequences.Show(0,
      X + 32, Y + 32, Viewer.FTime, Surface);
end;
procedure TCommandCA.Execute(Combat: TCombat);
var
  Source, Target: TCombatUnit;
  I: Integer;
begin
  if FSuccessful then
  begin
    Source := TCombatUnit(Combat.FCombatData.FindID(FSourceID));
    Target := TCombatUnit(Combat.FCombatData.FindID(FTargetID));
    Source.SetExperience(Source.GetExperience + Target.GetLevel);
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).ResetCommandedUnits(Target);
    for I := 0 to 2 do
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(CommandAbilityIDs[I])).Uncommand(Target);
    if Source.GetSide <> Target.GetSide then
      TCommandAbility(AoWHSSet.FAbilityControl.GetAbility(FAbilityID)).Command(Source, Target);
  end;
end;
function TCommandCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
    AoWHSSet.FAbilityControl.GetAbility(FAbilityID).FSFXLibrary.Play(0);
  if Viewer.FDelay = Viewer.FTime then Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;
constructor TCommandAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FSelectionTypes := [astUnit, astEditor];
end;
class function TCommandAbility.AbilityDataClass: TEObjectClass;
begin
  Result := TCommandAbilityData;
end;
function TCommandAbility.Remove(Owner: TAbilityOwner): Boolean;
begin
  Result := inherited Remove(Owner);
  if Result then Owner.RemoveAbilityDataID(FAbilityID);
end;
procedure TCommandAbility.CombatDone(CombatObject: TCombatObject);
begin
  CombatObject.GetAbilityOwner.RemoveAbilityDataID(FAbilityID);
end;
procedure TCommandAbility.CombatObjectDestroyed(CombatObject: TCombatObject);
begin
  ResetCommandedUnits(TCombatUnit(CombatObject));
end;
procedure TCommandAbility.Command(Source, Target: TCombatUnit); { AbilityDataClass is a class method; the call passes its VMT. }
var
  TargetData: TCommandedAbilityData;
  SourceData: TCommandAbilityData;
  { The returned class is consumed by its constructor. }
begin
  Uncommand(Target);
  { Inline the returned class receiver. }
  TargetData := TCommandedAbilityData(AoWHSSet.FAbilityControl.GetAbility(FCommandedAbilityID).AbilityDataClass.Create(nil));
  TargetData.FAbilityID := FCommandedAbilityID;
  TargetData.FCommandAbilityID := FAbilityID;
  TargetData.FSourceID := Source.FID;
  TargetData.FOriginalCombatPlayer := Target.FCombatPlayer;
  SetAb(Target.FUnit, FCommandedAbilityID, 1);
  Target.FUnit.AddAbilityData(TargetData);
  Target.SetCombatPlayer(Source.FCombatPlayer);
  SourceData := TCommandAbilityData(Source.FUnit.GetAbilityData(FAbilityID));
  if SourceData = nil then
  begin
    SourceData := TCommandAbilityData.Create(nil);
    SourceData.FAbilityID := FAbilityID;
    Source.FUnit.AddAbilityData(SourceData);
  end;
  SourceData.FCommandedUnits.Add(Target.FID);
end;
procedure TCommandAbility.Uncommand(Target: TCombatUnit);
var
  UnitOwner: TAbstractUnit;
  Data: TCommandedAbilityData;
  Source: TCombatUnit;
  SourceData: TCommandAbilityData;
begin
  UnitOwner := Target.FUnit;
  if UnitOwner.GetAbilityEnabled(FCommandedAbilityID) then
  begin
    Data := TCommandedAbilityData(UnitOwner.GetAbilityData(FCommandedAbilityID));
    { Original reads Data before checking it for nil. }
    Source := TCombatUnit(Target.FCombat.FCombatData.FindID(Data.FSourceID));
    if Data <> nil then Target.SetCombatPlayer(Data.FOriginalCombatPlayer);
    AoWHSSet.FAbilityControl.GetAbility(FCommandedAbilityID).Remove(Target.FUnit);
    if Source <> nil then
    begin
      SourceData := TCommandAbilityData(Source.FUnit.GetAbilityData(FAbilityID));
      if SourceData <> nil then SourceData.FCommandedUnits.Remove(Target.FID);
    end;
  end;
end;
procedure TCommandAbility.ResetCommandedUnits(Source: TCombatUnit);
var
  UnitOwner: TAbstractUnit;
  Data: TCommandAbilityData;
  I: Integer;
  Target: TCombatUnit;
begin
  UnitOwner := Source.FUnit;
  if UnitOwner.GetAbilityEnabled(FAbilityID) then
  begin
    Data := TCommandAbilityData(Source.FUnit.GetAbilityData(FAbilityID));
    if Data <> nil then
      for I := Data.FCommandedUnits.Count - 1 downto 0 do
      begin
        Target := TCombatUnit(Source.FCombat.FCombatData.FindID(Data.FCommandedUnits.List^[I]));
        if Target <> nil then Uncommand(Target);
      end;
  end;
end;
function TCommandAbility.CanTouch(Source, Target: TCombatObject): Boolean;
begin
  Result := inherited CanTouch(Source, Target); if Result then
    Result := (Source is TCombatUnit) and (Target is TCombatUnit) and
      (TCombatUnit(Target).FUnit.GetUnitType <> utMachine) and
      not Target.GetAbilityEnabled(107);
end;
function TCommandAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  Result := Result and (Target.GetUnitType <> utMachine);
end;

function TCommandAbility.GetAbilityType: TAbilityType;
begin
  Result := atCombat;
end;
function TCommandAbility.GetDamageValue(Attacker, Defender: TAbstractUnit): Integer;
var
  Probability: Single;
begin
  if CanTouchUnit(Attacker, Defender) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    Result := Round(Defender.GetHitPoints * 200 * Probability);
  end
  else Result := 0;
end;
procedure TCommandAbility.GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes);
begin
  if Owner <> nil then
  begin
    Strength := Round(GetTouchAttack(GetLevel(Owner)) * (TAbstractUnit(Owner).GetAttack * 5) * 0.1);
    Types := [dtNone];
  end;
end;
procedure TCommandAbility.GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if (WallSituation = wsNone) and
    (not Defender.GetAbilityEnabled(1) or Attacker.GetAbilityEnabled(1)) and
    (Defender.GetUnitType <> utMachine) then
  begin
    Probability := TouchRoleProbability(Attacker, Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * 200 * Probability);
    DamageValues.SourceCost := Defender.GetHitPoints * 2;
    DamageValues.TargetDamage := Round(UnitStrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := Defender.GetDamage;
    { Original leaves DamageTypes unchanged on this path. }
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
procedure TCommandAbility.fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues);
var
  Probability: Single;
begin
  if CanTouch(Attacker, Defender) and not (TCombatUnit(Defender).FUnit is TLeader) then
  begin
    Probability := CombatTouchRoleProbability(TCombatUnit(Attacker), Defender);
    DamageValues.SourceDamage := Round(Defender.GetHitPoints * 200 * Probability);
    DamageValues.SourceCost := Defender.GetHitPoints * 2;
    DamageValues.TargetDamage := Round(StrikeDV(Defender, Attacker) * (1 - Probability));
    DamageValues.TargetCost := Defender.GetDamage;
    { Original leaves DamageTypes unchanged on this path. }
  end
  else
  begin
    DamageValues.SourceDamage := 0;
    DamageValues.SourceCost := 0;
    DamageValues.TargetDamage := 0;
    DamageValues.TargetCost := 0;
    DamageValues.DamageTypes := [];
  end;
end;
function TCommandAbility.CreateCommandCA(Source, Target: TCombatUnit): TCommandCA;
begin
  Result := TCommandCA.Create(nil);
  Result.Initialize(Source.FID, Target.FID,
    not (Target.FUnit is TLeader) and CombatTouchRole(Source, Target));
  Result.FAbilityID := FAbilityID;
end;
function TCommandAbility.fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean;
var
  Target: TCombatObject;
  Action: TCommandCA;
  Strike: TStrikeCA;
begin
  Target := Command.FTarget;
  fcValidateMoveOutsideWall(Source, Target);
  Action := CreateCommandCA(TCombatUnit(Source), TCombatUnit(Target));
  Source.FCombat.ExecuteCombatAction(Action);
  if not Action.FSuccessful then
  begin
    Strike := AoWE.CreateStrikeCA(Target, Source, True);
    if Strike <> nil then
    begin
      Source.FCombat.ExecuteCombatAction(Strike);
      Strike.Release;
    end;
  end;
  Action.Release;
  Result := True;
end;
procedure TCommandAbility.fcPrefetchCombatCommands(Commands: TFastCombatCommandList);
var
  Distance, I: Integer;
  Target: TCombatObject;
  Values: TAbilityDamageValues;
  Command: TFastCombatCommand;
begin
  Distance := TFastCombat(Commands.FCombat).GetRoundDistance;
  if Commands.FSource.GetMoves >= 32 then Inc(Distance, 2);
  for I := 0 to Commands.FTargetSide.GetCount - 1 do
  begin
    Target := Commands.FTargetSide.GetObjects(I);
    if Target.GetEnabled and (Target.fcRoundDistance <= Distance) and
      CanTouch(Commands.FSource, Target) then
    begin
      fcGetDamageValueEx(Commands.FSource, Target, wsNone, Values);
      if Values.SourceDamage <> 0 then
      begin
        Command := TFastCombatCommand.Create(FAbilityID);
        Command.FTarget := Commands.FTargetSide.GetObjects(I);
        Command.FExpectedDV := DVtoDEV(Values.SourceDamage, Values.TargetDamage, Commands.FSource, Target);
        Command.FMoveCost := 0;
        Commands.Add(Command);
      end;
    end;
  end;
end;
constructor TDominatedAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 150;
  FAbilityName := TranslateRStr(DominatedRStr);
end;
constructor TDominateAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 28;
  FAbilityName := TranslateRStr(DominateRStr);
  FCommandedAbilityID := 150;
  FSelectionTypes := [astUnit];
end;
function TDominateAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 6;
end;
constructor TCharmedAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 149;
  FAbilityName := TranslateRStr(CharmedRStr);
end;
constructor TCharmAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 148;
  FAbilityName := TranslateRStr(CharmRStr);
  FCommandedAbilityID := 149;
end;
function TCharmAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 5;
end;
function TCharmAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then Result := (Target.GetUnitType = utHumanoid) and (Word(Target.GetRace) <> 11) and not Target.GetAbilityEnabled(129);
end;
function TCharmAbility.CanTouch(Source, ATarget: TCombatObject): Boolean;
var
  Target: TCombatUnit;
begin
  Result := inherited CanTouch(Source, ATarget);
  if Result then
  begin
    with TCombatUnit(ATarget) do
    Result := (FUnit.GetUnitType = utHumanoid) and (Word(FUnit.GetRace) <> 11) and not FUnit.GetAbilityEnabled(129);
  end;
end;
constructor TSeducedAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 48;
  FAbilityName := TranslateRStr(SeducedRStr);
end;
constructor TSeduceAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityID := 29;
  FAbilityName := TranslateRStr(SeduceRStr);
  FCommandedAbilityID := 48;
  FSelectionTypes := [astUnit];
end;
function TSeduceAbility.GetTouchAttack(Level: Integer): Shortint;
begin
  Result := 4;
end;
function TSeduceAbility.CanTouchUnit(Source, Target: TAbstractUnit): Boolean;
begin
  Result := inherited CanTouchUnit(Source, Target);
  if Result then Result := (Target.GetGender = ugMale) and (Target.GetUnitType = utHumanoid);
end;
function TSeduceAbility.CanTouch(Source, ATarget: TCombatObject): Boolean;
var
  Target: TCombatUnit;
begin
  Result := inherited CanTouch(Source, ATarget);
  if Result then
  begin
    with TCombatUnit(ATarget) do
    Result := (FUnit.GetGender = ugMale) and (FUnit.GetUnitType = utHumanoid);
  end;
end;
type
  TRebuildConstructionControl = class(TConstructionControl)
  public
    function GetStructure(AUnit: TAbstractUnit): TStructure;
    procedure GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer); override;
    function CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean; override;
    function Construct(AUnit: TAbstractUnit): Boolean; override;
    class function ID: Integer; override;
  end;
  TBuildRoadsControl = class(TConstructionControl)
  public
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer); override;
    function CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean; override;
    function Construct(AUnit: TAbstractUnit): Boolean; override;
    class function ID: Integer; override;
  end;
class function TRebuildConstructionControl.ID: Integer;
begin
  Result := 1;
end;
function TRebuildConstructionControl.GetStructure(AUnit: TAbstractUnit): TStructure;
var
  X, Y, L: Shortint;
begin
  AUnit.GetLocation(X, Y, L);
  Result := TStructure(AoWHSMap.MapContainer.GetField(X, Y, L).FindNoneTransparentHS(TStructure));
  if Result <> nil then
    if not Result.GetRazed or Result.GetBuilding then Result := nil;
end;
procedure TRebuildConstructionControl.GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer);
var
  Structure: TStructure;
begin
  Structure := GetStructure(AUnit);
  if Structure <> nil then
  begin
    Text := Format(TranslateRStr(RebuildXRStr), [Structure.EditName]);
    Structure.GetRebuildInfo(Gold, Days);
  end
  else
  begin
    Text := Format(TranslateRStr(RebuildXRStr), [TranslateRStr(StructureRStr)]);
    Gold := 0;
    Days := 0;
  end;
end;
function TRebuildConstructionControl.CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean;
begin
  if GetStructure(AUnit) <> nil then Result := inherited CanConstruct(AUnit, Reason)
  else
  begin
    Reason := TranslateRStr(NoRazedStructureFoundRStr);
    Result := False;
  end;
end;
function TRebuildConstructionControl.Construct(AUnit: TAbstractUnit): Boolean;
var
  Reason: string;
begin
  if CanConstruct(AUnit, Reason) then Result := GetStructure(AUnit).Rebuild(AUnit)
  else Result := False;
end;
constructor TBuildRoadsControl.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
end;
destructor TBuildRoadsControl.Destroy;
begin
  inherited Destroy;
end;
class function TBuildRoadsControl.ID: Integer;
begin
  Result := 2;
end;
procedure TBuildRoadsControl.GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer);
begin
  Text := TranslateRStr(BuildRoadsRStr);
  Gold := 0;
  Days := 0;
end;
function TBuildRoadsControl.CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean;
var
  X, Y, L: Shortint;
begin
  AUnit.GetLocation(X, Y, L);
  if L = 0 then Result := inherited CanConstruct(AUnit, Reason)
  else
  begin
    Result := False;
    Reason := Format(TranslateRStr(CannotBuildXInUndergroundRStr), [TranslateRStr(RoadsRStr)]);
  end;
end;
function TBuildRoadsControl.Construct(AUnit: TAbstractUnit): Boolean;
var
  Reason: string;
begin
  if CanConstruct(AUnit, Reason) then
  begin
    AoWHSMap.FSelectedArmy.SelectBuildRoad(AUnit);
    Result := True;
  end
  else Result := False;
end;
function CanConstructRoad(Player: Shortint; Field: TAoWMapField): Boolean;
begin Result := (Player = Field.GetPlayer) or (Field.GetPlayer = -1); Result := Result and (Field.TerrainType in [1..5]); Result := Result and not (Field.OverlayType in [0, 2, 4, 5]); Result := Result and (Field.FindNoneTransparentHS(TStructure) = nil); end; { Original shared helper at $55770FF0. }
{ Lays a road on the field for the player (TMoveArmyTE, mmBuildRoads); original $55771068. }
function ConstructRoad(Player: Shortint; Field: TAoWMapField): Boolean;
begin if CanConstructRoad(Player, Field) then begin AoWHSMap.ClearTerrain(Field.Xhx, Field.Yhx, Field.Lhx, 0, -1); if AoWHSSet.RoadControl.Place(AoWHSMap.MapContainer, Field.Xhx, Field.Yhx, Field.Lhx, Field.TerrainType) = nil then raise Exception.Create('Build Road Failure'); AoWHSMap.FPlayers.GetPlayers(Player).SetGems(AoWHSMap.FPlayers.GetPlayers(Player).FGems - 10); Result := True; end else Result := False; end;
function RoadConstructionCost(Player: Shortint; Path: TMovepath; MovePoints: Integer): Integer;
var I, Points: Integer; Field: TAoWMapField; begin Result := 0; I := Path.Count; Points := 0; while (I <> 0) and (Points <= MovePoints) do begin Dec(I); Inc(Points, Path[I].Flag); if Points <= MovePoints then begin Field := TAoWMapField(AoWHSMap.MapContainer.GetFieldXYL(Path[I].XYL)); if CanConstructRoad(Player, Field) then Inc(Result, 10); end; end; end;
procedure TConstructionControl.GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer);
begin
  Text := '';
  Gold := 0;
  Days := 0;
end;
function TConstructionControl.CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean;
var
  Gold, Days: Integer;
  Text: string;
begin
  GetInfo(AUnit, Text, Gold, Days);
  if AoWHSMap.FPlayers.GetPlayers(AUnit.FPlayer).FGems < Gold then
  begin
    Reason := TranslateRStr(NotEnoughGoldRStr);
    Result := False;
  end
  else Result := True;
end;
function TConstructionControl.Construct(AUnit: TAbstractUnit): Boolean;
begin
  Result := False;
end;
class function TConstructionControl.ID: Integer;
begin Result := 0; end;
function TConstructionControlList.GetConstructionControl(Index: Integer): TConstructionControl;
begin
  Result := TConstructionControl(FChildren.List^[Index]);
end;
function TConstructionControlList.FindID(ID: Integer): TConstructionControl;
var
  I: Integer;
  Control: TConstructionControl;
begin
  Result := nil;
  I := GetCount;
  while (Result = nil) and (I <> 0) do
  begin
    Dec(I);
    { Read the list again after the virtual ID call. }
    if TConstructionControl(FChildren.List^[I]).ID = ID then Result := TConstructionControl(FChildren.List^[I]);
  end;
end;
constructor TConstructAbility.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FAbilityName := TranslateRStr(ConstructRStr);
  FAbilityID := 125;
  FAbilityType := atEnhancement;
  FSelectionTypes := [astUnit];
  FConstructionControls := TConstructionControlList.Create(nil);
  RegisterConstructionControl(TRebuildConstructionControl.Create(nil));
  RegisterConstructionControl(TBuildRoadsControl.Create(nil));
end;
destructor TConstructAbility.Destroy;
begin
  FConstructionControls.Free;
  inherited Destroy;
end;
function TConstructAbility.GetControlType(Owner: TAbilityOwner): TAbilityControlType;
begin Result := [acAction]; end;
function TConstructAbility.CanActivate(Owner: TAbilityOwner; var Reason: string): Boolean;
begin
  if Owner is TAbstractUnit then Result := True
  else Result := False;
end;
procedure TConstructAbility.RegisterConstructionControl(Control: TConstructionControl);
var
  ControlID: Integer;
begin
  { Pass the control ID directly without retaining a local. }
  if FConstructionControls.FindID(Control.ID) <> nil then
    raise Exception.Create('Construction Control ID already used');
  Control.SetOwner(FConstructionControls);
end;
procedure RegisterAbilities(Control: TAbilityControl); begin AoWEngine.RegisterEClasses([TCosmeticSurgeryEnchantment, TLeadershipAbilityData, TDispelMagicAbilityCA]); AoWEngine.RegisterEClasses([TDurationAbilityData, TMultiLevelAbilityData, TRangedAttackCA, TSelfDestructCA, TStrikeCA]); AoWEngine.RegisterEClasses([TUnitEnchantmentAbilityData, TUnitEnchantment, TDispelMagicAbilityTE, TPossessedAbilityData]); AoWEngine.RegisterEClasses([TCommandCA, TCommandedAbilityData, TCommandAbilityData, THealingTE, TDispelMagicAbilityData]); AoWEngine.RegisterEClasses([TPossessCA, TWebCA, THealingCA, TEntangleCA, THealingAbilityData, TTurnUndeadCA, TInvokeDeathCA]);
  Control.RegisterAbility(TLeadershipAbility.Create(nil)); Control.RegisterAbility(TEntangleAbility.Create(nil)); Control.RegisterAbility(TWebAbility.Create(nil)); Control.RegisterAbility(TSelfDestructAbility.Create(nil)); Control.RegisterAbility(TRoundAttackAbility.Create(nil)); Control.RegisterAbility(TCharmAbility.Create(nil)); Control.RegisterAbility(TCharmedAbility.Create(nil)); Control.RegisterAbility(TDominateAbility.Create(nil)); Control.RegisterAbility(TDominatedAbility.Create(nil));
  Control.RegisterAbility(TSeduceAbility.Create(nil)); Control.RegisterAbility(TSeducedAbility.Create(nil)); Control.RegisterAbility(THealingAbility.Create(nil)); Control.RegisterAbility(TSpellCastingAbility.Create(nil)); Control.RegisterAbility(TTurnUndeadAbility.Create(nil)); Control.RegisterAbility(TInvokeDeathAbility.Create(nil)); Control.RegisterAbility(TConstructAbility.Create(nil)); Control.RegisterAbility(TDispelMagicAbility.Create(nil)); Control.RegisterAbility(TWallCrushingAbility.Create(nil)); Control.RegisterAbility(TTransportAbility.Create(nil)); Control.RegisterAbility(TPossessAbility.Create(nil)); Control.RegisterAbility(TPossessedAbility.Create(nil)); RegisterEnhancements(Control); RegisterTouches(Control); end;
procedure UnregisterCoreAbilities(Control:TAbilityControl);begin with Control do begin AoWEngine.UnregisterEClasses([TCosmeticSurgeryEnchantment, TLeadershipAbilityData]);AoWEngine.UnregisterEClasses([TDurationAbilityData, TMultiLevelAbilityData, TRangedAttackCA, TSelfDestructCA, TStrikeCA, TDispelMagicAbilityCA]);AoWEngine.UnregisterEClasses([TUnitEnchantmentAbilityData, TUnitEnchantment, TDispelMagicAbilityTE]);AoWEngine.UnregisterEClasses([TCommandCA, TCommandedAbilityData, TCommandAbilityData, THealingTE, TDispelMagicAbilityData]);AoWEngine.UnregisterEClasses([TPossessCA, TWebCA, THealingCA, TEntangleCA, THealingAbilityData, TInvokeDeathCA]);UnregisterAbilityID(86);UnregisterAbilityID(87);UnregisterAbilityID(88);UnregisterAbilityID(89);UnregisterAbilityID(90);UnregisterAbilityID(114);UnregisterAbilityID(40);UnregisterAbilityID(27);UnregisterAbilityID(65);UnregisterAbilityID(148);UnregisterAbilityID(149);UnregisterAbilityID(28);UnregisterAbilityID(150);UnregisterAbilityID(29);
UnregisterAbilityID(48);UnregisterAbilityID(22);UnregisterAbilityID(47);UnregisterAbilityID(46);UnregisterAbilityID(52);UnregisterAbilityID(38);UnregisterAbilityID(35);UnregisterAbilityID(146);UnregisterAbilityID(147);UnregisterAbilityID(125);UnregisterAbilityID(60);UnregisterAbilityID(117);UnregisterAbilityID(50);UnregisterAbilityID(106);UnregisterAbilityID(107);UnregisterEnhancementAbilities(Control);UnregisterTouchAbilities(Control);end;end; { $557717A4 }
function TAbilityPlugIn.Name: string;
begin
  Result := AbilitiesRStr;
end;
function TAbilityPlugIn.Initialize(AEngine: Engine.TEngine): Boolean;
begin
  if AEngine is TAoWEngine then Result := inherited Initialize(AEngine)
  else Result := False;
end;
function TAbilityPlugIn.Finalize(AEngine: Engine.TEngine): Boolean;
begin
  AddRef;
  Result := inherited Finalize(AEngine);
  Release;
end;