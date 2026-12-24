unit AoWWinMan;

{ Draft declarations of AoWWinMan, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Classes, Forms, Engine, AoWE, AoWWindow, AoWTC, City, PrdPlace, Sign, AOWToolTip, AOWWinManager;

type
  TGeneral = class;


  { TGeneral (instance size $CC, VMT 00453FC4).
    $68 preview settings; $78 abilities; $7C active ability count;
    $84 selected indices; $A4 unit list; $C0 selected unit; $C4 combat sprite. }
  TGeneral = class(TDataModule)
  public
    published
    Manager: TAOWWinManager; { +0044 }
    ToolTip: TAOWToolTip; { +0048 }
    public
    FWindowsHidden: Boolean; FReserved4D: array[0..10] of Byte; FInfoVisible, FRealmVisible, FMagicVisible, FReserved5B, FReserved5C, FUnitVisible, FScannerVisible, FControlVisible, FChatVisible, FMapVisible, FReserved62, FReserved63, FReserved64, FTargetVisible: Boolean; FReserved66: array[0..1] of Byte; { $4C..$67; 00455A34 }
    { conflict: FSavedWindowVisibility: array[0..15] of Boolean; }
    { conflict: FPInfoVisible, FControlVisible, FUnitVisible: Boolean; FReserved5B: array[0..1] of Byte; FRealmVisible, FScannerVisible, FInfoVisible, FChatVisible, FMapVisible: Boolean; FReserved62: array[0..2] of Byte; FMagicVisible: Boolean; }
    FUnitShowInfo: TP2UnitShowInfo; { $68; 0044A1E5 }
    { $69..$73 are part of FUnitShowInfo. }
    FReserved74: Integer; { $74 }
    FAbilities: TList; { $78 }
    FActiveAbilityCount: Integer; { $7C } F_General_80: Integer;
    FSelectedUnits: array[0..7] of Integer; { $84 }
    FUnitList: TArmy; { $A4 }
    FStructure: TStructure; { $A8; 00442354 } FPreviousStructure: TStructure; { $AC } FCity: TCity; { $B0 } FProductionPlace: TProductionPlace; { $B4 } FProductionControl: TProductionControl; { $B8; 004437FC } FSign: TSign; { $BC }
    FSelectedUnit: TAbstractUnit; { $C0; 00449DCD }
    { conflict: FUnit: TAbstractUnit; }
    FCombatUnit: TTacticalCombatUnitHS; { $C4 }
    F_General_C8: array[0..3] of Byte;
    procedure ReturnToTitle;
    procedure HideWindows;
    procedure ShowWindows;
    procedure HideTransientWindows;
    procedure SaveLayout;
    procedure PlayButtonSound(Kind: Byte); { draft; 00455DFC }
    { conflict: procedure ButtonSound(Index: Byte); }
    procedure SortLists(var Lists: TList; Order: Byte); { draft; 00455744 }
    procedure RegisterDialog(Window: TAOWWindow); { draft; 00456AAC }
    procedure UnregisterDialog(Window: TAOWWindow); { draft; 00456B34 }
    function IndexOfUnit(U: TAbstractUnit): Integer;
    procedure BuildAbilities; { 00455D10 }
    published procedure ManagerChangeCursor; public  { draft }
    function SphereToImage(Sphere: TMagicSphere): Integer;
    published procedure GeneralCreate; public  { draft }
    published procedure GeneralDestroy; public  { draft }
    published procedure ResetLayout; public  { draft }
    published function MTtoInt(MoveTypes: TMoveTypes): Integer; public
    published procedure ManagerDebugMessage(Text: string); public
    published procedure MapProgress(Sender: TEObject; const Message: string; Progression: Integer); public { 00454CA7 }
    { conflict: procedure MapProgress(Sender: TObject; const Text: string; Position: Integer); }
    published procedure ManagerKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
    published procedure ManagerUpdate; public  { draft }
  end;


var
  General: TGeneral;

procedure LoadGame(Controller: TGeneral; Name: string);

procedure LoadCampaign(Controller: TGeneral; Name: string);

procedure StartGame(Controller: TGeneral);

procedure SaveGame(Controller: TGeneral; Name: string);
procedure SaveCampaign(Controller: TGeneral; Name: string);
function HasModalWindow(Controller: TGeneral): Boolean;
procedure RestoreWindowLayout(Controller: TObject);

implementation

uses AoWRealm, AoWMemo, AoWHTMLMemo, aowIntGfxMod, aowHelpWin, AOWGauge, AoWHScroll, AoWListBox, aowUserDrawBox, CMapCtrl, aowDPlayComp, Scanner, AoWComboBox, AoWBookWindow, WMCampaign, FileCtrl, AowUserWindow, StartMenu, FontMod, AoWEmailSettingsDlg, AoWArnoLine, AoWLenLine, AoWPInfoWin, CenterViewLoc, CombatStructure, MainStructure, SingleCombatHex, House, Townhall, IsoCombatHex, WorkShop, AoWArenaDlg, AoWIntStr, AoWSoundDlg, AoWMagic, AoWTCUnit, AoWTCScanner, AOWChatWin, AoWInfoWin, AoWPWindows, AOWTitleWindow, AoWProgressDialog, AoWTitleScene, AOWMWindow, AoWSWindow, AoWVideoDlg, aowSetupEvents, AoWWorldMap, AoWUnitBanner, aowMapEvents, AOWDialogWin, AoWUnitWindow, AOWControlWin, AoWInfoBanner, AoWTBWindow, Windows, SysUtils, AoWReg, Sound, HSEngine, AoWComp, AoWLabel, AOWMenu, AoWWinGeneric, AoWTabPanel, TurnButton, AoWTargetSelection, AoWUnit;

function TGeneral.IndexOfUnit(U: TAbstractUnit): Integer;
var
  I: Integer;
begin
  Result := -1;
  if (FSelectedUnits[0] > -1) and (FUnitList <> nil) then
    for I := 0 to 7 do
      if (FSelectedUnits[I] > -1) and (I < FUnitList.Count) then
        if U = FUnitList.GetUnit(FSelectedUnits[I]) then Result := I;
end;

function TGeneral.SphereToImage(Sphere: TMagicSphere): Integer;
begin
  case Sphere of
    msLife: Result := 27;
    msDeath: Result := 30;
    msEarth: Result := 33;
    msAir: Result := 36;
    msWater: Result := 39;
  else Result := 42;
  end;
end;

function TGeneral.MTtoInt(MoveTypes: TMoveTypes): Integer;
begin
  Result := 0;
  if MoveTypes * [mtForestry] = [mtForestry] then Result := 2;
  if MoveTypes * [mtMountaineering] = [mtMountaineering] then Result := 4;
  if MoveTypes * [mtSwimming] = [mtSwimming] then Result := 6;
  if MoveTypes * [mtWalking, mtSwimming] = [mtWalking, mtSwimming] then Result := 8;
  if MoveTypes * [mtSwimming, mtForestry] = [mtSwimming, mtForestry] then Result := 10;
  if MoveTypes * [mtSwimming, mtMountaineering] = [mtSwimming, mtMountaineering] then Result := 12;
  if MoveTypes * [mtForestry, mtMountaineering] = [mtForestry, mtMountaineering] then Result := 14;
  if MoveTypes * [mtSwimming, mtForestry, mtMountaineering] = [mtSwimming, mtForestry, mtMountaineering] then Result := 16;
  if MoveTypes * [mtFlying] = [mtFlying] then Result := 18;
end;

procedure TGeneral.ManagerChangeCursor;
begin
  SetMainCursor(MainForm, Manager.Cursor);
end;

procedure TGeneral.GeneralCreate;
begin
  FUnitShowInfo.Direction := 3;
  FUnitShowInfo.Overlays := [uoRank];
  FAbilities := TList.Create;
end;

procedure TGeneral.GeneralDestroy;
var
  I: Integer;
begin
  for I := 0 to FAbilities.Count - 1 do TObject(FAbilities[I]).Free;
  FAbilities.Free;
end;

procedure TGeneral.ResetLayout; { Tried addressable Self; no exact match. }
begin
  with SWindow.ScannerWindow do
  begin
    with Alignment do begin TopOffset := 0; RightOffset := 0; end;
    if General.Manager.WinHeight > 700 then
      WinHeight := (General.Manager.WinHeight - TBWindow.TaskWindow.WinHeight) div 3
    else
      WinHeight := (General.Manager.WinHeight - TBWindow.TaskWindow.WinHeight) div 2;
    WinWidth := (WinHeight * 200) div 216;
    if AoWHSMap <> nil then Visible := (AoWHSMap.FCombatMap = nil) and MWindow.MapWindow.Visible;
  end;
  with PInfoW.PInfoWin do
  begin
    with Alignment do begin BottomOffset := 0; RightOffset := 0; end;
    WinWidth := SWindow.ScannerWindow.WinWidth;
    WinHeight := SWindow.ScannerWindow.WinHeight;
    if AoWHSMap <> nil then Visible := (AoWHSMap.FCombatMap = nil) and MWindow.MapWindow.Visible;
  end;
  with ControlWin.ControlWindow do
  begin
    with Alignment do begin TopOffset := SWindow.ScannerWindow.WinHeight; RightOffset := 0; end;
    WinWidth := SWindow.ScannerWindow.WinWidth;
    WinHeight := SWindow.ScannerWindow.WinHeight;
    Visible := False;
  end;
  with IWindow.InfoWin do
  begin
    with Alignment do begin TopOffset := SWindow.ScannerWindow.WinHeight; RightOffset := 0; end;
    WinWidth := SWindow.ScannerWindow.WinWidth;
    WinHeight := SWindow.ScannerWindow.WinHeight;
    Visible := False;
  end;
  with AoWTargetSelection.TargetSelectionDlg.Dlg do
  begin
    with Alignment do begin TopOffset := SWindow.ScannerWindow.WinHeight; RightOffset := 0; end;
    WinWidth := SWindow.ScannerWindow.WinWidth;
    WinHeight := SWindow.ScannerWindow.WinHeight;
  end;
  with AoWRealm.RealmWin.Dlg do
  begin
    with Alignment do
    begin
      BottomOffset := TBWindow.TaskWindow.WinHeight;
      LeftOffset := 0; RightOffset := SWindow.ScannerWindow.WinWidth;
      AlignWidth := awBoth; AlignHeight := ahBottom;
    end;
    WinWidth := MinWidth; WinHeight := MinHeight; Visible := False;
  end;
  with MagicWin.Dlg do
  begin
    with Alignment do
    begin
      BottomOffset := TBWindow.TaskWindow.WinHeight;
      LeftOffset := 0; RightOffset := SWindow.ScannerWindow.WinWidth;
      AlignWidth := awBoth; AlignHeight := ahBottom;
    end;
    WinWidth := MinWidth; WinHeight := MinHeight; Visible := False;
  end;
  with UnitWindow.UnitWin do
  begin
    with Alignment do begin AlignWidth := awCenter; AlignHeight := ahCenter; end;
    WinWidth := MinWidth; WinHeight := MinHeight; Visible := False;
  end;
  with ChatWindow.ChatWin do
  begin
    with Alignment do
    begin
      BottomOffset := TBWindow.TaskWindow.WinHeight;
      LeftOffset := 0; RightOffset := SWindow.ScannerWindow.WinWidth;
      AlignWidth := awBoth; AlignHeight := ahBottom;
    end;
    WinWidth := MinWidth; WinHeight := MinHeight; Visible := False;
  end;
  with TCScanner.TCScannerWin do
  begin
    with Alignment do begin TopOffset := 0; RightOffset := 0; end;
    WinHeight := ((General.Manager.WinHeight - TBWindow.TaskWindow.WinHeight) * 170) div 432;
    WinWidth := (WinHeight * 150) div 170;
    if AoWHSMap <> nil then Visible := (AoWHSMap.FCombatMap <> nil) and MWindow.MapWindow.Visible;
  end;
  with TCUnit.TCUnitWin do
  begin
    with Alignment do begin BottomOffset := 0; RightOffset := 0; end;
    WinHeight := General.Manager.WinHeight - TBWindow.TaskWindow.WinHeight - TCScanner.TCScannerWin.WinHeight;
    WinWidth := TCScanner.TCScannerWin.WinWidth; Visible := False;
  end;
  with MWindow.MapWindow.Alignment do
  begin
    AlignHeight := ahBoth; AlignWidth := awBoth; TopOffset := 0; LeftOffset := 0;
  end;
  MWindow.FWorldAlignHeight := ahBoth; MWindow.FWorldAlignWidth := awBoth;
  MWindow.FWorldRect := Rect(0, 0, SWindow.ScannerWindow.WinWidth, TBWindow.TaskWindow.WinHeight);
  MWindow.FMapAlignHeight := ahBoth; MWindow.FMapAlignWidth := awBoth;
  MWindow.FMapRect := Rect(0, 0, TCScanner.TCScannerWin.WinWidth, TBWindow.TaskWindow.WinHeight);
  if AoWHSMap <> nil then
    if AoWHSMap.FCombatMap = nil then
      MWindow.MapWindow.Alignment.RightOffset := SWindow.ScannerWindow.WinWidth
    else
      MWindow.MapWindow.Alignment.RightOffset := TCScanner.TCScannerWin.WinWidth;
  MWindow.MapWindow.Alignment.BottomOffset := TBWindow.TaskWindow.WinHeight;
  if ChatWindow.ChatWin.Visible then RegisterDialog(ChatWindow.ChatWin);
  Manager.FAligned := False;
end;

procedure TGeneral.ManagerDebugMessage(Text: string);
begin
  DialogWin.AddDebugMessage(Text);
end;

procedure LoadCampaign(Controller: TGeneral; Name: string);
begin
  if AoWHSMap <> nil then AoWEngine.CloseHSM(nil);
  AoWEngine.LoadCampaign(Name);
  if AoWEngine.FCampaign <> nil then
    if AoWEngine.FCampaign.FScenarioStarted then
    begin
      AoWProgressDialog.ProgressDialog.Title.Text := TranslateRStr(LoadingRStr) + ': ' + ExtractFileName(Name) + '...';
      AoWProgressDialog.ProgressDialog.StatusLbl.Text := '';
      AoWProgressDialog.ProgressDialog.Bar.Position := 0;
      AoWProgressDialog.ProgressDialog.Bar.Max := 100;
      AoWProgressDialog.ProgressDialog.ProgDlg.Visible := True;
      if not AoWTitleScene.TitleScene.Window.Visible then General.Manager.OverlayPriority := 5000;
      SongPlayer.Stop(False);
      SongPlayer.Songs.Clear;
      FadeMusicVolume(0, 1);
      AoWEngine.LoadCampaignMap(Controller.MapProgress);
      General.Manager.OverlayPriority := 0;
      AoWProgressDialog.ProgressDialog.ProgDlg.Visible := False;
    end
    else
    begin
      AoWTitleScene.TitleScene.HideScene;
      ShowCampaignMap(AoWWorldMap.WorldMap);
    end;
end;


procedure SaveCampaign(Controller: TGeneral; Name: string);
begin
  AoWHSMap.SaveGame(Name); { Original campaign-save command uses the map save routine. }
end;

procedure LoadGame(Controller: TGeneral; Name: string);
begin
  if AoWHSMap <> nil then AoWEngine.CloseHSM(nil);
  AoWProgressDialog.ProgressDialog.Title.Text := TranslateRStr(LoadingRStr) + ': ' + ExtractFileName(Name) + '...';
  AoWProgressDialog.ProgressDialog.StatusLbl.Text := '';
  AoWProgressDialog.ProgressDialog.Bar.Position := 0;
  AoWProgressDialog.ProgressDialog.Bar.Max := 100;
  AoWProgressDialog.ProgressDialog.ProgDlg.Visible := True;
  if not AoWTitleScene.TitleScene.Window.Visible then General.Manager.OverlayPriority := 5000;
  SongPlayer.Stop(False);
  SongPlayer.Songs.Clear;
  FadeMusicVolume(0, 1);
  AoWEngine.LoadHSM(Name, False, Controller.MapProgress);
  if AoWEngine.FDemo and (AoWHSMap <> nil) and not AoWHSMap.FShowAllPlayers then Controller.ReturnToTitle;
  General.Manager.OverlayPriority := 0;
  AoWProgressDialog.ProgressDialog.ProgDlg.Visible := False;
end;

procedure StartGame(Controller: TGeneral);
var
  I: Integer;
begin
  Controller.FWindowsHidden := False;
  SongPlayer.Songs.Clear;
  if AoWHSMap.FGameSongs.Songs.Count <> 0 then
    SongPlayer.Songs.AddStrings(AoWHSMap.FGameSongs.Songs)
  else
  begin
    if AoWHSMap.FStartupSongs.Songs.Count <> 0 then
    begin
      for I := 0 to AoWHSMap.FStartupSongs.Songs.Count - 1 do
        if CompareText(AoWHSMap.FStartupSongs.SongNames[I], TranslateRStr(FileNotFoundRStr)) <> 0 then
          SongPlayer.Songs.Add(AoWHSMap.FStartupSongs.Songs[I]);
    end
    else SongPlayer.Songs.Add('Songs\Heartwoo.it');
  end;
  SongPlayer.Play(0);
  SetMusicVolume(AoWSoundDlg.SoundDlg.MusicVolume.Position);
  AoWPWindows.PopupWindows.OverViewsMenu.Items.Clear;
  AoWPWindows.PopupWindows.OverViewsMenu.Items.Add(TranslateRStr(BackgroundRStr));
  if AoWEngine.FCampaign <> nil then AoWPWindows.PopupWindows.OverViewsMenu.Items.Add(TranslateRStr(CampaignRStr));
  AoWTitleScene.TitleScene.Window.Visible := False;
  AOWTitleWindow.TitleWindow.TitleWin.Visible := False;
  AoWTBWindow.TBWindow.TaskWindow.Visible := True;
  AOWMWindow.MWindow.MapWindow.Visible := True;
  AoWSWindow.SWindow.ScannerWindow.Visible := True;
  AOWMWindow.MWindow.MapViewer.HSMap := AoWHSMap;
  AoWSWindow.SWindow.Scanner.SetMap(AoWHSMap);
  AoWSWindow.SWindow.Scanner.SetLevel(AoWHSMap.MapContainer.GetMapLevel(0));
  AoWTBWindow.TBWindow.TurnButton.FButtonChecked := False;
  AoWTBWindow.TBWindow.ChatBtn.Visible := SetupEvents.DPlay.Connected;
  General.Manager.FAligned := False;
  with AoWSWindow.SWindow.Scanner do
  begin
    FPreviousWidth := 0;
    FIncremental := False;
    FSized := False;
  end;
  AoWSWindow.SWindow.ScannerTab.Items.Clear;
  AoWSWindow.SWindow.ScannerTab.Items.Add(TranslateRStr(SurfaceRStr));
  if AoWHSMap.MapContainer.LevelCount > 1 then AoWSWindow.SWindow.ScannerTab.Items.Add(TranslateRStr(CavernsRStr));
  if AoWHSMap.MapContainer.LevelCount > 2 then AoWSWindow.SWindow.ScannerTab.Items.Add(TranslateRStr(DepthsRStr));
  AoWSWindow.SWindow.ScannerTab.Selected := 0;
  with AoWSWindow.SWindow.ScannerTab do FSized := False;
  AoWSWindow.SWindow.Scanner.SetTWidth(0);
  AoWSWindow.SWindow.Scanner.SetTHeight(0);
  AoWSWindow.SWindow.Scanner.SetTLeft(-1);
  AoWSWindow.SWindow.Scanner.SetTTop(-1);
  AoWSWindow.SWindow.Scanner.FUpdateStep := -1;
  AoWSWindow.SWindow.Scanner.SetMap(AoWHSMap);
  AoWSWindow.SWindow.Scanner.SetLevel(AoWHSMap.MapContainer.GetMapLevel(0));
  AOWMWindow.MWindow.MapViewer.HSMap := AoWHSMap;
  AOWMWindow.MWindow.MapViewer.SceneWidth := AOWMWindow.MWindow.MapWindow.WinWidth - 24;
  AOWMWindow.MWindow.MapViewer.SceneHeight := AOWMWindow.MWindow.MapWindow.WinHeight - 24;
  AoWHSMap.Activate;
  AoWRealm.RealmWin.Dlg.Visible := False;
  aowMapEvents.MapEvents.TheMapArmyDeselected(nil);
  aowMapEvents.MapEvents.TheMapStructureDeselected(nil);
  AoWTBWindow.TBWindow.UpdatePlayerIndicator;
  AoWPInfoWin.PInfoW.UpdatePlayer;
  if msActivated in AoWHSMap.Status then
    with AoWTBWindow.TBWindow.TurnButton do
      if AoWHSMap.FSeatedPlayer <> -1 then
      begin
        FLastPlayer := AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FPlayerRace;
        if FLastPlayer = -1 then FLastPlayer := 12;
        FCurPlayer := FLastPlayer;
        FAnimationFrame := FCurPlayer * 7;
        AoWTBWindow.TBWindow.CurP.Visible := AoWHSMap.FPlayMode = pmTurn;
      end
      else
      begin
        FCurPlayer := 12;
        FLastPlayer := FCurPlayer;
        FAnimationFrame := FCurPlayer * 7;
        AoWTBWindow.TBWindow.CurP.Visible := False;
      end;
  AoWTBWindow.TBWindow.FWorldClockDelay := 0;
  AoWTBWindow.TBWindow.ChatBtn.ILIndexUp := 14;
  AoWTBWindow.TBWindow.FChatFlash := 0;
  AoWVideoDlg.VideoDialog.SetSceneSize(AoWVideoDlg.VideoDialog.FDisplayWidth, AoWVideoDlg.VideoDialog.FDisplayHeight);
end;

procedure TGeneral.ReturnToTitle;
begin
  AoWEngine.CloseHSM(nil); AoWEngine.CloseCampaign;
  SWindow.Scanner.SetMap(nil); TCScanner.Scanner.SetMap(nil);
  SongPlayer.Stop(False); SongPlayer.Songs.Clear;
  SetCurrentDir(AoWEngine.StartupDirectory);
  General.HideWindows;
  TBWindow.TaskWindow.Visible := False; TitleWindow.TitleWin.Visible := False;
  TitleScene.ResetScene; TitleScene.ShowScene(True);
end;


procedure SaveGame(Controller: TGeneral; Name: string);
begin
  AoWHSMap.SaveGame(Name);
end;

procedure TGeneral.MapProgress(Sender: TEObject; const Message: string; Progression: Integer);
{ conflict: procedure TGeneral.MapProgress(Sender: TObject; const Text: string; Position: Integer); }
begin
  AoWProgressDialog.ProgressDialog.StatusLbl.Text := Message;
  AoWProgressDialog.ProgressDialog.Bar.Position := Progression;
  AoWProgressDialog.ProgressDialog.ProgDlg.FSurfaceValid := False;
  General.Manager.DrawSurface(AoWUnit.MainForm.Display.ActiveDC.GetSurface(1));
  AoWUnit.MainForm.Display.ActiveDC.BltSurface(AoWUnit.MainForm.Display.FSurfaceIndex);
end;

procedure TGeneral.ManagerKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); { Tried Self identity; no exact match. }
var
  Player: TPlayer;
  S: string;
