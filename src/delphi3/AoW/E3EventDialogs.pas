unit E3EventDialogs;

{ Event-log dialog routines called by TMapEvents in AoW.exe. }
interface
uses Classes, SysUtils, AoWE, EventLog, FastCombatWin, AoWRelations,
  E2Globals, AoWWorldMap, AoWSMTPDlg, TCFCDlg, AoWNewTurnDialog, aowHelpWin, AoWSendEmailGameDlg, AoWPasswordDlg, AoWArmyEventDlg, AoWCityRebelDlg, AoWCityJoinDlg, AoWPartyJoin, AoWHeroJoinDlg, AoWMsgReceiveDlg, AoWTutorialWin, AoWHeroUpgradeDlg, AoWHeroInfoDlg, AoWWizardsTowerDlg, AoWArenaDlg, AoWItemsFoundDlg;


procedure ShowInformationBook(Dialog: TWorldMap; Event: TShowBookEventLog; Done: TExecuteDoneEvent);
procedure ShowCombatType(Dialog: TTCFCDialog; Event: TCombatTypeRequestEventLog; Done: TExecuteDoneEvent);
procedure ShowSMTPEvent(Dialog: TSMTPDlg; Event: TSMTPEventLog; Done: TExecuteDoneEvent);
var
  HelpWindow: THelpWindow absolute aowHelpWin.HelpWindow; { $45B04C } SendEmailGameDlg: TSendEmailGameDlg; PasswordDlg: TPasswordDlg;
  ArmyEventDlg: TArmyEventDlg;
  CityRebelDlg: TCityRebelDlg;
  CityJoinDlg: TCityJoinDlg;
  PartyJoinDlg: TPartyJoinDlg;
  HeroJoinDlg: THeroJoinDlg;
  MsgReceiveDlg: TMsgReceiveDlg;
  TutorialWindow: TTutorialWindow absolute E2Globals.TutorialWindow; { $45B278 }
  HeroUpgradeDlg: THeroUpgradeDlg;
  HeroInfoDlg: THeroInfoDlg;
  WizardsTowerDlg: TWizardsTowerDlg;
  ArenaDlg: TArenaDlg;
  ItemsFoundDlg: TItemsFoundDlg;
  FastCombatWindow: TFastCombatWindow; { $45B1B0 }
  NewTurnDlg: TNewTurnDlg; { $45B1E8 }
  TCFCDialog: TTCFCDialog; { $45B1F0 }

implementation
uses AoWWinMan, E3Globals, AoWComp, AoWButton, AoWImage, aowIntStr;








































































































































procedure ShowCombatType(Dialog: TTCFCDialog; Event: TCombatTypeRequestEventLog; Done: TExecuteDoneEvent);
begin
  with Dialog do
    if E3Globals.DialogWin.FSkipCombatChoice then
    begin
      if TCchk.Checked then Event.Select(TCombatType(2)) else Event.Select(TCombatType(1));
      Done(Event);
    end
    else
    begin
      FRequest := Event; FRequest.AddRef;
      FOnDone := TNotifyEvent(Done);
      General.Manager.OverlayPriority := 49;
      if TCchk.Checked then Event.Select(TCombatType(2)) else Event.Select(TCombatType(1));
      if AoWHSMap.FPlayers.GetPlayers(FRequest.FPlayer).FPlayerType = ptHuman then
      begin CancelBtn.Visible := True; FightBtn.Alignment.AlignWidth := awLeft; end
      else
      begin CancelBtn.Visible := False; FightBtn.Alignment.AlignWidth := awCenter; end;
      Dlg.ReAlign;
      Dlg.Visible := True;
      AoWHSMap.FTutorialControl.ShowMessage(61, True, True);
    end;
end;

