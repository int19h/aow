unit aowTCMapEvents;

{ Partly recovered aowTCMapEvents handlers, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Any remaining stub bodies are placeholders for source recovery. }

interface

uses
  Forms, HSEngine, AoWE, AoWTC, CMapCtrl, Classes;

type
  TTCMapEvents = class;


  { TTCMapEvents (instance size 76, VMT 00458004) }
  TTCMapEvents = class(TDataModule)
  public
    published
    TCMap: TAoWCombatMapControl; { +0044 }
    public
    FChatHeight: Integer; { $48; 004584BE }
    published procedure TCMapActivateMap; public  { draft }
    published procedure TCMapDeActivateMap; public  { draft }
    published procedure TCMapDeselected(HS: THexagonSprite); public
    published procedure TCMapMapChanged(const R: TMapChangedInfo); public
    published procedure TCMapMouseOverTarget(HS: THexagonSprite); public
    published procedure TCMapSeatedPlayerChanged(Player: Shortint); public
    published procedure TCMapSelected(HS: THexagonSprite); public
    published procedure TCMapShowMessage(const Info: TShowMessageInfo); public
    published procedure TCMapUnitChanged(HS: TTacticalCombatUnitHS); public
    published procedure TCMapCastSpell(Caster: TCombatSpellCaster); public
    published procedure TCMapActivateAbility(Info: TActivateAbilityInfo); public
    published procedure TCMapTurnChanged; public  { draft }
  end;

var
  TCMapEvents: TTCMapEvents;

implementation

uses SysUtils, Sound, AoWComp, Scanner, AOWWinManager, AoWLabel, AoWImage, AoWEdit, AoWListBox, AoWTBWindow, AoWSpellBook, AoWTCUnit, AoWTCScanner, AOWChatWin, AOWMWindow, AoWSWindow, aowMapEvents, AoWWinMan, AoWUnitWindow;