begin
  if AoWEngine.FDebug then
  begin
    if (AoWHSMap <> nil) and
      ((AoWHSMap.FPlayMode <> pmSimultaneous) or (AoWHSMap.FPlayers.FLocalPlayers.Count = 1)) and
      (Key in [Ord('1')..Ord('9')]) and (AoWCombatMap = nil) and
      (AoWHSMap.FPlayers.GetCount > Key - Ord('0')) and AoWEngine.FRegistry.GetDebugMode then
    begin
      Player := AoWHSMap.FPlayers.GetPlayers(Key - Ord('0'));
      if Player.FPlayerType = ptCPU5 then Player.FPlayerType := ptHuman
      else Inc(Player.FPlayerType);
      S := 'Player ' + IntToStr(Key - Ord('0')) + ' set to: ' + TranslateRStr(TPlayerTypeRStr[Player.FPlayerType]);
      AoWHSMap.ShowMessage(S);
      AoWHSMap.FPlayers.Update;
      AoWHSMap.FRequestCombatType := AoWHSMap.FPlayers.FLocalHumanPlayers.Count > 1;
    end;
    case Key of
      VK_F11:
        begin
          S := ExtractFileDir(Application.ExeName);
          S := S + '\Scenario\Custom';
          SetCurrentDir(S);
          LoadGame(Self, 'Crap.hsm');
          StartGame(Self);
        end;
      VK_F12:
        begin
          S := ExtractFileDir(Application.ExeName);
          S := S + '\Scenario\Custom';
          SetCurrentDir(S);
          LoadGame(Self, 'demomap.hsm');
          StartGame(Self);
        end;
    end;
  end;
