unit AoWWorldMap;

{ AoWWorldMap handlers recovered from AoW.exe.
  Class layouts and field offsets follow the original executable. }

interface

uses
  Classes, Controls, Forms, Engine, GFXE, IvMulti, WMCampaign, AoWComp, AoWBookWindow, AoWButton, AoWFrame, AoWImage, AoWLabel, AoWMemo, AoWPanel, AoWVScroll, AoWTargetSelection, EventLog;

type
  TWorldMap = class;
  TFileTime = class;


  { TWorldMap: size $16C; $13C star image, $140/$144 brightness, $148/$14C path animation, $150/$154 pawn timing, $158 hover, $15C context, $160 completion event, $168 book action. VMT 0041B5B8. }
  TWorldMap = class(TDataModule)
  public
    published
    MemoL: TAOWMemo; { +0044 }
    PicR: TAOWImage; { +0048 }
    WorldPnl: TAOWPanel; { +004C }
    Path1: TAOWImage; { +0050 }
    Path2: TAOWImage; { +0054 }
    Path3: TAOWImage; { +0058 }
    PPawn: TAOWImage; { +005C }
    EPawn: TAOWImage; { +0060 }
    DescLbl: TAOWLabel; { +0064 }
    Back: TAOWButton; { +0068 }
    Next: TAOWButton; { +006C }
    Cancel: TAOWButton; { +0070 }
    BookStart: TAOWButton; { +0074 }
    LabelL: TAOWLabel; { +0078 }
    MemoR: TAOWMemo; { +007C }
    LabelR: TAOWLabel; { +0080 }
    PicL: TAOWImage; { +0084 }
    BookWin: TAoWBookWindow; { +0088 }
    InfoPnl: TAOWPanel; { +008C }
    Elves: TAOWLabel; { +0090 }
    Halflings: TAOWLabel; { +0094 }
    Goblins: TAOWLabel; { +0098 }
    Orcs: TAOWLabel; { +009C }
    Dwarves: TAOWLabel; { +00A0 }
    Undead: TAOWLabel; { +00A4 }
    Highmen: TAOWLabel; { +00A8 }
    Lizardmen: TAOWLabel; { +00AC }
    DarkElves: TAOWLabel; { +00B0 }
    VoW: TAOWLabel; { +00B4 }
    ElvenC: TAOWLabel; { +00B8 }
    IoLG: TAOWLabel; { +00BC }
    Deepmir: TAOWLabel; { +00C0 }
    Aldor: TAOWLabel; { +00C4 }
    Serpent: TAOWLabel; { +00C8 }
    Blackwater: TAOWLabel; { +00CC }
    Skull: TAOWLabel; { +00D0 }
    Sylvanus: TAOWLabel; { +00D4 }
    Pass: TAOWLabel; { +00D8 }
    Arcalot: TAOWLabel; { +00DC }
    Flowershire: TAOWLabel; { +00E0 }
    Sobek: TAOWLabel; { +00E4 }
    Steppe: TAOWLabel; { +00E8 }
    Bronnam: TAOWLabel; { +00EC }
    UC: TAOWLabel; { +00F0 }
    Woods: TAOWLabel; { +00F4 }
    Burbatak: TAOWLabel; { +00F8 }
    QuitBtn: TAOWButton; { +00FC }
    ShowBtn: TAOWButton; { +0100 }
    SelectLbl: TAOWLabel; { +0104 }
    AlliesLnl: TAOWLabel; { +0108 }
    Frame: TAOWPanel; { +010C }
    Azrac: TAOWLabel; { +0110 }
    StarImg: TAOWImage; { +0114 }
    Terstar: TAOWLabel; { +0118 }
    HeroPnl: TAoWFrame; { +011C }
    Ally1Pnl: TAoWFrame; { +0120 }
    Ally2Pnl: TAoWFrame; { +0124 }
    Ally3Pnl: TAoWFrame; { +0128 }
    SetBtn: TAOWButton; { +012C }
    Translator: TIvTranslator; { +0130 }
    leftSB: TAOWVScrollBar; { +0134 }
    rightSB: TAOWVScrollBar; { +0138 }
    public
    FStarImage: Integer; { $13C }
    FStarStep: Integer; { $140 }
    FStarIntensity: Integer; { $144 }
    FPathFrame: Integer; { $148 }
    FPathDelay: Integer; { $14C }
    FPawnTicks: Integer; { $150 }
    FEnemyDelay: Integer; { $154 }
    FDescriptionHandled: Boolean; { $158 }
    F_WorldMap_159: array[0..2] of Byte; FBookContext: TEObject; { $15C } FOnBookClosed: TNotifyEvent; { $160 }
    FBookAction: Byte; { $168 }
    F_WorldMap_169: array[0..2] of Byte;
    function GetCampaign: TWMCampaign;
    procedure UpdateCampaignState; { 0041CA5C }
    procedure ShowIntroPages(Index: Integer);
    procedure ShowSpheres;
    procedure SpheresDone(Sender: TObject);
    procedure BookClosed; procedure ResetCampaign; procedure ShowCampaignHistory;
    published procedure BackClick; procedure WorldMapCreate; public
    published procedure NextStartClick; public
    published procedure WorldPnlUpdate; public
    published procedure Path1MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure Path2MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure Path3MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure CancelClick; public
    published procedure PPawnMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure PPawnMouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer); public
    published procedure Path1MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer); public
    published procedure Path2MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer); public
    published procedure Path3MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer); public
    published procedure WorldPnlMouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer); public
    published procedure BookStartClick; public
    published procedure BookWinAnimDone; public
    published procedure BookWinShow; public
    published procedure BookWinUpdate; public
    published procedure ShowBtnClick; public
    published procedure QuitBtnClick; public
    published procedure StarImgUpdate; public
    published procedure StarImgDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure Ally1PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure Ally2PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure Ally3PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure HeroPnlPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure SetBtnClick; public
    published procedure BookWinHide; public
  end;

  { TFileTime (instance size 12, VMT 0041EB14) }
  TFileTime = class(TObject)
  public
    FTime: TDateTime; { $04; 0041F71B }
  end;



