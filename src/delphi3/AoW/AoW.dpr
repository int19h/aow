program AoW;

{$APPTYPE GUI}
{$R '..\..\res\AoW.res'}

{ Unit order from the original CODE layout; form order from the original startup code. }
uses
  Windows, AoWTBWindow, Messages,
  SysUtils, ActiveX, consts,
  typinfo, Classes, Graphics,
  Forms, commdlg, StdCtrls,
  ExtCtrls, Dialogs, IvCommon,
  IvStamp, IvDemoD, IvParser,
  IvMLDFil, IvMlRead, IvReader,
  Galaxy, GalSndS, EList,
  LicenseF, AoWHTMLMemo, FileCtrl,
  AoWLenLine, ProgDlg, agConst,
  agtypes, msCls, msaddred,
  msutils, msmime, agwsock,
  agrasAPI, agRasCmp, msconst,
  mspop3cl, msnwscls, msuucode,
  mspars, mspop3, AoWTCReg,
  AoWE, AoWReg, aowTCMapEvents,
  AoWRegistrationDlg, AoWIntroScene, AoWGamePlayDlg,
  AoWTutorialWin, AoWPasswordDlg, AoWSMTPDlg,
  AoWSendEmailGameDlg, AoWItemsFoundDlg, AoWArenaDlg,
  AoWWizardsTowerDlg, AoWRealm, AoWHeroInfoDlg,
  AoWArmyInfoDlg, AoWHeroUpgradeDlg, AoWDeformFaceDlg,
  AoWUnitSelDlg, AoWTargetSelection, AoWProdScreen,
  AoWCityScreen, AoWInfoWin, TCFCDlg,
  AoWNewTurnDialog, AoWMsgReceiveDlg, AoWHeroJoinDlg,
  AoWPartyJoin, AoWCityJoinDlg, AoWPInfoWin,
  AoWRelations, AoWCityRebelDlg, AoWArmyEventDlg,
  FastCombatWin, AoWTCUnit, AoWDisjunctionDlg,
  AoWCastUnitSpellDlg, AoWConstructDlg, AoWPowerDlg,
  AoWMagic, AoWPOP3Dlg, AoWResultsWin,
  AOWPyreScrn, AoWSoundDlg, WMCampaign,
  AoWSyncDlg, AoWProgressDialog, AOWChatWin,
  AoWEmailSettingsDlg, AoWEmailGameSettingsDlg, AoWScenSetup,
  aowSetupEvents, AoWMessageDlg, AoWLeaderSetup,
  AoWCampaignJoin, AoWSelFactionWin, AoWTitleScene,
  AoWCampaignTransferDlg, AoWWorldMap, AoWFileDialog,
  AoWTCScanner, AoWSWindow, AOWMWindow,
  AoWVideoDlg, AOWTitleWindow, AOWMultiWin,
  AoWSpellBook, aowMapEvents, AoWInfoBanner,
  AoWItemBanner, aowHelpWin, aowIntGfxMod,
  AoWUnitBanner, AOWControlWin, AoWUnitWindow,
  AOWDialogWin, AoWPWindows, FontMod,
  AoWUnit, AoWWinMan, AoWCampaignSettings;















































































var
  InstanceMapping: THandle;
  InstanceTTCMapEvents: aowTCMapEvents.TTCMapEvents;

{$I AoWStart.inc}