end;

procedure TGeneral.SortLists(var Lists: TList; Order: Byte);
var
  L: TAOWListBox;
  I, J, InsertAt, ValueI, ValueJ: Integer;
begin
  L := TAOWListBox(Lists[0]);
  for I := 1 to L.Items.Count - 1 do
  begin
    J := I - 1; InsertAt := -1;
    while J > -1 do
    begin
      case Order of
        0: if CompareStr(UpperCase(L.Items[I]), UpperCase(L.Items[J])) < 0 then InsertAt := J;
        1: if CompareStr(UpperCase(L.Items[I]), UpperCase(L.Items[J])) > 0 then InsertAt := J;
        2: try ValueI := StrToInt(L.Items[I]); ValueJ := StrToInt(L.Items[J]); if ValueI > ValueJ then InsertAt := J; except end;
        3: try ValueI := StrToInt(L.Items[I]); ValueJ := StrToInt(L.Items[J]); if ValueI < ValueJ then InsertAt := J; except end;
      end;
      Dec(J);
    end;
    if InsertAt > -1 then
      for J := 0 to Lists.Count - 1 do TAOWListBox(Lists[J]).Items.Move(I, InsertAt);
  end;
  for I := 0 to Lists.Count - 1 do
  begin
    L := TAOWListBox(Lists[I]); L.ListOffset := 0; L.Selected := -1; L.FSized := False;
  end;
  Lists.Free;