var TargetSelectionDlg: TTargetSelectionDlg; WorldMap: TWorldMap; { $45B0F8 }

procedure ShowInformationBook(Dialog: TWorldMap; Event: TShowBookEventLog; Done: TExecuteDoneEvent);
procedure LoadWorldCampaign(Dialog: TWorldMap; Name: string);
procedure ShowCampaignMap(Dialog: TWorldMap);

implementation

uses Windows, SysUtils, ImageLib, Sound, AoWE, AoWWinMan, PageTurnCtrl, AoWIntStr, aowIntGfxMod, AoWTBWindow, AOWDialogWin, AOWWinManager, AoWBaseWin, AoWLeaderSetup, AOWTitleWindow, AoWCampaignSettings, AoWTitleScene, AoWCampaignTransferDlg;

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


procedure LoadWorldCampaign(Dialog: TWorldMap; Name: string);
begin
  AoWEngine.LoadCampaign(AoWEngine.StartupDirectory + 'Scenario\Campaign\' + Name);
end;


procedure ShowCampaignMap(Dialog: TWorldMap);
var
  Song: string;
begin
  Dialog.ResetCampaign;
  AoWEngine.CloseHSM(nil);
  TitleWindow.TitleWin.Visible := True;
  TitleWindow.TitlePnl.Visible := False;
  Dialog.WorldPnl.Visible := True;
  Dialog.FPathFrame := 0;
  Dialog.FPathDelay := 5;
  Dialog.DescLbl.Text := '';
  General.Manager.OverlayPriority := 249;
  SongPlayer.Stop(False);
  SetCurrentDir(AoWEngine.StartupDirectory);
  if GetCampaignScenario(Dialog.GetCampaign, Dialog.GetCampaign.FCurrentScenarioID).FImageLibrary = '' then
    Song := 'Songs\Title.IT'
  else Song := 'Songs\' + GetCampaignScenario(Dialog.GetCampaign, Dialog.GetCampaign.FCurrentScenarioID).FImageLibrary;
  PlaySongEx(Song, 1, 0, True);
  Dialog.PPawn.CurrentImage := Dialog.GetCampaign.FFaction + 7;
  Dialog.EPawn.CurrentImage := 8 - Dialog.GetCampaign.FFaction;
  Dialog.UpdateCampaignState;
end;


var
  BookStartVisible: Boolean;
procedure TWorldMap.ResetCampaign; begin GetCampaign.FState := 0; GetCampaign.FPage := 0; InfoPnl.Visible := False; ShowBtn.Text := TranslateRStr(ShowInfoRStr); end;
procedure TWorldMap.ShowCampaignHistory; var Scenario: TWMCampaignScenario; begin GetCampaign.FState := 10; GetCampaign.FPage := 0; Scenario := GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID); while (Scenario.FIntroPages.Count > GetCampaign.FPage + 2) and ((GetCampaignPage(Scenario.FIntroPages, GetCampaign.FPage + 2).FImageLibrary <> '') or (GetCampaignPage(Scenario.FIntroPages, GetCampaign.FPage + 2).FText.Count > 0)) do Inc(GetCampaign.FPage, 2); ShowIntroPages(GetCampaign.FCurrentScenarioID); end;
function TWorldMap.GetCampaign: TWMCampaign;
begin
  Result := TWMCampaign(AoWEngine.FCampaign);
