program AoWEd;

{$APPTYPE GUI}
{$R '..\..\res\AoWEd.res'}

{ Unit order from the original PACKAGEINFO; form order from the original startup code. }
uses
  Forms,
  AboutDialog,
  Windows,
  Dialogs,
  HSEdMod,
  AoWRegistrationDlg,
  RandomNode,
  NewMapDialog,
  GameSDlg,
  ItemLibF,
  SplashFrm,
  ScannerFlt,
  TextCtrlEd,
  MapSDlg,
  HSSetDlg,
  ValidateMapDlg,
  HeroLibF,
  FontMod,
  RPad,
  RBridge,
  RHexagon,
  RRoad,
  RIsoHex,
  RAoWTer,
  ROverlay,
  RCity,
  RProdP,
  RFire,
  RExploreS,
  RDungeon,
  RTerrain,
  RCTerrain,
  RILTer,
  RCILTer,
  RConstr,
  RMultiHx,
  RPlayerStructure,
  EUGFXGen,
  EUnitGFX,
  EUnitRes,
  ERaceRes,
  EAUnitRes,
  EHeroRes,
  EItemGFX,
  EFaceRes,
  ESign,
  Ecity,
  ETeleprt,
  RMapObj,
  FaceSel,
  EHero,
  EArmy,
  EGems,
  EDungeon,
  EExplorS,
  EItmExpS,
  EManaC,
  EWizardsTower,
  ESmokeC,
  EFire,
  EFarm,
  EConstr,
  EProdP,
  ETCUnitPos,
  EPoisonC,
  EChangeSong,
  EShowMessage,
  EMoveOnEvent,
  EPlaySample,
  EFlagEvent,
  EAoWMO,
  ETutorialMessageEvent,
  AoWEMod,
  UnitFlt,
  ItemFlt,
  ResEForm,
  AoWREFrm,
  ItemSel,
  SelAbDlg,
  EItem,
  EItemHS,
  AoWEdStr,
  PlInfFlt,
  TextEdDlg,
  PasswordDialog,
  AoWDlg,
  MDIForm,
  AoWMapEF,
  EFlagMsgEvent,
  TerTSFrm,
  Spin;




















var
  InstanceMapping: THandle;
  InstanceTAoWEngineModule: AoWEMod.TAoWEngineModule;
  InstanceTAboutDlg: AboutDialog.TAboutDlg;
  InstanceTMapValidationDlg: ValidateMapDlg.TMapValidationDlg;
  Splash: SplashFrm.TSplashForm;

function CanStartEditor: Boolean;
begin
  Result := True;
end;

begin
  InstanceMapping := CreateFileMapping(THandle(-1), nil, PAGE_READONLY, 0, 32, 'AOWED');
  try
    if (InstanceMapping <> 0) and (GetLastError = ERROR_ALREADY_EXISTS) then
      ShowMessage(AoWEdStr.AlreadyRunningRStr)
    else if CanStartEditor then begin
      Splash := SplashFrm.TSplashForm.Create(Application);
      Splash.Show;
      Splash.Update;
      Application.Initialize;
      Application.Title := 'Age of Wonders Editor';
      Application.CreateForm(HSEdMod.THSEditModule, HSEdMod.HSEditModule);
      Application.CreateForm(FontMod.TFontModule, FontMod.FontModule);
      Application.CreateForm(AoWEMod.TAoWEngineModule, InstanceTAoWEngineModule);
      Application.CreateForm(MDIForm.TMainForm, MDIForm.MainForm);
      Application.CreateForm(UnitFlt.TUnitFloater, UnitFlt.UnitFloater);
      Application.CreateForm(ItemFlt.TItemFloater, ItemFlt.ItemFloater);
      Application.CreateForm(PlInfFlt.TPlayerInfoFloater, PlInfFlt.PlayerInfoFloater);
      Application.CreateForm(ScannerFlt.TScannerFloater, ScannerFlt.ScannerFloater);
      Application.CreateForm(AboutDialog.TAboutDlg, InstanceTAboutDlg);
      Application.CreateForm(ValidateMapDlg.TMapValidationDlg, InstanceTMapValidationDlg);
      MDIForm.MainForm.Show;
      MDIForm.MainForm.Update;
      Splash.Hide;
      Splash.Free;
      Application.Run;
    end;
  finally
    if InstanceMapping <> 0 then CloseHandle(InstanceMapping);
  end;
end.
