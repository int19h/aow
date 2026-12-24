unit aowSetupEvents;

{ aowSetupEvents handlers recovered from AoW.exe.
  Class layouts and field offsets follow the original executable. }

interface

uses
  Forms, AoWSetup, aowDPlayComp;

type
  TSetupEvents = class;


  { TSetupEvents (instance size 80, VMT 0041375C) }
  TSetupEvents = class(TDataModule)
  public
    published
    DPlay: TGDPlay; { +0044 }
    SetupControl: TSetupControl; { +0048 }
    public
    FLobbyGame: Boolean; FReserved4D: array[0..2] of Byte; { $4C }
    { conflict: FCommandLineLaunch: Boolean; FSetupPad: array[0..2] of Byte; }
    procedure ClearChat;
    procedure UpdateChatPlayers;
    procedure UpdatePlayerName(const Name: string);
    published procedure SetupControlStart; public
    published procedure SetupControlSendMap(Control: TSetupControl; Data: Pointer; Size, Recipient: Integer); public
    published procedure DPlayFileStartMessage(ID: Integer; var Name: string; Size: Integer; var Response: Byte); public
    published procedure DPlayFileDoneMessage(ID: Integer; const FileData: TGDFile); public
    published procedure DPlayFileProgressMessage(ID, Position, Size: Integer); public
    published procedure DPlayChatMessage(var Message: string; var ToID, FromID: Integer); public
    published procedure DPlayMessageTimeout(var Message: TGDMessage); public
    published procedure DPlayEjected; public
    published procedure DPlayPingMessage(PingMS, Player: Integer); public
    published procedure SetupControlCustomizeLeader(Control: TSetupControl; Leader: TCustomizeLeaderControl); public
    published procedure SetupControlLoadMap(Control: TSetupControl; const FileName: string); public
    published function SetupControlSendData(Data: Pointer; Size, Recipient: Integer): Boolean; public
    published procedure SetupControlSettingChanged; public
    published procedure SetupControlEjectPlayer(Control: TSetupControl; RemoteID: Integer); public
    published procedure DPlayMessage(var Data: Pointer; var Size, ToID, FromID: Integer); public
    published procedure SetupControlSynchronize(Control: TSetupControl); public
    published procedure SetupControlPlayerSetupDone; public
    published procedure SetupControlIncompatibleVersion(Control: TSetupControl; Major, Minor: Integer); public
    published procedure DPlaySessionLost; public
    published procedure SetupControlSendingMaps; public
    published procedure DPlayMessageError; public
    published procedure SetupEventsCreate; public
    published procedure DPlayDestroyPlayer(ID, NumPlayers: Integer); public
  end;


var
  SetupEvents: TSetupEvents;

function StartLobby(Events: TSetupEvents): Boolean;

implementation

uses
  SysUtils, Classes, Engine, Sound, NetworkE, HSEngine, AoWE, AoWWinMan, AoWReg, AoWTBWindow, AoWLeaderSetup, AoWEdit, AoWListBox, AoWLabel, AOWGauge, EventLog, AOWWinManager, AOWMultiWin, AoWUnit, AoWMessageDlg, AoWSyncDlg, AoWProgressDialog, AOWChatWin, AoWScenSetup;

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


procedure TSetupEvents.ClearChat;
begin
  ChatWindow.ChatMemo.Items.Clear;
  ChatWindow.ChatEdit.Text := '';
end;

procedure TSetupEvents.UpdateChatPlayers;
var
  I: Integer;
begin
  ChatWindow.PlayerList.Items.Clear;
  ChatWindow.PlayerList.Items.AddObject(TranslateRStr(AllPlayersRStr), nil);
  if AoWHSMap <> nil then
    for I := 1 to AoWHSMap.FPlayers.Count - 1 do
      if (I <> AoWHSMap.FSeatedPlayer) and (AoWHSMap.FPlayers.GetPlayers(I).FStatus <> psTerminated) and
        (AoWHSMap.FPlayerCommunicator.PCC.Players[I].ConnectionMode = cmRemote) then
      begin
        ChatWindow.PlayerList.Items.AddObject(AoWHSMap.FPlayers.GetPlayers(I).FLeader.FHeroName,
          TObject(AoWHSMap.FPlayerCommunicator.PCC.Players[I].SystemID));
        ChatWindow.PlayerList.Selected := 0;
      end;
end;

procedure TSetupEvents.UpdatePlayerName(const Name: string);
begin
  if SetupControl.GetRemote and DPlay.Connected then
    DPlay.PlayerName := Name;
end;

procedure TSetupEvents.SetupControlStart;
begin
  SynchronizeDlg.Dlg.Visible := False;
  ScenSetup.CloseSetup;
  StartGame(General);
  if DPlay.Connected then
  begin
    ClearChat;
    UpdateChatPlayers;
  end;
end;