end;

const CampaignDir = 'Scenario\Campaign\'; { Untyped constant: both concatenations below get the original's string temporaries. } procedure TWorldMap.UpdateCampaignState;
var
  Index: Integer;
  Preview: TAoWHSMap;
begin
  if GetCampaign <> nil then
    case GetCampaign.FState of
      0:
        begin
          if (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, 0).FImageLibrary <> '') or (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, 0).FText.Count > 0) then
          begin
            SetCurrentDir(AoWEngine.StartupDirectory + '\Int\Scenes');
            LabelL.Text := GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage).FHeading;
            LabelR.Text := GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 1).FHeading;
            MemoL.Items.Assign(GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage).FText);
            MemoR.Items.Assign(GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 1).FText);
            FStarIntensity := 50;
            FStarStep := 1;
            case GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapKind of
              0: begin WorldPnl.ILIndexTexture := 0; FStarImage := 13; end;
              1: begin WorldPnl.ILIndexTexture := 10; FStarImage := 14; end;
              2: begin WorldPnl.ILIndexTexture := 11; FStarImage := 15; end;
            end;
            if GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage).FImageLibrary = '' then PicL.ImageLib := nil
            else
            begin
              IntGfxMod.BookPL.LoadFromFile(GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage).FImageLibrary);
              PicL.ImageLib := IntGfxMod.BookPL;
              PicL.CurrentImage := GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage).FImageIndex;
              PicL.WinWidth := 0;
              PicL.WinHeight := 0;
              PicL.Visible := True;
            end;
            if GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 1).FImageLibrary = '' then PicR.ImageLib := nil
            else
            begin
              IntGfxMod.BookPR.LoadFromFile(GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 1).FImageLibrary);
              PicR.ImageLib := IntGfxMod.BookPR;
              PicR.CurrentImage := GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 1).FImageIndex;
              PicR.WinWidth := 0;
              PicR.WinHeight := 0;
              PicR.Visible := True;
            end;
            Back.Visible := GetCampaign.FPage > 0;
            if GetCampaign.FPage = 8 then Next.Visible := False
            else Next.Visible := (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 2).FImageLibrary <> '') or (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FOutroPages, GetCampaign.FPage + 2).FText.Count > 0);
            BookStart.Visible := not Next.Visible;
            Cancel.Visible := False;
            with BookWin do begin FHidden := True; Visible := True; end;
            SetBtn.Visible := False;
            ShowBtn.Visible := False;
            QuitBtn.Visible := False;
            if BookWin.FBackSurface <> nil then BookWin.FBackSurface.Cls(BookWin.FMaskColor);
            if TitleWindow.TitleWin.Visible then General.Manager.OverlayPriority := 249;
          end
          else
          begin
            Inc(GetCampaign.FState);
            UpdateCampaignState;
          end;
        end;
      1:
        begin
          SetBtn.Visible := True;
          ShowBtn.Visible := True;
          QuitBtn.Visible := True;
          BookWin.Visible := False;
          PPawn.Visible := True;
          EPawn.Visible := True;
          PPawn.WinLeft := GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapX - 25;
          PPawn.WinTop := GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapY - 65;
          Index := GetCampaign.FScenarios.IndexOfID(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[3]);
          if Index <> -1 then
          begin
            EPawn.WinLeft := GetCampaignScenario(GetCampaign, Index).FMapX - 25;
            EPawn.WinTop := GetCampaignScenario(GetCampaign, Index).FMapY - 65;
          end;
          with PPawn do
          begin
            if WinTop > EPawn.WinTop then
            begin Priority := 10; EPawn.Priority := 5; end
            else begin Priority := 5; EPawn.Priority := 10; end;
          end;
          if GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[0] > -1 then
          begin
            Path1.Visible := True;
            Path1.CurrentImage := GetCampaign.FFaction * 3 + (FPathFrame + 2);
            Index := GetCampaign.FScenarios.IndexOfID(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[0]);
            Path1.WinLeft := GetCampaignScenario(GetCampaign, Index).FMapX;
            Path1.WinTop := GetCampaignScenario(GetCampaign, Index).FMapY;
          end
          else Path1.Visible := False;
          if GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[1] > -1 then
          begin
            Path2.Visible := True;
            Path2.CurrentImage := GetCampaign.FFaction * 3 + (FPathFrame + 2);
            Index := GetCampaign.FScenarios.IndexOfID(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[1]);
            Path2.WinLeft := GetCampaignScenario(GetCampaign, Index).FMapX;
            Path2.WinTop := GetCampaignScenario(GetCampaign, Index).FMapY;
          end
          else Path2.Visible := False;
          if GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[2] > -1 then
          begin
            Path3.Visible := True;
            Path3.CurrentImage := GetCampaign.FFaction * 3 + (FPathFrame + 2);
            Index := GetCampaign.FScenarios.IndexOfID(GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[2]);
            Path3.WinLeft := GetCampaignScenario(GetCampaign, Index).FMapX;
            Path3.WinTop := GetCampaignScenario(GetCampaign, Index).FMapY;
          end
          else Path3.Visible := False;
          if not Path1.Visible and not Path2.Visible and not Path3.Visible then
          begin
            TitleWindow.TitlePnl.Visible := False;
            TitleWindow.TitlePnl.FRedraw := False;
            TitleWindow.TitleWin.Visible := False;
            TBWindow.TaskWindow.Visible := False;
            WorldPnl.Visible := False;
            BookWin.Visible := False;
            AoWEngine.CloseCampaign;
            TitleScene.ResetScene;
            TitleScene.ShowScene(True);
          end;
        end;
      2:
        begin
          if (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FIntroPages, 0).FImageLibrary <> '') or
            (GetCampaignPage(GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FIntroPages, 0).FText.Count > 0) then
          begin
          SetBtn.Visible := False;
          ShowBtn.Visible := False;
          QuitBtn.Visible := False;
          ShowIntroPages(GetCampaign.FNextScenarioID);
          end
          else
          begin
            FPawnTicks := 20;
            BookWin.Visible := False;
            SetBtn.Visible := False;
            ShowBtn.Visible := False;
            QuitBtn.Visible := False;
            Inc(GetCampaign.FState);
            UpdateCampaignState;
          end;
        end;
      3:
        begin
          CampaignTransferDlg.Execute;
          SetBtn.Visible := False;
          ShowBtn.Visible := False;
          QuitBtn.Visible := False;
        end;
      4:
        begin
          Preview := TAoWHSMap(AoWEngine.CreatePreviewHSM(AoWEngine.StartupDirectory +
            CampaignDir + GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FFileName));
          if Preview <> nil then
          begin
            Index := Preview.FPlayers.IndexOfPlayerType(ptHuman);
            if (Index <> -1) and (GetCampaign.FRaceHistory.Count > 0) and
              (GetCampaign.FRaceHistory.IndexOf(Preview.FPlayers.GetPlayers(Index).FPlayerRace) = -1) and
              (GetCampaign.FTransferSettings.FLeader.GetSphereCount < GetCampaign.FRaceHistory.Count * 2 + 3) then
              ShowSpheres
            else Inc(GetCampaign.FState);
            Preview.Free;
          end;
        end;
      7:
        if GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FFileName <> '' then
        begin
          Inc(GetCampaign.FState);
          GetCampaign.StartScenario(GetCampaign.FNextScenarioID, nil);
          SetCurrentDir(AoWEngine.StartupDirectory + CampaignDir);
          AoWWinMan.LoadGame(General, GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FFileName);
          TitleWindow.TitlePnl.Visible := True;
          WorldPnl.Visible := False;
          GetCampaign.SetupScenario;
          AoWWinMan.StartGame(General);
          WorldMap.DescLbl.Text := '';
        end
        else
        begin
          WorldMap.DescLbl.Text := '';
          GetCampaign.FState := 0;
          UpdateCampaignState;
        end;
      10: ShowIntroPages(GetCampaign.FCurrentScenarioID);
    end;
