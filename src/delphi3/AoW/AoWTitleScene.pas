unit AoWTitleScene;

{ AoWTitleScene recovered from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, PlugInM, GFXE, ImageLib, DisplayC, Sound, NetworkE, aowFX, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, IvDictio, IvAMulti, IvBinDic, IvMulti, AoWE, AoWLabel, AoWMemo, AowUserWindow;

type
  TTitleScene = class;


  { TTitleScene (size $B4, VMT 004192F4): $64/$68 frame counters, $6C mouse button, $70/$74 mouse position, $78/$7C/$80 selected/pressed/hover button, $84 scene rectangle, $94/$95 redraw/credits, $98 credits, $9C/$A0 credit page/frame, $A4/$A8 intro flag/frame, $AC font. }
  TTitleScene = class(TDataModule)
  public
    published
    TitleSceneIL: TImageLibrary; { +0044 }
    Window: TAoWUserWindow; { +0048 }
    LegalNotice: TAOWMemo; { +004C }
    StrLbl: TAOWLabel; { +0050 }
    NameLbl: TAOWLabel; { +0054 }
    Copyright: TAOWLabel; { +0058 }
    Version: TAOWLabel; { +005C }
    public
    FReserved60: Integer; FFrame: Integer; FTotalFrame: Integer; { $60, $64, $68 }
    FMouseButton: TMouseButton; { $6C }
    F_TitleScene_6D: array[0..2] of Byte;
    FMouseX: Integer; { $70 }
    FMouseY: Integer; { $74 }
    FSelectedButton: Integer; { $78 }
    FPressedButton: Integer; { $7C }
    FHoverButton: Integer; { $80 }
    FSceneRect: TRect; { $84 }
    FRedrawBackground: Boolean; { $94 }
    FShowCredits: Boolean; { $95 }
    F_TitleScene_96: array[0..1] of Byte;
    FCredits: TList; { $98 }
    FCreditPage: Integer; FCreditFrame: Integer; FShowIntro: Boolean; FPadA5: array[0..2] of Byte; FIntroFrame: Integer; FFont: TImageLibraryFont; FCreditsFont: TImageLibraryFont; { $9C, $A0, $A4, $A8, $AC, $B0 }
    { conflict: FShadowFont: TImageLibraryFont; }
    procedure DrawCredits(var Surface: TSurfaceDesc);
    procedure DrawIntro(var Surface: TSurfaceDesc);
    procedure DrawScene(var Surface: TSurfaceDesc);
    procedure ShowScene(PlayMusic: Boolean);
    procedure HideScene;
    procedure ResetScene;
    procedure AdvanceFrame;
    function HitTest: Integer;
    published procedure WindowDrawSurfaceEx(Surface: TSurface; var Drawn: Boolean); public
    published procedure TitleSceneCreate; public
    published procedure TitleSceneDestroy; public
    published procedure WindowUpdate; public  { draft }
    published procedure WindowMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure WindowMouseMove(Sender: TObject; Shift: TShiftState; X, Y: Integer); public
    published procedure WindowMouseUp(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure WindowHide; public
  end;


implementation

uses AoWMessageDlg, AoWSelFactionWin, AoWUnit, E1Globals, E1GameFlow, AoWWinMan, AoWExeForms, E3Globals, AoWFileDialog, AoWVideoDlg;


const
  TitleButtons: array[0..4] of string = (ScenarioRStr, CampaignRStr, TutorialRStr, LoadGameRStr, ExitRStr);

procedure TTitleScene.ShowScene(PlayMusic: Boolean);
begin
  if PlayMusic and not ((SongPlayer.CurrentIndex <> -1) and (SongPlayer.CurrentIndex < SongPlayer.Songs.Count) and
      (SongPlayer.Songs[SongPlayer.CurrentIndex] = 'SONGS\TITLE.IT')) then
    begin
      SongPlayer.Songs.Clear;
      SongPlayer.Songs.Add('SONGS\TITLE.IT');
      SongPlayer.Play(0);
    end;
  General.Manager.OverlayPriority := 0;
  TitleSceneIL.LoadDiscardableImageData;
  VideoDialog.SetSceneSize(640, 480);
  SetVideoMode(VideoDialog, scmTitle);
  VideoDialog.ApplyMode;
  MainForm.Display.FrameRate := 30;
  MainForm.DXDC.UseVerticalBlank := True; { Original enables vertical blank synchronization. }
  FRedrawBackground := True;
  FPressedButton := -1;
  FHoverButton := -1;
  FFont := FontModule.AoW15WhiteGrey;
  FCreditsFont := FontModule.AoW15WhiteGrey;
  Window.WinManager.ILIndexTBack := 4;
  Window.Visible := True;
end;

procedure TTitleScene.DrawCredits(var Surface: TSurfaceDesc);
var
  X, Y, I, Duration, Alpha: Integer;
  Info: TShowInfo;
  Lines: TStrings;
begin
  Inc(FCreditFrame);
  Info.ShowMode := smBlended;
  Info.BlendMode := bmAlpha;
  Lines := TStrings(FCredits[FCreditPage]);
  X := Surface.Width div 2;
  Y := Surface.Height div 2 - ((Lines.Count * 25 + FCreditsFont.Height) div 2 + 35);
  Duration := Lines.Count * 30 + 20 + 50;
  if Lines.Count > 0 then
  begin
    Alpha := FCreditFrame;
    if Alpha > Duration then
      Alpha := 100 - (Alpha - Duration) * 5
    else Alpha := Alpha * 10;
    Info.BlendPercentage := Alpha; if Alpha > 0 then
      if Alpha < 100 then
        FCreditsFont.SetTextEx(X, Y, Lines[0], Surface, [stmCenter], Info)
      else FCreditsFont.SetTextCentered(X, Y, Lines[0], Surface);
    for I := 1 to Lines.Count - 1 do
    begin
      if FCreditFrame > Duration then Alpha := 100 - (FCreditFrame - Duration) * 5
      else Alpha := (FCreditFrame - (I * 30 + 20)) * 10;
      if Alpha > 0 then begin Info.BlendPercentage := Alpha;
        if Alpha < 100 then
          FCreditsFont.SetTextEx(X, Y + I * 25 + 5, Lines[I], Surface, [stmCenter], Info)
        else FCreditsFont.SetTextCentered(X, Y + I * 25 + 5, Lines[I], Surface); end;
    end;
  end;
  if FCreditFrame > Duration + 20 then
  begin
    Inc(FCreditPage);
    if FCreditPage < FCredits.Count then
      FCreditFrame := 0
    else begin
      FTotalFrame := 0;
      FShowCredits := False;
    end;
  end;
end;

procedure TTitleScene.DrawIntro(var Surface: TSurfaceDesc);
var
  Page, X, Y, Frame, Opacity: Integer;
  Info: TShowInfo;
  Text: string;
begin
  Inc(FIntroFrame);
  X := Surface.Width div 2;
  Y := Surface.Height div 2;
  Page := FIntroFrame div 130;
  Frame := FIntroFrame mod 130;
  case Frame of
    0..10: Opacity := Frame * 10;
    11..30: Opacity := 100;
    31..40: Opacity := 100 - (Frame - 30) * 10;
  else Opacity := 0;
  end;
  if Opacity <> 0 then
  begin
    case Page of
      0: Text := TranslateRStr(CoDevelopedByRStr);
      1: Text := TranslateRStr(CoPublishedByRStr);
      2: Text := '';
    end;
    if Opacity < 100 then
    begin
      Info.ShowMode := smBlended;
      Info.BlendMode := bmAlpha;
      Info.BlendPercentage := Opacity;
      FCreditsFont.SetTextEx(X, Y - FCreditsFont.Height div 2, Text, Surface, [stmCenter], Info);
    end
    else FCreditsFont.SetTextCentered(X, Y - FCreditsFont.Height div 2, Text, Surface);
  end;
  if (Frame > 45) and (Frame < 130) then
    case Page of
      0: begin
        if TitleSceneIL[4] <> nil then TitleSceneIL[4].Show(X - 75 - TitleSceneIL[4].Width div 2, Y - TitleSceneIL[4].Height div 2, Surface);
        if TitleSceneIL[5] <> nil then TitleSceneIL[5].Show(X + 75 - TitleSceneIL[5].Width div 2, Y - TitleSceneIL[5].Height div 2, Surface);
      end;
      1: begin
        FCreditsFont.SetTextCentered(X - 75, Y - TitleSceneIL[6].Height div 2 - 20, TranslateRStr(NorthAmericaRStr), Surface);
        FCreditsFont.SetTextCentered(X + 75 + 15, Y - TitleSceneIL[6].Height div 2 - 20, TranslateRStr(EuropeRStr), Surface);
        if TitleSceneIL[6] <> nil then TitleSceneIL[6].Show(X - 75 - TitleSceneIL[6].Width div 2, Y - TitleSceneIL[6].Height div 2 + 20, Surface);
        if TitleSceneIL[2] <> nil then TitleSceneIL[2].Show(X + 75 + 15 - TitleSceneIL[2].Width div 2, Y - TitleSceneIL[2].Height div 2 + 20, Surface);
      end;
      2: begin
        case Frame of
          45..55: Opacity := (Frame - 45) * 10;
          121..130: Opacity := 100 - (Frame - 120) * 10;
        else Opacity := 101;
        end;
        if Opacity <= 100 then
        begin
          Info.ShowMode := smBlended;
          Info.BlendMode := bmAlpha;
          Info.BlendPercentage := Opacity;
          FCreditsFont.SetTextEx(X, Y - FCreditsFont.Height div 2, 'Copyright (C) 1999,2000 Triumph Studios', Surface, [stmCenter], Info);
        end
        else FCreditsFont.SetTextCentered(X, Y - FCreditsFont.Height div 2, 'Copyright (C) 1999,2000 Triumph Studios', Surface);
      end;
    end;
  if Page = 3 then FShowIntro := False;
end;
{ Abstract override view of TLibraryImage.Show and a string cursor steer register allocation to the original. } type PTitleString = ^string; TTitleImageView = class(TLibraryImage) public procedure Show(X, Y: Integer; const SD: TSurfaceDesc); override; abstract; end;
procedure TTitleScene.DrawScene(var Surface: TSurfaceDesc);
var
  X, Y, Frame, Spacing, I, Image: Integer;
  P: PTitleString; R: TRect;
begin
  FSceneRect.Left := 0;
  FSceneRect.Right := Surface.Width;
  FSceneRect.Top := Surface.Height div 2 - 240;
  FSceneRect.Bottom := FSceneRect.Top + 480;
  if FRedrawBackground then
  begin
    R := FSceneRect;
    Inc(R.Top, TitleSceneIL[0].Height);
    ColorFillSD(R, 0, Surface);
  end;
  Y := FSceneRect.Top;
  Frame := FFrame - 25;
  if Frame < 0 then Frame := 0;
  Frame := -((Frame + 490) mod TitleSceneIL[0].Width);
  TTitleImageView(TitleSceneIL[0]).Show(Frame, Y, Surface);
  TTitleImageView(TitleSceneIL[0]).Show(Frame + TitleSceneIL[0].Width, Y, Surface);
  if not FShowCredits and (FFrame > 25) then
  begin
    if FFrame < 75 then Frame := (FFrame - 25) * 2
    else if FTotalFrame > 730 then Frame := (750 - FTotalFrame) * 5
    else Frame := 100;
    X := (FSceneRect.Right - FSceneRect.Left - TitleSceneIL[1].Width) div 2;
    if Frame < 100 then TitleSceneIL[1].ShowBlended(X, Y + 10, Surface, AlphaBlendTable.GetLookupTables(Frame))
    else TTitleImageView(TitleSceneIL[3]).Show(X, Y + 10, Surface);
  end;
  Spacing := 120;
  X := (TitleSceneIL[10].Width + (FSceneRect.Left + FSceneRect.Right)) div 2 - 320;
  I := 0; P := PTitleString(Integer(@TitleButtons) + 0);
  repeat
    if (I = FPressedButton) and (I = HitTest) then Image := 2
    else if (FPressedButton = -1) and (I = FHoverButton) then Image := 1
    else Image := 0;
    TTitleImageView(TitleSceneIL[I * 3 + 10 + Image]).Show(X + Spacing * I, Y + 355, Surface);
    if I = HitTest then
    begin
      FFont.Color := $FFFFFF;
      FFont.SetTextCentered(X + Spacing * I + TitleSceneIL[10].Width div 2, Y + 445, TranslateRStr(P^), Surface);
    end;
    if AoWEngine.FAnimationDetail = 2 then TTitleImageView(TitleSceneIL[25]).Show(X + Spacing * I, Y + 355, Surface);
  Inc(I); Inc(P); until I = 5;
  if FShowCredits then DrawCredits(Surface);
  if FShowIntro then DrawIntro(Surface);
end;

procedure TTitleScene.HideScene;
begin
  Window.Visible := False;
end;

procedure TTitleScene.ResetScene;
begin
  FHoverButton := -1;
  FFrame := 0;
  FTotalFrame := 0;
  FShowCredits := False;
  FTotalFrame := 0; { Original repeats the total-frame reset. }
  FShowIntro := False;
end;

procedure TTitleScene.AdvanceFrame;
begin
  Inc(FFrame);
  Inc(FTotalFrame);
  if not FShowCredits and (FTotalFrame = 750) then
  begin
    FCreditPage := 0;
    FCreditFrame := 0;
    FShowCredits := True;
  end;
  if not FShowIntro and (FTotalFrame = 300) then
  begin
    FIntroFrame := 0;
    FShowIntro := True;
  end;
end;

function TTitleScene.HitTest: Integer;
var
  Found: Boolean;
  X, Spacing: Integer;
begin
  if (FSceneRect.Bottom - 125 < FMouseY) and (FMouseY < FSceneRect.Bottom) then
  begin
    Spacing := 120;
    X := (TitleSceneIL[10].Width + (FSceneRect.Left + FSceneRect.Right)) div 2 - 320;
    Result := 5;
    Found := False;
    while (Result <> 0) and not Found do
    begin
      Dec(Result);
      Found := (Spacing * Result + X < FMouseX) and
        (TitleSceneIL[10].Width + X + Spacing * Result > FMouseX);
    end;
    if not Found then Result := -1;
  end
  else Result := -1;
end;

procedure TTitleScene.WindowDrawSurfaceEx(Surface: TSurface; var Drawn: Boolean);
var
  SD: TSurfaceDesc;
begin
  try
    if Windows.Succeeded(Surface.Lock(SD)) then
    begin
      DrawScene(SD);
      if AoWEngine.RegisteredVersion and not FShowCredits then
      begin
        LegalNotice.Draw(SD);
        StrLbl.Draw(SD);
        NameLbl.Draw(SD);
      end;
      Version.Draw(SD);
      Surface.Unlock;
    end;
    Drawn := True;
  except
    raise Exception.Create('Failure during TitleScene DrawSurface');
  end;
end;

procedure TTitleScene.TitleSceneCreate;
var
  Lines: TStringList;
begin
  ResetScene;
  NameLbl.Text := AoWEngine.RegisteredTo;
  Version.Text := AoWE.Format(TranslateRStr(VersionXRStr), [AoWEngine.GetVersionStr]);
  FCredits := TList.Create;
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(DesignerAndDirectorRStr));
  Lines.Add('Lennart Sas');
  Lines.Add('');
  Lines.Add(TranslateRStr(AdditionalDesignRStr));
  Lines.Add('Arno van Wingerden');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(LeadProgrammerRStr));
  Lines.Add('Arno van Wingerden');
  Lines.Add('');
  Lines.Add(TranslateRStr(ProgrammerRStr));
  Lines.Add('Josh Farley');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(ArtistsRStr));
  Lines.Add('Lennart Sas');
  Lines.Add('Thomas Cardin');
  Lines.Add('Roy Postma');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(LeadScenarioDesignerRStr));
  Lines.Add('Menno Sas');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(ScenarioDesignersRStr));
  Lines.Add('Doug Gibson');
  Lines.Add('Arnout Sas');
  Lines.Add('Hugo van Wingerden');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(WriterRStr));
  Lines.Add('Raymond Bingham');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(MusicRStr));
  Lines.Add('Michiel van den Bos');
  Lines.Add('');
  Lines.Add(TranslateRStr(SoundFXRStr));
  Lines.Add('Nando Eweg');
  FCredits.Add(Lines);
  Lines.Add('');
  Lines.Add(TranslateRStr(IntroVoiceRStr));
  Lines.Add('John McGinn (English)');
  Lines.Add('Norbert Gastell (German)');
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(GalaxySoundSystemRStr));
  Lines.Add('Carlo Vogelsang');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(InternetMailSuiteRStr));
  Lines.Add('Argo Software Design');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(QACoreRStr));
  Lines.Add('Cliff Benjamin');
  Lines.Add('Ian Calderon');
  Lines.Add('Ted Stephenson');
  Lines.Add('Hugo van Wingerden');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr('Take 2 Europe'));
  Lines.Add('');
  Lines.Add('Producer');
  Lines.Add('Ken Jordan');
  Lines.Add('');
  Lines.Add('Manuals + Translations');
  Lines.Add('Frazer Nash');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add('Tarantula Studios testing suite');
  Lines.Add('');
  Lines.Add('Test Manager');
  Lines.Add('Mark Lloyd');
  Lines.Add('');
  Lines.Add('Lead Tester');
  Lines.Add('Paul Byers');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add('Testers');
  Lines.Add('');
  Lines.Add('Jim Thompson');
  Lines.Add('Kit Brown');
  Lines.Add('Julian Turner');
  Lines.Add('Jim Cree');
  Lines.Add('Lee Johnson');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(BizzRStr));
  Lines.Add('Jay Wilbur');
  Lines.Add('Mark Rein');
  FCredits.Add(Lines);
  Lines := TStringList.Create;
  Lines.Add(TranslateRStr(SpecialThanksRStr));
  Lines.Add('Eelco van der Snoek');
  Lines.Add('Doug Gibson');
  Lines.Add('Dietmer Tan');
  Lines.Add('Arjan Brussee');
  Lines.Add('Daniel Cook');
  FCredits.Add(Lines);