procedure TTCMapEvents.TCMapActivateMap;
begin
  SongPlayer.Pause(False);
  if AoWEngine.FDemo then PlaySongEx('Songs\Combat\Defend.IT', 2, 0, True)
  else
    case Random(3) of
      0: PlaySongEx('Songs\Combat\Defend.IT', 2, 0, True);
      1: PlaySongEx('Songs\Combat\Outnum.IT', 2, 0, True);
      2: PlaySongEx('Songs\Combat\Races.IT', 2, 0, True);
    end;
  AOWMWindow.MWindow.MapViewer.HSMap := AoWCombatMap;
  AoWTCScanner.TCScanner.Scanner.SetMap(AoWCombatMap);
  with TCScanner do
  begin
    Scanner.FPreviousWidth := 0;
    Scanner.FIncremental := False;
    Scanner.FSized := False;
    Scanner.FUpdateStep := -1;
  end;
  AOWMWindow.MWindow.MapWindow.Visible := True;
  General.HideWindows;
  AoWCombatMap := TAoWCombatMap(AoWHSMap.FCombatMap);
  AOWMWindow.MWindow.MapWindow.Visible := AoWCombatMap.FPlaySounds;
  AOWMWindow.MWindow.FWorldAlignWidth := AOWMWindow.MWindow.MapWindow.Alignment.AlignWidth;
  AOWMWindow.MWindow.FWorldAlignHeight := AOWMWindow.MWindow.MapWindow.Alignment.AlignHeight;
  AOWMWindow.MWindow.FWorldRect.Left := AOWMWindow.MWindow.MapWindow.Alignment.LeftOffset;
  AOWMWindow.MWindow.FWorldRect.Top := AOWMWindow.MWindow.MapWindow.Alignment.TopOffset;
  if AOWMWindow.MWindow.FWorldAlignWidth = awBoth then
    AOWMWindow.MWindow.FWorldRect.Right := AOWMWindow.MWindow.MapWindow.Alignment.RightOffset
  else AOWMWindow.MWindow.FWorldRect.Right := AOWMWindow.MWindow.MapWindow.WinWidth;
  if AOWMWindow.MWindow.FWorldAlignHeight = ahBoth then
    AOWMWindow.MWindow.FWorldRect.Bottom := AOWMWindow.MWindow.MapWindow.Alignment.BottomOffset
  else AOWMWindow.MWindow.FWorldRect.Bottom := AOWMWindow.MWindow.MapWindow.WinHeight;
  AOWMWindow.MWindow.MapWindow.Alignment.LeftOffset := AOWMWindow.MWindow.FMapRect.Left;
  AOWMWindow.MWindow.MapWindow.Alignment.TopOffset := AOWMWindow.MWindow.FMapRect.Top;
  AOWMWindow.MWindow.MapWindow.Alignment.RightOffset := AOWMWindow.MWindow.FMapRect.Right;
  AOWMWindow.MWindow.MapWindow.Alignment.BottomOffset := AOWMWindow.MWindow.FMapRect.Bottom;
  AOWMWindow.MWindow.MapWindow.WinWidth := AOWMWindow.MWindow.FMapRect.Right;
  AOWMWindow.MWindow.MapWindow.WinHeight := AOWMWindow.MWindow.FMapRect.Bottom;
  AOWMWindow.MWindow.MapWindow.Alignment.AlignWidth := AOWMWindow.MWindow.FMapAlignWidth;
  AOWMWindow.MWindow.MapWindow.Alignment.AlignHeight := AOWMWindow.MWindow.FMapAlignHeight;
  AOWMWindow.MWindow.MapWindow.FAligned := False;
  AoWTBWindow.TBWindow.TBWorld.Visible := False;
  AoWTBWindow.TBWindow.TBCombat.Visible := True;
  AoWTBWindow.TBWindow.TCUpdatePlayerIndicator;
  AoWTBWindow.TBWindow.AutoBtn.Checked := False;
  AoWTBWindow.TBWindow.TCChatBtn.Visible := AoWTBWindow.TBWindow.ChatBtn.Visible;
  AoWTBWindow.TBWindow.TCUnitBtn.Visible := False;
  AoWTBWindow.TBWindow.TaskWindow.FDrawn := False;
  AoWTCScanner.TCScanner.TCScannerWin.Visible := AoWCombatMap.FPlaySounds;
  AoWTBWindow.TBWindow.TCScannerBtn.Visible := AoWCombatMap.FPlaySounds;
  AoWTCUnit.TCUnit.TCUnitWin.Visible := False;
  if not AoWCombatMap.FPlaySounds then
  begin
    FChatHeight := AOWChatWin.ChatWindow.ChatWin.WinHeight;
    AOWChatWin.ChatWindow.ChatWin.Alignment.AlignHeight := ahBoth;
  end
  else FChatHeight := 0;
  if General.FChatVisible or not AoWCombatMap.FPlaySounds then
    AOWChatWin.ChatWindow.ChatWin.Visible := True;
end;

