{ P1 shared world globals; original addresses $558FA048 and $558FA040. }
var
  AoWEngine: TAoWEngine;
  AoWHSMap: TAoWHSMap;
  AoWHSSet: TAoWHSSet;  { $558FA044 }

const
  RaceColors: array[0..12] of TColor = ($00E03430, $0066A4FF, $00AFCB2C,
    $00FEDA87, $0060EF41, $0015FDFD, $00A5C1E4, $00F7FFFD, $00B370BC,
    $005050E9, $004266BB, $00797898, $00A8A8A8); { $558E8294 }
  dAlignmentToStatusValue: array[TAlignment, TAlignment] of Shortint = (
    (100,90,30,40,10,0,50), (90,90,40,50,10,10,50),
    (30,40,70,50,40,30,50), (40,50,50,50,50,40,50),
    (10,10,40,50,90,90,50), (0,10,30,40,90,100,50),
    (50,50,50,50,50,50,50)); { $558E8480 }
  dtAll: TDamageTypes = [dtFire..dtNone]; { $558E8044 } itAll: TItemTypes = [itHead..itUse]; { $558E803C; ItemExpS 557C2996 }
  ExplosionSFX: array[0..1] of string = ('SFX\ATTACK\STORM.WAV', 'SFX\ATTACK\EXPLOD1.WAV'); { $558E8030 }
  alsPureGood: TAlignments = [alPureGood, alGood, alNone]; { $558E8050 }
  alsGood: TAlignments = [alPureGood, alGood, alNeutral, alNone]; { $558E8054 }
  alsNeutral: TAlignments = [alGood, alNeutral, alEvil, alNone]; { $558E8058 }
  alsEvil: TAlignments = [alNeutral, alEvil, alPureEvil, alNone]; { $558E805C }
  alsPureNeutral: TAlignments = [alNeutral, alNone]; { $558E8064 }
  alsPureEvil: TAlignments = [alEvil, alPureEvil, alNone]; { $558E8060 }
  { Original alsAll at $558E8068 excludes alPureNeutral. }
  RaceTerrain: TRaceTerrainTable = (
    (Bonus: []; Penalty: []),
    (Bonus: [2]; Penalty: [3, 6, 13]),
    (Bonus: [0]; Penalty: [2, 5]),
    (Bonus: [3, 6, 13]; Penalty: [2]),
    (Bonus: [1]; Penalty: [5]),
    (Bonus: [1]; Penalty: [5]),
    (Bonus: [12]; Penalty: []),
    (Bonus: []; Penalty: []),
    (Bonus: [12]; Penalty: []),
    (Bonus: []; Penalty: []),
    (Bonus: [12]; Penalty: []),
    (Bonus: [5]; Penalty: [1])); { $558E8394 }
  alsAll: TAlignments = [alPureGood, alGood, alNeutral, alEvil, alPureEvil, alNone];
