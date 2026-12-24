unit aowIntStr;

{ The game's own resource strings. The original's PACKAGEINFO names the unit second, as an
  implicit unit (flag $10: no  its 43 ResStringRecs
  (004033F4..00403544, IDs 65520..65535, 65504..65519, 65488..65498, in this order) sit right
  before the unit's finalization and initialization at 0040354C/0040357C, with no other code.
  Other units reach them through pointer cells, the code Delphi 3 emits for a resource string
  of another unit. }

interface

resourcestring
  TurnLimitRStr = 'Turn Limit: %s';
  LoadingRStr = 'Loading';
  BackgroundRStr = 'Background';
  CampaignRStr = 'Campaign';
  SurfaceRStr = 'Surface';
  CavernsRStr = 'Caverns';
  DepthsRStr = 'Depths';
  SurrenderRStr = 'Surrender your forces?';
  AbilitiesRStr = 'Abilities';
  InfoRStr = 'Info';
  NoneRStr = 'None';
  CreatureRStr = 'Creature';
  MachineRStr = 'Machine';
  UnitRStr = 'Unit';
  LeaderRStr = 'Leader';
  HeroRStr = 'Hero';
  NoHeroLeaderRStr = 'Hero has no Leader';
  LeaderSpheresRStr = 'Leaders magic spheres';
  ItemsRStr = 'Items';
  LevelRStr = 'Level';
  ExpRStr = 'Exp';
  DisbandRStr = 'Disband this unit?';
  ChooseFactionRStr = 'Choose a Faction';
  StormsRStr = 'The Cult of Storms';
  KeepersRStr = 'The Keepers';
  ShowInfoRStr = 'Show Info';
  HideInfoRStr = 'Hide Info';
  ScenInfoRStr = 'Scenario Info:';
  ViewSumRStr = 'View Summary';
  ConfirmRStr = 'Confirm';
  QuitCampaignRStr = 'Quit the Campaign?';
  DamageRStr = 'Damage';
  PartyActionRStr = 'Party Action:';
  PatrollingRStr = 'Patrolling';
  GuardingRStr = 'Guarding';
  ScoutingRStr = 'Scouting';
  RefugeRStr = 'Seeking Refuge';
  RaidingRStr = 'Raiding';
  HuntingRStr = 'Hunting';
  ProtectingRStr = 'Protecting';
  FortifiedRStr = 'Fortified';
  BerserkRStr = 'Berserk';
  WanderingRStr = 'Wandering';

implementation

end.