procedure TTCMapEvents.TCMapDeActivateMap; { Tried Self identity; no exact match. }
begin
  StopSong;
  SongPlayer.Resume;
  AOWMWindow.MWindow.MapViewer.HSMap := AoWHSMap;
  SWindow.Scanner.SetMap(AoWHSMap);
  with SWindow do
  begin
    Scanner.FPreviousWidth := 0;
    Scanner.FIncremental := False;
    Scanner.FSized := False;
    Scanner.FUpdateStep := -1;
  end;
  if FChatHeight > 0 then AOWChatWin.ChatWindow.ChatWin.WinHeight := FChatHeight;
  with ChatWindow do
  begin
    ChatWin.Alignment.AlignHeight := ahBottom;
    ChatWin.Visible := False;
  end;
  AOWChatWin.ChatWindow.FScrollPending := True;
  AOWMWindow.MWindow.FMapAlignWidth := AOWMWindow.MWindow.MapWindow.Alignment.AlignWidth;
  AOWMWindow.MWindow.FMapAlignHeight := AOWMWindow.MWindow.MapWindow.Alignment.AlignHeight;
  AOWMWindow.MWindow.FMapRect.Left := AOWMWindow.MWindow.MapWindow.Alignment.LeftOffset;
  AOWMWindow.MWindow.FMapRect.Top := AOWMWindow.MWindow.MapWindow.Alignment.TopOffset;
  if AOWMWindow.MWindow.FMapAlignWidth = awBoth then
    AOWMWindow.MWindow.FMapRect.Right := AOWMWindow.MWindow.MapWindow.Alignment.RightOffset
  else AOWMWindow.MWindow.FMapRect.Right := AOWMWindow.MWindow.MapWindow.WinWidth;
  if AOWMWindow.MWindow.FMapAlignHeight = ahBoth then
    AOWMWindow.MWindow.FMapRect.Bottom := AOWMWindow.MWindow.MapWindow.Alignment.BottomOffset
  else AOWMWindow.MWindow.FMapRect.Bottom := AOWMWindow.MWindow.MapWindow.WinHeight;
  AOWMWindow.MWindow.MapWindow.Alignment.LeftOffset := AOWMWindow.MWindow.FWorldRect.Left;
  AOWMWindow.MWindow.MapWindow.Alignment.TopOffset := AOWMWindow.MWindow.FWorldRect.Top;
  AOWMWindow.MWindow.MapWindow.Alignment.RightOffset := AOWMWindow.MWindow.FWorldRect.Right;
  AOWMWindow.MWindow.MapWindow.Alignment.BottomOffset := AOWMWindow.MWindow.FWorldRect.Bottom;
  AOWMWindow.MWindow.MapWindow.WinWidth := AOWMWindow.MWindow.FWorldRect.Right;
  AOWMWindow.MWindow.MapWindow.WinHeight := AOWMWindow.MWindow.FWorldRect.Bottom;
  AOWMWindow.MWindow.MapWindow.Alignment.AlignWidth := AOWMWindow.MWindow.FWorldAlignWidth;
  repeat
  AOWMWindow.MWindow.MapWindow.Alignment.AlignHeight := AOWMWindow.MWindow.FWorldAlignHeight;
  General.ShowWindows;
  General.Manager.FAligned := False;
  AoWTBWindow.TBWindow.TBWorld.Visible := True;
  AoWTBWindow.TBWindow.TBCombat.Visible := False;
  AoWTBWindow.TBWindow.TurnButton.FButtonChecked := AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FSingleProcessCycle;
  until True;
  AoWTCScanner.TCScanner.TCScannerWin.Visible := False;
  AoWTCUnit.TCUnit.TCUnitWin.Visible := False;
  AoWTCScanner.TCScanner.Scanner.SetMap(nil);
  General.Manager.OverlayPriority := 0;
  MapEvents.TheMapGemsChanged(AoWHSMap.FSeatedPlayer);
  MapEvents.TheMapIncomeChanged(AoWHSMap.FSeatedPlayer);
  MapEvents.TheMapPlayerMagicChanged(AoWHSMap.FSeatedPlayer);
end;

procedure TTCMapEvents.TCMapDeselected(HS: THexagonSprite);
begin
  if HS is TTacticalCombatUnitHS then
  begin
    General.FCombatUnit := nil;
    General.FSelectedUnit := nil;
    UnitWindow.UnitWin.Visible := False;
    AoWTBWindow.TBWindow.TCUnitBtn.Visible := False;
    AoWTCUnit.TCUnit.TCUnitWin.Visible := False;
  end;
end;

procedure TTCMapEvents.TCMapMapChanged(const R: TMapChangedInfo);
begin
  AoWTCScanner.TCScanner.Scanner.DrawMap(R.Bounds.Left - 8, R.Bounds.Top - 6, R.Bounds.Right - R.Bounds.Left, R.Bounds.Bottom - R.Bounds.Top);
end;

procedure TTCMapEvents.TCMapMouseOverTarget(HS: THexagonSprite);
var
  U: TAbstractUnit;