procedure TSetupEvents.SetupControlSendMap(Control: TSetupControl; Data: Pointer; Size, Recipient: Integer);
begin
  ProgressDialog.Title.Text := 'Sending Map to ' + DPlay.Players[DPlay.GetPlayerIndex(Recipient)] + '...';
  ProgressDialog.StatusLbl.Text := '0k of ' + IntToStr(Size div 1000) + 'k';
  ProgressDialog.Bar.Position := 0;
  ProgressDialog.Bar.Max := Size;
  DPlay.SendFileDataMessage(Recipient, Data, Size, 'MP Map', fsmBurst);
end;

procedure TSetupEvents.DPlayFileStartMessage(ID: Integer; var Name: string; Size: Integer; var Response: Byte);
begin
  ProgressDialog.StatusLbl.Text := '0k of ' + IntToStr(Size div 1000) + 'k';
  ProgressDialog.Title.Text := 'Receiving File';
  ProgressDialog.Bar.Max := Size;
  ProgressDialog.Bar.Position := 0;
end;

procedure TSetupEvents.DPlayFileDoneMessage(ID: Integer; const FileData: TGDFile);
begin
  if FileData <> nil then SetupControl.MapReceived(FileData.FData, FileData.FSize)
  else SetupControl.MapReceived(nil, 0);
end;

procedure TSetupEvents.DPlayFileProgressMessage(ID, Position, Size: Integer);
begin
  if Position > ProgressDialog.Bar.Position then
  begin
    ProgressDialog.StatusLbl.Text := IntToStr(Position div 1000) + 'k of ' + IntToStr(Size div 1000) + 'k';
    ProgressDialog.Bar.Position := Position;
  end;
end;

procedure TSetupEvents.DPlayChatMessage(var Message: string; var ToID, FromID: Integer);
begin
  if ScenSetup.ScenSetupPnl.Visible then
  begin
    ScenSetup.ChatMemo.Items.Add(Message);
    ScenSetup.FChatScrollPending := True;
  end
  else
  begin
    ChatWindow.ChatMemo.Items.Add(Message);
    TBWindow.FChatFlash := 136;
    ChatWindow.FScrollPending := True;
    PlaySample('SFX\EVENTS\CHAT.WAV');
  end;
end;

procedure TSetupEvents.DPlayMessageTimeout(var Message: TGDMessage);
var
  Player: Shortint;
  Event: TPlayerConnectionEventLog;
begin
  if AoWHSMap <> nil then
  begin
    Player := AoWHSMap.FPlayerCommunicator.PCC.IndexOfSystemID(Message.FToID);
    if Player <> -1 then
      if AoWHSMap.FPlayers.GetPlayers(Shortint(Player)) <> nil then
        if AoWHSMap.FPlayers.GetPlayers(Player).FStatus = psPlaying then
        begin
          Event := TPlayerConnectionEventLog.Create(nil);
          Event.Setup(Player, 1);
          AoWHSMap.TriggerExecuteEventLog(Event, False, nil);
          Event.Release;
        end;
  end;
end;

procedure TSetupEvents.DPlayEjected;
begin
  if ScenSetup.ScenSetupPnl.Visible then
  begin
    ScenSetup.ExitGameClick(nil);
    ResetMessageDialog(AoWMessageDlg.MessageDlg);
    AoWMessageDlg.MessageDlg.TitleLbl.Text := TranslateRStr(WarningRStr);
    AoWMessageDlg.MessageDlg.MessageMemo.Items.Add('');
    AoWMessageDlg.MessageDlg.MessageMemo.Items.Add(TranslateRStr(YouWereEjectedByTheHostRStr));
    AoWMessageDlg.MessageDlg.OKPnl.Visible := True;
    AoWMessageDlg.MessageDlg.Dlg.Visible := True;
  end;
end;

procedure TSetupEvents.DPlayPingMessage(PingMS, Player: Integer);
begin
  if ScenSetup.ScenSetupPnl.Visible then ScenSetup.PingList.FDrawn := False;
end;

procedure TSetupEvents.SetupControlCustomizeLeader(Control: TSetupControl; Leader: TCustomizeLeaderControl);
begin
  ScenSetup.ScenSetupPnl.Visible := False;
  LeaderSetupWin.Execute(Leader);
end;

procedure TSetupEvents.SetupControlLoadMap(Control: TSetupControl; const FileName: string);
begin
  ProgressDialog.Title.Text := AoWE.Format(TranslateRStr(LoadingXRStr), [ExtractFileName(FileName)]);
  ProgressDialog.StatusLbl.Text := '';
  ProgressDialog.Bar.Position := 0;
  ProgressDialog.Bar.Max := 100;
  ProgressDialog.ProgDlg.Visible := True;
  General.Manager.OverlayPriority := 5000;
  if not Control.FSettings.FCustomizeLeaders then
  begin
    SongPlayer.Stop(False);
    SongPlayer.Songs.Clear;
    FadeMusicVolume(0, 1);
  end;
  if Control.FStream.Size <> 0 then
  begin
    AoWEngine.LoadHSMfromStream(Control.FStream, False, General.MapProgress);
    AoWHSMap.FileName := AoWEngine.StartupDirectory + 'Scenario\' + ExtractFileName(FileName);
  end
  else AoWEngine.LoadHSM(FileName, False, General.MapProgress);
  General.Manager.OverlayPriority := 0;
  ProgressDialog.ProgDlg.Visible := False;
  Control.MapLoaded;
