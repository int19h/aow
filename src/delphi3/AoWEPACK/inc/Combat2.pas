destructor TCombatTypeRequestEventLog.Destroy;
var Obj: TObject;
begin
  SetTokenEvent(nil);
  Obj := TObject(FArmyID);
  if Obj <> nil then Obj.Free;
  inherited Destroy;
end;

procedure TCombatTypeRequestEventLog.SetTokenEvent(Event: TTokenEvent);
begin
  { Original releases the old token before retaining its replacement. }
  if FTokenEvent <> nil then FTokenEvent.Release;
  FTokenEvent := TEObject(Event);
  if FTokenEvent <> nil then FTokenEvent.AddRef;
end;

function TCombatTypeRequestEventLog.Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean;
begin
  Result := inherited Execute(Mode, Trigger, Done);
end;

procedure TCombatTypeRequestEventLog.Select(CombatType: TCombatType);
begin FCombatType := CombatType; end;

procedure TCombatTypeRequestEventLog.SetCenterLocation(X, Y, L: Byte);
begin
  FX := X;
  FY := Y;
  FL := L;
end;

constructor TCombatParty.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FArmy := TArmy.Create(nil); end;

destructor TCombatParty.Destroy;
begin
  FArmy.Deactivate;
  FArmy.Free;
  inherited Destroy;
end;

class function TCombatParty.ClassID: Integer;
begin Result := $202A2; end;

procedure TCombatParty.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FX, $0B);
  Stream.rwInteger(FY, $0C);
  Stream.rwInteger(FL, $0D);
  Stream.rwByte(FPlayerIndex, $0E);
  Stream.rwData(FWall, 1, $0F);
  Stream.rwByte(FPosition, $10);
end;

procedure TCombatParty.Activate(Combat: Integer);
begin
  FArmy.SetPlayer(
    TCombatPlayerList(TCombat(Combat).FCombatData.FPlayers).GetPlayers(FPlayerIndex).FPlayer);
end;

procedure TCombatParty.Deactivate(Combat: Integer);
begin end;

function TCombatPartyList.GetControlStyle: Engine.TEControlStyles;
begin Result := [csSaveLoad, csArrayMode]; end;

function TCombatPartyList.CreateParty(Combat: Integer; Position, CombatPlayerIndex: Byte; X, Y, L, Army: Integer): TCombatParty;
var Party: TCombatParty;
begin
  if GetParty(Position) = nil then
  begin
    Party := TCombatParty.Create(nil);
    Party.FPlayerIndex := CombatPlayerIndex;
    Party.FPosition := Position;
    Party.FX := X;
    Party.FY := Y;
    Party.FL := L;
    Party.SetArrayOwner(Self, Position);
    TArmy(Party.FArmy).SetXYL(Byte(X), Byte(Y), L);
    TArmy(Party.FArmy).SetPlayer(
      TCombatPlayerList(TCombatData(TCombat(Combat).FCombatData).FPlayers).
        GetPlayers(Shortint(CombatPlayerIndex)).FPlayer);
    if Army <> 0 then TArmy(Party.FArmy).AssignSettings(TArmy(Army));
    TArmy(Party.FArmy).Activate;
  end
  else raise Exception.Create('CombatParty already exists!');
  Result := Party;
end;

function TCombatPartyList.GetParty(Position: Byte): TCombatParty;
begin if Position < FChildren.Count then Result := TCombatParty(FChildren.List^[Position]) else Result := nil; end;

procedure TCombatPartyList.Activate(Combat: Integer);
var I: Integer;
begin
  for I := 0 to FChildren.Count - 1 do
    if FChildren.List^[I] <> nil then
      TCombatParty(FChildren.List^[I]).Activate(Combat);
end;

procedure TCombatPartyList.Deactivate(Combat: Integer);
var I: Integer;
begin
  for I := 0 to FChildren.Count - 1 do
    if FChildren.List^[I] <> nil then
      TCombatParty(FChildren.List^[I]).Deactivate(Combat);
end;

class function TCombatPlayer.ClassID: Integer;
begin Result := $202A0; end;

procedure TCombatPlayer.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(Byte(FPlayer), $14);
  Stream.rwByte(FIndependentRelation, $15);
  Stream.rwData(FSideIndex, 1, $16);
end;

constructor TCombatPlayerList.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); end;

destructor TCombatPlayerList.Destroy;
begin inherited Destroy; end;

function TCombatPlayerList.GetPlayers(Index: Shortint): TCombatPlayer;
begin Result := TCombatPlayer(FChildren.List^[Index]); end;

function TCombatPlayerList.IndexOfPlayer(PlayerNumber: Byte): Integer;
begin
  Result := FChildren.Count;
  while Result <> 0 do
  begin
    Dec(Result);
    if PlayerNumber = Byte(TCombatPlayer(FChildren.List^[Result]).FPlayer) then Exit;
  end;
  Result := -1;
