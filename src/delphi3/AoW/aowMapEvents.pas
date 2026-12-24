unit aowMapEvents;

{ Strategic map events and event-log dispatch recovered from AoW.exe.
  TMapEvents has instance size $48; its map control is at $44. }

interface


uses
  Forms, HSEngine, MapCtrl, AoWE, EventLog, City,
  WizardsTower, FlagEvents, Dungeon, ItemExpS, Classes;

type
  TMapEvents = class;


  { TMapEvents (instance size $48, VMT 0044E554); $44 map control. }
  TMapEvents = class(TDataModule)
  public
    published
    TheMap: TAoWMapControl; { +0044 }
    public
    published procedure TheMapActivateAbility(Request: TActivateAbilityInfo); public
    published procedure TheMapArmyChanged(Army: TArmy); public
    published procedure TheMapArmyDeselected(Army: TArmy); public
    published procedure TheMapArmyDestroyed(Army: TArmy); public
    published procedure TheMapArmySelected(Army: TArmy); public
    published procedure TheMapDayChanged(Day: Integer); public
    published procedure TheMapDeactivateHSM; public  { draft }
    published procedure TheMapEndTurn(Player: Shortint; Cancelled: Boolean); public
    published procedure TheMapExecuteEventLog(Event: TEventLog; Mode: Boolean; Done: TExecuteDoneEvent); public
    published procedure TheMapGameOver; public  { draft }
    published procedure TheMapGemsChanged(Player: Shortint); public
    published procedure TheMapGlobalMagicChanged; public  { draft }
    published procedure TheMapIncomeChanged(Player: Shortint); public
    published procedure TheMapLogbookChanged(Player: Shortint);
    published procedure TheMapMapChanged(var Info: TMapChangedInfo); public
    published procedure TheMapPlayerMagicChanged(Player: Shortint); published procedure TheMapPlayerTerminated(Player: Shortint); public { $44FA8D } published procedure TheMapSeatedPlayerChanged(Player: Shortint); public  { draft }
    published procedure TheMapShowMessage(var Info: TShowMessageInfo); public
    published procedure TheMapStructureChanged(Structure: TStructure); public
    published procedure TheMapStructureDeselected(Structure: TStructure); public
    published procedure TheMapStructureSelected(Structure: TStructure); public
    published procedure TheMapStructureDestroyed(Structure: TStructure); public
    published procedure TheMapTargetSelectionChange(Control: TTargetSelectionControl; Change: TTargetSelectionChange); public
    published procedure TheMapUnitChanged(U: TAbstractUnit); public
    published procedure TheMapCastSpell(Caster: TSpellCaster); public
    published procedure TheMapScannerIconsChanged(var Info: TMapChangedInfo); public
    published procedure TheMapItemsDeselected; public  { draft }
    published procedure TheMapItemsSelected(Items: TItemHS); public
    published procedure TheMapHSChanged(HS: THexagonSprite); public
    published procedure TheMapRelationsChanged; public  { draft }
    published procedure TheMapDiplomaticChange; public  { draft }
    published procedure TheMapStructureDblClick(Structure: TStructure); public
  end;





var
  MapEvents: TMapEvents;

implementation

uses AoWTutorialWin, AoWPasswordDlg, AoWSMTPDlg, AoWSendEmailGameDlg, AoWItemsFoundDlg, AoWArenaDlg, AoWWizardsTowerDlg, AoWRealm, Dialogs, SysUtils, Arena, PrdPlace, GlobalSpells, UnitSpells, AoWLabel, aowDPlayComp, Scanner, AOWWinManager, TurnButton, AoWEdit, Sign, AoWUnitBanner, aowHelpWin, AOWControlWin, AoWUnitWindow, AoWMessageDlg, aowSetupEvents, AoWWorldMap, AoWFileDialog, AoWPInfoWin, AOWPyreScrn, AoWMagic, AoWCityScreen, AoWProdScreen, AOWMWindow, AoWSWindow, AoWUnit, AoWWinMan, AoWTBWindow, AoWHeroInfoDlg, AoWArmyInfoDlg, AoWHeroUpgradeDlg, AoWDeformFaceDlg, AoWUnitSelDlg, AoWTargetSelection, AoWInfoWin, TCFCDlg, AoWNewTurnDialog, AoWMsgReceiveDlg, AoWHeroJoinDlg, AoWPartyJoin, AoWCityJoinDlg, AoWRelations, AoWCityRebelDlg, AoWArmyEventDlg, FastCombatWin, AoWTCUnit, AoWDisjunctionDlg, AoWCastUnitSpellDlg, AoWConstructDlg, AoWSpellBook;