end;


procedure TWorldMap.ShowIntroPages(Index: Integer);
begin
  SetCurrentDir(AoWEngine.StartupDirectory + 'Int\Scenes');
  LabelL.Text := GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage).FHeading;
  LabelR.Text := GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 1).FHeading;
  MemoL.Items.Assign(GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage).FText);
  MemoR.Items.Assign(GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 1).FText);
  leftSB.Position := 0;
  rightSB.Position := 0;
          if GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage).FImageLibrary = '' then PicL.ImageLib := nil
          else
          begin
            IntGfxMod.BookPL.LoadFromFile(GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage).FImageLibrary);
            PicL.ImageLib := IntGfxMod.BookPL;
            PicL.CurrentImage := GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage).FImageIndex;
            PicL.WinWidth := 0;
            PicL.WinHeight := 0;
            PicL.Visible := True;
          end;
          if GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 1).FImageLibrary = '' then PicR.ImageLib := nil
          else
          begin
            IntGfxMod.BookPR.LoadFromFile(GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 1).FImageLibrary);
            PicR.ImageLib := IntGfxMod.BookPR;
            PicR.CurrentImage := GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 1).FImageIndex;
            PicR.WinWidth := 0;
            PicR.WinHeight := 0;
            PicR.Visible := True;
          end;
  Back.Visible := GetCampaign.FPage > 0;
  if GetCampaign.FPage = 8 then Next.Visible := False
  else Next.Visible := (GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 2).FImageLibrary <> '') or (GetCampaignPage(GetCampaignScenario(GetCampaign, Index).FIntroPages, GetCampaign.FPage + 2).FText.Count > 0);
  BookStart.Visible := not Next.Visible or (GetCampaign.FState = 10);
  Cancel.Visible := WorldPnl.Visible;
  with BookWin do begin FHidden := True; Visible := True; end;
  if BookWin.FBackSurface <> nil then BookWin.FBackSurface.Cls(BookWin.FMaskColor);
  if TitleWindow.TitleWin.Visible then General.Manager.OverlayPriority := 249;