end;


procedure TGeneral.HideWindows;
var I: Integer;
begin
  if not FWindowsHidden then
  begin
    FWindowsHidden := True;
    FInfoVisible := PInfoW.PInfoWin.Visible;
    FRealmVisible := ControlWin.ControlWindow.Visible;
    FMagicVisible := UnitWindow.UnitWin.Visible;
    FUnitVisible := AoWRealm.RealmWin.Dlg.Visible;
    FTargetVisible := MagicWin.Dlg.Visible;
    FScannerVisible := SWindow.ScannerWindow.Visible;
    FControlVisible := IWindow.InfoWin.Visible;
    FChatVisible := ChatWindow.ChatWin.Visible;
    FMapVisible := MWindow.MapWindow.Visible;
    for I := 0 to General.Manager.FChildren.Count - 1 do
      if TAoWComponent(General.Manager.FChildren[I]) <> TBWindow.TaskWindow then
        TAoWComponent(General.Manager.FChildren[I]).Visible := False;
  end;
end;

procedure TGeneral.ShowWindows;
begin
  if FWindowsHidden then
  begin
    FWindowsHidden := False;
    PInfoW.PInfoWin.Visible := FInfoVisible;
    ControlWin.ControlWindow.Visible := FRealmVisible;
    UnitWindow.UnitWin.Visible := FMagicVisible;
    SWindow.ScannerWindow.Visible := FScannerVisible;
    IWindow.InfoWin.Visible := FControlVisible;
    MWindow.MapWindow.Visible := FMapVisible;
    AoWRealm.RealmWin.Dlg.Visible := FUnitVisible;
    MagicWin.Dlg.Visible := FTargetVisible;
    ChatWindow.ChatWin.Visible := FChatVisible;
  end;