procedure TMapEvents.TheMapActivateAbility(Request: TActivateAbilityInfo);
begin
  if Request.FAbilityID = 52 then SpellBook.ShowCasting(Request)
  else if Request.FAbilityID = 125 then ConstructDlg.Execute(Request)
  else if Request is TUnitSelectorAAI then UnitSelectionDlg.Execute(TUnitSelectorAAI(Request));
end;

procedure TMapEvents.TheMapArmyChanged(Army: TArmy);
begin
  if Army <> nil then
  begin
    if Army = General.FUnitList then
    begin
      TheMapArmySelected(Army);
      if UnitWindow.UnitWin.Visible then UnitWindow.ShowUnit;
      if UnitBanner.BannerPopup.Visible then UnitBanner.BannerPopupShow(Self);
    end;
    if (AoWHSMap.FSeatedPlayer = Army.FPlayer) and AoWRealm.RealmWin.Dlg.Visible and
      (AoWRealm.RealmWin.HeaderTab.Selected = 3) then AoWRealm.RealmWin.UpdateOverview;
  end
  else
    if AoWRealm.RealmWin.Dlg.Visible and (AoWRealm.RealmWin.HeaderTab.Selected = 3) then AoWRealm.RealmWin.UpdateOverview;
end;

procedure TMapEvents.TheMapArmyDeselected(Army: TArmy);
begin
  General.FAbilities.Clear;
  General.FUnitList := nil;
  ControlWin.MovesLbl.Text := '';
  ControlWin.MoveIcon.Visible := False;
  ControlWin.Emp1Fr.Visible := True;
  ControlWin.Emp1Chk.Visible := True;
  ControlWin.Emp2Fr.Visible := True;
  ControlWin.Emp2Chk.Visible := True;
  ControlWin.Emp3Fr.Visible := True;
  ControlWin.Emp3Chk.Visible := True;
  ControlWin.Emp4Fr.Visible := True;
  ControlWin.Emp4Chk.Visible := True;
  ControlWin.Emp5Fr.Visible := True;
  ControlWin.Emp5Chk.Visible := True;
  ControlWin.Emp6Fr.Visible := True;
  ControlWin.Emp6Chk.Visible := True;
  ControlWin.Emp7Fr.Visible := True;
  ControlWin.Emp7Chk.Visible := True;
  ControlWin.Emp8Fr.Visible := True;
  ControlWin.Emp8Chk.Visible := True;
  ControlWin.ControlWindow.Visible := False;
  TBWindow.ConButton.Visible := False;
  if UnitWindow.UnitWin.Visible then UnitWindow.UnitWin.Visible := False;
end;

procedure TMapEvents.TheMapArmyDestroyed(Army: TArmy);
begin
  if (Army <> nil) and (Army = General.FUnitList) then TheMapArmyDeselected(Army);
  if AoWRealm.RealmWin.Dlg.Visible and (AoWRealm.RealmWin.HeaderTab.Selected = 3) then AoWRealm.RealmWin.UpdateOverview;
end;

procedure TMapEvents.TheMapArmySelected(Army: TArmy);
var
  I, Count: Integer;
begin
  Count := 0;
  for I := 0 to 7 do General.FSelectedUnits[I] := -1;
  for I := 0 to Army.GetCount - 1 do
    if not Army.GetUnitConcealedForPlayer(I, AoWHSMap.FSeatedPlayer) then
    begin
      General.FSelectedUnits[Count] := I;
      Inc(Count);
    end;
  General.FUnitList := Army;
  ControlWin.UpdateArmy;
  if AoWHSMap.FSeatedPlayer = Army.FPlayer then AoWHSMap.FTutorialControl.ShowMessage(63, True, True);