end;

function TCombatPlayerList.IndexOf(PlayerNumber, Relation: Byte): Integer;
var P: TCombatPlayer;
begin
  Result := FChildren.Count;
  while Result <> 0 do
  begin
    Dec(Result);
    P := TCombatPlayer(FChildren.List^[Result]);
    if (Shortint(PlayerNumber) = P.FPlayer) and (P.FIndependentRelation = Relation) then Exit;
  end;
  Result := -1;
end;

procedure TCombatPlayerList.Delete(Index: Integer);
begin GetPlayers(Shortint(Index)).Free; end;

constructor TCombatData.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FPlayers := TCombatPlayerList.Create(nil);
  FParties := TCombatPartyList.Create(nil);
  FCombatObjects := TENode.Create(nil);
  FDefeatedLeaders := Integer(TByteList.Create);
  FTurnOrder := TByteList.Create;
  FInvolvedLeaders := Integer(TByteList.Create);
end;

destructor TCombatData.Destroy;
begin
  TObject(FParties).Free;
  TObject(FPlayers).Free;
  FCombatObjects.Free;
  TObject(FDefeatedLeaders).Free;
  TObject(FInvolvedLeaders).Free;
  TObject(FTurnOrder).Free;
  inherited Destroy;
end;

class function TCombatData.ClassID: Integer;
begin Result := $202A3; end;

procedure TCombatData.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FX, $0A);
  Stream.rwInteger(FY, $0B);
  Stream.rwInteger(FL, $0C);
  Stream.rwData(FImmunityTypes, 2, $0D);
  Stream.rwByte(Byte(FAttackerPlayer), $0E);
  Stream.rwByte(Byte(FDefenderPlayer), $0F);
  Stream.rwData(FCombatResult, 1, $10);
  Stream.rwInteger(FRound, $11);
  Stream.rwEObject(TEObject(FPlayers), $12);
  Stream.rwEObject(FCombatObjects, $13);
  Stream.rwEObject(TEObject(FParties), $14);
  Stream.rwString(FHeader, $15);
  Stream.rwInteger(FAttackerX, $16);
  Stream.rwInteger(FAttackerY, $17);
  Stream.rwInteger(FAttackerL, $18);
  Stream.rwStreamProc($19, TByteList(FDefeatedLeaders).LoadFromStream, TByteList(FDefeatedLeaders).SaveToStream);
  Stream.rwStreamProc($1A, TByteList(FTurnOrder).LoadFromStream, TByteList(FTurnOrder).SaveToStream);
  Stream.rwData(FWallType, 1, $1B);
  Stream.rwBool(FWallBreached, $1C);
  Stream.rwStreamProc($1D, TByteList(FInvolvedLeaders).LoadFromStream, TByteList(FInvolvedLeaders).SaveToStream);
end;

function TCombatData.GetSideLeaderInvolved(Side: Byte): Boolean;
var I: Integer;
begin
  Result := False;
  I := TByteList(FInvolvedLeaders).Count;
  while not Result and (I <> 0) do
  begin
    Dec(I);
    Result := TCombatPlayerList(FPlayers).GetPlayers(Shortint(TByteList(FInvolvedLeaders)[I])).FSideIndex = Side;
  end;
end;

procedure TCombatData.MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject);
begin
  inherited MsgProc(Msg, Sender);
  FCombatObjects.MsgProc(Msg, Sender);
  TEObject(FParties).MsgProc(Msg, Sender);
end;

function TCombatData.GetCount: Integer;
begin
  Result := FCombatObjects.FChildren.Count;
end;

function TCombatData.GetObjects(Index: Integer): TCombatObject;
begin
  Result := TCombatObject(FCombatObjects.FChildren.List^[Index]);
end;

procedure TCombatData.Clear;
begin
  inherited Clear;
  TByteList(FTurnOrder).Clear;
  TCombatPlayerList(FPlayers).Clear;
  FCombatObjects.Clear;
  TCombatPartyList(FParties).Clear;
end;

function TCombatData.IndexOfID(ID: Integer): Integer;
begin
  for Result := FCombatObjects.Count - 1 downto 0 do
    if TCombatObject(FCombatObjects.FChildren.List^[Result]).FID = ID then Exit;
  Result := -1;
end;

function TCombatData.FindID(ID: Integer): TCombatObject;
var
  I: Integer;
begin
  I := FCombatObjects.FChildren.Count;
  while I <> 0 do
  begin
    Dec(I);
    if TCombatObject(FCombatObjects.FChildren.List^[I]).FID = ID then
    begin
      Result := TCombatObject(FCombatObjects.FChildren.List^[I]);
      Exit;
    end;
  end;
  Result := nil;