end;

procedure TTitleScene.TitleSceneDestroy;
var
  I: Integer;
begin
  for I := FCredits.Count - 1 downto 0 do TObject(FCredits.List^[I]).Free;
  FCredits.Free;
end;

procedure TTitleScene.WindowUpdate;
begin
  Window.FSurfaceValid := False;
  if not FileDlgWindow.FileDialog.Visible and not ProgressDialog.ProgDlg.Visible then AdvanceFrame;
end;

procedure TTitleScene.WindowMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  FMouseX := X;
  FMouseY := Y;
  FMouseButton := Button;
  FPressedButton := HitTest;
end;

procedure TTitleScene.WindowMouseMove(Sender: TObject; Shift: TShiftState; X, Y: Integer);
begin
  FMouseX := X;
  FMouseY := Y;
  if FHoverButton <> -1 then FRedrawBackground := True;
  FHoverButton := HitTest;
end;

procedure TTitleScene.WindowMouseUp(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  FMouseX := X;
  FMouseY := Y;
  FMouseButton := Button;
  if HitTest = FPressedButton then
  begin
    FSelectedButton := FPressedButton;
    case FSelectedButton of
      0: begin
        Window.Visible := False;
        General.PlayButtonSound(0);
        MultiWindow.Execute( '');
      end;
      1: if not AoWEngine.FDemo then
        begin
          Window.Visible := False;
          General.PlayButtonSound(0);
          ShowFactionSelection(SelFactionWin);
        end
        else ShowDemoMessage;
      2: begin
        LoadGame(General, AoWEngine.StartupDirectory + 'Scenario\Custom\' + 'TUTORIAL.HSM');
        if AoWHSMap <> nil then
        begin
          AoWHSMap.FFixedLeaders := True;
          StartGame(General);
          Window.Visible := False;
        end;
      end;
      3: begin
        General.PlayButtonSound(0);
        FileDlgWindow.FMode := 0;
        FileDlgWindow.FileDialog.Visible := True;
      end;
      4: begin
        Window.Visible := False;
        General.PlayButtonSound(0);
        if AoWEngine.FDemo then TitleWindow.ShowExitSplash
        else MainForm.Close;
      end;
    end;
  end;
  FPressedButton := -1;
end;

procedure TTitleScene.WindowHide;
begin
  Window.WinManager.ILIndexTBack := 0;
  MainForm.Display.FrameRate := 30;
  MainForm.DXDC.UseVerticalBlank := False;
  Window.Visible := False;
  TitleSceneIL.ReleaseDiscardableImageData;
end;


end.