end;

procedure TMapEvents.TheMapDayChanged(Day: Integer);
begin
  if msActivated in AoWHSMap.Status then TBWindow.TurnButton.FLastPlayer := -1;
  PInfoW.Turn.Text := AoWE.Format(TranslateRStr(DayXRStr), [Day]);
  aowMapEvents.MapEvents.TheMapGemsChanged(AoWHSMap.FSeatedPlayer);
  aowMapEvents.MapEvents.TheMapIncomeChanged(AoWHSMap.FSeatedPlayer);
  if AoWRealm.RealmWin.Dlg.Visible then AoWRealm.RealmWin.UpdateOverview;
end;

procedure TMapEvents.TheMapDeactivateHSM;
begin
  try
    General.SaveLayout; General.HideWindows;
    MWindow.MapViewer.HSMap := nil;
    SetupEvents.DPlay.DisConnect;
    if SetupEvents.FLobbyGame then AoWUnit.MainForm.Close;
  except ShowMessage('Error during close');
  end;
end;

procedure TMapEvents.TheMapEndTurn(Player: Shortint; Cancelled: Boolean);
begin
  if (AoWHSMap.FSeatedPlayer = Player) and
    (AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FGameOverStatus = goNone) then
      if Cancelled then
        begin TBWindow.TurnButton.FDrawn := False; TBWindow.TurnButton.FButtonChecked := False; end
      else General.HideTransientWindows;
  TBWindow.PInd.FDrawn := False;
end;


procedure TMapEvents.TheMapExecuteEventLog(Event: TEventLog; Mode: Boolean; Done: TExecuteDoneEvent);
var
  ArmyHS: TArmyHS;
  UnitObject: TAbstractUnit;