const
  ItemAvailabilityRStr: array[TItemAvailability] of string = (ExceptionalRStr, RareRStr, CommonRStr, FrequentRStr); UnitTypeRStr: array[TUnitType] of string = (HumanoidRStr, CreatureRStr, MachineRStr); UnitTypePluralRStr: array[TUnitType] of string = (HumanoidsRStr, CreaturesRStr, MachinesRStr); { export $558E806C; 55802A7F }
  TDamageTypeRStr: array[TDamageType] of string = (FireRStr, ColdRStr, LightningRStr, MagicRStr, PoisonRStr, DeathRStr, HolyRStr, PhysicalRStr, WallRStr, NoneRStr); TMoraleRStr: array[TMorale] of string = (TerribleRStr, PoorRStr, OkayRStr, GoodRStr, HighRStr); { AoW 00409284 / 004092EA }
  TStatusRStr: array[TStatus] of string = (HostileRStr, WaryRStr, NeutralRStr, PoliteRStr, FriendlyRStr); TAlignmentRStr: array[TAlignment] of string = (PureGoodRStr, GoodRStr, PureNeutralRStr, NeutralRStr, EvilRStr, PureEvilRStr, NoneRStr); { export $558E80E4; AoW 0043C43C }
  TCombatModeRStr: array[TCombatMode] of string = (NoneRStr, MeleeRStr, TouchRStr, ShortRangeRStr, MediumRangeRStr, LongRangeRStr); TMagicSphereRStr: array[TMagicSphere] of string = (CosmosRStr, LifeRStr, DeathRStr, EarthRStr, AirRStr, FireRStr, WaterRStr, SecretRStr, NoneRStr); { $558E8118; 0042F009 }
  TPlayerBehaviorRStr: array[TPlayerBehavior] of string = (NormalRStr, AggressorRStr, DefenderRStr, ExpanderRStr, ScorcherRStr, RandomRStr); TGroupBehaviorStr: array[TGroupBehavior] of string = (NoneRStr, PatrolRStr, GuardRStr, GuardAreaRStr, ScoutRStr, RefugeRStr, RaidRStr, AggressiveRStr, DefensiveRStr, FortifyRStr, SuicidalRStr, PassiveRStr, UndefinedRStr, HuntRStr, ExpandRStr, ScorchRStr, NormalRStr, SkirmishRStr, TransportRStr); { $558E813C; $558E8154; 5579389C }
  TPlayerTypeRStr: array[TPlayerType] of string = (HumanRStr, CPUWarriorRStr, CPUKnightRStr, CPULordRStr, IndependentRStr, FreeRStr, CPUKingRStr, CPUEmperorRStr); TSpellTypeRStr: array[TSpellType] of string = (CombatRStr, UnitRStr, GlobalRStr); TDiplomaticRelationRStr: array[TDiplomaticRelation] of string = (PeaceRStr, WarRStr, AllianceRStr, UnknownRStr); { $558E81A0; $558E81CC, AoWEd 0042307B/00423DFF }
  TCombatResolveModeRStr: array[TCombatResolveMode] of string = (ChooseRStr, AlwaysFastCombatRStr, AlwaysTacticalCombatRStr); TAbilitySelectionTypeRStr: array[TAbilitySelectionType] of string = (UnitRStr, HeadItemRStr, TorsoItemRStr, AttackItemRStr, DefenseItemRStr, RingItemRStr, UseItemRStr, CustomizeLeaderRStr, HeroUpgradeRStr, EditorRStr); { $558E81DC; AoW 00422576; AoWEd 0042C336 }
  TPlayModeRStr: array[TPlayMode] of string = (NoneRStr, ClassicRStr, SimultaneousRStr); TPlayerConnectionTypeRStr: array[TPlayerConnectionType] of string = (LocalRStr, InternetLanRStr, PlayByEmailRStr); TCampaignDifficultyLevelRStr: array[TCampaignDifficultyLevel] of string = (EasyRStr, NormalRStr, HardRStr); { AoW 0041B3CA / 0041B43B; 0041BCB4 }
  TTacticalCombatAvailabilityRStr: array[TTacticalCombatAvailability] of string = (NeverRStr, BetweenHumansRStr, AlwaysRStr); TVictoryConditionRStr: array[TVictoryCondition] of string = (NoneRStr, ConquerLocationsRStr, AccumulateGoldRStr, AccumulateManaRStr); TAbilityTypeRStr: array[TAbilityType] of string = (EnhancementRStr, HandicapRStr, MovementRStr, CombatRStr, EnchantmentRStr); { $558E8240 }
  TStormTypeRStr: array[TStormType] of string = (NoneRStr, FireStormRStr, DeathStormRStr, DivineStormRStr, IceStormRStr, LightningStormRStr, PestilenceStormRStr); TPartyStatusRStr: array[TPartyStatus] of string = (UnrulyRStr, UnrestRStr, StableRStr, ContentRStr, CheerfulRStr); { 0040667C }
  RaceNamesRStr: array[0..12] of string = (HumanRStr, AzracRStr, LizardRStr, FrostlingRStr, ElfRStr, HalflingRStr, DwarfRStr, HighmanRStr, DarkElfRStr, OrcRStr, GoblinRStr, UndeadRStr, IndependentRStr); { $558E82C8 }
  RaceNamesPluralRStr: array[0..12] of string = (HumanPluralRStr, AzracPluralRStr, LizardPluralRStr, FrostlingPluralRStr, ElfPluralRStr, HalflingPluralRStr, DwarfPluralRStr, HighmanPluralRStr, DarkElfPluralRStr, OrcPluralRStr, GoblinPluralRStr, UndeadPluralRStr, IndependentsRStr); { $558E82FC; ListDebugInfo ($55730868) reads its entries }
  { AIDID $558FA050 goes to TEngine.OutputDebugMessage. (P5) }
var
  astAll: TAbilitySelectionTypes = [astUnit..astEditor]; msAll: TMagicSpheres = [msCosmos..msSecret]; { AoWEd 0042A5A4 / 0042A5E1 }
  AIDID: Integer;


resourcestring PoisonedRStr = 'Poisoned';
  WebbedRStr = 'Webbed';
  VertigoRStr = 'Vertigo';
  NaturesBlessingRStr = 'Nature''s Blessing';
  ChargeRStr = 'Charge';

  DragonSlayingRStr = 'Dragon Slaying';
  ParryRStr = 'Parry';
  RoundAttackRStr = 'Round Attack';
  ExtraStrikeRStr = 'Extra Strike';
  FirstStrikeRStr = 'First Strike';
  WallCrushingRStr = 'Wall Crushing';
  LifeStealingRStr = 'Life Stealing';
  StunnedRStr = 'Stunned';
  BlackCurseRStr = 'Black Curse';
  DispelMagicRStr = 'Dispel Magic';
  UndergroundConcealmentRStr = 'Underground Concealment';
  SteppeConcealmentRStr = 'Steppe Concealment';
  GrassConcealmentRStr = 'Grass Concealment';
  SnowConcealmentRStr = 'Snow Concealment';
  DesertConcealmentRStr = 'Desert Concealment';
  WastelandConcealmentRStr = 'Wasteland Concealment';
  WaterConcealmentRStr = 'Water Concealment';

  CharmedRStr = 'Charmed';
  DominatedRStr = 'Dominated';
  PossessRStr = 'Possess';
  PossessedRStr = 'Possessed';
  HasteRStr = 'Haste';
  StoneSkinRStr = 'Stone Skin';
  EnchantedWeaponRStr = 'Enchanted Weapon';
  FireAuraRStr = 'Fire Halo';

  WaterWalkingRStr = 'Water Walking';
  WindWalkingRStr = 'Wind Walking';