end;

type
  TManagerPopupView = class(TAOWMenu)
  private
    F0, F1, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, F13,
      F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27,
      F28, F29, F30, F31, F32, F33, F34, F35, F36, F37, F38, F39, F40, F41,
      F42, F43, F44, F45, F46, F47, F48, F49, F50, F51, F52, F53, F54, F55: Byte;
  public
    procedure SetWinLeft(Value: Integer); override; abstract;
  end;

procedure TGeneral.ManagerUpdate;
begin
  if UnitBanner.BannerPopup.FShowPending and not UnitBanner.BannerPopup.Visible then
  begin
    TManagerPopupView(UnitBanner.BannerPopup).SetWinLeft(UnitBanner.BannerPopup.FMenuLeft);
    UnitBanner.BannerPopup.WinTop := UnitBanner.BannerPopup.FMenuTop;
    UnitBanner.BannerPopup.Visible := True;
  end;
  if AoWInfoBanner.InfoBanner.BannerPopup.FShowPending and not AoWInfoBanner.InfoBanner.BannerPopup.Visible then
  begin
    TManagerPopupView(AoWInfoBanner.InfoBanner.BannerPopup).SetWinLeft(AoWInfoBanner.InfoBanner.BannerPopup.FMenuLeft);
    AoWInfoBanner.InfoBanner.BannerPopup.WinTop := AoWInfoBanner.InfoBanner.BannerPopup.FMenuTop;
    AoWInfoBanner.InfoBanner.BannerPopup.Visible := True;
  end;
  with MWindow do MapWindow.DoubleBuffered := Manager.FOverlayPriority > MapWindow.Priority;
  if AoWUnit.MainForm.FCursorChanged then Manager.AddDrawRect(AoWUnit.MainForm.FLastCursorRect, nil);