begin
  if not Mode then General.HideTransientWindows;
  if Event is TCombatEventLog then
    FastCombatWin.ShowCombatEvent(FastCombatWindow, TCombatEventLog(Event), Done)
  else if Event is TArmyEventLog then
    ShowArmyEvent(ArmyEventDlg, TArmyEventLog(Event), Done)
  else if Event is TCityRebellionEventLog then
    ShowRebellion(CityRebelDlg, TCityRebellionEventLog(Event), Done)
  else if Event is TDiplomaticActionEventLog then
    ShowDiplomaticEvent(RelWindow, TDiplomaticActionEventLog(Event), Done)
  else if Event is TNegotiateRequestEventLog then
  begin
    with TNegotiateRequestEventLog(Event) do
      if FObject = noCity then ShowCityNegotiation(CityJoinDlg, TNegotiateRequestEventLog(Event), Done)
      else if FObject = noArmy then
      begin
        ArmyHS := TArmyHS(AoWHSMap.MapContainer.GetField(FX, FY, FL).FindOwnedChild($20217));
        if ArmyHS <> nil then
          if ArmyHS.FArmy.Hero(ArmyHS.FArmy.GetJoinSelection(FPlayer), htAll) = nil then
            ShowPartyJoin(PartyJoinDlg, TNegotiateRequestEventLog(Event), Done)
          else ShowHeroNegotiation(HeroJoinDlg, TNegotiateRequestEventLog(Event), Done);
      end;
  end
  else if Event is TGameOverEventLog then
    if AoWHSMap.FSeatedPlayer = Event.FPlayer then
      PyreScreen.ShowGameOver(TGameOverEventLog(Event), Done)
    else ShowReceivedMessage(MsgReceiveDlg, Event, Done)
  else if Event is TNewTurnEventLog then
    NewTurnDlg.ShowNewTurn(TNewTurnEventLog(Event), Done)
  else if Event is TCombatTypeRequestEventLog then
    ShowCombatType(TCFCDialog, TCombatTypeRequestEventLog(Event), Done)
  else if Event is TShowBookEventLog then
    ShowInformationBook(WorldMap, TShowBookEventLog(Event), Done)
  else if Event is TPlayerMagicEventLog then
  begin
    with TPlayerMagicEventLog(Event) do
      case FMode of
        pmemSpellResearched: SpellBook.ShowResearchedEvent(TPlayerMagicEventLog(Event), Done);
        pmemOutOfMana: ShowMagicEvent(MagicWin, TPlayerMagicEventLog(Event), Done);
        pmemStartResearch: SpellBook.ShowResearchEvent(TPlayerMagicEventLog(Event), Done);
      end;
  end
  else if Event is THeroUpgradeEventLog then
    ShowHeroUpgrade(HeroUpgradeDlg, THeroUpgradeEventLog(Event), Done)
  else if Event is THeroJoinEventLog then
    ShowHeroJoin(HeroJoinDlg, THeroJoinEventLog(Event), Done)
  else if Event is TArmyInfoEventLog then
    with TArmyInfoEventLog(Event) do
      if FArmyView.Hero(FSelection, htAll) = nil then
        ShowArmyInfo(ArmyInfoDlg, TArmyInfoEventLog(Event), Done)
      else ShowHeroInfo(HeroInfoDlg, TArmyInfoEventLog(Event), Done)
  else if Event is TPrisonersJoinEventLog then
  begin
    UnitObject := AoWHSMap.FUnitControl.FindUnit(TPrisonersJoinEventLog(Event).FFirstUnitID);
    if (UnitObject <> nil) and (UnitObject is THero) then
      ShowPrisonerHero(HeroJoinDlg, TPrisonersJoinEventLog(Event), Done)
    else ShowPrisonersJoin(PartyJoinDlg, TPrisonersJoinEventLog(Event), Done);
  end
  else if Event is TEnterWizardsTowerEventLog then
    ShowTower(WizardsTowerDlg, TEnterWizardsTowerEventLog(Event), Done)
  else if Event is TEnterArenaEventLog then
    ShowArena(ArenaDlg, TEnterArenaEventLog(Event), Done)
  else if Event is TMessageEventLog then
    ShowMessageEvent(AoWMessageDlg.MessageDlg, TMessageEventLog(Event), Done)
  else if Event is TTutorialMessageEventLog then
    ShowTutorialEvent(TutorialWindow, TTutorialMessageEventLog(Event), Mode, Done)
  else if Event is TFlagMessageEventLog then
    ShowFlagMessage(TutorialWindow, TFlagMessageEventLog(Event), Mode, Done)
  else if Event is THelpMessageEventLog then
    HelpWindow.ShowHelpEvent(THelpMessageEventLog(Event), Mode, Done)
  else if Event is TSaveGameEventLog then
    ShowSaveGameEvent(FileDlgWindow, TSaveGameEventLog(Event), Done)
  else if Event is TSendEmailGameEventLog then
    SendEmailGameDlg.ShowSendDialog(TSendEmailGameEventLog(Event), Done)
  else if Event is TSMTPEventLog then
    ShowSMTPEvent(SMTPDlg, TSMTPEventLog(Event), Done)
  else if Event is TPasswordEventLog then
    ShowPasswordEvent(PasswordDlg, TPasswordEventLog(Event), Done)
  else if Event is TItemExplorationSiteEventLog then
    ShowItemsFound(ItemsFoundDlg, TItemExplorationSiteEventLog(Event), Done)
  else if Event is TCityProductionEventLog then CityScreen.ProductionEvent(TCityProductionEventLog(Event))
  else if Event is TProductionPlaceEventLog then ProductionScreen.ProductionEvent(TProductionPlaceEventLog(Event))
  else if Event is TUserEventLog then Done(Event);
end;

procedure TMapEvents.TheMapGameOver;
begin end;

procedure TMapEvents.TheMapGemsChanged(Player: Shortint);
var
  Update: Boolean;
