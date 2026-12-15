unit E2GameFlow;

{ Unnamed executable flow routines called by E2. Original addresses are in E2.json. }
interface
uses AoWTutorialWin, AoWCampaignJoin, AoWScenSetup, AOWMultiWin, AoWSpellBook, aowSetupEvents, AoWVideoDlg, E2Globals, AOWDialogWin, AoWCampaignSettings, AoWWindow, AoWLabel, AOWGauge, Classes, AoWTitleScene, AOWTitleWindow, AoWCampaignTransferDlg,
  AoWTargetSelection, AoWWinMan, AoWLeaderSetup, AoWFileDialog, AoWIntroScene;
function StartLobby(Events: TSetupEvents): Boolean;
procedure OpenSelectedGame(Dialog: TFileDlgWindow);
procedure ShowTutorialMessage(Dialog: TTutorialWindow);
procedure UpdateScenarioSetup(Setup: TScenSetup);
procedure StartCampaignJoin(Dialog: TCampaignJoinDlg; Faction: Integer);
function HasModalWindow(Controller: TGeneral): Boolean;

implementation
uses Windows, SysUtils, AoWE, AoWExeForms, AoWUnit, E1Globals,
  AoWComp, AoWSWindow, AOWMWindow,
  AoWTBWindow, AoWPInfoWin, aowHelpWin, Sound, HSEngine, AoWSetup, aowDPlayComp, AoWComboBox, AoWPanel, AoWImage, AoWWorldMap, E2CampaignSupport, ImageLib;

