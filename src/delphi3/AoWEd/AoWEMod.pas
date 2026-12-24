unit AoWEMod;

{ AoWEd.exe engine-module initialization and editor registration.
  The registration helpers are the original 15-byte routines called at $41FE38/$41FEFC. }

interface
uses
  Classes,
  Forms, Engine;

type
  TAoWEngineModule = class;


  { TAoWEngineModule (instance size 68, VMT 0041FDB4) }
  TAoWEngineModule = class(TDataModule)
  public
    procedure RegisterResourceEditors(AEngine: TEngine);
    procedure RegisterMapEditors(AEngine: TEngine);
    published procedure AoWEngineModuleCreate(Sender: TObject); public
  end;


var
  AoWEngineModule: TAoWEngineModule;

implementation
uses
  AoWE, FontMod, AoWTCReg, RPad, RBridge, TerTSFrm, RHexagon, RRoad, RIsoHex, RAoWTer, UnitFlt, ROverlay, RCity, RProdP, RFire, RExploreS, RDungeon, RTerrain, RCTerrain, RILTer, RCILTer, RConstr, RMultiHx, RPlayerStructure, EUnitGFX, EUnitRes, ERaceRes,
  EHeroRes, EItemGFX, EFaceRes, EItemHS, ESign, Ecity, ETeleprt, RMapObj, EArmy, EGems, EDungeon, EExplorS, EItmExpS, EManaC, EWizardsTower, ESmokeC, EFire, EFarm, EConstr, EProdP, ETCUnitPos, EPoisonC, EChangeSong, EShowMessage, EPlaySample, ETutorialMessageEvent, EFlagMsgEvent;

procedure TAoWEngineModule.RegisterResourceEditors(AEngine: TEngine);
begin
  RegisterPadResourceEditor(AEngine);
  RegisterHexagonResourceEditor(AEngine);
  RegisterRoadResourceEditor(AEngine);
  RegisterBridgeResourceEditor(AEngine);
  RegisterIsometricHexagonResourceEditor(AEngine);
  RegisterILTerrainResourceEditor(AEngine);
  RegisterAoWTerrainResourceEditor(AEngine);
  RegisterMultiHexResourceEditor(AEngine);
  RegisterConstructionResourceEditor(AEngine);
  RegisterCityResourceEditor(AEngine);
  RegisterUnitGFXResourceEditor(AEngine);
  RegisterUnitResourceEditor(AEngine);
  RegisterRaceResourceEditor(AEngine);
  RegisterHeroResourceEditor(AEngine);
  RegisterItemGFXEditor(AEngine);
  RegisterFaceResourceEditor(AEngine);
  RegisterItemHSEditor(AEngine);
  RegisterProductionPlaceResourceEditor(AEngine);
  RegisterMapObjectResourceEditor(AEngine);
  RegisterFireResourceEditor(AEngine);
  RegisterExplorationSiteResourceEditor(AEngine);
  RegisterDungeonResourceEditor(AEngine);
  RegisterCombatTerrainResourceEditor(AEngine);
  RegisterCombatILTerrainResourceEditor(AEngine);
  RegisterUnitPositionEditor(AEngine);
  RegisterPlayerStructureResourceEditor(AEngine);
  RegisterOverlayObjectResourceEditor(AEngine);
end;

procedure TAoWEngineModule.RegisterMapEditors(AEngine: TEngine);
begin
  RegisterSignEditor(AEngine);
  RegisterCityEditor(AEngine);
  RegisterTeleportEditor(AEngine);
  RegisterPlayerConstructionEditor(AEngine);
  RegisterArmyHSEditor(AEngine);
  RegisterGemsEditor(AEngine);
  RegisterExplorationSiteEditor(AEngine);
  RegisterDungeonEditor(AEngine);
  RegisterItemExplorationSiteEditor(AEngine);
  RegisterFireEditor(AEngine);
  RegisterFarmEditor(AEngine);
  RegisterProductionPlaceEditor(AEngine);
  RegisterPoisonCloudEditor(AEngine);
  RegisterManaCrystalsEditor(AEngine);
  RegisterChangeSongEditor(AEngine);
  RegisterShowMessageEditor(AEngine);
  RegisterPlaySampleEditor(AEngine);
  RegisterWizardsTowerEditor(AEngine);
  RegisterTutorialMessageEventEditor(AEngine);
  RegisterFlagMessageEventEditor(AEngine);
  RegisterSmokeCloudEditor(AEngine);
end;

procedure TAoWEngineModule.AoWEngineModuleCreate(Sender: TObject);
begin
  AoWEngine.FCombatFont := FontModule.SmallFont;
  RegisterTacticalCombat(AoWEngine);
  RegisterResourceEditors(AoWEngine);
  RegisterMapEditors(AoWEngine);
end;

end.