begin
  Update := False;
  if AoWHSMap.FSeatedPlayer = Player then Update := True
  else if AoWHSMap.FCombatMap <> nil then
    if AoWHSMap.FCombatMap.FSeatedPlayer = Player then Update := True;
  if Update then
  begin
    if Player = -1 then Update := False
    else if AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType <> ptHuman then Update := False;
    if not Update then
    begin
      { The original clears both income signs when the gold display is cleared. }
      TBWindow.WGTLbl.Text := '';
      TBWindow.WGSign.Text := '';
      TBWindow.WMTSign.Text := '';
    end
    else
    begin
      TBWindow.WGTLbl.Text := IntToStr(AoWHSMap.FPlayers.GetPlayers(Player).FGems);
      if AoWRealm.RealmWin.Dlg.Visible and (AoWRealm.RealmWin.HeaderTab.Selected = 0) then AoWRealm.RealmWin.UpdateOverview;
    end;
    TBWindow.TGTLbl.Text := TBWindow.WGTLbl.Text;
    TBWindow.TGSign.Text := TBWindow.WGSign.Text;
    TBWindow.TMTSign.Text := TBWindow.WMTSign.Text;
  end;
end;

procedure TMapEvents.TheMapGlobalMagicChanged;
begin GlobalMagicChanged(MagicWin); end;

procedure TMapEvents.TheMapIncomeChanged(Player: Shortint);
var
  Update: Boolean;
  NetIncome: Integer;
begin
  Update := False;
  if AoWHSMap.FSeatedPlayer = Player then Update := True
  else if AoWHSMap.FCombatMap <> nil then
    if AoWHSMap.FCombatMap.FSeatedPlayer = Player then Update := True;
  if Update then
  begin
    if Player = -1 then Update := False
    else if AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType <> ptHuman then Update := False;
    if not Update then TBWindow.WGILbl.Text := ''
    else
    begin
      NetIncome := AoWHSMap.FPlayers.GetPlayers(Player).FIncome - AoWHSMap.FPlayers.GetPlayers(Player).GetUpkeep;
      if NetIncome >= 0 then
      begin
        TBWindow.WGSign.Text := '+';
        TBWindow.WGSign.TextColor := $77FF77;
        TBWindow.WGILbl.TextColor := $77FF77;
      end
      else
      begin
        TBWindow.WGSign.Text := '-';
        TBWindow.WGSign.TextColor := $77;
        TBWindow.WGILbl.TextColor := $77;
      end;
      TBWindow.WGILbl.Text := IntToStr(Abs(NetIncome));
      if AoWRealm.RealmWin.Dlg.Visible and (AoWRealm.RealmWin.HeaderTab.Selected = 0) then AoWRealm.RealmWin.UpdateOverview;
    end;
    TBWindow.TGILbl.Text := TBWindow.WGILbl.Text;
    TBWindow.TGSign.Text := TBWindow.WGSign.Text;
    TBWindow.TGSign.TextColor := TBWindow.WGSign.TextColor;
    TBWindow.TGILbl.TextColor := TBWindow.WGILbl.TextColor;
  end;
end;


procedure TMapEvents.TheMapLogbookChanged(Player: Shortint);
begin
  if Player = AoWHSMap.FSeatedPlayer then PInfoW.UpdateEvents;
end;
procedure TMapEvents.TheMapMapChanged(var Info: TMapChangedInfo);
begin
  if Info.MapLevel = SWindow.Scanner.FLevel then
    SWindow.Scanner.DrawMap(Info.Bounds.Left - 6, Info.Bounds.Top - 6,
      Info.Bounds.Right - Info.Bounds.Left,
      Info.Bounds.Bottom - Info.Bounds.Top);
end;

procedure TMapEvents.TheMapScannerIconsChanged(var Info: TMapChangedInfo);
begin
  if Info.MapLevel = SWindow.Scanner.FLevel then SWindow.Scanner.SetObDrawn(False);
end;

