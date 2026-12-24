unit AoWPWindows;

{ Strategic and tactical popup menus, recovered from AoW.exe. }

interface

uses
  Forms, IvMulti, AOWMenu, StartMenu;

type
  TPopupWindows = class;


  { TPopupWindows: size $78; $44..$74 published menu components. VMT 00427450. }
  TPopupWindows = class(TDataModule)
  public
    published
    StartMenu: TStartMenu; { +0044 }
    OverViewsMenu: TAOWMenu; { +0048 }
    SettingsMenu: TAOWMenu; { +004C }
    EndMenu: TAOWMenu; { +0050 }
    DiskMenu: TAOWMenu; { +0054 }
    TCStartMenu: TStartMenu; { +0058 }
    Translator: TIvTranslator; { +005C }
    HelpMenu: TAOWMenu; { +0060 }
    TCOVMenu: TAOWMenu; { +0064 }
    TCDiskMenu: TAOWMenu; { +0068 }
    TCHelpMenu: TAOWMenu; { +006C }
    TCSettingsMenu: TAOWMenu; { +0070 }
    TCEndMenu: TAOWMenu; { +0074 }
    public
    published procedure SettingsMenuSelect(Sender: TAOWMenu); public
    published procedure EndMenuSelect(Sender: TAOWMenu); public
    published procedure DiskMenuSelect(Sender: TAOWMenu); public
    published procedure OverViewsMenuSelect(Sender: TAOWMenu); public
    published procedure TCEndMenuSelect(Sender: TAOWMenu); public
    published procedure HelpMenuSelect(Sender: TAOWMenu); public
  end;


var
  PopupWindows: TPopupWindows;

implementation

uses
  Classes, ShellAPI, AoWE, AoWUnit, AoWWinMan, AoWIntStr, AoWGamePlayDlg, AoWSoundDlg,
  AoWEmailSettingsDlg, AoWWorldMap, AoWFileDialog, AoWVideoDlg, AOWTitleWindow, aowHelpWin, AOWDialogWin;

procedure ShowSoundSettings(Dialog: TSoundDlg);
begin
  Dialog.AddBtn.Visible := False;
  Dialog.FindFiles;
  Dialog.SoundSetup;
  Dialog.Dlg.Visible := True;
end;

procedure TPopupWindows.SettingsMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: VideoDialog.ShowModes;
    1: ShowSoundSettings(SoundDlg);
    2: GamePlayDialog.GamePlayDlg.Visible := True;
    3: General.ResetLayout;
    4: AoWEmailSettingsDlg.ShowEmailSettings(AoWEmailSettingsDlg.EmailSettingsDlg);
    5: AOWDialogWin.DialogWin.DebugWin.Visible := True;
  end;
end;

procedure TPopupWindows.EndMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: AOWDialogWin.DialogWin.Confirm( TranslateRStr(ConfirmRStr),
         TranslateRStr(SurrenderYourEmpireRStr), 4);
    1: AoWHSMap.ExitGame(egmTerminate, nil);
    2: if AoWEngine.FDemo then AOWTitleWindow.TitleWindow.ShowExitSplash else MainForm.Close;
  end;
end;

procedure TPopupWindows.DiskMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: begin AoWFileDialog.FileDlgWindow.FMode := 0; AoWFileDialog.FileDlgWindow.FileDialog.Visible := True; end;
    1: begin AoWFileDialog.FileDlgWindow.FMode := 1; AoWFileDialog.FileDlgWindow.FileDialog.Visible := True; end;
  end;
end;

procedure TPopupWindows.OverViewsMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: AoWWorldMap.ShowInformationBook(AoWWorldMap.WorldMap, nil, nil); { Original opens the information book. }
    1: if AoWEngine.FCampaign <> nil then AoWWorldMap.WorldMap.ShowCampaignHistory;
  end;
end;

procedure TPopupWindows.TCEndMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: AOWDialogWin.DialogWin.Confirm( TranslateRStr(ConfirmRStr),
         TranslateRStr(QuitCombatRStr), 6);
  end;
end;

procedure TPopupWindows.HelpMenuSelect(Sender: TAOWMenu);
begin
  case Sender.FSelectedItem of
    0: ShowHelp(507);
    1: ShowHelp(500);
    2: begin
         SetVideoMode(VideoDialog, scmWindowed);
         VideoDialog.ApplyMode;
         ShellExecute(Application.Handle, 'open', 'http://www.ageofwonders.com', nil, nil, 5);
       end;
  end;
end;

end.
