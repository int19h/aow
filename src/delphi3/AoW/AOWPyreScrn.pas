unit AOWPyreScrn;

{ Draft declarations of AOWPyreScrn, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Classes, Controls, Forms, GFXE, Sound, AoWImage, AoWPanel, aowUserDrawBox, EventLog;

type
  TPyreScreen = class;


  { TPyreScreen (instance size $6C, VMT 004290B0): $64 game-over event, $68 animation frame. }
  TPyreScreen = class(TDataModule)
  public
    published
    DeadPnl: TAOWPanel; { +0044 }
    PyreTop: TAOWImage; { +0048 }
    LeaderFaceFr: TAOWImage; { +004C }
    PyreAnimation: TaowUserDrawBox; { +0050 }
    public
    FAnimation: TObject; FSavedSongStatus: TSongStatus; FDone: TExecuteDoneEvent; { $54, $58, $5C; 004293AC }
    { conflict: FFire: TSample; FSongStatus: TSongStatus; }
    FGameOverEvent: TGameOverEventLog; { $64 }
    FAnimationFrame: Integer; { $68 }
    procedure ClearFire;
    procedure FinishScreen;
    procedure ShowGameOver(Event: TGameOverEventLog; Done: TExecuteDoneEvent);
    published procedure DeadPnlUpdate; public  { draft }
    published procedure DeadPnlMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
    published procedure LeaderFaceFrPreDraw(Sender: TObject; SD: TSurfaceDesc); public
    published procedure PyreAnimationUpdate; public  { draft }
    published procedure PyreAnimationDraw(Sender: TObject; SD: TSurfaceDesc); public
    published procedure DeadPnlKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
  end;


var
  PyreScreen: TPyreScreen;

procedure FinishPyre(Dialog: TPyreScreen);

implementation

uses Windows, SysUtils, ImageLib, AoWE, AOWWinManager, AoWTitleScene, AoWResultsWin, aowIntGfxMod, FontMod, AoWSoundDlg, AOWTitleWindow, AoWVideoDlg, AoWWinMan;


procedure TPyreScreen.ShowGameOver(Event: TGameOverEventLog; Done: TExecuteDoneEvent);
begin
  FAnimationFrame := 0;
  FGameOverEvent := Event; FGameOverEvent.AddRef; FDone := Done;
  FSavedSongStatus := BackupSongStatus;
  FadeMusicVolume(0, 1);
  General.Manager.OverlayPriority := 249;
  case AoWHSMap.FPlayers.GetPlayers(Event.FPlayer).FGameOverStatus of
    goLost:
      begin
        FAnimation := PlaySampleEx('Sfx\Attack\Fireloop.wav', 64, True, 0, spCenter, nil);
        AoWHSMap.FTutorialControl.ShowMessage(68, True, True);
      end;
    goWon: AoWHSMap.FTutorialControl.ShowMessage(67, True, True);
  end;
  IntGfxMod.PyreFrames.LoadDiscardableImageData;
  TitleWindow.TitlePnl.Visible := False;
  AOWPyreScrn.PyreScreen.DeadPnl.Visible := True;
  AoWVideoDlg.VideoDialog.SetSceneSize(640, 480);
  SetVideoMode(AoWVideoDlg.VideoDialog, scmTitle);
  AoWVideoDlg.VideoDialog.ApplyMode;
  TitleWindow.TitleWin.Visible := True;
  SetCurrentDir(ExtractFileDir(Application.ExeName));
end;
procedure FinishPyre(Dialog: TPyreScreen);
var
  Done: TExecuteDoneEvent;
  Event: TGameOverEventLog;
begin
  SetSFXVolume(SoundDlg.SFXVolume.Position);
  Dialog.ClearFire;
  if Dialog.FSavedSongStatus <> nil then
  begin
    RestoreSongStatus(Dialog.FSavedSongStatus);
    Dialog.FSavedSongStatus.Free;
    Dialog.FSavedSongStatus := nil;
  end;
  Dialog.FGameOverEvent.Handled;
  General.Manager.OverlayPriority := 0;
  Done := Dialog.FDone;
  Event := Dialog.FGameOverEvent;
  Dialog.FDone := nil;
  Dialog.FGameOverEvent := nil;
  if Assigned(Done) then Done(Event);
  if Event <> nil then Event.Release;
end;


procedure TPyreScreen.ClearFire;
begin
  if FAnimation <> nil then begin FAnimation.Free; FAnimation := nil; end;
end;

procedure TPyreScreen.FinishScreen;
begin
  ClearFire;
  IntGfxMod.PyreFrames.ReleaseDiscardableImageData;
  AOWPyreScrn.PyreScreen.DeadPnl.Visible := False;
  AoWResultsWin.ShowResults(ResultsWin);
end;


procedure TPyreScreen.DeadPnlUpdate;
begin end;

procedure TPyreScreen.DeadPnlMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin FinishScreen; end;

procedure TPyreScreen.LeaderFaceFrPreDraw(Sender: TObject; SD: TSurfaceDesc);
var
  R: TRect;
begin
  if AoWHSMap <> nil then
  begin
    R.Left := DeadPnl.WinLeft + LeaderFaceFr.WinLeft + $2D;
    R.Right := R.Left + $67;
    R.Top := DeadPnl.WinTop + LeaderFaceFr.WinTop + $23;
    R.Bottom := R.Top + $80;
    AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FLeader.ShowFace(R, SD);
  end;
end;


procedure TPyreScreen.PyreAnimationUpdate;
begin
  PyreAnimation.FDrawn := False; DeadPnl.FDrawn := False;
  Inc(FAnimationFrame);
  if FAnimationFrame > 450 then FinishScreen;
  if FAnimationFrame > $FFFFFF then FAnimationFrame := 0;
end;

procedure TPyreScreen.PyreAnimationDraw(Sender: TObject; SD: TSurfaceDesc);
var
  X, Y, Frame: Integer;
  Text: string;
begin
  X := PyreAnimation.WinWidth div 2;
  Y := PyreAnimation.WinHeight + 20 - FAnimationFrame div 2;
  if Y < 400 then Y := 400;
  Inc(Y, DeadPnl.WinTop);
  Inc(X, DeadPnl.WinLeft);
  case AoWHSMap.FPlayers.GetPlayers(FGameOverEvent.FPlayer).FGameOverStatus of
    goLost:
    begin
      Frame := (FAnimationFrame div 3) mod 9;
      if AoWEngine.FDemo then Frame := 0;
      IntGfxMod.PyreFrames[Frame].Show(DeadPnl.WinLeft + PyreAnimation.WinLeft,
        DeadPnl.WinTop + PyreAnimation.WinTop, SD);
      Text := AoWHSMap.FPlayers.GetPlayers(FGameOverEvent.FPlayer).GetNameEx + ', ' +
        TranslateRStr(YourReignHasEndedRStr);
      FontModule.AoW15BlackBrown.SetTextCentered(X, Y, Text, SD);
    end;
    goWon:
    begin
      IntGfxMod.VictoryFrames[0].Show(DeadPnl.WinLeft + PyreAnimation.WinLeft,
        DeadPnl.WinTop, SD);
      Text := AoWHSMap.FPlayers.GetPlayers(FGameOverEvent.FPlayer).GetNameEx + ', ' +
        TranslateRStr(YouWhereVictoriousRStr);
      FontModule.AoW15WhiteGrey.SetTextCentered(X, Y, Text, SD);
    end;
  end;
end;


procedure TPyreScreen.DeadPnlKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState);
begin case Key of VK_RETURN, VK_ESCAPE: FinishScreen; end; end;

end.