procedure TMapEvents.TheMapPlayerMagicChanged(Player: Shortint);
var Update: Boolean; NetIncome: Integer;
begin
  MagicPlayerChanged(MagicWin, Player);
  SpellBook.PlayerChanged(Player);
  Update := False;
  if AoWHSMap.FSeatedPlayer = Player then Update := True
  else if AoWHSMap.FCombatMap <> nil then
    if AoWHSMap.FCombatMap.FSeatedPlayer = Player then Update := True;
  if Update then
  begin
    if Player = -1 then Update := False
    else if AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType <> ptHuman then Update := False;
    if not Update then
    begin TBWindow.WMTLbl.Text := ''; TBWindow.WMILbl.Text := ''; end
    else
    begin
      TBWindow.WMTLbl.Text := IntToStr(AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.FMana);
      NetIncome := AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.GetManaIncome -
        AoWHSMap.FPlayers.GetPlayers(Player).FMagicControl.GetManaUpkeep;
      if NetIncome >= 0 then
      begin TBWindow.WMTSign.Text := '+'; TBWindow.WMTSign.TextColor := $77FF77; TBWindow.WMILbl.TextColor := $77FF77; end
      else
      begin TBWindow.WMTSign.Text := '-'; TBWindow.WMTSign.TextColor := $77; TBWindow.WMILbl.TextColor := $77; end;
      TBWindow.WMILbl.Text := IntToStr(Abs(NetIncome));
    end;
    TBWindow.TMTLbl.Text := TBWindow.WMTLbl.Text;
    TBWindow.TMILbl.Text := TBWindow.WMILbl.Text;
    TBWindow.TMTSign.Text := TBWindow.WMTSign.Text;
    TBWindow.TMTSign.TextColor := TBWindow.WMTSign.TextColor;
    TBWindow.TMILbl.TextColor := TBWindow.WMILbl.TextColor;
  end;
end;


procedure TMapEvents.TheMapPlayerTerminated(Player: Shortint);
begin
  TBWindow.UpdatePlayerIndicator;
  if AoWHSMap <> nil then
    if AoWHSMap.FConnectionType = pcNetwork then
      if Player = AoWHSMap.FSeatedPlayer then SetupEvents.DPlay.DisConnect;
end;
procedure TMapEvents.TheMapSeatedPlayerChanged(Player: Shortint);
begin
  if Player = -1 then
  begin
    General.HideWindows;
    General.Manager.OverlayPriority := 0;
    TBWindow.CurP.Visible := False;
    TBWindow.FWorldClockDelay := 0;
    TBWindow.TurnButton.FCurPlayer := 12;
    TBWindow.TurnButton.FLastPlayer := TBWindow.TurnButton.FCurPlayer;
    TBWindow.TurnButton.FAnimationFrame := TBWindow.TurnButton.FCurPlayer * 7;
  end
  else
  begin
    General.ShowWindows;
    with TBWindow.TurnButton do
      if (msActivated in AoWHSMap.Status) and not FAnimating then
      begin
        if Player > -1 then FCurPlayer := AoWHSMap.FPlayers.GetPlayers(Player).FPlayerRace else FCurPlayer := -2;
        if FCurPlayer = -1 then FCurPlayer := 12;
        FLastPlayer := -1;
      end;
    TBWindow.CurP.Visible := AoWHSMap.FPlayMode = pmTurn;
    PInfoW.UpdatePlayer;
    if AoWRealm.RealmWin.Dlg.Visible then AoWRealm.RealmWin.UpdateOverview;
  end;
  TheMapGemsChanged(Player); TheMapIncomeChanged(Player); TheMapPlayerMagicChanged(Player);
  TBWindow.PInd.FDrawn := False;
  PInfoW.UpdateEvents;
end;

procedure TMapEvents.TheMapShowMessage(var Info: TShowMessageInfo);
begin
  TBWindow.TBMessEdit.TextColor := Info.Color;
  TBWindow.TBMessEdit.Text := Info.Text;
end;

procedure TMapEvents.TheMapStructureChanged(Structure: TStructure);
begin
  UpdateStructureInfo(IWindow, Structure);
  if Structure <> nil then
  begin
    CityScreen.CityChanged(Structure);
    ProductionScreen.PlaceChanged(Structure);
  end;
  if AoWRealm.RealmWin.Dlg.Visible and (AoWRealm.RealmWin.HeaderTab.Selected < 3) then AoWRealm.RealmWin.UpdateOverview;