end;

procedure TGeneral.BuildAbilities;
var
  I: Integer;
  A: TTCAbility;
begin
  FActiveAbilityCount := 0;
  for I := 0 to FAbilities.Count - 1 do TObject(FAbilities[I]).Free;
  FAbilities.Clear;
  for I := 0 to 169 do
    if FSelectedUnit.GetAbilityEnabled(I) then
    begin
      A := TTCAbility.Create;
      A.Ability := I;
      if (General.FSelectedUnit.FPlayer = AoWHSMap.FSeatedPlayer) and
        (AoWHSSet.FAbilityControl.GetAbility(I).GetControlType(General.FSelectedUnit) * [acAction] <> []) then
        begin
          FAbilities.Insert(FActiveAbilityCount, A);
          Inc(FActiveAbilityCount);
        end
      else FAbilities.Add(A);
    end;
end;

procedure TGeneral.PlayButtonSound(Kind: Byte);
begin
  case Kind of
    0: PlaySample('Sfx\Int\Btn1.wav');
    3: PlaySample('Sfx\Int\Btn3.wav');
    1: PlaySample('Sfx\Int\Btn5.wav');
    2: PlaySample('Sfx\Int\Btn6.wav');
  end;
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

procedure TGeneral.HideTransientWindows;
var I: Integer; Window: TAOWWindow;
begin
  for I := 0 to Manager.FChildren.Count - 1 do
  begin
    Window := TAOWWindow(Manager.FChildren[I]);
    if (Window <> MWindow.MapWindow) and Window.Modal and Window.Visible then
      Window.Visible := False;
  end;
end;


procedure RestoreWindowLayout(Controller: TObject); { Tried addressable rectangle to force width reloads; no exact match. }
var
  R: TRect;