end;

procedure TWorldMap.SpheresDone(Sender: TObject);
var
  Control: TLeaderSetupControl;
  Leader: TLeader;
  I: Integer;
begin
  Control := TLeaderSetupControl(Sender);
  with TLeaderSetupControl(Sender) do if FStatus = lssDone then
  begin
    Leader := TLeader(FOriginalLeader.Copy(AoWEngine));
    for I := GetCampaign.FTransferSettings.FLeader.GetSphereCount to Leader.GetSphereCount - 1 do
      GetCampaign.FTransferSettings.FSelectedSpheres.Add(Ord(Leader.GetSpheres(I)));
    WorldPnl.Visible := True;
    Inc(GetCampaign.FState);
    UpdateCampaignState;
  end;
end;

procedure TWorldMap.ShowSpheres;
var
  Picks: Integer;
  Control: TLeaderSetupControl;
begin
  WorldPnl.Visible := False;
  Picks := GetCampaign.FTransferSettings.FLeader.FSpherePicksMax;
  Control := TLeaderSetupControl.Create(nil);
  Control.FLeader.Assign(GetCampaign.FTransferSettings.FLeader, AoWEngine);
  Control.FLeader.SetSpherePicksMax(Picks + 2);
  Control.FOriginalLeader.Assign(Control.FLeader, AoWEngine);
  Control.FMode := [lsmSpheres];
  LeaderSetupWin.Execute(Control);
  LeaderSetupWin.ClearBtn.Visible := False;
  LeaderSetupWin.DefaultBtn.Visible := False;
  LeaderSetupWin.PrevBtn.Visible := False;
  LeaderSetupWin.SetFixedSpheres(Picks);
  LeaderSetupWin.Phase3Header.Text := AoWE.Format(TranslateRStr(AssignXNewSpheresRStr), [IntToStr(2)]);
  Control.FOnDone := SpheresDone;
  Control.Release;
  LeaderSetupWin.LeaderPnl.ILTexture := IntGfxMod.WorldMap;
  LeaderSetupWin.LeaderPnl.ILIndexTexture := 0;
end;

procedure TWorldMap.BookClosed;
var
  Done: TNotifyEvent;
  Context: TEObject;
begin
  Done := FOnBookClosed;
  Context := FBookContext;
  FOnBookClosed := nil;
  FBookContext := nil;
  if Assigned(Done) then Done(Context);
  if Context <> nil then Context.Release;
  General.Manager.OverlayPriority := 0;
end;

procedure TWorldMap.BackClick;
begin
  Back.CaptureInput := False;
  Next.CaptureInput := False;
  with BookStart do
  begin
    CaptureInput := False;
    Visible := False;
  end;
  with BookWin do
  begin
    FDrawn := False;
    if FBackSurface <> nil then FBackSurface.Cls(FMaskColor);
  end;
  PlaySample('Sfx\Int\Pagef1.wav');
  FBookAction := 1;
end;


procedure TWorldMap.NextStartClick;
begin
  Back.CaptureInput := False;
  Next.CaptureInput := False;
  BookStart.CaptureInput := False;
  PlaySample('Sfx\Int\Pagef1.wav');
  FBookAction := 2;
end;


procedure TWorldMap.WorldPnlUpdate;
var
  Frame, StartIndex, EndIndex: Integer;