procedure LoadWorldCampaign(Dialog: TWorldMap; Name: string);
begin
  AoWEngine.LoadCampaign(AoWEngine.StartupDirectory + 'Scenario\Campaign\' + Name);
end;

procedure StartCampaignJoin(Dialog: TCampaignJoinDlg; Faction: Integer);
var
  Lines: TStringList;
  Campaign: TWMCampaign;
  Index, I: Integer;
  Preview: TAoWHSMap;
begin
  Dialog.ResetCampaignJoin;
  Dialog.FFaction := Faction;
  Dialog.FStage := 0;
  Lines := TStringList.Create;
  case Dialog.FFaction of
    0: begin
         LoadWorldCampaign(E1Globals.WorldMap, 'Keepers.cam');
         Dialog.CharGenPnl.ILIndexTexture := 10;
         AoWHSSet.FTextControl.RetrieveText(10, Lines);
       end;
    1: begin
         LoadWorldCampaign(E1Globals.WorldMap, 'Storm.cam');
         Dialog.CharGenPnl.ILIndexTexture := 11;
         AoWHSSet.FTextControl.RetrieveText(11, Lines);
       end;
  end;
  ParseFontText(Lines.Text, Dialog.FScrollText, FontModule.AoW15WhiteGrey, 300);
  Campaign := E1Globals.WorldMap.GetCampaign;
  Index := Campaign.FScenarios.IndexOfID(GetCampaignScenario(Campaign, 0).FPaths[0]);
  Preview := TAoWHSMap(AoWEngine.CreatePreviewHSM(AoWEngine.StartupDirectory +
    'Scenario\Campaign\' + GetCampaignScenario(E1Globals.WorldMap.GetCampaign, Index).FFileName));
  I := 0;
  { Original uses the preview map child count as the player-search bound. }
  while (I < Preview.Count) and (Ord(Preview.FPlayers.GetPlayers(I).FPlayerType) <> 0) do Inc(I);
  Dialog.FLeader.Assign(Preview.FPlayers.GetPlayers(I).FLeaderSetup, AoWEngine);
  Preview.Free;
  Lines.Free;
end;

procedure UpdateScenarioRow(Setup: TScenSetup; Settings: TPlayerSetupSettings;
  PlayerBox, BehaviorBox: TAOWComboBox; Icon: TAOWImage;
  PlayerName, Info: TAOWLabel; Fog: TAOWPanel); { Tried split remote index, addressable byte loop index, inverted race-byte branch; no exact match. }
var
  Behavior: TSetupPlayerBehavior;
  B: Byte;
  I: Integer;
  Visible, Found: Boolean;
begin
  if Settings <> nil then
  begin
    Visible := Setup.FSetupControl.GetHost and not (pssFixed in Settings.FStatus);
    if Visible <> PlayerBox.Visible then PlayerBox.Visible := Visible;
    if PlayerBox.Visible then
    begin
      PlayerBox.Items.BeginUpdate;
      PlayerBox.Items.Clear;
      Setup.FSetupControl.ListAvailablePlayers(PlayerBox.Items);
      PlayerBox.Items.EndUpdate;
      Found := False;
      I := PlayerBox.Items.Count;
      while not Found and (I <> 0) do
      begin
        Dec(I);
        if Setup.FSetupControl.PlayerNameToPlayerID(PlayerBox.Items[I], Behavior) then
          Found := (Settings.FBehavior.PlayerType = Behavior.PlayerType) and
            (Settings.FBehavior.Flags = Behavior.Flags);
      end;
      if Found then PlayerBox.Selected := I else PlayerBox.Selected := -1;
      PlayerName.Visible := False;
    end
    else
    begin
      PlayerName.Visible := True;
      if (Settings.FBehavior.PlayerType = 0) and (Settings.FBehavior.Flags <> 0) then
      begin
        I := Setup.FSetupControl.FSettings.FRemotePlayers.IndexOfRemoteID(Settings.FBehavior.Flags);
        if I <> -1 then PlayerName.Text := Setup.FSetupControl.FSettings.FRemotePlayers.GetPlayers(I).FName
        else PlayerName.Text := TranslateRStr(HumanRStr);
      end
      else PlayerName.Text := TranslateRStr(TPlayerTypeRStr[TPlayerType(Settings.FBehavior.PlayerType)]);
    end;
    Info.Text := '';
    Info.Visible := Setup.FSetupControl.GetRemote or (pssFixed in Settings.FStatus);
    if Info.Visible then
      if pssFixed in Settings.FStatus then Info.Text := TranslateRStr(FixedRStr)
      else if Setup.FSetupControl.GetRemote and (pssForced in Settings.FStatus) and
        (Settings.FBehavior.PlayerType = 0) then
      begin
        I := Setup.FSetupControl.FSettings.FRemotePlayers.IndexOfRemoteID(Settings.FBehavior.Flags);
        if I <> -1 then
          if Setup.FSetupControl.FSettings.FRemotePlayers.GetPlayers(I).FPreferredRace = Byte(Settings.FRace) then { Original compares race bytes, including the FF sentinel. }
            Info.Text := TranslateRStr(TakenRStr)
          else Info.Text := TranslateRStr(ForcedRStr);
      end
      else if Settings.FBehavior.Flags <> 0 then Info.Text := TranslateRStr(TakenRStr)
      else if Settings.FBehavior.PlayerType in [1..3, 6..7] then
        Info.Text := TranslateRStr(TPlayerBehaviorRStr[TPlayerBehavior(Settings.FBehaviorMode)]);
    BehaviorBox.Visible := Setup.FSetupControl.GetHost and
      (Settings.FBehavior.PlayerType in [1..3, 6..7]);
    if BehaviorBox.Visible then
    begin
      BehaviorBox.Items.BeginUpdate;
      BehaviorBox.Items.Clear;
      for B := 0 to 5 do
        BehaviorBox.Items.AddObject(TranslateRStr(TPlayerBehaviorRStr[TPlayerBehavior(B)]), TObject(B));
      BehaviorBox.Items.EndUpdate;
      BehaviorBox.Selected := Settings.FBehaviorMode;
    end;
    Icon.Visible := Settings.FBehavior.PlayerType in [0..3, 6..7];
    if Icon.Visible then
      case Settings.FBehavior.PlayerType of
        1: Icon.CurrentImage := 1;
        2: Icon.CurrentImage := 2;
        3: Icon.CurrentImage := 3;
        6: Icon.CurrentImage := 4;
        7: Icon.CurrentImage := 5;
      else Icon.CurrentImage := 0;
      end;
    Fog.Visible := pssFixed in Settings.FStatus;
  end
  else
  begin
    Icon.Visible := False;
    PlayerBox.Visible := False;
    BehaviorBox.Visible := False;
    PlayerName.Visible := False;
    Info.Visible := True;
    Info.Text := TranslateRStr(UnavailableRStr);
    Fog.Visible := True;
  end;
end;

procedure UpdateScenarioSetup(Setup: TScenSetup);
var
  I, HostIndex: Integer;
  HostName, Connection: string;
  Player: TRemotePlayer;
  Control: TSetupControl;
begin
  with Setup do
    if FSetupControl <> nil then
    begin
      Control := FSetupControl;
      PlayerList.Items.Clear;
      PingList.Items.Clear;
      PreferredRaceList.Items.Clear;
      for I := 0 to Control.FSettings.FRemotePlayers.Count - 1 do
      begin
        Player := Control.FSettings.FRemotePlayers.GetPlayers(I);
        PlayerList.Items.AddObject(Player.FName, TObject(Player.FRemoteID));
        if Player.FPreferredRace <> $FF then
          PreferredRaceList.Items.Add(TranslateRStr(RaceNamesPluralRStr[Shortint(Player.FPreferredRace)]))
        else PreferredRaceList.Items.Add(TranslateRStr(NoneRStr));
        PingList.Items.AddObject('', TObject(Player.FRemoteID));
      end;
      PlayerListSB.Max := PlayerList.Items.Count - 1;
      SelectPlayer(PlayerList.Selected);
      CustomizeLeaders.Checked := FSetupControl.FSettings.FCustomizeLeaders;
      PlayModeCB.Selected := PlayModeCB.Items.IndexOfObject(TObject(FSetupControl.FSettings.FPlayMode));
      Exploration.Checked := FSetupControl.FSettings.FExplorationEnabled;
      TurnTimeSl.Position := FSetupControl.FSettings.FTurnTime;
      if FSetupControl.FSettings.FDayLimit <> 0 then
        TurnsSl.Position := FSetupControl.FSettings.FDayLimit div 10
      else TurnsSl.Position := 0;
      UpdateTurnLimit;
      UpdateTurnTime;
      StartBtn.Visible := FSetupControl.GetHost and FSetupControl.GetPlayerSetupValid;
      PickScenarioBtn.Visible := FSetupControl.GetHost;
      SettingsFogPnl.Visible := not FSetupControl.GetHost;
      RestartSettingsFogPnl.Visible := not SettingsFogPnl.Visible and (FSetupControl.FSettings.FMapDay <> 0);
      LeadersOnMapCB.Checked := FSetupControl.FSettings.FLeadersOnMap;
      AlliedVictoryCB.Checked := FSetupControl.FSettings.FAlliedVictory;
      TacticalCombatCB.Selected := TacticalCombatCB.Items.IndexOfObject(TObject(FSetupControl.FSettings.FTacticalCombatAvailability));
      AlwaysViewTCCB.Visible := TacticalCombatCB.Visible and (FSetupControl.FSettings.FTacticalCombatAvailability <> 0);
      AlwaysViewTCCB.Checked := FSetupControl.FSettings.FAlwaysViewTC;
      AlwaysViewTCLbl.Visible := AlwaysViewTCCB.Visible;
      PreferredRaceLbl.Visible := FSetupControl.GetRemote;
      PreferredRaceCB.Visible := FSetupControl.GetRemote;
      if PreferredRaceCB.Visible then
      begin
        PreferredRaceCB.Items.Clear;
        PreferredRaceCB.Items.AddObject(TranslateRStr(NoneRStr), TObject(-1));
        for I := 0 to FSetupControl.FSettings.Count - 1 do
          if not (pssFixed in FSetupControl.FSettings.GetSettings(I).FStatus) then
            PreferredRaceCB.Items.AddObject(
              TranslateRStr(RaceNamesPluralRStr[Shortint(FSetupControl.FSettings.GetSettings(I).FRace)]),
              TObject(Shortint(FSetupControl.FSettings.GetSettings(I).FRace)));
        with PreferredRaceCB do
        begin
          NumberVisible := 5; FSized := False;
          Selected := Items.IndexOfObject(TObject(Shortint(FSetupControl.FRemotePlayer.FPreferredRace)));
        end;
      end;
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(0)),
        R1PlayerCB, R1BehaviorCB, R1PlayerIcon, R1PlayerLbl, R1InfoLbl, R1FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(1)),
        R2PlayerCB, R2BehaviorCB, R2PlayerIcon, R2PlayerLbl, R2InfoLbl, R2FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(2)),
        R3PlayerCB, R3BehaviorCB, R3PlayerIcon, R3PlayerLbl, R3InfoLbl, R3FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(3)),
        R4PlayerCB, R4BehaviorCB, R4PlayerIcon, R4PlayerLbl, R4InfoLbl, R4FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(4)),
        R5PlayerCB, R5BehaviorCB, R5PlayerIcon, R5PlayerLbl, R5InfoLbl, R5FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(5)),
        R6PlayerCB, R6BehaviorCB, R6PlayerIcon, R6PlayerLbl, R6InfoLbl, R6FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(6)),
        R7PlayerCB, R7BehaviorCB, R7PlayerIcon, R7PlayerLbl, R7InfoLbl, R7FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(7)),
        R8PlayerCB, R8BehaviorCB, R8PlayerIcon, R8PlayerLbl, R8InfoLbl, R8FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(8)),
        R9PlayerCB, R9BehaviorCB, R9PlayerIcon, R9PlayerLbl, R9InfoLbl, R9FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(9)),
        R10PlayerCB, R10BehaviorCB, R10PlayerIcon, R10PlayerLbl, R10InfoLbl, R10FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(10)),
        R11PlayerCB, R11BehaviorCB, R11PlayerIcon, R11PlayerLbl, R11InfoLbl, R11FogPnl);
      UpdateScenarioRow(Setup, Control.FSettings.GetSettings(Control.FSettings.IndexOfRace(11)),
        R12PlayerCB, R12BehaviorCB, R12PlayerIcon, R12PlayerLbl, R12InfoLbl, R12FogPnl);
      if FSetupControl.GetRemote then
      begin
        case SetupEvents.DPlay.ConnectionType of
          conTCP: Connection := TranslateRStr(TCPIPRStr);
          conIPX: Connection := TranslateRStr(IPXRStr);
          conModem: Connection := TranslateRStr(ModemRStr);
          conSerial: Connection := TranslateRStr(SerialRStr);
        else Connection := '';
        end;
        with FSetupControl.FSettings do HostIndex := FRemotePlayers.IndexOfRemoteID(FHostRemoteID);
        if HostIndex <> -1 then HostName := FSetupControl.FSettings.FRemotePlayers.GetPlayers(HostIndex).FName
        else HostName := '?';
        HostNameLbl.Visible := True;
        FileNameLbl.Visible := True;
        PlayerNameLbl.Visible := True;
        HostNameLbl.Text := AoWE.Format(TranslateRStr(XHostYRStr), [Connection, HostName]);
        PlayerNameLbl.Text := AoWE.Format(TranslateRStr(PlayerNameXRStr), [FSetupControl.FRemotePlayer.FName]);
        FileNameLbl.Text := AoWE.Format(TranslateRStr(FileNameXRStr), [FSetupControl.FSettings.FMapName]);
        if FSetupControl.FRemotePlayer.FMapValidation = mviInvalid then FileNameLbl.TextColor := $FF
        else FileNameLbl.TextColor := $9D9D9D;
      end
      else
      begin
        HostNameLbl.Visible := False;
        FileNameLbl.Visible := False;
        PlayerNameLbl.Visible := False;
      end;
      ScenarioLbl.Text := AoWE.Format(TranslateRStr(ScenarioXRStr), [FSetupControl.FSettings.FFileName]);
      TitleWindow.TitleWin.FDrawn := False;
    end;