begin
  R := AoWEngine.FRegistry.GetRectangle(6);
  with SWindow.ScannerWindow do
    if R.Right <> 0 then
    begin
      Alignment.TopOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.TopOffset := 0;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(0);
  with PInfoW.PInfoWin do
    if R.Right <> 0 then
    begin
      Alignment.BottomOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.BottomOffset := 0;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(2);
  with UnitWindow.UnitWin do
    if R.Right <> 0 then
    begin
      with Alignment do
      begin
        AlignWidth := awLeft;
        AlignHeight := ahTop;
        TopOffset := R.Top;
        LeftOffset := R.Left;
      end;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      with Alignment do
      begin
        AlignWidth := awCenter;
        AlignHeight := ahCenter;
      end;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(3);
  R := AoWEngine.FRegistry.GetRectangle(4);
  R := AoWEngine.FRegistry.GetRectangle(5);
  with RealmWin.Dlg do
    if R.Right <> 0 then
    begin
      with Alignment do
      begin
        AlignWidth := awLeft;
        AlignHeight := ahTop;
        TopOffset := R.Top;
        LeftOffset := R.Left;
      end;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      with Alignment do
      begin
        BottomOffset := TBWindow.TaskWindow.WinHeight;
        LeftOffset := 0;
        RightOffset := SWindow.ScannerWindow.WinWidth;
        AlignWidth := awBoth;
        AlignHeight := ahBottom;
      end;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(13);
  with MagicWin.Dlg do
    if R.Right <> 0 then
    begin
      with Alignment do
      begin
        AlignWidth := awLeft;
        AlignHeight := ahTop;
        TopOffset := R.Top;
        LeftOffset := R.Left;
      end;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      with Alignment do
      begin
        BottomOffset := TBWindow.TaskWindow.WinHeight;
        LeftOffset := 0;
        RightOffset := SWindow.ScannerWindow.WinWidth;
        AlignWidth := awBoth;
        AlignHeight := ahBottom;
      end;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(1);
  with ControlWin.ControlWindow do
    if R.Right <> 0 then
    begin
      Alignment.TopOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.TopOffset := SWindow.ScannerWindow.WinHeight;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(7);
  with IWindow.InfoWin do
    if R.Right <> 0 then
    begin
      Alignment.TopOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.TopOffset := SWindow.ScannerWindow.WinHeight;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(8);
  with ChatWindow.ChatWin do
    if R.Right <> 0 then
    begin
      with Alignment do
      begin
        AlignWidth := awLeft;
        BottomOffset := R.Top;
        LeftOffset := R.Left;
      end;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      with Alignment do
      begin
        AlignWidth := awBoth;
        LeftOffset := 0;
        RightOffset := SWindow.ScannerWindow.MinWidth;
        BottomOffset := TBWindow.TaskWindow.WinHeight;
      end;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(12);
  with TCScanner.TCScannerWin do
    if R.Right <> 0 then
    begin
      Alignment.TopOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.TopOffset := 0;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(10);
  with TCUnit.TCUnitWin do
    if R.Right <> 0 then
    begin
      Alignment.BottomOffset := R.Top;
      Alignment.RightOffset := R.Left;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      Alignment.BottomOffset := 0;
      Alignment.RightOffset := 0;
      WinWidth := MinWidth;
      WinHeight := MinHeight;
    end;
  R := AoWEngine.FRegistry.GetRectangle(11);
  if R.Right <> 0 then
    begin
    MWindow.FMapRect := R;
    MWindow.FMapAlignHeight := ahTop;
    MWindow.FMapAlignWidth := awLeft;
  end
    else
    begin
    MWindow.FMapAlignHeight := ahBoth;
    MWindow.FMapAlignWidth := awBoth;
    MWindow.FMapRect := Rect(0, 0, TCScanner.TCScannerWin.MinWidth, TBWindow.TaskWindow.WinHeight);
  end;
  R := AoWEngine.FRegistry.GetRectangle(9);
  with MWindow.MapWindow do
    if R.Right <> 0 then
    begin
      with Alignment do
      begin
        AlignHeight := ahTop;
        AlignWidth := awLeft;
        TopOffset := R.Top;
        LeftOffset := R.Left;
      end;
      WinWidth := R.Right;
      WinHeight := R.Bottom;
    end
    else
    begin
      with Alignment do
      begin
        AlignHeight := ahBoth;
        AlignWidth := awBoth;
        TopOffset := 0;
        LeftOffset := 0;
        RightOffset := SWindow.ScannerWindow.MinWidth;
        BottomOffset := TBWindow.TaskWindow.WinHeight;
      end;
    end;
end;

