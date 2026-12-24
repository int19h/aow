unit aowIntStr;

{ The game's own resource strings. The original's PACKAGEINFO names the unit second, as an
  implicit unit (flag $10: no  its 43 ResStringRecs
  (004033F4..00403544, IDs 65520..65535, 65504..65519, 65488..65498, in this order) sit right
  before the unit's finalization and initialization at 0040354C/0040357C, with no other code.
  Other units reach them through pointer cells, the code Delphi 3 emits for a resource string
  of another unit. }

interface

resourcestring
  DayLimitXRStr = 'Turn Limit: %s';
  LoadingRStr = 'Loading';
  BackgroundRStr = 'Background';
  CampaignRStr = 'Campaign';
  SurfaceRStr = 'Surface';
  CavernsRStr = 'Caverns';
  DepthsRStr = 'Depths';
  QuitCombatRStr = 'Surrender your forces?';
  AbilitiesRStr = 'Abilities';
  InfoRStr = 'Info';
  NoneRStr = 'None';
  CreatureRStr = 'Creature';
  MachineRStr = 'Machine';
  UnitRStr = 'Unit';
  LeaderRStr = 'Leader';
  HeroRStr = 'Hero';
  NoLeaderRStr = 'Hero has no Leader';
  LeaderSpheresRStr = 'Leaders magic spheres';
  ItemsRStr = 'Items';
  LevelRStr = 'Level';
  ExpRStr = 'Exp';
  DisbandUnitRStr = 'Disband this unit?';
  ChooseFactionRStr = 'Choose a Faction';
  CultOfStormsRStr = 'The Cult of Storms';
  KeepersRStr = 'The Keepers';
  ShowInfoRStr = 'Show Info';
  HideInfoRStr = 'Hide Info';
  MapSettingsRStr = 'Scenario Info:';
  ViewSummaryRStr = 'View Summary';
  ConfirmRStr = 'Confirm';
  QuitCampaignRStr = 'Quit the Campaign?';
  DamageRStr = 'Damage';
  PartyActionRStr = 'Party Action:';
  PatrollingRStr = 'Patrolling';
  GuardingRStr = 'Guarding';
  ScoutingRStr = 'Scouting';
  SeekingRefugeRStr = 'Seeking Refuge';
  RaidingRStr = 'Raiding';
  HuntingRStr = 'Hunting';
  ProtectingRStr = 'Protecting';
  FortifiedRStr = 'Fortified';
  BerserkRStr = 'Berserk';
  WanderingRStr = 'Wandering';

implementation uses imm, Messages, ActiveX, SysUtils, CommCtrl, typinfo, consts, Classes, Graphics, winspool, printers, StdCtrls, commdlg, dlgs, ExtCtrls, Dialogs, Registry, dsgnintf, MMSystem, clipbrd, mask, Grids, GFXDiag, GFXE, IniFiles, HashTabU, Buttons, PerfDlg, FMemStr, zlib, Engine, Galaxy, GalSndS, EList, HSEngine, ILTer, NetworkE, AoWReg, IvCommon, IvParser, IvDemoD, IvStamp, IvDictio, IvAMulti, IvMLDFil, IvReader, IvMlRead, IvBinDic, Math, aowFX, Terrain, Hexagon, RndHex, EventLog, LicenseF, DisplayC, AoWComp, AOWInterfaceImgLib, AoWWinControl, AoWDialogForm, AOWWinManager, AoWBaseWin, AoWWinGeneric, AoWWindow, AOWToolTip, AoWControl, AoWVScroll, AoWTabPanel, AoWImage, AOWMenuBar, AOWMenu, AoWButton, AoWLabel, AoWEdit, TurnButton, MapCtrl, AoWPanel, AoWFrame, CombatHex, AoWCheckBox;

end.