end;


function StartLobby(Events: TSetupEvents): Boolean;
begin
  if Events.DPlay.CheckLobby then
  begin
    if Events.DPlay.IsHost then
    begin
      AoWEngine.OutputDebugStr('Setting up host (DPID:' + IntToStr(Events.DPlay.PlayerID) + ')');
      Events.SetupControl.SetupHost(Events.DPlay.PlayerName, 1, Events.DPlay.PlayerID);
    end
    else
    begin
      AoWEngine.OutputDebugStr('Joining session (DPID:' + IntToStr(Events.DPlay.PlayerID) + ')');
      Events.SetupControl.SetupUser(Events.DPlay.PlayerName, Events.DPlay.PlayerID);
    end;
    ScenSetup.Execute(Events.SetupControl);
    Events.FLobbyGame := True;
    Result := True;
  end
  else
  begin
    AoWEngine.OutputDebugStr('Not lobbied');
    Events.FLobbyGame := False;
    Result := False;
  end;
end;

procedure OpenSelectedGame(Dialog: TFileDlgWindow);
begin
  Dialog.LoadSelectedGame(Dialog.FLastFileName);
end;

procedure ShowTutorialMessage(Dialog: TTutorialWindow);
begin
  if Dialog.MessageMemo.Items.Count > 0 then Dialog.Dlg.Visible := True;
end;

function HasModalWindow(Controller: TGeneral): Boolean;
var
  I: Integer;
  Window: TAOWWindow;
begin
  Result := False;
  I := Controller.Manager.FChildren.Count - 1;
  while I >= 0 do
  begin
    Window := TAOWWindow(Controller.Manager.FChildren[I]);
    if (Window <> MWindow.MapWindow) and Window.Modal and Window.Visible then
    begin Result := True; I := -1; end
    else Dec(I);
  end;
end;

end.