end;

function TSetupEvents.SetupControlSendData(Data: Pointer; Size, Recipient: Integer): Boolean;
begin
  Result := DPlay.SendMessage(Recipient, Data, Size) <> 0; { Original reports a nonzero HRESULT as true. }
end;

procedure TSetupEvents.SetupControlSettingChanged;
begin UpdateScenarioSetup(ScenSetup); end;

procedure TSetupEvents.SetupControlEjectPlayer(Control: TSetupControl; RemoteID: Integer);
begin DPlay.EjectPlayer(RemoteID); end;

procedure TSetupEvents.DPlayMessage(var Data: Pointer; var Size, ToID, FromID: Integer);
begin
  if ssBusy in SetupControl.FStatus then SetupControl.DataReceived(Data, Size, FromID);
  if (AoWHSMap <> nil) and (msActivated in AoWHSMap.Status) then
    if AoWHSMap.FPlayerCommunicator.PCC is TRemotePCC then
      TRemotePCC(AoWHSMap.FPlayerCommunicator.PCC).DataReceived(Data, Size, FromID);
end;

procedure TSetupEvents.SetupControlSynchronize(Control: TSetupControl);
begin
  General.Manager.FAligned := False;
  ScenSetup.ScenSetupPnl.Visible := False;
  if Control.GetRemote then SynchronizeDlg.Dlg.Visible := True;
end;

procedure TSetupEvents.SetupControlPlayerSetupDone;
begin DPlay.LockSession; end;

procedure TSetupEvents.SetupControlIncompatibleVersion(Control: TSetupControl; Major, Minor: Integer);
begin
  ResetMessageDialog(AoWMessageDlg.MessageDlg);
  AoWMessageDlg.MessageDlg.TitleLbl.Text := TranslateRStr(WarningRStr);
  AoWMessageDlg.MessageDlg.MessageMemo.Items.Add('');
  AoWMessageDlg.MessageDlg.MessageMemo.Items.Add(TranslateRStr(IncompatibleVersionRStr));
  AoWMessageDlg.MessageDlg.MessageMemo.Items.Add(AoWE.Format(TranslateRStr(VersionXYRequiredRStr), [IntToStr(Major), IntToStr(Minor)]));
  AoWMessageDlg.MessageDlg.OKPnl.Visible := True;
  AoWMessageDlg.MessageDlg.Dlg.Visible := True;
  DPlay.CloseSession;
  ScenSetup.CloseSetup;
  if SetupEvents.FLobbyGame then MainForm.Close else MultiWindow.Execute('');
end;

procedure TSetupEvents.DPlaySessionLost;
begin
  if AoWHSMap = nil then
  begin
    ResetMessageDialog(AoWMessageDlg.MessageDlg);
    AoWMessageDlg.MessageDlg.TitleLbl.Text := TranslateRStr(WarningRStr);
    AoWMessageDlg.MessageDlg.MessageMemo.Items.Add('');
    AoWMessageDlg.MessageDlg.MessageMemo.Items.Add(TranslateRStr(ConnectionLostRStr));
    AoWMessageDlg.MessageDlg.OKPnl.Visible := True;
    AoWMessageDlg.MessageDlg.Dlg.Visible := True;
    DPlay.Disconnect;
    ScenSetup.CloseSetup;
    General.Manager.OverlayPriority := 0;
    ProgressDialog.ProgDlg.Visible := False;
    if SetupEvents.FLobbyGame then MainForm.Close else MultiWindow.Execute('');
  end
  else AoWHSMap.PlayerConnectionLost;
end;

procedure TSetupEvents.SetupControlSendingMaps;
begin
  General.Manager.OverlayPriority := 5000;
  ProgressDialog.ProgDlg.Visible := True;
  ProgressDialog.Title.Text := 'Transferring Files...';
  ProgressDialog.StatusLbl.Text := 'Please Wait';
  ProgressDialog.Bar.Position := 0;
end;

procedure TSetupEvents.DPlayMessageError;
begin
  if AoWHSMap <> nil then AoWHSMap.PlayerConnectionLost;
end;

procedure TSetupEvents.SetupEventsCreate;
begin DPlay.AppGUID := ID_AOWAPP; end;

procedure TSetupEvents.DPlayDestroyPlayer(ID, NumPlayers: Integer);
var
  Player: Shortint;
begin
  if ScenSetup.FSetupControl <> nil then
    if ScenSetup.FSetupControl.GetHost then ScenSetup.FSetupControl.hDisconnectPlayer(ID);
  if (AoWHSMap <> nil) and (AoWHSMap.FPlayerCommunicator.PCC <> nil) then
  begin
    Player := AoWHSMap.FPlayerCommunicator.PCC.IndexOfSystemID(ID);
    if Player <> -1 then
      if AoWHSMap.FPlayers.GetPlayers(Shortint(Player)) <> nil then
      begin
        if AoWHSMap.FPlayers.GetPlayers(Player).FStatus = psPlaying then AoWHSMap.PlayerDisconnected(Player);
        UpdateChatPlayers;
      end;
  end;
end;

end.