procedure TGeneral.SaveLayout; { Read the saved rectangle through the window pointer cell. }
begin
      AoWEngine.FRegistry.SetRectangle(0, Rect(PInfoW.PInfoWin.Alignment.RightOffset, PInfoW.PInfoWin.Alignment.BottomOffset, PInfoW.PInfoWin.WinWidth, PInfoW.PInfoWin.WinHeight));
      AoWEngine.FRegistry.SetRectangle(1, Rect(ControlWin.ControlWindow.Alignment.RightOffset, ControlWin.ControlWindow.Alignment.TopOffset, ControlWin.ControlWindow.WinWidth, ControlWin.ControlWindow.WinHeight));
    if UnitWindow.UnitWin.Alignment.AlignWidth <> awCenter then AoWEngine.FRegistry.SetRectangle(2, Rect(UnitWindow.UnitWin.Alignment.LeftOffset, UnitWindow.UnitWin.Alignment.TopOffset, UnitWindow.UnitWin.WinWidth, UnitWindow.UnitWin.WinHeight))
    else AoWEngine.FRegistry.SetRectangle(2, Rect(0, 0, 0, 0));
    if AoWRealm.RealmWin.Dlg.Alignment.AlignWidth <> awBoth then AoWEngine.FRegistry.SetRectangle(5, Rect(AoWRealm.RealmWin.Dlg.Alignment.LeftOffset, AoWRealm.RealmWin.Dlg.Alignment.TopOffset, AoWRealm.RealmWin.Dlg.WinWidth, AoWRealm.RealmWin.Dlg.WinHeight))
    else AoWEngine.FRegistry.SetRectangle(5, Rect(0, 0, 0, 0));
    if MagicWin.Dlg.Alignment.AlignWidth <> awBoth then AoWEngine.FRegistry.SetRectangle(13, Rect(MagicWin.Dlg.Alignment.LeftOffset, MagicWin.Dlg.Alignment.TopOffset, MagicWin.Dlg.WinWidth, MagicWin.Dlg.WinHeight))
    else AoWEngine.FRegistry.SetRectangle(13, Rect(0, 0, 0, 0));
      AoWEngine.FRegistry.SetRectangle(6, Rect(SWindow.ScannerWindow.Alignment.RightOffset, SWindow.ScannerWindow.Alignment.TopOffset, SWindow.ScannerWindow.WinWidth, SWindow.ScannerWindow.WinHeight));
      AoWEngine.FRegistry.SetRectangle(7, Rect(IWindow.InfoWin.Alignment.RightOffset, IWindow.InfoWin.Alignment.TopOffset, IWindow.InfoWin.WinWidth, IWindow.InfoWin.WinHeight));
    if ChatWindow.ChatWin.Alignment.AlignWidth <> awBoth then AoWEngine.FRegistry.SetRectangle(8, Rect(ChatWindow.ChatWin.Alignment.LeftOffset, ChatWindow.ChatWin.Alignment.BottomOffset, ChatWindow.ChatWin.WinWidth, ChatWindow.ChatWin.WinHeight))
    else AoWEngine.FRegistry.SetRectangle(8, Rect(0, 0, 0, 0));
    if MWindow.MapWindow.Alignment.AlignWidth <> awBoth then AoWEngine.FRegistry.SetRectangle(9, Rect(MWindow.MapWindow.Alignment.LeftOffset, MWindow.MapWindow.Alignment.TopOffset, MWindow.MapWindow.WinWidth, MWindow.MapWindow.WinHeight))
    else AoWEngine.FRegistry.SetRectangle(9, Rect(0, 0, 0, 0));
      AoWEngine.FRegistry.SetRectangle(12, Rect(TCScanner.TCScannerWin.Alignment.RightOffset, TCScanner.TCScannerWin.Alignment.TopOffset, TCScanner.TCScannerWin.WinWidth, TCScanner.TCScannerWin.WinHeight));
      AoWEngine.FRegistry.SetRectangle(10, Rect(TCUnit.TCUnitWin.Alignment.RightOffset, TCUnit.TCUnitWin.Alignment.BottomOffset, TCUnit.TCUnitWin.WinWidth, TCUnit.TCUnitWin.WinHeight));
  if AOWMWindow.MWindow.FMapAlignWidth <> awBoth then AoWEngine.FRegistry.SetRectangle(11, Rect(MWindow.FMapRect.Left, MWindow.FMapRect.Top, MWindow.FMapRect.Right, MWindow.FMapRect.Bottom))
  else AoWEngine.FRegistry.SetRectangle(11, Rect(0, 0, 0, 0));

end;

procedure TGeneral.RegisterDialog(Window: TAOWWindow);
begin
  { Repeating MWindow.MapWindow preserves the original global loads. }
  if (MWindow.MapWindow.Alignment.AlignWidth = awBoth) and
    (Window.Alignment.AlignWidth = awBoth) then
  begin
    MWindow.MapWindow.Alignment.BottomOffset := TBWindow.TaskWindow.WinHeight + Window.WinHeight;
    MWindow.MapWindow.FAligned := False;
    if MWindow.MapWindow.Visible then
      Window.Alignment.RightOffset := MWindow.MapWindow.Alignment.RightOffset
    else Window.Alignment.RightOffset := 0;

    Window.FAligned := False;
  end;
end;

procedure TGeneral.UnregisterDialog(Window: TAOWWindow); { Tried direct initial map alignment receiver; no exact match. }
begin
  with MWindow.MapWindow do
  if (Alignment.AlignWidth = awBoth) and (Window.Alignment.AlignWidth = awBoth) and
    ((Window = ChatWindow.ChatWin) or not ChatWindow.ChatWin.Visible or (ChatWindow.ChatWin.Alignment.AlignWidth <> awBoth)) and
    ((Window = MagicWin.Dlg) or not MagicWin.Dlg.Visible or (MagicWin.Dlg.Alignment.AlignWidth <> awBoth)) and
    ((Window = AoWRealm.RealmWin.Dlg) or not AoWRealm.RealmWin.Dlg.Visible or (AoWRealm.RealmWin.Dlg.Alignment.AlignWidth <> awBoth)) then
  begin
    begin
      MWindow.MapWindow.Alignment.BottomOffset := TBWindow.TaskWindow.WinHeight; MWindow.MapWindow.FAligned := False;
      Window.Alignment.RightOffset := MWindow.MapWindow.Alignment.RightOffset;
    end;
    Window.FAligned := False;
  end;
end;

end.