end;

function TCombatData.FindPosition(Position: Byte): TCombatObject;
var
  I: Integer;
begin
  Result := nil;
  I := FCombatObjects.FChildren.Count;
  while (I <> 0) and (Result = nil) do
  begin
    Dec(I);
    if Position = TCombatObject(FCombatObjects.FChildren.List^[I]).FPosition then
      Result := TCombatObject(FCombatObjects.FChildren.List^[I]);
  end;
end;



























































procedure TCombatData.AddObject(CombatObject: TCombatObject);
begin
  Assert((FindID(CombatObject.FID) = nil) and (FindPosition(CombatObject.FPosition) = nil),
    'CombatObject Position/ID double defined');
  CombatObject.SetOwner(FCombatObjects);
end;

constructor TCombatLogbook.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FRefCount := 1;
  FActions := TCombatActionList.Create(nil);
  FFinalData := TCombatData.Create(nil);
  FInitialData := TCombatData.Create(nil);
  FPlayerEliminated := False;
end;

destructor TCombatLogbook.Destroy;
begin
  Clear;
  TObject(FActions).Free;
  TObject(FFinalData).Free;
  TObject(FInitialData).Free;
  inherited Destroy;
end;

procedure TCombatLogbook.SetInitialData(Data: TCombatData);
begin FInitialData.Assign(Data,AoWEngine); end;

procedure TCombatLogbook.SetFinalData(Data: TCombatData);
begin FFinalData.Assign(Data,AoWEngine); end;

procedure TCombatLogbook.Clear;
begin
  TEObject(FFinalData).Clear;
  TEObject(FInitialData).Clear;
  TEObject(FActions).Clear;
end;

class function TCombatLogbook.ClassID: Integer;
begin Result := $202A5; end;

function TCombatLogbook.AddRef: Integer;
begin Inc(FRefCount); Result := FRefCount; end;

function TCombatLogbook.Release: Integer;
var RefCount: Integer;
begin
  Dec(FRefCount);
  RefCount := FRefCount;
  Result := RefCount;
  if RefCount = 0 then Destroy;
end;

procedure TCombatLogbook.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwEObject(TEObject(FInitialData), 5);
  Stream.rwEObject(TEObject(FFinalData), 6);
  Stream.rwEObject(TEObject(FActions), 7);
  Stream.rwBool(FPlayerEliminated, 8);
end;

destructor TCombatEventLog.Destroy;
var L: TCombatLogbook;
begin
  L := TCombatLogbook(FLogbook);
  if L <> nil then begin L.Release; FLogbook := nil; end;
  inherited Destroy;
end;

class function TCombatEventLog.ClassID: Integer;
begin Result := $202E2; end;

procedure TCombatEventLog.SetCombatLogbook(Logbook: TCombatLogbook);
var Old: TCombatLogbook;
begin
  Old := FLogbook;
  if Old <> Logbook then
  begin
    if Old <> nil then Old.Release;
    FLogbook := Logbook;
    if FLogbook <> nil then FLogbook.AddRef;
  end;
end;

procedure TCombatEventLog.ReadWrite(Stream: Engine.TEStorageStream);
begin inherited ReadWrite(Stream); Stream.rwCreateEObject(FLogbook, nil, $14); end;

function TCombatEventLog.GetTextColor: TColor;
var Data: TCombatData;
begin
  Data := FLogbook.FFinalData;
  if TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer <> 0 then
    Result := RaceColors[AoWHSMap.FPlayers.GetPlayers(Shortint(TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer)).FPlayerRace]
  else Result := RaceColors[12];
end;

function TCombatEventLog.GetLeftIcon: Integer;
var Data: TCombatData;
begin
  Data := FLogbook.FFinalData;
  if TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer <> 0 then
    Result := AoWHSMap.FPlayers.GetPlayers(Shortint(TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer)).FPlayerRace
  else Result := 12;
end;

function TCombatEventLog.GetMiddleIcon: Integer;
begin Result := $0D; end;

function TCombatEventLog.GetRightIcon: Integer;
var Data: TCombatData;
begin
  Data := FLogbook.FFinalData;
  if TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer <> 0 then
    Result := AoWHSMap.FPlayers.GetPlayers(Shortint(TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FDefenderPlayer).FPlayer)).FPlayerRace
  else Result := 12;
end;

function TCombatEventLog.GetText: string;
begin

  Result := TCombatData(TCombatLogbook(FLogbook).FFinalData).FHeader;
end;

procedure TCombatEventLog.PlayLoggedSFX(Logbook: TEventLogbook);
begin
  if TCombatPlayerList(FLogbook.FInitialData.FPlayers).IndexOfPlayer(AoWHSMap.FSeatedPlayer) <> -1 then
    PlaySample('SFX\EVENTS\ROLL.WAV')
  else PlaySample('SFX\EVENTS\NEWEVENT.WAV');