begin
  if WorldPnl.Visible and not BookWin.Visible then
  begin
    Path1.FDrawn := False;
    Path2.FDrawn := False;
    Path3.FDrawn := False;
    PPawn.FDrawn := False;
    EPawn.FDrawn := False;
    Dec(FPathDelay);
    if FPathDelay < 1 then
    begin
      FPathDelay := 5;
      Frame := 1 - FPathFrame;
      FPathFrame := Frame;
      Path1.CurrentImage := GetCampaign.FFaction * 3 + (Frame + 2);
      Path2.CurrentImage := GetCampaign.FFaction * 3 + (FPathFrame + 2);
      Path3.CurrentImage := GetCampaign.FFaction * 3 + (FPathFrame + 2);
    end;
    if GetCampaign.FState = 5 then
    begin
      if FPawnTicks > 0 then
      begin
        PPawn.WinLeft := (GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FMapX -
          GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapX) * (20 - FPawnTicks) div 19 +
          GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapX - 25;
        PPawn.WinTop := (GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FMapY -
          GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapY) * (20 - FPawnTicks) div 19 +
          GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FMapY - 65;
        with PPawn do
        begin
          if WinTop > EPawn.WinTop then
          begin Priority := 10; EPawn.Priority := 5; end
          else
          begin Priority := 5; EPawn.Priority := 10; end;
        end;
      end
      else
      begin
        FPawnTicks := 20;
        FEnemyDelay := 30;
        Inc(GetCampaign.FState);
        if DescLbl.Text <> GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FDescription then
        begin
          DescLbl.Text := GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FDescription;
          with DescLbl do WinTop := 460 - WinHeight;
          FDescriptionHandled := True;
        end;
      end;
      Dec(FPawnTicks);
    end;
    if GetCampaign.FState = 6 then
    begin
      if FPawnTicks > 0 then
      begin
        FDescriptionHandled := True;
        StartIndex := GetCampaign.FScenarios.IndexOfID(
          GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[3]);
        EndIndex := GetCampaign.FScenarios.IndexOfID(
          GetCampaignScenario(GetCampaign, GetCampaign.FNextScenarioID).FPaths[3]);
        if (StartIndex <> -1) and (EndIndex <> -1) then
        begin
          EPawn.WinLeft := (GetCampaignScenario(GetCampaign, EndIndex).FMapX -
            GetCampaignScenario(GetCampaign, StartIndex).FMapX) * (20 - FPawnTicks) div 19 +
            GetCampaignScenario(GetCampaign, StartIndex).FMapX - 25;
          EPawn.WinTop := (GetCampaignScenario(GetCampaign, EndIndex).FMapY -
            GetCampaignScenario(GetCampaign, StartIndex).FMapY) * (20 - FPawnTicks) div 19 +
            GetCampaignScenario(GetCampaign, StartIndex).FMapY - 65;
          with PPawn do
          begin
            if WinTop > EPawn.WinTop then
            begin Priority := 10; EPawn.Priority := 5; end
            else
            begin Priority := 5; EPawn.Priority := 10; end;
          end;
        end;
      end
      else
      begin
        if FEnemyDelay > 0 then
      Dec(FEnemyDelay)
      else
      begin
          Inc(GetCampaign.FState);
          UpdateCampaignState;
        end;
      end;
      Dec(FPawnTicks);
    end;
  end;
end;


procedure TWorldMap.Path1MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  if not BookWin.Visible then
    if GetCampaign.FState = 1 then
    begin
      DescLbl.Text := '';
      SelectCampaignPath(GetCampaign, 0);
      UpdateCampaignState;
    end;
end;


procedure TWorldMap.Path2MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  if not BookWin.Visible then
    if GetCampaign.FState = 1 then
    begin
      DescLbl.Text := '';
      SelectCampaignPath(GetCampaign, 1);
      UpdateCampaignState;
    end;
end;


procedure TWorldMap.Path3MouseDown(Sender: TAoWComponent; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  if not BookWin.Visible then
    if GetCampaign.FState = 1 then
    begin
      DescLbl.Text := '';
      SelectCampaignPath(GetCampaign, 2);
      UpdateCampaignState;
    end;
end;


procedure TWorldMap.CancelClick;
begin
  GetCampaign.ResetNextScenario;
  GetCampaign.FState := 1;
  PlaySample('Sfx\Int\BookClse.wav');
  UpdateCampaignState;
end;


procedure TWorldMap.PPawnMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
var Control: TObject; begin Control := Sender;
  if (X > 20) and (Control = PPawn) then
    if GetCampaign.FState = 1 then
    begin
      GetCampaign.FState := 0;
      GetCampaign.FPage := 0;
      UpdateCampaignState;
    end;
  TAoWComponent(Control).FHandled := False; { Original hit test uses X. }
end;


procedure TWorldMap.PPawnMouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer);
var
  Description: string; Pawn: TAoWComponent;
