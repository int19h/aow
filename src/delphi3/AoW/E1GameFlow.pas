unit E1GameFlow;

{ Unnamed executable game-flow routines used by E1. }

interface

uses Classes, AoWWinMan, AoWScenSetup, AoWSelFactionWin, AoWWorldMap, AOWMultiWin, AOWTitleWindow, AOWPyreScrn, AoWMagic;

procedure HideMagic(Window: TMagicWin);
procedure FinishPyre(Dialog: TPyreScreen);
procedure SaveGame(Controller: TGeneral; Name: string);
procedure SaveCampaign(Controller: TGeneral; Name: string);
procedure PickScenarioMap(Dialog: TScenSetup; Name: string);

procedure ShowCampaignMap(Dialog: TWorldMap);

implementation

uses SysUtils, HSEngine, EventLog, AoWE, AoWWindow, E3Globals, AoWExeForms, AoWFileDialog,
  AoWTitleScene, Sound, E1Globals, E1Resources, AoWComp, AoWVideoDlg, E2CampaignSupport, AoWUnit, AoWReg, aowSetupEvents, aowDPlayComp;

procedure HideMagic(Window: TMagicWin);
begin
  if Window.Dlg.Visible then Window.Dlg.Visible := False;
end;

procedure SaveGame(Controller: TGeneral; Name: string);
begin
  AoWHSMap.SaveGame(Name);
end;

procedure SaveCampaign(Controller: TGeneral; Name: string);
begin
  AoWHSMap.SaveGame(Name); { Original campaign-save command uses the map save routine. }
end;

procedure PickScenarioMap(Dialog: TScenSetup; Name: string);
begin
  Name := ExtractRelativePath(AoWEngine.StartupDirectory, GetCurrentDir + '\' + Name);
  FileDlgWindow.FileDialog.Visible := False;
  Dialog.FSetupControl.hPickMap(Name);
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

end.