begin
  InstanceMapping := CreateFileMapping(THandle(-1), nil, PAGE_READONLY, 0, 32, 'AOW');
  if CanStartGame and CheckSystemMemory then
  begin
    Application.Title := TranslateRStr(AgeOfWondersRStr);
    Application.Initialize;
    Application.CreateForm(aowIntGfxMod.TIntGfxMod, aowIntGfxMod.IntGfxMod);
    Application.CreateForm(FontMod.TFontModule, FontMod.FontModule);
    Application.CreateForm(AoWWinMan.TGeneral, AoWWinMan.General);
    Application.CreateForm(AoWTargetSelection.TTargetSelectionDlg, AoWTargetSelection.TargetSelectionDlg);
    Application.CreateForm(aowSetupEvents.TSetupEvents, aowSetupEvents.SetupEvents);
    Application.CreateForm(aowMapEvents.TMapEvents, aowMapEvents.MapEvents);
    Application.CreateForm(aowTCMapEvents.TTCMapEvents, InstanceTTCMapEvents);
    Application.CreateForm(AOWTitleWindow.TTitleWindow, AOWTitleWindow.TitleWindow);
    Application.CreateForm(AoWPWindows.TPopupWindows, AoWPWindows.PopupWindows);
    Application.CreateForm(AoWTBWindow.TTBWindow, AoWTBWindow.TBWindow);
    Application.CreateForm(AoWSWindow.TSWindow, AoWSWindow.SWindow);
    Application.CreateForm(AOWMWindow.TMWindow, AOWMWindow.MWindow);
    Application.CreateForm(AoWInfoWin.TIWindow, AoWInfoWin.IWindow);
    Application.CreateForm(AOWDialogWin.TDWin, AOWDialogWin.DialogWin);
    Application.CreateForm(AOWControlWin.TControlWin, AOWControlWin.ControlWin);
    Application.CreateForm(AoWUnitBanner.TUnitBanner, AoWUnitBanner.UnitBanner);
    Application.CreateForm(AoWUnitWindow.TUnitWindow, AoWUnitWindow.UnitWindow);
    Application.CreateForm(AOWChatWin.TChatWindow, AOWChatWin.ChatWindow);
    Application.CreateForm(AOWMultiWin.TMultiWindow, AOWMultiWin.MultiWindow);
    Application.CreateForm(AoWFileDialog.TFileDlgWindow, AoWFileDialog.FileDlgWindow);
    Application.CreateForm(AoWPInfoWin.TPInfoW, AoWPInfoWin.PInfoW);
    Application.CreateForm(AoWProgressDialog.TProgressDialog, AoWProgressDialog.ProgressDialog);
    Application.CreateForm(AoWSoundDlg.TSoundDlg, AoWSoundDlg.SoundDlg);
    Application.CreateForm(AoWVideoDlg.TVideoDialog, AoWVideoDlg.VideoDialog);
    Application.CreateForm(FastCombatWin.TFastCombatWindow, FastCombatWin.FastCombatWindow);
    Application.CreateForm(AOWPyreScrn.TPyreScreen, AOWPyreScrn.PyreScreen);
    Application.CreateForm(AoWNewTurnDialog.TNewTurnDlg, AoWNewTurnDialog.NewTurnDlg);
    Application.CreateForm(AoWArmyEventDlg.TArmyEventDlg, AoWArmyEventDlg.ArmyEventDlg);
    Application.CreateForm(AoWCityJoinDlg.TCityJoinDlg, AoWCityJoinDlg.CityJoinDlg);
    Application.CreateForm(AoWItemBanner.TItemBanner, AoWItemBanner.ItemBanner);
    Application.CreateForm(AoWCityRebelDlg.TCityRebelDlg, AoWCityRebelDlg.CityRebelDlg);
    Application.CreateForm(AoWSelFactionWin.TSelFactionWin, AoWSelFactionWin.SelFactionWin);
    Application.CreateForm(AoWMsgReceiveDlg.TMsgReceiveDlg, AoWMsgReceiveDlg.MsgReceiveDlg);
    Application.CreateForm(AoWHeroInfoDlg.THeroInfoDlg, AoWHeroInfoDlg.HeroInfoDlg);
    Application.CreateForm(AoWPartyJoin.TPartyJoinDlg, AoWPartyJoin.PartyJoinDlg);
    Application.CreateForm(AoWArmyInfoDlg.TArmyInfoDlg, AoWArmyInfoDlg.ArmyInfoDlg);
    Application.CreateForm(AoWWorldMap.TWorldMap, AoWWorldMap.WorldMap);
    Application.CreateForm(AoWTCUnit.TTCUnit, AoWTCUnit.TCUnit);
    Application.CreateForm(AoWTCScanner.TTCScanner, AoWTCScanner.TCScanner);
    Application.CreateForm(AoWScenSetup.TScenSetup, AoWScenSetup.ScenSetup);
    Application.CreateForm(TCFCDlg.TTCFCDialog, TCFCDlg.TCFCDialog);
    Application.CreateForm(AoWRelations.TRelWindow, AoWRelations.RelWindow);
    Application.CreateForm(AoWUnitSelDlg.TUnitSelectionDlg, AoWUnitSelDlg.UnitSelectionDlg);
    Application.CreateForm(AoWArenaDlg.TArenaDlg, AoWArenaDlg.ArenaDlg);
    Application.CreateForm(AoWConstructDlg.TConstructDlg, AoWConstructDlg.ConstructDlg);
    Application.CreateForm(AoWMagic.TMagicWin, AoWMagic.MagicWin);
    Application.CreateForm(AoWWizardsTowerDlg.TWizardsTowerDlg, AoWWizardsTowerDlg.WizardsTowerDlg);
    Application.CreateForm(AoWPowerDlg.TPowerDlg, AoWPowerDlg.PowerDlg);
    Application.CreateForm(AoWSpellBook.TSpellBook, AoWSpellBook.SpellBook);
    Application.CreateForm(AoWLeaderSetup.TLeaderSetupWin, AoWLeaderSetup.LeaderSetupWin);
    Application.CreateForm(AoWDeformFaceDlg.TDeformFaceDlg, AoWDeformFaceDlg.DeformFaceDlg);
    Application.CreateForm(AoWHeroUpgradeDlg.THeroUpgradeDlg, AoWHeroUpgradeDlg.HeroUpgradeDlg);
    Application.CreateForm(AoWEmailGameSettingsDlg.TEmailGameSettingsDlg, AoWEmailGameSettingsDlg.EmailGameSettingsDlg);
    Application.CreateForm(AoWCastUnitSpellDlg.TCastUnitSpellDlg, AoWCastUnitSpellDlg.CastUnitSpellDlg);
    Application.CreateForm(AoWDisjunctionDlg.TDisjunctionDlg, AoWDisjunctionDlg.DisjunctionDlg);
    Application.CreateForm(AoWHeroJoinDlg.THeroJoinDlg, AoWHeroJoinDlg.HeroJoinDlg);
    Application.CreateForm(AoWResultsWin.TResultsWin, AoWResultsWin.ResultsWin);
    Application.CreateForm(AoWSyncDlg.TSynchronizeDlg, AoWSyncDlg.SynchronizeDlg);
    Application.CreateForm(AoWCityScreen.TCityScreen, AoWCityScreen.CityScreen);
    Application.CreateForm(AoWProdScreen.TProductionScreen, AoWProdScreen.ProductionScreen);
    Application.CreateForm(AoWRealm.TRealmWin, AoWRealm.RealmWin);
    Application.CreateForm(AoWCampaignTransferDlg.TCampaignTransferDlg, AoWCampaignTransferDlg.CampaignTransferDlg);
    Application.CreateForm(AoWTitleScene.TTitleScene, AoWTitleScene.TitleScene);
    Application.CreateForm(AoWIntroScene.TIntroScene, AoWIntroScene.IntroScene);
    Application.CreateForm(AoWSendEmailGameDlg.TSendEmailGameDlg, AoWSendEmailGameDlg.SendEmailGameDlg);
    Application.CreateForm(AoWEmailSettingsDlg.TEmailSettingsDlg, AoWEmailSettingsDlg.EmailSettingsDlg);
    Application.CreateForm(AoWPOP3Dlg.TPOP3Dlg, AoWPOP3Dlg.POP3Dlg);
    Application.CreateForm(AoWSMTPDlg.TSMTPDlg, AoWSMTPDlg.SMTPDlg);
    Application.CreateForm(aowHelpWin.THelpWindow, aowHelpWin.HelpWindow);
    Application.CreateForm(AoWCampaignJoin.TCampaignJoinDlg, AoWCampaignJoin.CampaignJoinDlg);
    Application.CreateForm(AoWItemsFoundDlg.TItemsFoundDlg, AoWItemsFoundDlg.ItemsFoundDlg);
    Application.CreateForm(AoWGamePlayDlg.TGamePlayDlg, AoWGamePlayDlg.GamePlayDialog);
    Application.CreateForm(AoWPasswordDlg.TPasswordDlg, AoWPasswordDlg.PasswordDlg);
    Application.CreateForm(AoWInfoBanner.TInfoBanner, AoWInfoBanner.InfoBanner);
    Application.CreateForm(AoWMessageDlg.TMessageDlg, AoWMessageDlg.MessageDlg);
    Application.CreateForm(AoWTutorialWin.TTutorialWindow, AoWTutorialWin.TutorialWindow);
    Application.CreateForm(AoWCampaignSettings.TCampaignSettingsDlg, AoWCampaignSettings.CampaignSettingsDlg);
    Application.CreateForm(AoWUnit.TMainForm, AoWUnit.MainForm);
    Application.Run;
  end;
  if InstanceMapping <> 0 then CloseHandle(InstanceMapping);
end.