end;

function TCombatEventLog.Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean;
var ShowCombat: Boolean; Data: TCombatData;
begin
  Result := False;
  case Trigger of
    etUser:
      begin
        AoWHSMap.TriggerExecuteEventLog(Self, False, Done);
        Result := True;
      end;
    etEvent, etNewTurn:
      begin
        if TCombatPlayerList(FLogbook.FInitialData.FPlayers).IndexOfPlayer(AoWHSMap.FSeatedPlayer) <> -1 then
        begin
          Data := FLogbook.FInitialData;
          ShowCombat := TCombatPlayerList(Data.FPlayers).GetPlayers(Data.FAttackerPlayer).FPlayer = AoWHSMap.FSeatedPlayer;
          ShowCombat := ShowCombat or (AoWHSMap.FRequestCombatType and
            (AoWHSMap.FConnectionType = pcEmail) and
            (TCombatPlayerList(FLogbook.FInitialData.FPlayers).GetPlayers(FLogbook.FInitialData.FDefenderPlayer).FPlayer = AoWHSMap.FSeatedPlayer));
          ShowCombat := ShowCombat or ((Trigger = etEvent) and (AoWHSMap.FPlayMode = pmTurn) and
            (wpCombat in TAoWRegistry(AoWEngine.FRegistry).GetClassicWindowPopupEvents));
          ShowCombat := ShowCombat or ((Trigger = etEvent) and (AoWHSMap.FPlayMode = pmSimultaneous) and
            (wpCombat in TAoWRegistry(AoWEngine.FRegistry).GetSimultaneousWindowPopupEvents));
          ShowCombat := ShowCombat and (FLogbook.FCombatResult <> crNoDefenders);
        end
        else ShowCombat := False;
        ShowCombat := ShowCombat or FLogbook.FPlayerEliminated;
        if ShowCombat then
        begin
          AoWHSMap.TriggerExecuteEventLog(Self, False, Done);
          Result := True;
        end
        else Result := False;
      end;
  end;
end;

procedure TCombatEventLog.ViewLocation;
begin
  with FLogbook.FFinalData do CenterViewTo(FX, FY, FL);
end;

procedure DistributeCombatEvent(Logbook: TCombatLogbook; Execute: Boolean);
var
  Data: TCombatData;
  I: Integer;
  Event: TCombatEventLog;
begin
  Data := TCombatData(Logbook.FFinalData);
  for I := 1 to AoWHSMap.FPlayers.GetCount - 1 do
    if AoWHSMap.VisibleForPlayer(
      Data.FX, Data.FY, Data.FL, I) or
      (TCombatPlayerList(TCombatData(Logbook.FInitialData).FPlayers).IndexOfPlayer(I) <> -1) then
    begin
      Event := TCombatEventLog.Create(nil);
      Event.SetCombatLogbook(Logbook);
      AoWHSMap.FPlayers.GetPlayers(I).FEventLogbook.AddEvent(Event);
      if Execute and (I = AoWHSMap.FSeatedPlayer) and
        (AoWHSMap.FPlayers.GetPlayers(I).FPlayerType = ptHuman) and
        (TCombatData(Logbook.FFinalData).FCombatResult <> 6) then
        Event.Execute(False, etEvent, nil);
      Event.Release;
    end;
end;

constructor TCombatViewer.Create;
begin
  inherited Create;
  FCombat := TCombat.Create(nil);
  FTime := -1;
  FSpeed := 5;
  FDelay := 5;
end;

destructor TCombatViewer.Destroy;
begin
  if vsInitialized in FStatus then Finalize;
  TObject(FCombat).Free;
  inherited Destroy;
end;

procedure TCombatViewer.Initialize(Logbook: TCombatLogbook);
begin
  if vsInitialized in FStatus then Finalize;
  FStatus := [vsInitialized];
  FLogbook := Logbook;
  FLogbook.AddRef;
  FPosition := 0;
  FTime := -1;
  TCombatData(FCombat.FCombatData).Assign(Logbook.FInitialData, AoWEngine);
  FCombat.Activate;
  FDelay := FSpeed;
end;

procedure TCombatViewer.Finalize;
begin
  if vsInitialized in FStatus then
  begin
    TCombat(FCombat).Deactivate;
    TCombat(FCombat).Clear;
    TCombatLogbook(FLogbook).Release;
    FLogbook := nil;
    FStatus := FStatus - [vsInitialized];
  end;
end;

function TCombatViewer.GetEndPosition: Integer;
begin Result := TCombatActionList(TCombatLogbook(FLogbook).FActions).Count + 1; end;

procedure TCombatViewer.SetSpeed(Speed: Byte);
begin if Speed = 0 then Speed := 1; FSpeed := Speed; end;