begin
  Pawn := Sender; if X > 20 then { Original hit test uses X. }
    if GetCampaign.FState = 1 then
      if Pawn = PPawn then Description := TranslateRStr(ViewSummaryRStr)
      else
        if GetCampaign.FFaction = 0 then Description := TranslateRStr(CultOfStormsRStr)
        else Description := TranslateRStr(KeepersRStr);
  if (DescLbl.Text <> Description) and (Description <> '') then
  begin
    DescLbl.Text := Description;
    with DescLbl do WinTop := 460 - WinHeight;
  end;
  FDescriptionHandled := True;
  Pawn.FHandled := False;
end;

procedure TWorldMap.Path1MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer);
var
  Index: Integer;
begin
  if GetCampaign.FState = 1 then
  begin
    Index := GetCampaign.FScenarios.IndexOfID(
      GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[0]);
    if DescLbl.Text <> GetCampaignScenario(GetCampaign, Index).FPathDescription then
    begin
      DescLbl.Text := GetCampaignScenario(GetCampaign, Index).FPathDescription;
      with DescLbl do WinTop := 460 - WinHeight;
    end;
  end;
  FDescriptionHandled := True;
end;


procedure TWorldMap.Path2MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer);
var
  Index: Integer;
begin
  if GetCampaign.FState = 1 then
  begin
    Index := GetCampaign.FScenarios.IndexOfID(
      GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[1]);
    if DescLbl.Text <> GetCampaignScenario(GetCampaign, Index).FPathDescription then
    begin
      DescLbl.Text := GetCampaignScenario(GetCampaign, Index).FPathDescription;
      with DescLbl do WinTop := 460 - WinHeight;
    end;
  end;
  FDescriptionHandled := True;
end;


procedure TWorldMap.Path3MouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer);
var
  Index: Integer;
begin
  if GetCampaign.FState = 1 then
  begin
    Index := GetCampaign.FScenarios.IndexOfID(
      GetCampaignScenario(GetCampaign, GetCampaign.FCurrentScenarioID).FPaths[2]);
    if DescLbl.Text <> GetCampaignScenario(GetCampaign, Index).FPathDescription then
    begin
      DescLbl.Text := GetCampaignScenario(GetCampaign, Index).FPathDescription;
      with DescLbl do WinTop := 460 - WinHeight;
    end;
  end;
  FDescriptionHandled := True;
end;


procedure TWorldMap.WorldPnlMouseMove(Sender: TAoWComponent; Shift: TShiftState; X, Y: Integer);
begin
  if not FDescriptionHandled then
    if GetCampaign.FState = 1 then
      with DescLbl do if Text <> '' then Text := '';
  FDescriptionHandled := False;
end;


procedure TWorldMap.BookStartClick;
begin
  BookWin.Visible := False;
  PlaySample('Sfx\Int\BookClse.wav');
  if not WorldPnl.Visible then General.Manager.OverlayPriority := 0;
  if WorldPnl.Visible then
  begin
    FPawnTicks := 20;
    Inc(GetCampaign.FState);
    UpdateCampaignState;
  end;
end;


procedure TWorldMap.BookWinAnimDone;
begin
  Back.CaptureInput := True;
  Next.CaptureInput := True;
  BookStart.CaptureInput := True;
  BookWin.FHidden := True;
end;


procedure TWorldMap.BookWinShow;
begin FBookAction := 0; end;


procedure TWorldMap.BookWinUpdate;
var
  R: TRect;
begin repeat
  case FBookAction of
    3: begin
      BookWin.StartAnim(TPageTurnMode(1));
      Dec(GetCampaign.FPage, 2);
      UpdateCampaignState;
      FBookAction := 0;
    end;
    4: begin
      BookWin.StartAnim(TPageTurnMode(0));
      Inc(GetCampaign.FPage, 2);
      UpdateCampaignState;
      FBookAction := 0;
    end;
    1: FBookAction := 3;
    2: FBookAction := 4;
  end;
  if BookStart.Visible <> BookStartVisible then
  begin
    R := Rect(BookWin.WinLeft + BookStart.WinLeft, BookWin.WinTop + BookStart.WinTop,
      BookWin.WinLeft + BookStart.WinLeft + BookStart.WinWidth,
      BookWin.WinTop + BookStart.WinTop + BookStart.WinHeight);
    General.Manager.AddDrawRect(R, BookWin);
    BookStartVisible := BookStart.Visible;
  end;
  until True; end;


