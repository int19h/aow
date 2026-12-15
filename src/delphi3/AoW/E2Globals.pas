unit E2Globals;

{ Form references and resource strings accessed by executable E2 routines. }
interface
uses AoWWorldMap, AoWTutorialWin, AoWUnit, AoWCampaignJoin, AoWProgressDialog, AoWSyncDlg, AoWWindow, AoWLabel, AOWGauge, AoWTitleScene, AOWTitleWindow,
  AoWCampaignTransferDlg, AoWTargetSelection, AoWLeaderSetup, AoWFileDialog, AoWGamePlayDlg,
  AoWPowerDlg, AoWIntroScene, AOWDialogWin, AoWCampaignSettings;
var
  GamePlayDialog: TGamePlayDlg;
  TitleScene: TTitleScene;
  CampaignJoinDlg: TCampaignJoinDlg;
  TutorialWindow: TTutorialWindow;
  TitleWindow: TTitleWindow;
  CampaignTransferDlg: TCampaignTransferDlg;
  TargetSelectionDlg: TTargetSelectionDlg absolute AoWWorldMap.TargetSelectionDlg;
  LeaderSetupWin: TLeaderSetupWin absolute AoWLeaderSetup.LeaderSetupWin; { $45B0D0 }
  FileDlgWindow: TFileDlgWindow absolute AoWFileDialog.FileDlgWindow;
  IntroScene: TIntroScene;
  PowerDlg: TPowerDlg;
  SynchronizeDlg: TSynchronizeDlg;
  DialogWin: TDWin;
  CampaignSettingsDlg: TCampaignSettingsDlg;
  ProgressDialog: TProgressDialog;
  DeferredSetupAction: Byte absolute AoWUnit.DeferredSetupAction; { $45B2B5 }
  DisplayActivated: Boolean absolute AoWUnit.DisplayActivated; { $45B2B4 }

resourcestring
  FileNotFoundRStr = 'File not found';
  WarningRStr = 'Warning';
  ConnectionLostRStr = 'Connection Lost!';

implementation
end.