procedure TCombatViewer.SetPosition(Position: Integer);
begin
  if vsInitialized in FStatus then
  begin
    FTime := -1;
    if Position > GetEndPosition then Position := GetEndPosition;
    if (Position > 0) and (Position <= FLogbook.FActions.Count) then
    begin
      FCombat.Deactivate;
      TCombatData(FCombat.FCombatData).Assign(FLogbook.FInitialData, AoWEngine);
      FCombat.Activate;
      FPosition := 0;
      while Position > FPosition do
      begin
        Inc(FPosition);
        if Position <> FPosition then FLogbook.FActions.GetCombatActions(FPosition-1).Execute(FCombat);
      end;
    end
    else if Position = 0 then
    begin
      FPosition := 0;
      FCombat.Deactivate;
      TCombatData(FCombat.FCombatData).Assign(FLogbook.FInitialData, AoWEngine);
      FCombat.Activate;
    end
    else
    begin
      FPosition := GetEndPosition;
      FCombat.Deactivate;
      TCombatData(FCombat.FCombatData).Assign(FLogbook.FFinalData, AoWEngine);
      FCombat.Activate;
    end;
  end
  else FPosition := Position;
end;

procedure TCombatViewer.Play;
begin FStatus := (FStatus + [vsPlaying]) - [vsPaused]; end;

procedure TCombatViewer.Pause;
begin FStatus := FStatus + [vsPaused]; end;

procedure TCombatViewer.Update;
var Playing: Boolean;
begin
  if (FStatus * [vsInitialized, vsPlaying, vsPaused] = [vsInitialized, vsPlaying]) and
    (GetEndPosition <> FPosition) then
  begin
    Playing := False;
    if FPosition = 0 then
    begin
      Inc(FTime);
      if FTime >= FDelay then
      begin
        FPosition := 1;
        FTime := -1;
      end;
    end;
    while (FPosition > 0) and
      (FPosition <= TCombatActionList(TCombatLogbook(FLogbook).FActions).Count) and not Playing do
    begin
      Inc(FTime);
      Playing := TCombatActionList(TCombatLogbook(FLogbook).FActions).GetCombatActions(FPosition - 1).Play(Self);
      if not Playing then
      begin
        Inc(FPosition);
        FDelay := FSpeed;
        FTime := -1;
      end;
    end;
    if GetEndPosition = FPosition then SetPosition(GetEndPosition);
  end;
end;