end;

procedure TMapEvents.TheMapStructureDeselected(Structure: TStructure);
begin
  if General.FSign <> nil then
    General.FSign.ChangeText(AoWHSMap.FSeatedPlayer, IWindow.SignText.Items);
  General.FStructure := nil; General.FCity := nil; General.FProductionPlace := nil;
  General.FProductionControl := nil; General.FSign := nil;
  IWindow.StructNameLbl.Text := ''; IWindow.StructLine.Visible := False;
  IWindow.InfoWin.Visible := False; TBWindow.StructButton.Visible := False;
end;

procedure TMapEvents.TheMapStructureDestroyed(Structure: TStructure);
begin
  if (Structure <> nil) and (Structure = General.FStructure) then TheMapStructureDeselected(Structure);
  if AoWRealm.RealmWin.Dlg.Visible then if (AoWRealm.RealmWin.HeaderTab.Selected = 2) or (AoWRealm.RealmWin.HeaderTab.Selected = 1) then AoWRealm.RealmWin.UpdateOverview;
end;

procedure TMapEvents.TheMapStructureSelected(Structure: TStructure);
begin
  General.FPreviousStructure := General.FStructure;
  General.FStructure := Structure;
  General.FProductionControl := nil;
  ShowStructureInfo(IWindow, Structure);
end;

procedure TMapEvents.TheMapItemsDeselected;
begin HideItemSelection(IWindow); end;

procedure TMapEvents.TheMapItemsSelected(Items: TItemHS);
begin ShowItemSelection(IWindow, Items); end;

procedure TMapEvents.TheMapTargetSelectionChange(Control: TTargetSelectionControl; Change: TTargetSelectionChange);
begin ShowTargetSelection(TargetSelectionDlg, Control, Change); end;

procedure TMapEvents.TheMapUnitChanged(U: TAbstractUnit);
begin
  if U = General.FSelectedUnit then
  begin
    if UnitWindow.UnitWin.Visible then UnitWindow.ShowUnit;
    if UnitBanner.BannerPopup.Visible then UnitBanner.BannerPopupShow(Self);
  end;
  SpellBook.UnitChanged(U);
end;

procedure TMapEvents.TheMapCastSpell(Caster: TSpellCaster);
begin
  if Caster is TUnitSpellCaster then ShowUnitSpellCaster(CastUnitSpellDlg, TUnitSpellCaster(Caster))
  else if Caster is TDisjunctionSpellCaster then DisjunctionDlg.Execute(TDisjunctionSpellCaster(Caster))
  else if Caster is TCosmeticSurgerySpellCaster then DeformFaceDlg.Execute(TCosmeticSurgerySpellCaster(Caster));
end;

procedure TMapEvents.TheMapHSChanged(HS: THexagonSprite);
begin
  if HS is TItemHS then UpdateItemSelection(IWindow, TItemHS(HS));
end;

procedure TMapEvents.TheMapRelationsChanged;
begin RefreshRelations(RelWindow); end;

procedure TMapEvents.TheMapDiplomaticChange;
begin RefreshRelations(RelWindow); end;

procedure TMapEvents.TheMapStructureDblClick(Structure: TStructure);
begin
  if Structure = General.FStructure then
    if (General.FStructure is TCity) and (TCity(General.FStructure).FPlayer = AoWHSMap.FSeatedPlayer) then
      CityScreen.ShowCity(TCity(General.FStructure))
    else if (General.FStructure is TProductionPlace) and TProductionPlace(General.FStructure).CanDblClick and
      (TPlayerStructure(General.FStructure).FPlayer = AoWHSMap.FSeatedPlayer) then
      ProductionScreen.ShowPlace(TProductionPlace(General.FStructure))
    else if General.FStructure is TWizardsTower then TWizardsTower(General.FStructure).Enter
    else if General.FStructure is TArena then TArena(General.FStructure).Enter;
end;


end.