procedure TWorldMap.ShowBtnClick;
begin
  if InfoPnl.Visible then
  begin
    UpdateCampaignState;
    SelectLbl.Visible := True;
    InfoPnl.Visible := False;
    ShowBtn.Text := TranslateRStr(ShowInfoRStr);
  end
  else
  begin
    SelectLbl.Visible := False;
    PPawn.Visible := False;
    EPawn.Visible := False;
    Path1.Visible := False;
    Path2.Visible := False;
    Path3.Visible := False;
    InfoPnl.Visible := True;
    ShowBtn.Text := TranslateRStr(HideInfoRStr);
  end;
end;

procedure TWorldMap.QuitBtnClick;
begin
  DialogWin.Confirm( TranslateRStr(ConfirmRStr), TranslateRStr(QuitCampaignRStr), 5);
end;

procedure TWorldMap.StarImgUpdate;
begin
  Inc(FStarIntensity, FStarStep);
  if FStarIntensity + FStarStep > 100 then FStarStep := -1;
  if FStarIntensity + FStarStep < 50 then FStarStep := 1;
  StarImg.FDrawn := False;
end;


procedure TWorldMap.StarImgDraw(Sender: TObject; Surface: TSurfaceDesc);
begin
  IntGfxMod.WorldMap[FStarImage].ShowBlended(WorldPnl.WinLeft + StarImg.WinLeft,
    WorldPnl.WinTop + StarImg.WinTop, Surface, IntensityBlendTable.LookupTables[FStarIntensity]);
end;

procedure TWorldMap.Ally1PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  R: TRect;
begin
  R := Rect(InfoPnl.WinLeft + Ally1Pnl.WinLeft, InfoPnl.WinTop + Ally1Pnl.WinTop,
    InfoPnl.WinLeft + Ally1Pnl.WinLeft + Ally1Pnl.WinWidth,
    InfoPnl.WinTop + Ally1Pnl.WinTop + Ally1Pnl.WinHeight);
  if GetCampaign.FRaceHistory.Count > 0 then
    AoWHSSet.FRaceResources.GetRaceResource(GetCampaign.FRaceHistory[0]).GetFace.ShowStretched(R, Surface);
end;


procedure TWorldMap.Ally2PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  R: TRect;
begin
  R := Rect(InfoPnl.WinLeft + Ally2Pnl.WinLeft, InfoPnl.WinTop + Ally2Pnl.WinTop,
    InfoPnl.WinLeft + Ally2Pnl.WinLeft + Ally2Pnl.WinWidth,
    InfoPnl.WinTop + Ally2Pnl.WinTop + Ally2Pnl.WinHeight);
  if GetCampaign.FRaceHistory.Count > 1 then
    AoWHSSet.FRaceResources.GetRaceResource(GetCampaign.FRaceHistory[1]).GetFace.ShowStretched(R, Surface);
end;


procedure TWorldMap.Ally3PnlPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  R: TRect;
begin
  R := Rect(InfoPnl.WinLeft + Ally3Pnl.WinLeft, InfoPnl.WinTop + Ally3Pnl.WinTop,
    InfoPnl.WinLeft + Ally3Pnl.WinLeft + Ally3Pnl.WinWidth,
    InfoPnl.WinTop + Ally3Pnl.WinTop + Ally3Pnl.WinHeight);
  if GetCampaign.FRaceHistory.Count > 2 then
    AoWHSSet.FRaceResources.GetRaceResource(GetCampaign.FRaceHistory[2]).GetFace.ShowStretched(R, Surface);
end;


procedure TWorldMap.HeroPnlPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  R: TRect;
begin
  R := Rect(InfoPnl.WinLeft + HeroPnl.WinLeft, InfoPnl.WinTop + HeroPnl.WinTop,
    InfoPnl.WinLeft + HeroPnl.WinLeft + HeroPnl.WinWidth,
    InfoPnl.WinTop + HeroPnl.WinTop + HeroPnl.WinHeight);
  if GetCampaign.FTransferSettings.FLeader <> nil then
    GetCampaign.FTransferSettings.FLeader.ShowFace(R, Surface);
end;


procedure TWorldMap.SetBtnClick;
begin
  CampaignSettingsDlg.Dlg.Visible := True;
end;

procedure TWorldMap.BookWinHide;
begin BookClosed; end;


procedure TWorldMap.WorldMapCreate;
begin
  RegisterWorldMapCampaign(AoWEngine);
end;

end.