procedure TCombatViewer.ShowObject(CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if TCombatActionList(TCombatLogbook(FLogbook).FActions).Count >= FPosition then
    TCombatActionList(TCombatLogbook(FLogbook).FActions).GetCombatActions(FPosition - 1).ShowObject(Self, TCombatObject(CombatObject), Frame, Direction, X, Y, Surface)
  else TCombatObject(CombatObject).Show(Frame, Direction, X, Y, Surface);
end;

procedure TCombatViewer.ShowFieldObject(CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if (FPosition > 0) and (FPosition <= TCombatActionList(TCombatLogbook(FLogbook).FActions).Count) then
    TCombatActionList(TCombatLogbook(FLogbook).FActions).GetCombatActions(FPosition - 1).ShowFieldObject(Self, TCombatObject(CombatObject), Frame, Direction, X, Y, Surface)
  else TCombatObject(CombatObject).Show(Frame, Direction, X, Y, Surface);
end;

procedure TCombatViewer.ShowFightingObjects(Frame, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if (FPosition > 0) and
    (FPosition <= TCombatActionList(TCombatLogbook(FLogbook).FActions).Count) then
    TCombatActionList(TCombatLogbook(FLogbook).FActions).GetCombatActions(FPosition - 1).ShowFightingObjects(Self, Frame, X, Y, Surface);
end;

procedure TCombatViewer.DefaultShowFightingObjects(Source, Target: TCombatObject; Frame, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if Target <> nil then
    if TCombatObject(Target).GetSide = csAttacker then ShowObject(Target, Frame, 3, X, Y, Surface)
    else ShowObject(Target, Frame, 5, X + 25, Y, Surface);
  if Source <> nil then
    if TCombatObject(Source).GetSide = csAttacker then ShowObject(Source, Frame, 2, X, Y + 15, Surface)
    else ShowObject(Source, Frame, 6, X + 25, Y + 15, Surface);
end;

constructor TCombatAction.Create(AOwner: Engine.TECustomNode);
begin inherited Create(AOwner); FRefCount := 1; end;

function TCombatAction.AddRef: Integer;
begin Inc(FRefCount); Result := FRefCount; end;

function TCombatAction.Release: Integer;
var RefCount: Integer;
begin
  Dec(FRefCount);
  RefCount := FRefCount;
  Result := RefCount;
  if RefCount = 0 then Destroy;
end;

function TCombatAction.GetName: string;
begin Result := ClassName; end;

procedure TCombatAction.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  TCombatObject(CombatObject).Show(Frame, Direction, X, Y, Surface);
end;

procedure TCombatAction.ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  TCombatObject(CombatObject).Show(Frame, Direction, X, Y, Surface);
end;

procedure TCombatAction.ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc);
begin end;

function TCombatActionList.GetCombatActions(Index: Integer): TCombatAction;
begin Result := TCombatAction(FChildren.List^[Index]); end;

procedure TSingleTargetCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FSourceID, $0A);
  Stream.rwByte(FTargetID, $0B);
  Stream.rwData(FMode, 1, $0C);
end;

function TSingleTargetCA.GetDefensive: Boolean;
begin Result := smDefensive in FMode; end;

procedure TSingleTargetCA.SetDefensive(Defensive: Boolean);
begin
  if Defensive then FMode := FMode + [smDefensive]
  else FMode := FMode - [smDefensive];
end;

procedure TSingleTargetCA.ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if not (smDefensive in FMode) then
  begin
    if TCombatObject(CombatObject).FID = FSourceID then AoWHSSet.FCombatImages[2].Show(X+15,Y+18,Surface);
  end
  else if TCombatObject(CombatObject).FID = FTargetID then AoWHSSet.FCombatImages[2].Show(X+15,Y+18,Surface);
  ShowObject(TCombatViewer(Viewer),TCombatObject(CombatObject),Frame,Direction,X,Y,Surface);
  if not (smDefensive in FMode) then
  begin
    if TCombatObject(CombatObject).FID = FTargetID then AoWHSSet.FCombatImages[3].Show(X+15,Y+18,Surface);
  end
  else if TCombatObject(CombatObject).FID = FSourceID then AoWHSSet.FCombatImages[3].Show(X+15,Y+18,Surface);
end;

procedure TSingleTargetCA.ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc);
var Source, Target: TCombatObject;
begin
  Source := TCombatData(Viewer.FCombat.FCombatData).FindID(FSourceID);
  Target := TCombatData(Viewer.FCombat.FCombatData).FindID(FTargetID);
  if not (smDefensive in FMode) then
    Viewer.DefaultShowFightingObjects(Source,Target,Frame,X,Y,Surface)
  else Viewer.DefaultShowFightingObjects(Target,Source,Frame,X,Y,Surface);
end;

class function TDamageCA.ClassID: Integer;
begin Result := $202B1; end;

procedure TDamageCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FDamage, $0F);
  Stream.rwData(FEffects, 2, $10);
  Stream.rwData(FDamageTypes, 2, $11);
end;

