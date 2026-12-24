{ Shared AoWE globals and interface typed constants in shipped BSS and DATA order. }
var
  AoWHSMap: TAoWHSMap; AoWHSSet: TAoWHSSet; AoWEngine: TAoWEngine;
  CombatDID, AIDID, TMPDID, MAGICDID: Integer;
const
  ExplosionSFX: array[0..1] of string = ('SFX\ATTACK\STORM.WAV', 'SFX\ATTACK\EXPLOD1.WAV');
  htAll: THeroTypes = [htHero..htMerchant];
  itAll: TItemTypes = [itHead..itRing, itUse];
  cmAll: TCombatModes = [cmMelee..cmLongRange];
  dtAll: TDamageTypes = [dtFire..dtNone];
  msAll: TMagicSpheres = [msCosmos..msSecret];
  astAll: TAbilitySelectionTypes = [astUnit..astEditor];
  alsPureGood: TAlignments = [alPureGood, alGood, alNone];
  alsGood: TAlignments = [alPureGood, alGood, alNeutral, alNone];
  alsNeutral: TAlignments = [alGood, alNeutral, alEvil, alNone];
  alsEvil: TAlignments = [alNeutral, alEvil, alPureEvil, alNone];
  alsPureEvil: TAlignments = [alEvil, alPureEvil, alNone];
  alsPureNeutral: TAlignments = [alNeutral, alNone];
  alsAll: TAlignments = [alPureGood, alGood, alNeutral, alEvil, alPureEvil, alNone];
  ItemAvailabilityRStr: array[TItemAvailability] of string = (ExceptionalRStr, RareRStr, CommonRStr, FrequentRStr); UnitTypeRStr: array[TUnitType] of string = (HumanoidRStr, CreatureRStr, MachineRStr); UnitTypePluralRStr: array[TUnitType] of string = (HumanoidsRStr, CreaturesRStr, MachinesRStr);
  TDamageTypeRStr: array[TDamageType] of string = (FireRStr, ColdRStr, LightningRStr, MagicRStr, PoisonRStr, DeathRStr, HolyRStr, PhysicalRStr, WallRStr, NoneRStr); TMoraleRStr: array[TMorale] of string = (TerribleRStr, PoorRStr, OkayRStr, GoodRStr, HighRStr);
  TStatusRStr: array[TStatus] of string = (HostileRStr, WaryRStr, NeutralRStr, PoliteRStr, FriendlyRStr); TAlignmentRStr: array[TAlignment] of string = (PureGoodRStr, GoodRStr, PureNeutralRStr, NeutralRStr, EvilRStr, PureEvilRStr, NoneRStr);
  TCombatModeRStr: array[TCombatMode] of string = (NoneRStr, MeleeRStr, TouchRStr, ShortRangeRStr, MediumRangeRStr, LongRangeRStr); TMagicSphereRStr: array[TMagicSphere] of string = (CosmosRStr, LifeRStr, DeathRStr, EarthRStr, AirRStr, FireRStr, WaterRStr, SecretRStr, NoneRStr);
  TPlayerBehaviorRStr: array[TPlayerBehavior] of string = (NormalRStr, AggressorRStr, DefenderRStr, ExpanderRStr, ScorcherRStr, RandomRStr); TGroupBehaviorStr: array[TGroupBehavior] of string = (NoneRStr, PatrolRStr, GuardRStr, GuardAreaRStr, ScoutRStr, RefugeRStr, RaidRStr, AggressiveRStr, DefensiveRStr, FortifyRStr, SuicidalRStr, PassiveRStr, UndefinedRStr, HuntRStr, ExpandRStr, ScorchRStr, NormalRStr, SkirmishRStr, TransportRStr);
  TPlayerTypeRStr: array[TPlayerType] of string = (HumanRStr, CPUWarriorRStr, CPUKnightRStr, CPULordRStr, IndependentRStr, FreeRStr, CPUKingRStr, CPUEmperorRStr); TSpellTypeRStr: array[TSpellType] of string = (CombatRStr, UnitRStr, GlobalRStr); TDiplomaticRelationRStr: array[TDiplomaticRelation] of string = (PeaceRStr, WarRStr, AllianceRStr, UnknownRStr);
  TCombatResolveModeRStr: array[TCombatResolveMode] of string = (ChooseRStr, AlwaysFastCombatRStr, AlwaysTacticalCombatRStr); TAbilitySelectionTypeRStr: array[TAbilitySelectionType] of string = (UnitRStr, HeadItemRStr, TorsoItemRStr, AttackItemRStr, DefenseItemRStr, RingItemRStr, UseItemRStr, CustomizeLeaderRStr, HeroUpgradeRStr, EditorRStr);
  TPlayModeRStr: array[TPlayMode] of string = (NoneRStr, ClassicRStr, SimultaneousRStr); TPlayerConnectionTypeRStr: array[TPlayerConnectionType] of string = (LocalRStr, InternetLanRStr, PlayByEmailRStr); TCampaignDifficultyLevelRStr: array[TCampaignDifficultyLevel] of string = (EasyRStr, NormalRStr, HardRStr);
  TTacticalCombatAvailabilityRStr: array[TTacticalCombatAvailability] of string = (NeverRStr, BetweenHumansRStr, AlwaysRStr); TVictoryConditionRStr: array[TVictoryCondition] of string = (NoneRStr, ConquerLocationsRStr, AccumulateGoldRStr, AccumulateManaRStr); TAbilityTypeRStr: array[TAbilityType] of string = (EnhancementRStr, HandicapRStr, MovementRStr, CombatRStr, EnchantmentRStr);
  TStormTypeRStr: array[TStormType] of string = (NoneRStr, FireStormRStr, DeathStormRStr, DivineStormRStr, IceStormRStr, LightningStormRStr, PestilenceStormRStr); TPartyStatusRStr: array[TPartyStatus] of string = (UnrulyRStr, UnrestRStr, StableRStr, ContentRStr, CheerfulRStr);
  RaceColors: array[0..12] of TColor = ($00E03430, $0066A4FF, $00AFCB2C, $00FEDA87, $0060EF41, $0015FDFD, $00A5C1E4, $00F7FFFD, $00B370BC, $005050E9, $004266BB, $00797898, $00A8A8A8);
  RaceNamesRStr: array[0..12] of string = (HumanRStr, AzracRStr, LizardRStr, FrostlingRStr, ElfRStr, HalflingRStr, DwarfRStr, HighmanRStr, DarkElfRStr, OrcRStr, GoblinRStr, UndeadRStr, IndependentRStr);
  RaceNamesPluralRStr: array[0..12] of string = (HumanPluralRStr, AzracPluralRStr, LizardPluralRStr, FrostlingPluralRStr, ElfPluralRStr, HalflingPluralRStr, DwarfPluralRStr, HighmanPluralRStr, DarkElfPluralRStr, OrcPluralRStr, GoblinPluralRStr, UndeadPluralRStr, IndependentsRStr);
  StormDamageType: array[TStormType] of TDamageType = (dtNone, dtFire, dtDeath, dtHoly, dtCold, dtLightning, dtPoison);
  Player2GroupBehaviorTable: array[pbNormal..pbScorcher, 0..9] of TGroupBehavior = (
    (gbNormal,gbNormal,gbNormal,gbNormal,gbNormal,gbNormal,gbNormal,gbNormal,gbNormal,gbNormal), (gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive,gbAggressive),
    (gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive,gbDefensive), (gbExpand,gbExpand,gbExpand,gbExpand,gbExpand,gbExpand,gbExpand,gbExpand,gbExpand,gbExpand),
    (gbScorch,gbScorch,gbScorch,gbScorch,gbScorch,gbScorch,gbScorch,gbScorch,gbScorch,gbScorch));
  IndependentGroupBehaviorTable: array[TIndependentAIMode, 0..9] of TGroupBehavior = (
    (gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive), (gbPatrol,gbScout,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive),
    (gbPatrol,gbPatrol,gbScout,gbScout,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive,gbPassive), (gbPatrol,gbPatrol,gbScout,gbScout,gbSuicidal,gbSuicidal,gbRaid,gbPassive,gbPassive,gbPassive));
  RaceTerrain: array[0..11] of TRaceTerrain = (
    (Bonus: []; Penalty: []), (Bonus: [ttDesert]; Penalty: [ttSnow, ttIce, ttUndergroundIce]), (Bonus: [ttWater]; Penalty: [ttDesert, ttWasteland]), (Bonus: [ttSnow, ttIce, ttUndergroundIce]; Penalty: [ttDesert]),
    (Bonus: [ttGrass]; Penalty: [ttWasteland]), (Bonus: [ttGrass]; Penalty: [ttWasteland]), (Bonus: [ttDirt]; Penalty: []), (Bonus: []; Penalty: []),
    (Bonus: [ttDirt]; Penalty: []), (Bonus: []; Penalty: []), (Bonus: [ttDirt]; Penalty: []), (Bonus: [ttWasteland]; Penalty: [ttGrass]));
  DefenseRankProgression: array[TUnitRank] of Shortint = (0, 1, 1); AttackRankProgression: array[TUnitRank] of Shortint = (0, 1, 1); DamageRankProgression: array[TUnitRank] of Shortint = (0, 0, 1);
  ResistanceRankProgression: array[TUnitRank] of Shortint = (0, 0, 1); HitsRankProgression: array[TUnitRank] of Shortint = (0, 1, 2);
  MoraleResistanceModifier: array[TMorale] of Shortint = (-2, -1, 0, 0, 0); MoraleDefenseModifier: array[TMorale] of Shortint = (-2, -1, 0, 0, 0);
  LeadershipAttackProgression: array[1..4] of Shortint = (1, 1, 2, 2); LeadershipDefenseProgression: array[1..4] of Shortint = (0, 1, 1, 2);
  DefaultRaceRelations: array[0..11, 0..11] of TStatus = (
    (sFriendly,sPolite,sPolite,sPolite,sNeutral,sNeutral,sNeutral,sPolite,sNeutral,sNeutral,sNeutral,sWary), (sPolite,sFriendly,sPolite,sNeutral,sNeutral,sNeutral,sNeutral,sWary,sNeutral,sNeutral,sNeutral,sWary), (sPolite,sPolite,sFriendly,sPolite,sNeutral,sNeutral,sNeutral,sWary,sNeutral,sNeutral,sNeutral,sWary),
    (sPolite,sNeutral,sPolite,sFriendly,sNeutral,sNeutral,sNeutral,sWary,sNeutral,sNeutral,sNeutral,sWary), (sNeutral,sNeutral,sNeutral,sNeutral,sFriendly,sFriendly,sPolite,sFriendly,sHostile,sHostile,sHostile,sHostile), (sNeutral,sNeutral,sNeutral,sNeutral,sFriendly,sFriendly,sFriendly,sPolite,sHostile,sHostile,sHostile,sHostile),
    (sNeutral,sNeutral,sNeutral,sNeutral,sPolite,sFriendly,sFriendly,sFriendly,sHostile,sHostile,sHostile,sHostile), (sPolite,sWary,sWary,sWary,sFriendly,sPolite,sFriendly,sFriendly,sHostile,sHostile,sHostile,sHostile), (sNeutral,sNeutral,sNeutral,sNeutral,sHostile,sHostile,sHostile,sHostile,sFriendly,sFriendly,sPolite,sPolite),
    (sNeutral,sNeutral,sNeutral,sNeutral,sHostile,sHostile,sHostile,sHostile,sFriendly,sFriendly,sFriendly,sPolite), (sNeutral,sNeutral,sNeutral,sNeutral,sHostile,sHostile,sHostile,sHostile,sPolite,sFriendly,sFriendly,sPolite), (sWary,sWary,sWary,sWary,sHostile,sHostile,sHostile,sHostile,sPolite,sPolite,sPolite,sFriendly));
  dAlignmentToStatusValue: array[TAlignment, TAlignment] of Shortint = ((100,90,30,40,10,0,50), (90,90,40,50,10,10,50), (30,40,70,50,40,30,50), (40,50,50,50,50,40,50), (10,10,40,50,90,90,50), (0,10,30,40,90,100,50), (50,50,50,50,50,50,50));
  HeroExperienceTable: array[0..5] of THeroExperienceRec = ((DailyExperience: 1; Experience: 15), (DailyExperience: 1; Experience: 15), (DailyExperience: 1; Experience: 20), (DailyExperience: 1; Experience: 20), (DailyExperience: 1; Experience: 25), (DailyExperience: 1; Experience: 25));
  CommandAbilityIDs: array[0..2] of Integer = (29, 28, 148);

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