procedure ShowInformationBook(Dialog: TWorldMap; Event: TShowBookEventLog; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    FOnBookClosed := TNotifyEvent(Done);
    FBookContext := Event;
    if FBookContext <> nil then FBookContext.AddRef;
    LabelL.Text := AoWHSMap.FMapName;
    MemoL.Items.Clear;
    MemoL.Items.AddStrings(AoWHSMap.FDescription);
    LabelR.Text := TranslateRStr(MapSettingsRStr);
    MemoR.Items.Clear;
    if AoWHSMap.FVictoryCondition = TVictoryCondition(0) then
      MemoR.Items.Add(AoWE.Format(TranslateRStr(ObjectiveXRStr), [TranslateRStr(ConquerTheMapRStr)]))
    else MemoR.Items.Add(AoWE.Format(TranslateRStr(ObjectiveXRStr), [TranslateRStr(AoWE.TVictoryConditionRStr[AoWHSMap.FVictoryCondition])]));
    if AoWHSMap.FDayLimit > 0 then MemoR.Items.Add(AoWE.Format(TranslateRStr(DayLimitXRStr), [IntToStr(AoWHSMap.FDayLimit)]));
    if AoWHSMap.FAlliedVictory then
      MemoR.Items.Add(AoWE.Format(TranslateRStr(AlliedVictoryXRStr), [TranslateRStr(EnabledRStr)]))
    else MemoR.Items.Add(AoWE.Format(TranslateRStr(AlliedVictoryXRStr), [TranslateRStr(DisabledRStr)]));
    MemoR.Items.Add(AoWE.Format(TranslateRStr(PlayersOnMapXRStr), [IntToStr(AoWHSMap.FPlayers.GetCount - 1)]));
    MemoR.Items.Add(AoWE.Format(TranslateRStr(MaximumSphereLevelXRStr), [IntToStr(AoWHSMap.FSphereCount)]));
    MemoR.Items.Add(AoWE.Format(TranslateRStr(MaximumPlayerHeroesXRStr), [IntToStr(AoWHSMap.FHeroCountMax)]));
    if (AoWHSMap.FConnectionType = TPlayerConnectionType(0)) and AoWHSMap.FRequestCombatType then
      MemoR.Items.Add(AoWE.Format(TranslateRStr(GametypeXRStr),
        [TranslateRStr(AoWE.TPlayerConnectionTypeRStr[AoWHSMap.FConnectionType]) + '/' + TranslateRStr(HotSeatRStr)]))
    else MemoR.Items.Add(AoWE.Format(TranslateRStr(GametypeXRStr), [TranslateRStr(AoWE.TPlayerConnectionTypeRStr[AoWHSMap.FConnectionType])]));
    MemoR.Items.Add(AoWE.Format(TranslateRStr(TurnModeXRStr), [TranslateRStr(TPlayModeRStr[AoWHSMap.FPlayMode])]));
    PicL.Visible := False; PicR.Visible := False; MemoL.Visible := True;
    MemoR.Visible := True; Back.Visible := False; Cancel.Visible := False;
    Next.Visible := False; BookWin.Visible := True;
    if BookWin.FBackSurface <> nil then BookWin.FBackSurface.Cls(BookWin.FMaskColor);
    General.Manager.OverlayPriority := 49;
  end;
end;

procedure ShowSMTPEvent(Dialog: TSMTPDlg; Event: TSMTPEventLog; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    ResetProgress;
    FDone := Done; FEvent := Event; with FEvent do AddRef;
    RecipientLbl.Text := AoWE.Format(TranslateRStr(RecipientXRStr), [Event.FToAddress]);
    try
      IMSSMTP.FMessage := IMSMessage;
      IMSSMTP.FHost := AoWEngine.FRegistry.GetSMTPServer;
      IMSSMTP.WinsockLoaded := True;
      with IMSMessage do
      begin
        FEncode := False; FIncludeHeader := False;
        FHeader.FFrom := Event.FFromAddress;
        FRecipients.Clear;
        Dialog.IMSMessage.FRecipients.AddAddress(Event.FToAddress, '');
      end;
      IMSMessage.FSubject := Event.FSubject;
      IMSMessage.SetBody(Event.FMessage);
      IMSMessage.FAttachments.Clear;
      IMSMessage.FAttachments.AddFile(Event.FFileName);
      StartSending;
      Dlg.Visible := True;
    except
      FEvent.FSuccess := False;
      FFinished := True;
      Dlg.Visible := True;
    end;
  end;
end;

end.