procedure TDamageCA.Setup(SourceID, TargetID, Damage: Byte; Effects, DamageTypes: TDamageTypes; Defensive: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FDamage := Damage;
  FEffects.Value := Effects;
  FDamageTypes.Value := DamageTypes;
  if Defensive then FMode := FMode + [smDefensive];
end;

procedure TDamageCA.Generate(Source, Target: TCombatObject; Attack, Damage: Shortint; ADamageTypes: TDamageTypes);
var DamageTypes: TDamageTypes absolute ADamageTypes;
begin
  FSourceID := TCombatObject(Source).FID;
  FTargetID := TCombatObject(Target).FID;
  FDamage := TCombatObject(Target).ExecuteDamageRole(Shortint(Attack), Shortint(Damage), DamageTypes);
  if FDamage <> 0 then FEffects.Value := TCombatObject(Target).ExecuteDamageEffectsRole(DamageTypes)
  else FEffects.Value := [];
  FDamageTypes.Value := DamageTypes - TCombatObject(Target).GetImmunityTypes;
end;

procedure TDamageCA.GenerateEx(Source, Target: TCombatObject; Attack, Damage: Shortint; ADamageTypes: TDamageTypes; DamageMode: Byte);
var DamageTypes: TDamageTypes absolute ADamageTypes;
begin
  FSourceID := TCombatObject(Source).FID;
  FTargetID := TCombatObject(Target).FID;
  FDamage := TCombatObject(Target).ExecuteDamageRoleEx(Shortint(Attack), Shortint(Damage), DamageTypes, Byte(DamageMode));
  if FDamage <> 0 then FEffects.Value := TCombatObject(Target).ExecuteDamageEffectsRole(DamageTypes)
  else FEffects.Value := [];
  FDamageTypes.Value := DamageTypes - TCombatObject(Target).GetImmunityTypes;
end;

procedure TDamageCA.Execute(Combat: TCombat);
var Target, Source: TCombatObject;
begin
  Source := Combat.FCombatData.FindID(FSourceID);
  Target := Combat.FCombatData.FindID(FTargetID);
  if FDamage <> 0 then FDamageDone := Source.DoDamage(Target, FDamage);
  if FEffects.Value <> [] then Target.ExecuteDamageEffects(FEffects.Value);
end;

function TDamageCA.Play(Viewer: TCombatViewer): Boolean;
var
  HitFrame, Duration, EffectFrames: Integer;
  Target: TCombatObject;
begin
  if Viewer.FDelay < 5 then HitFrame := Viewer.FDelay
  else HitFrame := 5;
  if HitFrame = Viewer.FTime then
  begin
    Execute(Viewer.FCombat);
    Target := TCombatData(TCombat(Viewer.FCombat).FCombatData).FindID(FTargetID);
    if FDamageDone <> 0 then
      if csDestroyed in Target.FStatus then Target.PlaySFX(3)
      else Target.PlaySFX(2);
  end;
  Duration := Viewer.FDelay * 2;
  if FEffects.Value <> [] then
  begin
    EffectFrames := Viewer.FDelay + AoWE.DamageEffectsAnimationFrames(FEffects.Value);
    HitFrame := Viewer.FDelay * 3;
    if Viewer.FDelay * 3 < EffectFrames then EffectFrames := Viewer.FDelay * 3;
    if EffectFrames > Duration then Duration := EffectFrames;
  end;
  Result := Duration > Viewer.FTime;
end;

procedure TDamageCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
var HitFrame: Integer; Delay: Byte;
begin
  if CombatObject.FID = FSourceID then
    CombatObject.ShowAttackAnimation(Viewer.FTime, Direction, X, Y, Surface)
  else
  begin
    Delay := Viewer.FDelay; if Delay < 5 then HitFrame := Delay else HitFrame := 5;
    if (CombatObject.FID = FTargetID) and (FDamageDone <> 0) and (HitFrame <= Viewer.FTime) then
    begin
      CombatObject.Show(Frame, Direction, X, Y, Surface);
      if FEffects.Value <> [] then AoWE.ShowDamageEffects(FEffects.Value, X, Y, Viewer.FTime - HitFrame, Surface);

      AoWE.ShowDamageIcon(X, Y, Surface, FDamageDone, AoWE.DamageTypesToDamageType(FDamageTypes.Value));
    end
    else CombatObject.Show(Frame, Direction, X, Y, Surface);
  end;
end;

function CreateDamageCA(Source, Target: TCombatObject; Attack, Damage: Integer; DamageTypes: TDamageTypes): TDamageCA;
var
  Action: TDamageCA;
begin
  Action := TDamageCA.Create(nil);
  Action.Generate(Source, Target, Shortint(Attack), Shortint(Damage), DamageTypes);
  Result := Action;
end;

class function TDamageEffectCA.ClassID: Integer;
begin Result := $202B2; end;

procedure TDamageEffectCA.ReadWrite(Stream: Engine.TEStorageStream);
begin inherited ReadWrite(Stream); Stream.rwData(FDamageType, 1, $0F); end;

procedure TDamageEffectCA.Initialize(SourceID, TargetID: Byte; DamageType: TDamageType; Defensive: Boolean);
begin
  FSourceID := SourceID;
  FTargetID := TargetID;
  FDamageType := DamageType;
  if Defensive then FMode := FMode + [smDefensive];
end;

procedure TDamageEffectCA.Execute(ACombat: TCombat);
var
  Combat: TCombat;
  Target, Source: TCombatObject;
begin
  { Use the incoming combat. }
  Target := TCombatData(ACombat.FCombatData).FindID(FTargetID);
  if not (csDestroyed in Target.FStatus) then
  begin
    Source := TCombatData(ACombat.FCombatData).FindID(FSourceID);
    Target.ExecuteDamageEffects([TDamageType(FDamageType)]);
    if csDestroyed in Target.FStatus then
      with Source do SetExperience(GetExperience + Target.GetLevel);
  end;
end;

function TDamageEffectCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FDelay * 2 = Viewer.FTime then Execute(Viewer.FCombat);
  Result := Viewer.FDelay * 2 > Viewer.FTime;
end;

procedure TDamageEffectCA.ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
begin
  if CombatObject.FID = FTargetID then
    case FDamageType of
      dtFire:
        begin
          CombatObject.Show(Frame,Direction,X,Y,Surface);
          AoWHSSet.FAbilityControl.GetAbility($7F).FImageSequences.Show(0,X+32,Y+32,Viewer.FTime,Surface);
        end;
      dtPoison:
        begin
          CombatObject.Show(Frame,Direction,X,Y,Surface);
          AoWHSSet.FAbilityControl.GetAbility($60).FImageSequences.Show(0,X+32,Y+32,Viewer.FTime,Surface);
        end;
      dtCold:
        begin
          CombatObject.Show(Frame,Direction,X,Y,Surface);
          AoWHSSet.FAbilityControl.GetAbility($5F).FImageSequences.Show(1,X+32,Y+32,Viewer.FTime,Surface);
        end;
      dtDeath:
        begin
          CombatObject.Show(Frame,Direction,X,Y,Surface);
          AoWHSSet.FAbilityControl.GetAbility($5D).FImageSequences.Show(0,X+32,Y+32,Viewer.FTime,Surface);
        end;
      dtHoly:
        begin
          CombatObject.Show(Frame,Direction,X,Y,Surface);
          AoWHSSet.FAbilityControl.GetAbility($62).FImageSequences.Show(0,X+32,Y+32,Viewer.FTime,Surface);
        end;
    else CombatObject.Show(Frame,Direction,X,Y,Surface);
    end
  else CombatObject.Show(Frame,Direction,X,Y,Surface);
end;

class function TUpdateHeaderCA.ClassID: Integer;
begin Result := $202B6; end;

procedure TUpdateHeaderCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwString(FHeader, $14);
end;

procedure TUpdateHeaderCA.Execute(Combat: TCombat);

begin TCombatData(TCombat(Combat).FCombatData).FHeader := FHeader; end;

function TUpdateHeaderCA.Play(Viewer: TCombatViewer): Boolean;
begin
  Execute(Viewer.FCombat);
  Result := False;
end;

class function TNewCombatTurnCA.ClassID: Integer;
begin Result := $202BA; end;

procedure TNewCombatTurnCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwByte(FCombatPlayer, $14);
end;

procedure TNewCombatTurnCA.Execute(Combat: TCombat);
var I: Integer;
begin
  TCombatData(TCombat(Combat).FCombatData).FCurrentPlayer := FCombatPlayer;
  for I := TCombatData(TCombat(Combat).FCombatData).GetCount - 1 downto 0 do
    TCombatData(TCombat(Combat).FCombatData).GetObjects(I).NewTurn(FCombatPlayer);
end;

function TNewCombatTurnCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then
  begin
    Execute(Viewer.FCombat);
    PlaySample('SFX\EVENTS\INFO2.WAV');
  end;
  Result := Viewer.FDelay > Viewer.FTime;
end;

class function TNewCombatRoundCA.ClassID: Integer;
begin Result := $202BB; end;

procedure TNewCombatRoundCA.Execute(Combat: TCombat);
var I: Integer;
begin
  with Combat.FCombatData do Inc(FRound);
  for I := Combat.FCombatData.GetCount - 1 downto 0 do
    Combat.FCombatData.GetObjects(I).NewRound;
end;

function TNewCombatRoundCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then Execute(Viewer.FCombat);
  Result := Viewer.FDelay > Viewer.FTime;
end;

class function TCombatObjectTurnDoneCA.ClassID: Integer;
begin Result := $202BC; end;

procedure TCombatObjectTurnDoneCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FCombatObjectID, 1, $14);
end;