begin
  if AoWTCUnit.TCUnit.TCUnitWin.Visible then
  begin
    AoWTCUnit.TCUnit.TargetSelPnl.Visible := HS <> nil;
    AoWTCUnit.TCUnit.NoTargetPnl.Visible := HS = nil;
    if HS <> nil then
      if HS is TTacticalCombatUnitHS then
      begin
        U := TTacticalCombatUnitHS(HS).FUnit.FUnit;
        AoWTCUnit.TCUnit.TargetULbl.Text := U.GetName;
        AoWTCUnit.TCUnit.AHits.Text := IntToStr(U.GetHitPoints) + '/' + IntToStr(U.GetHits);
        AoWTCUnit.TCUnit.AMoves.Text := IntToStr(U.GetMovePoints) + '/' + IntToStr(U.GetMoves);
        AoWTCUnit.TCUnit.AAttack.Text := IntToStr(U.GetAttack);
        AoWTCUnit.TCUnit.ADamage.Text := IntToStr(U.GetDamage);
        AoWTCUnit.TCUnit.ADefense.Text := IntToStr(U.GetDefense);
        AoWTCUnit.TCUnit.AResistance.Text := IntToStr(U.GetResistance);
        AoWTCUnit.TCUnit.AMovesIcon.SetCurrent(General.MTtoInt(U.GetMoveTypes));
        U.ListAbilities(AoWTCUnit.TCUnit.USelAbilLb.Items);
      end;
  end;
end;

procedure TTCMapEvents.TCMapSeatedPlayerChanged(Player: Shortint);
begin
  AOWMWindow.MWindow.MapWindow.Visible := AoWCombatMap.FPlaySounds;
  AoWTCScanner.TCScanner.TCScannerWin.Visible := AoWCombatMap.FPlaySounds;
  if AoWCombatMap.FSeatedCombatPlayer = -1 then AoWTBWindow.TBWindow.AutoBtn.Checked := False
  else AoWTBWindow.TBWindow.AutoBtn.Checked := AoWCombatMap.FPlayers.GetPlayers(AoWCombatMap.FSeatedCombatPlayer).FAuto;
  MapEvents.TheMapGemsChanged(Player);
  MapEvents.TheMapIncomeChanged(Player);
  MapEvents.TheMapPlayerMagicChanged(Player);
end;

procedure TTCMapEvents.TCMapSelected(HS: THexagonSprite);
begin
  if HS is TTacticalCombatUnitHS then
  begin
    General.FCombatUnit := TTacticalCombatUnitHS(HS);
    AoWTCUnit.RefreshCombatUnit(TCUnit);
  end;
end;

procedure TTCMapEvents.TCMapShowMessage(const Info: TShowMessageInfo);
begin
  AoWTBWindow.TBWindow.TCMsg.TextColor := Info.Color;
  AoWTBWindow.TBWindow.TCMsg.Text := Info.Text;
end;

procedure TTCMapEvents.TCMapUnitChanged(HS: TTacticalCombatUnitHS);
begin
  if (HS = General.FCombatUnit) and (HS <> nil) then AoWTCUnit.RefreshCombatUnit(TCUnit);
end;

procedure TTCMapEvents.TCMapCastSpell(Caster: TCombatSpellCaster);
begin
  AoWTCUnit.TCUnit.UAbilLB.Selected := General.FCombatUnit.SelectSpell(Caster.FCombatCasterSpellID);
end;

procedure TTCMapEvents.TCMapActivateAbility(Info: TActivateAbilityInfo);
begin
  if Info.FAbilityID = $34 then SpellBook.ShowCombatCasting(Info);
end;

procedure TTCMapEvents.TCMapTurnChanged;
begin
  with TBWindow do
  begin
    TCTurnButton.FCurPlayer := AoWHSMap.FPlayers.GetPlayers(AoWCombatMap.FCurrentPlayer).FPlayerRace;
    if TCTurnButton.FCurPlayer = -1 then TCTurnButton.FCurPlayer := 12;
    TCTurnButton.FLastPlayer := -1;
  end;
  General.Manager.OverlayPriority := 49;
  AoWTBWindow.TBWindow.TCPInd.FDrawn := False;
end;

end.
