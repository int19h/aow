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
  EFlagMsgEvent;






















var
  InstanceMapping: THandle;

function CanStartEditor: Boolean;
begin
  Result := True;
end;

begin
  InstanceMapping := CreateFileMapping(THandle(-1), nil, PAGE_READONLY, 0, 32, 'AOWED');
  if (InstanceMapping = 0) or (GetLastError <> ERROR_ALREADY_EXISTS) then begin
    if CanStartEditor then begin
      SplashForm := SplashFrm.TSplashForm.Create(Application);
      SplashForm.Show;
      SplashForm.Update;
      Application.Initialize;
      Application.Title := 'AoWEd';
      Application.CreateForm(HSEdMod.THSEditModule, HSEdMod.HSEditModule);
      Application.CreateForm(FontMod.TFontModule, FontMod.FontModule);
      Application.CreateForm(AoWEMod.TAoWEngineModule, AoWEMod.AoWEngineModule);
      Application.CreateForm(MDIForm.TMainForm, MDIForm.MainForm);
      Application.CreateForm(UnitFlt.TUnitFloater, UnitFlt.UnitFloater);
      Application.CreateForm(ItemFlt.TItemFloater, ItemFlt.ItemFloater);
      Application.CreateForm(PlInfFlt.TPlayerInfoFloater, PlInfFlt.PlayerInfoFloater);
      Application.CreateForm(ScannerFlt.TScannerFloater, ScannerFlt.ScannerFloater);
      Application.CreateForm(AboutDialog.TAboutDlg, AboutDialog.AboutDlg);
      Application.CreateForm(ValidateMapDlg.TMapValidationDlg, ValidateMapDlg.MapValidationDlg);
      MDIForm.MainForm.Show;
      MDIForm.MainForm.Update;
      SplashForm.Hide;
      SplashForm.Free;
      Application.Run;
    end;
  end else
    ShowMessage(AoWEdStr.AlreadyRunningStr);
  if InstanceMapping <> 0 then CloseHandle(InstanceMapping);
end.