procedure TCombatObjectTurnDoneCA.Execute(Combat: TCombat);
var Obj: TCombatObject;
begin
  Obj := TCombatData(TCombat(Combat).FCombatData).FindID(FCombatObjectID);
  Obj.FStatus := Obj.FStatus + [csTurnDone];
end;

function TCombatObjectTurnDoneCA.Play(Viewer: TCombatViewer): Boolean;
begin
  if Viewer.FTime = 0 then Execute(Viewer.FCombat);
  Result := Viewer.FDelay > Viewer.FTime;
end;

class function TMoveWallCA.ClassID: Integer;
begin Result := $202B7; end;

procedure TMoveWallCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FCombatObjectID, 1, $14);
  Stream.rwData(FInsideWall, 1, $15);
end;

procedure TMoveWallCA.Execute(Combat: TCombat);
var Obj: TFastCombatUnit;
begin
  Obj := TFastCombatUnit(TCombatData(TCombat(Combat).FCombatData).FindID(FCombatObjectID));
  if FInsideWall = 0 then Obj.FState := Obj.FState + [fsOutsideWall];
  if FInsideWall = 1 then Obj.FState := Obj.FState - [fsOutsideWall];
end;

function TMoveWallCA.Play(Viewer: TCombatViewer): Boolean;
begin
  Execute(Viewer.FCombat);
  Result := False;
end;

class function TFleeCA.ClassID: Integer;
begin Result := $202C0; end;

procedure TFleeCA.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwData(FObjectID, 1, $14);
end;

procedure TFleeCA.Execute(Combat: TCombat);
var Obj: TCombatObject;
begin
  Obj := TCombatData(TCombat(Combat).FCombatData).FindID(FObjectID);
  Obj.FStatus := Obj.FStatus + [csFled];
end;

function TFleeCA.Play(Viewer: TCombatViewer): Boolean;
begin
  Execute(Viewer.FCombat);
  Result := False;
end;



















































