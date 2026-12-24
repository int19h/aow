const
  ExplosionSFX: array[0..1] of string = ('SFX\ATTACK\STORM.WAV', 'SFX\ATTACK\EXPLOD1.WAV');
resourcestring AltarOfDeathRStr = 'Altar of Death'; AltarOfFireRStr = 'Altar of Fire';
  AltarOfIceRStr = 'Altar of Ice'; AltarOfLifeRStr = 'Altar of Life';
  AltarOfLightningRStr = 'Altar of Lightning'; AltarOfPestilenceRStr = 'Altar of Pestilence';
  ArmageddonRStr = 'Armageddon'; BuildersGuildRStr = 'Builders Guild';

  CaveRStr = 'Cave'; CryptRStr = 'Crypt';

  CityRStr = 'City'; ReflectingPoolRStr = 'Reflecting Pool';
  BloodShrineRStr = 'Blood Shrine'; WizardsTowerRStr = 'Wizards Tower';
  CropRStr = 'Crops'; DungeonRStr = 'Dungeon';
  FarmRStr = 'Farm'; PlayerRStr = 'Player';
  FrequentRStr = 'Frequent'; ExceptionalRStr = 'Exceptional';
  LeaderRStr = 'Leader'; SystemRStr = 'System';
  AirNodeRStr = 'Air Node'; EarthNodeRStr = 'Earth Node';
  FireNodeRStr = 'Fire Node'; DeathNodeRStr = 'Death Node';
  LifeNodeRStr = 'Life Node'; WaterNodeRStr = 'Water Node';
  GoldRStr = 'Gold'; ShipyardRStr = 'Shipyard';
  MerchantRStr = 'Merchant'; MineRStr = 'Mine';
  MonsterLairRStr = 'Monster Lair'; PoisonPlantRStr = 'Poison Plant';
  HolyGroundRStr = 'Holy Ground'; PyramidRStr = 'Pyramid';
  RuinRStr = 'Ruin'; CastleRuinRStr = 'Castle Ruin';
  SignRStr = 'Sign'; SpringOfLifeRStr = 'Spring of Life';
  TeleportRStr = 'Teleport'; TowerRStr = 'Tower';
  UnholyGroundRStr = 'Unholy Ground'; MagicSanctuaryRStr = 'Magic Sanctuary';
  ArenaRStr = 'Arena'; UniqueRStr = 'Unique';
  VeryRareRStr = 'Very Rare'; RareRStr = 'Rare';
  UncommonRStr = 'Uncommon'; CommonRStr = 'Common';
  HumanoidRStr = 'Humanoid'; CreatureRStr = 'Creature';
  MachineRStr = 'Machine'; HumanoidsRStr = 'Humanoids';
  CreaturesRStr = 'Creatures'; MachinesRStr = 'Machines';
  WaterRStr = 'Water'; GrassRStr = 'Grass';
  DesertRStr = 'Desert'; SnowRStr = 'Snow';
  SteppeRStr = 'Steppe'; WastelandRStr = 'Wasteland';
  IceRStr = 'Ice'; EarthRStr = 'Earth';
  RockRStr = 'Rock'; LavaRStr = 'Lava';
  DirtRStr = 'Dirt'; CoastRStr = 'Coast';
  BorderRStr = 'Border'; MountainRStr = 'Mountain';
  DenseVegetationRStr = 'Dense Vegetation'; HillRStr = 'Hill';
  VegetationRStr = 'Vegetation'; RoadRStr = 'Road';
  RoadsRStr = 'Roads'; BridgeRStr = 'Bridge';
  StructureRStr = 'Structure'; ReservedRStr = 'Reserved';
  ObstacleRStr = 'Obstacle'; RubbleRStr = 'Rubble';
  LightVegetationRStr = 'Light Vegetation'; SolidRStr = 'Solid';
  StormRStr = 'Storm'; DeadTreeRStr = 'Dead Tree';
  RocksRStr = 'Rocks'; BonesRStr = 'Bones';
  ToadstoolsRStr = 'Toadstools'; NoneRStr = 'None';
  StatusRStr = 'Status'; UsedRStr = 'Used';
  FreeRStr = 'Free'; NameRStr = 'Name';
  TitleRStr = 'Title'; LocalRStr = 'Single Computer';
  InternetLanRStr = 'Internet/Lan'; PlayByEmailRStr = 'Play by email';
  ObjectiveXRStr = 'Objective: %s'; PlayersOnMapXRStr = 'Players on map: %s';
  MaximumSphereLevelXRStr = 'Maximum sphere level: %s'; MaximumPlayerHeroesXRStr = 'Maximum player heroes: %s';
  GametypeXRStr = 'Game type: %s'; TurnModeXRStr = 'Turn mode: %s';
  AlliedVictoryXRStr = 'Allied victory: %s'; DoYouWantToSaveThisGameRStr = 'Do you want to save this game?';
  SaveGameToXRStr = 'Save game to %s?'; CannotCombineTransportersRStr = 'Cannot combine two transporters';
  CannotCombineArmiesRStr = 'Cannot combine armies'; LoadingGamePackRStr = 'Loading Game Pack';
  GamePackLoadedRStr = 'Game Pack Loaded'; LoadingUnitsRStr = 'Loading Units';
  LoadingItemsRStr = 'Loading Items'; LoadingHeroesRStr = 'Loading Heroes';
  LoadingMapDataRStr = 'Loading Map'; LoadingLevelRStr = 'Loading Level ';
  SavingLevelRStr = 'Saving Level '; InitializingLevelRStr = 'Initializing Level ';
  UpdatingTerrainLevelRStr = 'Updating Terrain Level '; ActivatingLevelRStr = 'Activating Level ';
  DestroyingLevelRStr = 'Destroying Level '; AoWAlreadyRunningRStr = 'Age Of Wonders is already running';
  MissingPlayerRStr = 'Missing player %d'; RaceXReachedGoldAmountRStr = '%s reached the gold amount for victory';
  RaceXHaveNoValidCaptureLocationRStr = '%s have no valid capture locations'; NotAllSpheresAssignedRStr = 'not all spheres assigned';
  NotPlacedOnMapRStr = 'not placed on map'; NotAllSkillPointsAssignedRStr = 'not all skill points assigned';
  MapValidationFailedRStr = 'Map validation failed!'; XLeaderRStr = '%s leader';
  ObjectiveValidationFailedRStr = 'Objective (%s) failed with message: %s'; MapSuccessfullyValidatedRStr = 'Map validated successfully';
  KillTheLeadersRStr = 'Kill enemy leaders'; DestroyAllEnemiesRStr = 'Destroy all enemies';
  AccumulateGoldRStr = 'Accumulate gold'; AccumulateManaRStr = 'Accumulate mana';
  ConquerLocationsRStr = 'Conquer locations'; EnterPasswordRStr = 'Enter password:';
  PasswordVerificationRStr = 'Password Verification'; PlayerNameExRStr = '%0:s of the %1:s';
  YourReignHasEndedRStr = 'your reign has ended!'; YouWhereVictoriousRStr = 'you were victorious!';
  XRazedRStr = '%s razed'; CityLootingRStr = '%s is being looted';
  PoisonPlantDamageRStr = 'Poison Plant Damage'; HolyGroundDamageRStr = 'Holy Ground Damage';
  UnholyGroundDamageRStr = 'Unholy Ground Damage'; PoisonCloudDamageRStr = 'Poison Cloud Damage';
  FireDamageRStr = 'Fire Damage'; FinishedTheirTurnRStr = 'finished their turn';
  CityBattleWonRStr = '%s captured'; CityBattleLostRStr = 'Battle of %s lost';
  CityBattleDrawnRStr = 'Battle of %s drawn'; MineBattleWonRStr = 'Mine captured';
  FarmBattleWonRStr = 'Farm captured'; PowerNodeBattleWonRStr = 'Power Node captured';
  PowerNodeRStr = 'Power Node'; StructureCapturedRStr = '%s captured';
  UserRStr = 'user'; SourceLibraryXRStr = 'Source Library: %s';
  IdleRStr = 'Idle'; ProducingRStr = 'Producing';
  MigratingRStr = 'Migrating'; BuildingWallsRStr = 'Building';
  RazedRStr = 'Razed'; LootingRStr = 'Looting';
  WarmodeRStr = 'Warmode'; CannotInflicDamageRStr = 'Cannot Inflict Damage';
  VictoryRStr = 'Victory'; DefeatRStr = 'Defeat';
  SuicidedRStr = 'Commited Suicide'; BattleWonRStr = 'Battle Won';
  BattleLostRStr = 'Battle Lost'; BattleDrawnRStr = 'Battle Drawn';
  GameOverDefeatEventLogRStr = '%s is defeated!'; GameOverVictoryEventLogRStr = '%s is victorious!';
  GoldFoundRStr = '%s gold pieces found'; ManaCrystalsFoundRStr = '%s mana crystals found';
  ManaCrystalsRStr = 'Mana Crystals'; BribeRStr = 'Bribe';
  AcceptRStr = 'Accept'; RejectRStr = 'Reject';
  DeclineRStr = 'Decline'; DiplomacyRStr = 'Diplomacy';
  AttackRStr = 'Attack'; CancelRStr = 'Cancel';
  FireRStr = 'Fire'; ColdRStr = 'Cold';
  LightningRStr = 'Lightning'; MagicRStr = 'Magic';
  PoisonRStr = 'Poison'; DeathRStr = 'Death';
  HolyRStr = 'Holy'; PhysicalRStr = 'Physical';
  WallRStr = 'Wall'; CosmosRStr = 'Cosmos';
  LifeRStr = 'Life'; AirRStr = 'Air';
  MeleeRStr = 'Melee'; TouchRStr = 'Touch';
  ShortRangeRStr = 'Short Range'; MediumRangeRStr = 'Medium Range';
  LongRangeRStr = 'Long Range'; WallBreachRStr = 'Wall Breach';
  CityTributeJoinRStr = 'The city council offers its allegiance for %s pieces of gold.'; CityFreeJoinRStr = 'The city council eagerly vows its loyalty and awaits your orders.';
  CityJoinHeaderRStr = 'A herald from %s:'; CityRebellionRStr = '%s rebelled';
  FromTheRStr = 'From the %s'; DurationDaysRStr = '(%s/%s days)';
  DurationCombatTurnRStr = '(%s/%s turns)'; DurationEntireCombatRStr = '(combat only)';
  EnhancementRStr = 'Enhancement'; HandicapRStr = 'Handicap';
  MovementRStr = 'Movement'; CombatRStr = 'Combat';
  EnchantmentRStr = 'Enchantment'; SecretRStr = 'Secret';
  DrinkRStr = 'Drink'; SearchRStr = 'Search';
  ExploredRStr = 'Explored'; UnexploredRStr = 'Unexplored';
  XExploredRStr = '%s explored'; LiberatePrisonersMessageRStr = 'Grateful to be rescued, the captives offer to join you. Do you accept?';
  LiberatePrisonerMessageRStr = 'In gratitude for rescue, the captive offers to join you. Do you accept?'; OnePrisonerLiberatedRStr = '1 prisoner liberated';
  XPrisonersLiberatedRStr = '%s prisoners liberated'; XLiberatedRStr = '%s liberated';
  AfterLiberationOneUnitJoinedTheForcesOfXRStr = 'After liberation 1 unit joined the forces of %s'; AfterLiberationXunitsJoinedTheForcesOfYRStr = 'After liberation %d units joined the forces of %s';
  AfterLiberationXJoinedTheForcesOfYRStr = 'After liberation %s joined the forces of %s'; PartyJoinHeaderRStr = 'The leader of the party steps forward:';
  DungeonPrisonersJoinHeaderRStr = 'A rescued prisoner steps forward:'; XUnitsJoinedRStr = '%s units joined';
  OneUnitJoinedRStr = '1 unit joined'; BribeUnitJoinRStr = 'For %s gold pieces, this one offers to join you.';
  BribeUnitsJoinRStr = 'For %s gold pieces, they offer to join you.'; RefugeJoinRStr = 'This one begs to join your cause.';
  RefugeesJoinRStr = 'This group wishes to join your forces.'; DesertUnitsNoUpkeepRStr = 'Without sufficient funds for support, these troops desert you.';
  DesertUnitsLowMoraleSplitRStr = 'Troubled and weary, these abandon your ranks.'; DesertUnitsLowMoraleRStr = 'No longer sharing your cause, these desert you.';
  DesertUnitNoUpkeepRStr = 'This one abandons you, refusing a voucher for pay.'; DesertUnitLowMoraleSplitRStr = 'Lacking faith, this one abandons your ranks';
  DesertUnitLowMoraleRStr = 'With no common cause, this one deserts you.'; GameOverDefeatMessageRStr = 'On day %0:s, the empire of the %1:s, led by %2:s was defeated.';
  GameOverVictoryMessageRStr = 'On day %0:s, the empire of the %1:s, led by %2:s was victorious.'; XUnitsDesertedRStr = '%s units deserted';
  OneUnitDesertedRStr = '1 unit deserted'; EnabledRStr = 'Enabled';
  DisabledRStr = 'Disabled'; NewDayRStr = 'Day %d dawns';
  DayRStr = 'Day'; ArmyRStr = 'Army';
  IndependentsRStr = 'Independents'; ItemsRStr = 'Items';
  PureGoodRStr = 'Pure Good'; GoodRStr = 'Good';
  PureNeutralRStr = 'Pure Neutral'; EvilRStr = 'Evil';
  PureEvilRStr = 'Pure Evil'; NeutralRStr = 'Neutral';
  HighRStr = 'High'; TerribleRStr = 'Terrible';
  PoorRStr = 'Poor'; OkayRStr = 'Okay';
  OKRStr = 'OK'; HostileRStr = 'Hostile';
  WaryRStr = 'Wary'; PoliteRStr = 'Polite';
  FriendlyRStr = 'Friendly'; HeadItemRStr = 'Head item';
  TorsoItemRStr = 'Torso item'; AttackItemRStr = 'Attack item';
  DefenseItemRStr = 'Defense item'; RingItemRStr = 'Ring item';
  UseItemRStr = 'Use item'; HeroUpgradeRStr = 'Hero upgrade';
  HeroRStr = 'Hero'; AbilitiesRStr = 'Abilities';
  HumanRStr = 'Human'; HumanPluralRStr = 'Humans';
  AzracRStr = 'Azrac'; AzracPluralRStr = 'Azracs';
  LizardRStr = 'Lizard'; LizardPluralRStr = 'Lizards';
  FrostlingRStr = 'Frostling'; FrostlingPluralRStr = 'Frostlings';
  ElfRStr = 'Elf'; ElfPluralRStr = 'Elves';
  HalflingRStr = 'Halfling'; HalflingPluralRStr = 'Halflings';
  DwarfRStr = 'Dwarf'; DwarfPluralRStr = 'Dwarves';
  HighmanRStr = 'Highman'; HighmanPluralRStr = 'Highmen';
  DarkElfRStr = 'DarkElf'; DarkElfPluralRStr = 'Dark Elves';
  OrcRStr = 'Orc'; OrcPluralRStr = 'Orcs';
  GoblinRStr = 'Goblin'; GoblinPluralRStr = 'Goblins';
  UndeadRStr = 'Undead'; UndeadPluralRStr = 'Undead(plural)';
  IndependentRStr = 'Independent'; CloseRStr = 'Close';
  DoneRStr = 'Done'; EnterRStr = 'Enter';
  UnitRStr = 'Unit'; LevelRStr = 'Level';
  PeaceRStr = 'Peace'; AllianceRStr = 'Alliance';
  WarRStr = 'War'; ItemsExploredRStr = '"From the %s","you recovered the following items:"';
  PrisonerLiberationRStr = 'Prisoner Liberation'; DungeonExploredRStr = 'Dungeon Explored';
  TheLeaderStepsForewardRStr = 'The leader of the party steps forward:'; RedDragonRStr = 'Red Dragon';
  FuryRStr = 'Fury'; SlugSlimeRStr = 'Slug Slime';
  DivineDraftRStr = 'Divine Draft'; WraithsDelightRStr = 'Wraith''s delight';
  ConquerTheMapRStr = 'Conquer the map'; ExecuteRStr = 'Execute';
  TargetRStr = 'Target'; WarningRStr = 'Warning';
  ConfirmRStr = 'Confirm'; UnitsDrownRStr = 'Units Drowned';
  UnitsBurnedRStr = 'Units Burned'; UnitsCrushedRStr = 'Units Crushed';
  InherentRStr = 'Inherent'; PartyJoinRStr = 'Party Join';
  DesertionRStr = 'Desertion'; TurnRStr = 'Turn';
  HotSeatRStr = 'Hot Seat'; NotEnoughManaRStr = 'Not enough mana.';
  NotEnoughGoldRStr = 'Not enough gold.'; MaxUpgradeLevelReachedRStr = 'Max. upgrade level reached.';
  MaxFortifyLevelReachedRStr = 'Max. fortify level reached.'; FireStormRStr = 'Fire Storm';
  DeathStormRStr = 'Death Storm'; DivineStormRStr = 'Divine Storm';
  IceStormRStr = 'Ice Storm'; LightningStormRStr = 'Lightning Storm';
  PestilenceStormRStr = 'Pestilence cloud'; PestilenceRStr = 'Pestilence';
  SelectTargetRStr = 'Select Target'; SelectUnitForDispelMagicRStr = 'Select unit for "Dispel Magic"';
  PlayerIsMovingRStr = '%s is moving'; IndependentsAreMovingRStr = 'Independents are moving';
  ItsYourTurnRStr = 'It''s your turn!'; YourTurnContinuesRStr = 'Your turn continues';
  LetTheGameBeginRStr = 'Let the game begin'; TheGameContinuesRStr = 'The game continues';
  MessageReceivedRStr = 'Message Received'; PatrolRStr = 'Patrol';
  GuardRStr = 'Guard'; GuardAreaRStr = 'Guard Area';
  ScoutRStr = 'Scout'; RefugeRStr = 'Refuge';
  RaidRStr = 'Raid'; AggressiveRStr = 'Aggressive';
  DefensiveRStr = 'Defensive'; FortifyRStr = 'Fortify';
  SuicidalRStr = 'Suicidal'; DefendRStr = 'Defend';
  PassiveRStr = 'Passive'; PineRStr = 'Pine';
  OakRStr = 'Oak'; WillowRStr = 'Willow';
  ToadRStr = 'Toad'; DeadPineRStr = 'Dead Pine';
  DeadOakRStr = 'Dead Oak'; DeadTrunkRStr = 'Dead Trunk';
  FlowerRStr = 'Flower'; TransportRStr = 'Transport';
  AutoRStr = 'Auto'; UnrulyRStr = 'Unruly';
  UnrestRStr = 'Unrest'; StableRStr = 'Stable';
  ContentRStr = 'Content'; CheerfulRStr = 'Cheerful';
  OppressedRStr = 'Oppressed'; SlaveryRStr = 'Enslaved';
  PanickedRStr = 'Panicked'; MoraleRStr = 'Morale';
  NormalRStr = 'Normal'; AggressorRStr = 'Aggressor';
  DefenderRStr = 'Defender'; ExpanderRStr = 'Expander';
  ScorcherRStr = 'Scorcher'; HuntRStr = 'Hunt';
  ExpandRStr = 'Expand'; ScorchRStr = 'Scorch';
  UndefinedRStr = 'Undefined'; AreMovingRStr = '%s are moving';
  RandomRStr = 'Random'; WoodenWallRStr = 'Wooden Wall';
  StoneWallRStr = 'Stone Wall'; CPUWarriorRStr = 'CPU Squire';
  CPUKnightRStr = 'CPU Knight'; CPULordRStr = 'CPU Lord';
  CPUKingRStr = 'CPU King'; CPUEmperorRStr = 'CPU Emperor';
  SavingGameRStr = 'saving: %s'; GameSavedRStr = '%s saved';
  CityMigratedToRStr = '%0:s migrated to %1:s'; CityLootedRStr = '%0:s looted (%1:s gold gained)';
  CityFortifiedRStr = '%s fortified'; ConcealAreaRStr = 'Conceal Area';
  BirdsViewRStr = 'Bird''s View'; FreezeWaterRStr = 'Freeze Water';
  FireBarrierRStr = 'Fire Barrier'; HolyGroundsRStr = 'Holy Woods';
  UnholyGroundsRStr = 'Evil Woods'; PoisonPlantsRStr = 'Poison Plants';
  EnchantWeaponRStr = 'Enchant Weapon'; LevelTerrainRStr = 'Level Terrain';
  RaiseTerrainRStr = 'Raise Terrain'; NotImplementedRStr = 'Not implemented';
  SpellRStr = 'Spell'; CannotCastSpellInUndergoundRStr = 'Cannot cast spell underground';
  XCastingReadyRStr = '%s ready'; CastingXInProgressRStr = 'Casting %s...';
  SummonMermaidRStr = 'Summon Mermaid'; SummonBlackSpiderRStr = 'Summon Black Spider';
  SummonFireSpriteRStr = 'Summon Fire Sprite'; SummonBoarRStr = 'Summon Boar';
  SummonFrogRStr = 'Summon Frog'; SummonGreatEagleRStr = 'Summon Great Eagle';
  SummonSyronRStr = 'Summon Syron'; SummonGoldDragonRStr = 'Summon Gold Dragon';
  SummonBlackDragonRStr = 'Summon Black Dragon'; SummonAirElementalRStr = 'Summon Air Elemental';
  SummonEarthElementalRStr = 'Summon Earth Elemental'; SummonFireElementalRStr = 'Summon Fire Elemental';
  SummonWaterElementalRStr = 'Summon Water Elemental'; SummonedRStr = 'Summoned';
  NoSummonLocationFoundRStr = 'No nearby summon location found'; BerserkRStr = 'Fury';
  FreeMovementRStr = 'Free Movement'; SurrenderYourEmpireRStr = 'Surrender your empire?';
  WarpPartyRStr = 'Warp Party'; TownGateRStr = 'Town Gate';
  CasterMustBeInsideCityRStr = 'Can only cast from inside city'; RejuvenateRStr = 'Rejuvenate';
  EnchantedRoadsRStr = 'Enchanted Roads'; HatredRStr = 'Hatred';
  HarmonyRStr = 'Tranquility'; ResurrectHeroRStr = 'Resurrect Hero';
  ResurrectedRStr = 'Resurrected'; XResurrectedRStr = '%s resurrected';
  NoHeroAnswersYourCallRStr = 'Nobody answers your call...'; NoJoinResurrectionRStr = 'I needed that... Goodbye.';
  NoJoinAnimateRStr = 'Who dares to call me! Do you really think I would serve you?!'; XAnimatedRStr = '%s animated';
  AnimateHeroRStr = 'Animate Hero'; AnimatedRStr = 'Animated';
  SpellWardRStr = 'Spell Ward'; LifeMasteryRStr = 'Life Mastery';
  DeathMasteryRStr = 'Death Mastery'; AirMasteryRStr = 'Air Mastery';
  EarthMasteryRStr = 'Earth Mastery'; WaterMasteryRStr = 'Water Mastery';
  FireMasteryRStr = 'Fire Mastery'; CannotDispelWhenSpellWardIsActiveRStr = 'Cannot dispel when Spell Ward is active';
  XIsAlreadyActiveRStr = '%s is already active'; XCastRStr = '%s cast';
  XDispelledRStr = '%s dispelled'; XRemovedRStr = '%s removed';
  DispelMagicFailedRStr = 'Dispel Magic failed'; XSuccessfullyDispelledRStr = '%s successfully dispelled';
  XSpellsSuccessfullyDispelledRStr = '%s spell(s) dispelled'; NotEnoughCastingPointsRStr = 'Not enough channeling points';
  CastingPointsRStr = 'Channeling Points'; CastingCostRStr = 'Casting Cost';
  UpkeepRStr = 'Upkeep'; DaysRStr = 'Days';
  TurnsRStr = 'Turns'; PowerLeakRStr = 'Power Leak';
  ResearchXspellRStr = 'Research %s Spell'; CastXSpellRStr = 'Cast %s Spell';
  XSpellsRStr = '%s Spells'; GlobalRStr = 'Global';
  FloodRStr = 'Flood'; RequiredManaRStr = 'Required Mana';
  CastingReadyRStr = 'Casting Ready'; CastingRStr = 'Casting';
  InstantRStr = 'Instant'; XTurnLeftRStr = '%s turn left';
  XTurnsLeftRStr = '%s turns left'; XTurnRStr = '%s turn';
  XTurnsRStr = '%s turns'; TurnsXRStr = 'Turns: %s';
  XDayLeftRStr = '%s day left'; XDaysLeftRStr = '%s days left';
  XDayRStr = '%s day'; XDaysRStr = '%s days';
  DisjunctionRStr = 'Disjunction'; NoGlobalOpponentEnchantmentsActiveRStr = 'No global opponent enchantments active';
  FountainOfLifeRStr = 'Fountain Of Life'; GoldRushRStr = 'Gold Rush';
  FixedRStr = 'Fixed'; SkillPointsRStr = 'Skill Points';
  NextRStr = 'Next'; FinishRStr = 'Finish';
  DesktopWindowRStr = 'Desktop Window'; FullScreenRStr = 'Full Screen';
  CurrentRStr = 'Current'; NotEnoughForcesRStr = 'Your forces aren''t sufficient';
  StructureRazedRStr = '%s razed'; StructureBuiltRStr = '%s built';
  StructureRebuiltRStr = '%s rebuilt'; RebuildXRStr = 'Rebuild %s';
  BuildXRStr = 'Build %s'; NoRazedStructureFoundRStr = 'No razed structure found';
  CannotBuildXInUndergroundRStr = 'Cannot build %s underground'; CannotBuildOnCurrentLocationRStr = 'Cannot build on current location';
  CanOnlyBuildNextToWaterRStr = 'Can only be built next to water'; AntiMagicShellRStr = 'Anti Magic Shell';
  BuildRoadsRStr = 'Build Roads'; ManaPoolRStr = 'Mana Pool';
  SelectConstructionPathRStr = 'Select road construction path';
  NotEnoughMovePointsRStr = 'Not enough move points';
  ConstructingRoadCostsXRStr = 'Constructing road will cost %s gold';
  RemedyRStr = 'Remedy';
  HealingWaterRStr = 'Healing Water';
  BlessedRStr = 'Blessed';
  WatcherRStr = 'Watcher';
  MapRStr = 'Map';
  AllSlotsAreInUseRStr = 'All slots are in use...';
  XResearchedRStr = '%s researched';
  WarmongerRStr = 'Warmonger';
  XRemovedOutOfManaRStr = '%s removed (out of mana)';
  CurrentlyResearchingRStr = 'Currently Researching';
  ResearchedRStr = 'Researched';
  ExplorationEnabledRStr = 'Exploration Enabled';
  ExplorationDisabledRStr = 'Exploration Disabled';
  FogEnabledRStr = 'Fog Enabled';
  FogDisabledRStr = 'Fog Disabled';
  SpellCheatEnabledRStr = 'All spells enabled';
  SpellCheatDisabledRStr = 'All spells disabled';
  FreeMovementEnabledRStr = 'Free movement enabled';
  FreeMovementDisabledRStr = 'Free movement disabled';
  ObserveEnabledRStr = 'Observe enabled';
  ObserveDisabledRStr = 'Observe disabled';
  SelectedSpheresRStr = 'Selected Spheres';
  ClickToBeginRStr = 'Click to begin';
  HiddenmovementPleaseWaitRStr = 'Hidden movement, please wait';
  SelectTargetLocationForXOnMapRStr = 'Select target location for %s on map.';
  SelectTargetCityForXOnMapRStr = 'Select target city for %s on map.';
  ThisInNotAnUseableItemRStr = 'This is not an usable item';
  XAlreadyResearchedRStr = '%s already researched';
  UseXRStr = 'Use %s';
  ResearchPointsRStr = 'Research Points';
  DebugSaveEnabledRStr = 'Debug save enabled';
  DebugSaveDisabledRStr = 'Debug save disabled';
  CosmeticSurgeryRStr = 'Cosmagic Surgery';
  CosmeticSurgeryOnXRStr = 'Cosmagic Surgery on %s';
  DeformFaceRStr = 'Cosmagic Surgery';
  UnknownRStr = 'Unknown';
  XAlreadyActiveRStr = '%s already active';
  XSelectedRStr = '%s selected';
  TornadoRStr = 'Tornado';
  DecayRStr = 'Decay';
  SolarBlastRStr = 'Solar Blast';
  SolarFlareRStr = 'Solar Flare';
  TurnUndeadRStr = 'Turn Undead';
  HighPrayerRStr = 'High Prayer';
  DeathRayRStr = 'Death Ray';
  TerrorRStr = 'Terror';
  MindDecayRStr = 'Mind Decay';
  ChainLightningRStr = 'Chain Lighting';
  SlowRStr = 'Slow';
  EntangleRStr = 'Entangle';
  TremorsRStr = 'Tremors';
  FlamingArrowRStr = 'Flaming Arrow';
  SwarmRStr = 'Swarm';
  GreatHailRStr = 'Great Hail';
  FireBallRStr = 'Fireball';
  DiseaseCloudRStr = 'Disease Cloud';
  IceShardsRStr = 'Ice Shards';
  FrostBeamsRStr = 'Frost Beam';
  VaporizeRStr = 'Vaporize';
  StoningRStr = 'Stoning';
  SacredWrathRStr = 'Sacred Wrath';
  OozeRStr = 'Ooze';
  BlessRStr = 'Bless';
  GeyserRStr = 'Geyser';
  WindsOfFuryRStr = 'Winds Of Fury';
  AnimateDeadRStr = 'Animate Dead';
  ShockwaveRStr = 'Shock Wave';
  SacrificialFlameRStr = 'Sacrificial Flame';
  RecallSpiritRStr = 'Recall Spirits';
  DesignerAndDirectorRStr = 'Designer & Director';
  AdditionalDesignRStr = 'Additional Design';
  LeadProgrammerRStr = 'Lead Programmer';
  ProgrammerRStr = 'Programmer';
  ArtistsRStr = 'Artists';
  ScenarioDesignersRStr = 'Scenario Designers';
  MusicRStr = 'Music';
  StoryAndEditingRStr = 'Story and Editing';
  GalaxySoundSystemRStr = 'Galaxy Sound System';
  SoundFXRStr = 'Sound FX';
  BizzRStr = 'Bizz';
  DevelopedByRStr = 'Developed by';
  AndRStr = 'And';
  PublishedByRStr = 'Published by';
  CanOnlyUpgradeHeroOnceRStr = 'Can only upgrade hero once';
  CanOnlyUpgradeOnTheDayALevelIsMadeRStr = 'Can only upgrade on the day a level is made';
  BurningRStr = 'Burning';
  SelectTargetPartyForXOnMapRStr = 'Select target party for %s on map';
  UnlimitedRStr = 'Unlimited';
  XIsOutOfSightRStr = '%s is out of sight';
  LevelXRStr = 'Level %s';
  XMadeALevelRStr = '%s made a level';
  XMadeYLevelsRStr = '%s made %d levels';
  SelectUnitForXRStr = 'Select unit for %s';
  NoUnitSelectedRStr = 'No unit selected';
  XOffersToJoinRStr = '%s offers to join!';
  XAlreadyJoinedRStr = '%s already joined';
  XDoesntWantToJoinAnymoreRStr = '%s doesn''t want to join anymore';
  XEmergedAtYAndOffersToJoinYouForZgpRStr = '%0:s emerged at %1:s and offers to join you for %d gold';
  XwasResurrectedAndOffersToJoinYouForZgpRStr = '%s was resurrected and offers to join you for %d gold';
  AUnitJoinedTheForcesofYRstr = 'A unit joined the forces of %s';
  XUnitsJoinedTheForcesofYRstr = '%d units joined the forces of %s';
  XJoinedRStr = '%s joined';
  XJoinedTheForcesOfYRstr = '%0:s joined the forces of %1:s';
  XOverthrownRStr = '%s overthrown';
  TheLeaderOfThePartyStepsForwardRStr = 'The leader of the party steps forward';
  UnavailableRStr = 'Unavailable';
  ForcedRStr = '(forced)';
  TakenRStr = '(taken)';
  ScenarioXRStr = 'Scenario: %s';
  XHostYRStr = '%0:s Host: %1:s';
  PlayerNameXRStr = 'Player name: %s';
  FileNameXRStr = 'File name: %s';
  OneMomentPleaseRStr = 'One moment please...';
  AWarRelationIsRequiredForXRStr = 'A state of WAR is required for %s';
  GoUpRStr = 'Go Up';
  GoDownRStr = 'Go Down';
  IncomeRStr = 'Income';
  IncomeXRStr = 'Income: %s';
  PowerXRStr = 'Power: %s';
  StatusXRStr = 'Status: %s';
  XGoldRStr = '%s gold';
  XPowerRStr = '%s power';
  OptionsRStr = 'Options';
  InfoRStr = 'Info';
  RaceRelationXRStr = 'Race Relation: %s';
  TerrainPenaltyXRStr = 'Terrain Penalty: %s';
  TerrainBonusXRStr = 'Terrain Bonus: %s';
  UpgradeLevelXRStr = 'Upgrade Level: %s';
  XCropFieldsRStr = '%s Crop Fields';
  BaseIncomeRStr = 'Base Income';
  OccupationForcesXRStr = 'Occupation Forces: %s';
  BasePowerRStr = 'Base Power';
  PowerRStr = 'Power';
  StrongRStr = 'Strong';
  AverageRStr = 'Average';
  WeakRStr = 'Weak';
  DefaultRStr = 'Default';
  CityTradeRStr = 'When producing merchandise, a city''s income increases by 25%.';
  CityUpgradeRStr = 'Upgrades the infrastructure of the town with the technology to buy more powerful units.';
  CityFortifyRStr = 'Improves town defenses. Ground based attackers must breach the wall to enter town. First level of fortification is a wooden pallisade, the second level is a stone wall.';
  CityLootRStr = 'Pillages the town, taking 1 turn per city hex, after which the town is turned to ruins. The amount of gold depends on the city size. Looting decreases your relation with the population''s race!';
  CityRazeRStr = 'Destroys the town instantly by burning it to the ground. Razing is faster as the loot option, but doens''t deliver any gold. Razing decreases your relation with the population''s race!';
  ProductionPlaceXRazeRStr = 'Destroys the %s instantly by burning it to the ground.';
  ActionAlreadyQueuedRStr = 'Action already queued';
  ProduceMerchandiseRStr = 'Produce Merchandise';
  ProducingMerchandiseRStr = 'Producing Merchandise';
  GeneratingXPowerRStr = 'Generating %s power';
  ProducingXIncomeRStr = 'Producing %s income';
  ChargingRStr = 'Charging';
  ReadyRStr = 'Ready';
  GeneratingExtraPowerRStr = 'Generating Extra Power';
  GenerateExtraPowerRStr = 'Generate Extra Power';
  ExtraPowerRStr = 'Extra Power';
  GenerateExtraPowerTextRStr = 'Increases the power generated by the node by 25%.';
  ProduceMerchandiseTextRStr = 'When producing merchandise the income is increased by 25%.';
  UpgradeRStr = 'Upgrade';
  UpgradingRStr = 'Upgrading';
  LootRStr = 'Loot';
  RazeRStr = 'Raze';
  FortifyingRStr = 'Fortifying';
  EmptyQueueRStr = '<empty>';
  ProduceXRStr = 'Produce %s';
  InstallXRStr = 'Install %s';
  SummonXRStr = 'Summon %s';
  ProducingXRStr = 'Producing %s';
  InstallingXRStr = 'Installing %s';
  SummoningXRStr = 'Summoning %s';
  InstallingRStr = 'Installing';
  DeleteRStr = 'Delete';
  ProduceRStr = 'Produce';
  InstallRStr = 'Install';
  XRelationPlusYRStr = '%s Relation +%d';
  XRelationMinusYRStr = '%s Relation %d';
  ChangeRStr = 'Change';
  ExitRStr = 'Exit';
  AlignmentXRStr = 'Alignment: %s';
  MigrateRStr = 'Migrate';
  QueueRStr = 'Queue';
  RaceXRStr = 'Race: %s';
  MoraleXRStr = 'Morale: %s';
  YouCannotChannelPowerFromThisNodeRStr = 'You cannot channel power from this node';
  XtimeYSphereRStr = '%0:sx %1:s sphere';
  TheXliesInRuinsRStr = 'The %s lies in ruins.';
  CityOfXRStr = 'city of %s';
  NotImplementedYetRStr = 'Not implemented yet...';
  CannotCastGlobalEnchantmentWhenSpellWardIsActiveRStr = 'Spell Ward locks all global enchantments';
  WaitingRStr = 'Waiting';
  ShowMessageEventRStr = 'Show Message Event';
  ChangeSongEventRStr = 'Change Song Event';
  PlaySampleEventRStr = 'Play Sample';
  RoundXRStr = 'Round: %s';
  WaterHexagonRStr = 'Water/Ice Hexagon';
  CannotBreachWallRStr = 'Cannot breach wall';
  CannotInflictDamageRStr = 'Cannot inflict damage';
  VersionXRStr = 'Version: %s';
  StatusWarmodeRStr = 'Status: Warmode';
  AoWEdRStr = 'AoWEd';
  SpellIsAlreadyResearchedRStr = 'Spell already researched';
  TheyTaughtYouTheSpellXRStr = 'They taught you the spell %s';
  TrainingCompletedRStr = 'Training completed';
  TotalCostXRStr = 'Total Cost: %s';
  XUnitsTrainedRStr = '%s units trained';
  OneUnitTrainedRStr = '1 unit trained';
  XAlreadyRemovedRStr = '%s already removed';
  ForXGoldRStr = 'For %s gold';
  CreateNewLibraryRStr = 'Create New Library';
  EnterLibraryNameRStr = 'Enter library name';
  XAlreadyExistsRStr = '%s already exists';
  spRStr = 'sp';
  PropertiesRStr = 'Properties';
  TransparentRStr = 'Transparent';
  CustomMapRStr = 'Custom map';
  CampaignMapRStr = 'Campaign map';
  VersusRStr = 'vs.';
  EnterNewPasswordRStr = 'Enter new password:';
  ReenterNewPasswordRStr = 'Confirm new password:';
  ChangePasswordRStr = 'Change Password';
  ConfirmPasswordRStr = 'Confirm Password';
  ConfirmationFailedRStr = 'Confirmation failed';
  InvalidPasswordRStr = 'Invalid password';
  PickupRStr = 'Pickup';
  ItemBagRStr = 'Item Bag';
  LeaderOfTheXRStr = 'Leader of the %s';
  ResearchSpellRStr = 'Research Spell';
  CastXRStr = 'Cast %s';
  ScenarioRStr = 'Scenario';
  CampaignRStr = 'Campaign';
  TutorialRStr = 'Tutorial';
  LoadGameRStr = 'Load Game';
  ExternalRStr = 'External';
  SplitOnEnterCaveWarningRStr = 'Entering the cave will split your party. Do you wish to continue?';
  RazeStructureWarningRStr = 'You''re about to raze this structure.';
  ErrorSavingXRStr = 'Error saving: %s';
  NoHeroAnsweredYourCallRStr = 'No hero answered your call';
  CallHeroRStr = 'Call Hero';
  VortexRStr = 'Vortex';
  VortexDamageRStr = 'Vortex Damage';
  FloatingRStr = 'Floating';
  TownQuakeRStr = 'Town Quake';
  TownQuakeDamageRStr = 'Town Quake Damage';
  HealingShowersRStr = 'Healing Showers';
  HeatWaveRStr = 'Heat Wave';
  AnarchyRStr = 'Anarchy';
  FlagMessageEventRStr = 'Flag Message Event';
  HelpRStr = 'Help';
  NoLimitRStr = 'No Limit';
  XMinutesRStr = '%s minutes';
  ClassicRStr = 'Classic';
  SimultaneousRStr = 'Simultaneous';
  NoTimerRStr = 'No Timer';
  SuggestWarWithYRStr = 'Suggest war with %s';
  SuggestSplitWithYRStr = 'Suggest split with %s';
  SendMessageRStr = 'Send Message';
  ThreatenToAttackRStr = 'Threaten to attack';
  MakeTributeRStr = 'Make tribute';
  NoContactRStr = 'No Contact';
  MessageFromXRStr = 'Message from %s';
  MessageSentRStr = 'Message sent';
  SendMessageAsXRStr = 'Send message as %s';
  ThreatRStr = 'Threat';
  DeclareWarSuggestionRStr = 'Declare war suggestion';
  SuggestAllianceBreakWithYRStr = 'Suggest alliance break with %s';
  BreakAllianceSuggestionRStr = 'Break alliance suggestion';
  BreakAllianceRStr = 'Break alliance';
  AllianceBrokenRStr = 'Alliance broken';
  XAcceptedRStr = '%s accepted';
  XRejectedRStr = '%s rejected';
  WarDeclaredRStr = 'War declared';
  DeclareWarRStr = 'Declare war';
  PeaceOfferRStr = 'Peace offer';
  OfferPeaceRStr = 'Offer peace';
  AllianceProposalRStr = 'Alliance proposal';
  ProposeAllianceRStr = 'Propose alliance';
  MadeAllianceRStr = 'Made alliance';
  TributeRStr = 'Tribute';
  AcceptAllianceRStr = 'Accept alliance';
  AllianceAcceptedRStr = 'Alliance accepted';
  YourAboutToExitAMultiPlayerGameRStr = 'You''re about to exit a multi-player game!';
  DoYouWishToContinueRStr = 'Do you wish to continue?';
  MessageRStr = 'Message';
  XIgnoredRStr = '%s ignored';
  NoGoldManaSpecifiedRStr = 'No gold/mana specified';
  NoWarDeclaredtoXRStr = 'Not at war with the %s';
  SaveRStr = 'Save';
  SaveEmailGameRStr = 'Save email game...';
  GameRestartedRStr = 'Game Restarted';
  CouldNotSaveXRStr = 'Could not save %s';
  GameSuccessfullySavedRStr = 'Game successfully saved';
  GameRestartEventLogXRStr = 'Game is restarted for unknown reason, contact %s for more information';
  RecipientXRStr = 'Recipient: %s';
  AoWEmailGameXRStr = 'AoW email game (%s)';
  SendingEmailGameRStr = 'Sending email game...';
  GameSuccessfullySentRStr = 'Game successfully sent';
  AgeOfWondersEmailGameRStr = 'Age of Wonders email game';
  NameXRStr = 'Name: %s';
  MapXRStr = 'Map: %s';
  TurnXRStr = 'Turn: %s';
  PlayersRStr = 'Players';
  XatYRStr = '%0:s at %1:s';
  PleaseSetupEmailSettingsFirstRStr = 'Please setup email settings first!';
  AttachmentDirectoryXRStr = 'Attachment directory: %s';
  MigratingToXRStr = 'Migrating to %s';
  MigrateToXRStr = 'Migrate to %s';
  NextPlayerXRStr = 'Next Player: %s';
  YouNeed2HumanPlayersToPlayAnEmailGameRStr = 'You need 2 human players to play an email game.';
  PleaseFillInAllSettingsRStr = 'Please fill in all settings.';
  ChooseRStr = 'Choose';
  AlwaysFastCombatRStr = 'Always fast combat';
  AlwaysTacticalCombatRStr = 'Always tactical combat';
  PasswordConfirmationRStr = 'Password confirmation';
  ReenterPasswordRStr = 'Confirm password:';
  PasswordFailedRStr = 'Password failed!';
  DoYouWantToTryAgainRStr = 'Do you want to try again?';
  DoYouWantToContinueRStr = 'Do you want to continue?';
  PBEMGameEndedRStr = 'This game''s turn has been ended. Restarting is only allowed for resend purposes.';
  PBEMRestartCheatRStr = 'This game isn''t the original game. Restarting it qualifies you as a cheater!';
  PleaseAssignAllSpheresRStr = 'Please assign all spheres!';
  Step1CustomizeLeaderRStr = 'Step 1: Customize Leader';
  Step2AssignSkillPointsRStr = 'Step 2: Assign Skill Points';
  Step3AssignSpheresRStr = 'Step 3: Assign Spheres';
  AssignXNewSpheresRStr = 'Assign %s new spheres!';
  ItemsFoundRStr = 'Items Found';
  OverlayObjectRStr = 'Overlay Object';
  CrusadeRStr = 'Crusade';
  SmokeCloudRStr = 'Cloud of Ashes';
  AnimateRuinsRStr = 'Animate Ruins';
  LowSytemResourcesRStr = 'Low System Resources! Age of Wonders requires at least 50MB of free virtual memory.  Please close down other programs, free up disk space, and/or reboot before trying to play the game again.';
  RandomNodeRStr = 'Random Node';
  TutorialMessageEventRStr = 'Tutorial Message Event';
  CitiesRStr = 'Cities';
  ArmiesRStr = 'Armies';
  MinesRStr = 'Mines';
  FarmsRStr = 'Farms';
  HighPrayerBlessingRStr = 'Blessed';
  DemoVersionMessageRStr = 'Sorry, this function isn''t available in the demo.';
  ResearchRStr = 'Research';
  ExternalIncomeRStr = 'External Income';
  PopulationRStr = 'Population';
  CoDevelopedByRStr = 'Co-developed by:';
  CoPublishedByRStr = 'XXXXXXXXXXXXXXXX'; { original text is unknown; shipped blanks it after linking. }
  NorthAmericaRStr = 'XXXXXXXXXXXXX'; { original text is unknown; shipped blanks it after linking. }
  EuropeRStr = 'Europe';
  OutOfSyncRStr = 'Out of sync!';
  TerminateGameSaveRStr = 'The game will be terminated, do you want to save?';
  ConnectionXTimeOutRStr = 'Connection to %s timed out!';
  ConnectionXLostRStr = 'Connection to %s lost!';
  ConnectionLostRStr = 'Connection Lost!';
  ResearchNewSpellRStr = 'Research new spell';
  CancelSpellResearchRStr = 'Cancels current spell research';
  CannotCastSpellInCombatRStr = 'Cannot cast spell in combat';
  InternetMailSuiteRStr = 'Internet Mail Suite';
  DarkGiftRStr = 'Dark Gift';
  XProducedAtYRStr = '%0:s produced at %1:s';
  XInstalledAtYRStr = '%0:s installed at %1:s';
  XUpgradedRStr = '%s upgraded';
  SkirmishRStr = 'Skirmish';
  LeadScenarioDesignerRStr = 'Lead Scenario Designer';
  SpecialThanksRStr = 'Special Thanks';
  QACoreRStr = 'QA Core';
  WriterRStr = 'Writer';
  TransportXUnitsRStr = 'Transport (%s units)';
  EasyRStr = 'Easy';
  HardRStr = 'Hard';
  ContinueRStr = 'Continue';
  ReplayRStr = 'Replay';
  RaisedMountainRStr = 'Raised Mountain';
  CrusaderRStr = 'Crusader';
  UpkeepXRStr = 'Upkeep: %d';
  CostXRStr = 'Cost: %d';
  EditorRStr = 'Editor';
  CustomizeLeaderRStr = 'Customize Leader';
  CouldntChangePasswordRStr = 'Couldn''t change password!';
  NotEnoughChannelingPointsRStr = 'Not enough channeling points';
  NeverRStr = 'Never';
  AlwaysRStr = 'Always';
  BetweenHumansRStr = 'Between Humans';
  XLeftTheGameRStr = '%s left the game!';
  BuildersGuildsRStr = 'Builder Guilds';
  XinYdaysRStr = '%s in %d day(s)';
  PleaseInsertTheAoWCDRStr = 'Please insert the Age of Wonders CD.';
  PleaseInsertTheAoWCDRetryRStr = 'Couldn''t find the Age of Wonders CD, do you want to retry?';
  IntroVoiceRStr = 'Intro Voice';
  WonRStr = 'Won';
  TurnLimitReachedRStr = 'Sorry, turn limit reached!';
  XatLocationYRStr = '%0:s at location %1:s';
  InvalidLocationSpecifiedRStr = 'invalid location specified';
  NonameRStr = 'Noname';
  NoNameSpecifiedRStr = 'no name specified';
  FileNotFoundRStr = 'File not found';
  AgeOfWondersRStr = 'Age of Wonders';
  XsGameRStr = '%s''s Game';
  DayXRStr = 'Day %d';
  SmallMapAbrRStr = 'S';
  MediumMapAbrRStr = 'M';
  LargeMapAbrRStr = 'L';
  ExtraLargeMapAbrRStr = 'XL';
  TCPIPRStr = 'TCP/IP';
  IPXRStr = 'IPX';
  ModemRStr = 'Modem';
  SerialRStr = 'Serial';
  GameTerminatedRStr = 'Game terminated';
  YouWereEjectedByTheHostRStr = 'You were ejected by the host.';
  LoadingXRStr = 'Loading: %s...';
  AllPlayersRStr = 'All players';
  ViewallTCRStr = 'View all TC';
  IncompatibleVersionRStr = 'Incompatible Version';
  VersionXYRequiredRStr = '(Version %0:s.%1:s required)';
  YouAreBeingAttackedRStr = 'You''re being attacked!';
  PleaseWaitTillItIsYourTurnRStr = 'Please, wait till it is your turn.';
  EntangleStrikeRStr = 'Entangle Strike';
  SelectAFileToLoadRStr = 'Select a File to Load...';
  OpenRStr = 'Open';
  SaveGameAsRStr = 'Save game as...';
  SelectAMapRStr = 'Select a Map...';
  SelectRStr = 'Select';
  DoYouWantToContinueExitingRStr = 'Do you want to continue exiting?';
  PartyOwnerXRStr = 'Party Owner: %s';
  EnhancementsRStr = 'Enhancements';
  RepeatRStr = 'Repeat';


type THashFit = record end;
  TAoWTerrainType = (ttWater, ttGrass, ttDesert, ttSnow, ttSteppe, ttWasteland, ttIce, ttEarth, ttRock, ttLaval, ttUndergroundWater, ttReserved, ttDirt, ttUndergroundIce, ttCost, ttBorder);  { ot=1 }
  TAoWTerrainTypes = set of TAoWTerrainType; { ot=3 }
  TPlayerBehavior = (pbNormal, pbAggressor, pbDefender, pbExpander, pbScorcher, pbRandom);  { ot=1 }
  TGroupBehavior = (gbNone, gbPatrol, gbGuard, gbGuardArea, gbScout, gbRefuge, gbRaid, gbAggressive, gbDefensive, gbFortify, gbSuicidal, gbPassive, gbUndefined, gbHunt, gbExpand, gbScorch, gbNormal, gbSkirmish, gbTransport);  { ot=1 }
  TStormType = (stNone, stFire, stDeath, stHoly, stIce, stLightning, stPestilence);  { ot=1 }
  { Storm damage summary (20 bytes): $0C friendly damage, $10 enemy damage. }
  THashFit_h4RURRVTZ = record end; TStormDamageInfo = record
    Player, IndependentRelation: Shortint; FriendlyRelations, EnemyRelations: set of 0..7; FriendlyValue, EnemyValue: Integer; { $00..08; 55790333..55790482 }
    FriendlyDamage: Integer;
    EnemyDamage: Integer;
  HashFit: THashFit_h4RURRVTZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  TPlayerType = (ptHuman, ptCPU1, ptCPU2, ptCPU3, ptIndependent, ptFree, ptCPU4, ptCPU5);  { ot=1 }
  TPlayerTypes = set of TPlayerType; { ot=1 }
  TGameOverStatus = (goNone, goWon, goLost);  { ot=1 }
  TGameType = (gtCustom, gtCampaign, gtTutorial);  { ot=1 }
  TGameStatus = (gsIdle, gsPlaying, gsTerminated);  { ot=1 }
  TGameResult = (grNone, grFailed, grSucceeded);  { ot=1 }
  TPlayerStatus = (psIdle, psPlaying, psTerminated);  { ot=1 }
  TUnitRank = (urNone, urSilver, urGold);  { ot=1 }
  TBehaviour = (btNormal, btLawful, btChaotic);  { ot=1 }
  TUnitType = (utHumanoid, utCreature, utMachine);  { ot=1 }
  TUnitTypes = set of TUnitType; { ot=1 }
  TUnitGender = (ugMale, ugFemale, ugNeutral);  { ot=1 }
  TMoveType = (mtWalking, mtFlying, mtSwimming, mtForestry, mtCaveCrawling, mtMountaineering, mtLavaCrossing, mtTunneling);  { ot=1 }
  TMoveTypes = set of TMoveType; { ot=1 }
  TCampaignDifficultyLevel = (cdlEasy, cdlNormal, cdlHard);  { ot=1 }
  TDamageType = (dtFire, dtCold, dtLightning, dtMagic, dtPoison, dtDeath, dtHoly, dtPhysical, dtWall, dtNone);  { ot=1 }
  TDamageTypes = set of TDamageType; { ot=3 }
  TVictoryCondition = (vcNone, vcCaptureLocations, vcAccumulateGold, vcAccumulateMana);  { ot=1 }
  TTurnOrderMode = (toFixed, toRandom, toChanging);  { ot=1 }
  TIndependentAIMode = (iaOff, iaPassive, iaNormal, iaAggressive);  { ot=1 }
  TItemType = (itHead, itTorso, itAttack, itDefense, itRing, itScroll, itUse);  { ot=1 }
  TItemTypes = set of TItemType; { ot=1 }
  TItemAvailability = (iaExceptional, iaRare, iaCommon, iaFrequent);  { ot=1 }
  THeroType = (htHero, htLeader, htHeroLeader, htMerchant);  { ot=1 }
  THeroTypes = set of THeroType; { ot=1 }
  TPlayMode = (pmNone, pmTurn, pmSimultaneous);  { ot=1 }
  TPlayerConnectionType = (pcLocal, pcNetwork, pcEmail);  { ot=1 }
  TMoveAction = (maNormal, maAttack, maNegotiate, maCombine);  { ot=1 }
  TBloodType = (btNone, btRed, btBlue, btGreen);  { ot=1 }
  TRaceTerrain = record Bonus, Penalty: TAoWTerrainTypes; end;
  THeroExperienceRec = record DailyExperience, Experience: Integer; end;

  TDefensePriority = (dpNone, dpLow, dpAverage, dpHigh);  { ot=1 }
  TAbilitySelectionType = (astUnit, astHeadItem, astTorsoItem, astAttackItem, astDefenseItem, astRingItem, astUseItem, astCustomizeLeader, astHeroUpgrade, astEditor);  { ot=1 }
  TAbilitySelectionTypes = set of TAbilitySelectionType; { ot=3 }
  TAbilityControlType = set of (acAction, acCombatAction); { ot=1 }
  TAbilityType = (atEnhancement, atHandicap, atMovement, atCombat, atEnchantment);  { ot=1 }
  TAlignment = (alPureGood, alGood, alPureNeutral, alNeutral, alEvil, alPureEvil, alNone);  { ot=1 }
  TAlignments = set of TAlignment; { ot=1 }
  TDiplomaticRelation = (drPeace, drWar, drAlliance, drUnknown);  { ot=1 }
  TDiplomaticRelations = set of TDiplomaticRelation; { ot=1 }
  TDiplomaticActionType = (daDeclareWar, daOfferPeace, daProposeAlliance, daSendMessage, daThreatenToAttack, daMakeTribute, daBreakAlliance, daSendMessageAsY, daBreakAllianceWithY, daDeclareWarToY);  { ot=1 }
  TDiplomaticActionReaction = (darNone, darAccept, darReject, darIgnore);  { ot=1 }
  TDamageRollType = (drtDefense, drtResistance);  { ot=1 }
  TUnitSize = (usSmall, usMedium, usLarge, usExtraLarge);  { ot=1 }
  TMorale = (mTerrible, mPoor, mOK, mGood, mHigh);  { ot=1 }
  TStatus = (sHostile, sWary, sNeutral, sPolite, sFriendly);  { ot=1 }

  TWallType = (wtNone, wtWood, wtStone);  { ot=1 }
  TWallSituation = (wsNone, wsSource, wsTarget);  { ot=1 }
  TExitGameMode = (egmLoad, egmReload, egmExit, egmTerminate);  { ot=1 }
  TCombatTargetType = set of (cttFriend, cttEnemy); { ot=1 }
  TTacticalCombatAvailability = (tcaNever, tcaBetweenHumans, tcaAlways);  { ot=1 }
  TCombatMode = (cmNone, cmMelee, cmTouch, cmShortRange, cmMediumRange, cmLongRange);  { ot=1 }
  TCombatModes = set of TCombatMode; { ot=1 }
  TCombatSideIndex = (csAttacker, csDefender, csNeutral);  { ot=1 }
  TWallCombatFeatures = set of (wcWallBreaching, wcWallPassing, wcParticipate); { ot=1 }
  TFogExplorationChanged = set of (feFog, feExploration); { ot=1 }
  TMagicSphere = (msCosmos, msLife, msDeath, msEarth, msAir, msFire, msWater, msSecret, msNone);  { ot=1 }
  TMagicSpheres = set of TMagicSphere; { ot=3 }
  TSpellType = (stCombat, stUnit, stGlobal);  { ot=1 }
  TSpellTypes = set of TSpellType; { ot=1 }
  TPartyStatus = (psUnruly, psUnrest, psStable, psContent, psCheerful);  { ot=1 }
  TAITargetMode = (tmAttack, tmRaid, tmRecruit, tmProduce, tmHunt, tmFortify, tmDefend, tmGuardArea, tmAttackArmies);  { ot=1 }
  TAITargetType = (attAttack, attNegotiate);  { ot=1 }
  TMovePointTable = array[0..15, -1..14] of Shortint; { $100; 557D7848 }
  TAITargetInfo = record Player, IndependentRelation: Shortint; Mode: TAITargetMode; Reserved03: Byte; Reserved04, Reserved08: Integer; end; { $0C; 557D779E }
const { in shipped DATA order; before the classes, as the import tables of other modules show (doc/unit-order.md) }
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
    (Bonus: [ttDirt]; Penalty: []), (Bonus: []; Penalty: []), (Bonus: [ttDirt]; Penalty: []), (Bonus: [ttWasteland]; Penalty: [ttGrass])); var MovePointTables: array[0..255] of TMovePointTable; { $558EA040 } const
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
resourcestring
  WalkingRStr = 'Walking';
  FlyingRStr = 'Flying';
  SwimmingRStr = 'Swimming';
  ForestryRStr = 'Forestry';
  CaveCrawlingRStr = 'Cave Crawling';
  MountaineeringRStr = 'Mountaineering';
  MagicImmunityRStr = 'Magic Immunity';
  FireImmunityRStr = 'Fire Immunity';
  ColdImmunityRStr = 'Cold Immunity';
  LightningImmunityRStr = 'Lightning Immunity';
  PoisonImmunityRStr = 'Poison Immunity';
  DeathImmunityRStr = 'Death Immunity';
  HolyImmunityRStr = 'Holy Immunity';
  PhysicalImmunityRStr = 'Physical Immunity';
  FireStrikeRStr = 'Fire Strike';
  ColdStrikeRStr = 'Cold Strike';
  LightningStrikeRStr = 'Lightning Strike';
  PoisonStrikeRStr = 'Poison Strike';
  DeathStrikeRStr = 'Death Strike';
  HolyStrikeRStr = 'Holy Strike';
  MagicStrikeRStr = 'Magic Strike';
  StrikeRStr = 'Strike';
  BardsSkillsRStr = 'Bard''s Skills';
  TrueVisionRStr = 'True Seeing';
  ArcheryRStr = 'Archery';
  SailingRStr = 'Sailing';
  TrailOfDarknessRStr = 'Trail Of Darkness';
  WebRStr = 'Web';
  DominateRStr = 'Dominate';
  HurlBoulderRStr = 'Hurl Boulder';
  HurlStonesRStr = 'Hurl Stones';
  SeduceRStr = 'Seduce';
  CharmRStr = 'Charm';
  FlameThrowingRStr = 'Flame Throwing';
  CallFlamesRStr = 'Call Flames';
  CallLightningRStr = 'Call Lightning';
  FreezeRStr = 'Freeze';
  WallClimbingRStr = 'Wall Climbing';
  NightVisionRStr = 'Night Vision';
  TunnelingRStr = 'Tunneling';
  IgnitionRStr = 'Ignition';
  HealingRStr = 'Healing';
  RegenerationRStr = 'Regeneration';
  PhaseRStr = 'Phase';
  CauseFearRStr = 'Cause Fear';
  HolyFearRStr = 'Holy Fear';
  PassWallRStr = 'Pass Wall';
  SeducedRStr = 'Seduced';
  PathOfFrostRStr = 'Path Of Frost';
  TurnedUndeadRStr = 'Turned Undead';
  InvisibilityRStr = 'Invisibility';
  SelfDestructRStr = 'Self Destruct';
  PoisonCloudRStr = 'Poison Cloud';
  MarksmanshipRStr = 'Marksmanship';
  InvokeDeathRStr = 'Invoke Death';
  ConcealmentRStr = 'Concealment';
  FireCannonRStr = 'Fire Cannon';
  FireMusketRStr = 'Fire Musket';
  LeadershipRStr = 'Leadership';
  DoomGazeRStr = 'Doom Gaze';
  HurlFireSkullRStr = 'Hurl Fire Skull';
  ShootJavelinRStr = 'Shoot Javelin';
  ShootBlackJavelinRStr = 'Shoot Black Javelin';
  LifeDrainRStr = 'Life Drain';
  PoisonDartsRStr = 'Poison Darts';
  VenomousSpitRStr = 'Venomous Spit';
  CurseRStr = 'Curse';
  DragonRStr = 'Dragon';
  VisionRStr = 'Vision';
  FearlessRStr = 'Fearless';
  PathOfDecayRStr = 'Path Of Decay';
  PathOfLifeRStr = 'Path Of Life';
  HolyChampionRStr = 'Holy Champion';
  UnholyChampionRStr = 'Unholy Champion';
  DeathProtectionRStr = 'Death Protection';
  FireProtectionRStr = 'Fire Protection';
  HolyProtectionRStr = 'Holy Protection';
  PoisonProtectionRStr = 'Poison Protection';
  LightningProtectionRStr = 'Lightning Protection';
  MagicProtectionRStr = 'Magic Protection';
  ColdProtectionRStr = 'Cold Protection';
  PhysicalProtectionRStr = 'Physical Protection';
  ManaRStr = 'Mana';
  SpellCastingRStr = 'Spell Casting';
  BlackBoltsRStr = 'Black Bolts';
  MagicBoltsRStr = 'Magic Bolts';
  FrostBoltsRStr = 'Frost Bolts';
  LightningBoltsRStr = 'Lightning Bolts';
  HolyBoltsRStr = 'Holy Bolts';
  FireBreathRStr = 'Fire Breath';
  ColdBreathRStr = 'Cold Breath';
  BlackBreathRStr = 'Black Breath';
  DivineBreathRStr = 'Divine Breath';
  GasBreathRStr = 'Gas Breath';
  CursedRStr = 'Cursed';
  EntangledRStr = 'Entangled';
  FrozenRStr = 'Frozen';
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
resourcestring LiquidFormRStr = 'Liquid Form';
  ConstructRStr = 'Construct';
  BloodlustRStr = 'Bloodlust';


type
  TworldFXType = (fxHatred, fxCrusade, fxWaterMastery, fxSpellWard, fxWMParticle, fxWMLParticle, fxHatredParticle, fxSWParticle, fxSWBeamParticle, fxEarthMastery, fxEMParticle, fxTranquility, fxTranqParticle);  { ot=1 }
  TWorldFXHS = class;
  { TWorldFXHS (instance size $28, VMT 55709CA8): $0C FFinished, $10 FFrame,
    $14 FX, $18 FY, $1C FLayer, $20 FPath, $24 FEffectType. }
  TWorldFXHS = class(TFixedVisibleHS)
  public
    FDone: Boolean; { $0C; 55779027 }
    { conflict: FFinished: Boolean; }
    F_WorldFXHS_0D: array[0..2] of Byte;
    FFrame: Integer; { $10 }
    FX: Integer; { $14; 557ED3B2 }
    FY: Integer; { $18; 557ED3BB }
    FLayer: Integer; { $1C; 557ED3C2 }
    FPath: TXYZList; { $20 }
    FEffectType: TworldFXType; { $24; 5577908E }
    F_WorldFXHS_25: array[0..2] of Byte;
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetShowPriority: Integer; override;
    procedure Show(XhpSurf: Integer; YhpSurf: Integer; const SurfaceDesc: GFXE.TSurfaceDesc); override;
    procedure Activate; override;
    procedure DeActivate; override;
    procedure NewFrame(Sender: TObject);
  private FHashFit_h8TQRWUVQ: THashFit; public property HashFit: THashFit read FHashFit_h8TQRWUVQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TBattleFieldInfoRequests = set of (bfrWallPassing, bfrReturnImmunityTypes, bfrIgnorePassiveIndependents, bfrEffectiveStrength, bfrIgnoreIndependents); { ot=1 }
  TBattleFieldRelations = set of 0..7;
  TDamageStrengths = array[TDamageType] of Integer; TDefenseRequirements = record case Integer of 0: (Reserved00: array[0..27] of Byte; Strength: Integer; Reserved20: array[0..7] of Byte); 1: (DamageStrengths: TDamageStrengths); end; { $28; 55771E58 }
  TAITargetData = record Priority: Integer; TargetType: TAITargetType; Cost: Integer; Reserved0C: array[0..11] of Byte; end; { $18; 557D77C1 }
  TPlayerStructureList = class;
  TArmyList = class;
  TUnitProduction = class;
  TUnitProductionList = class;
  TProductionItem = class;
  TProductionQueue = class;
  TProductionSettings = class;
  TProductionEventLog = class;
  TProductionTE = class;
  TProductionControl = class;
  TProductionControlList = class;
  TEnchantment = class;
  TEnchantmentList = class;
  TChangePlayerMagicTE = class;
  TPlayerMagicEventLog = class;
  TPowerSource = class;
  TExternalPowerSource = class;
  TPowerSourceList = class;
  TPlayerMagicControl = class;
  TGlobalEnchantment = class;
  TGlobalEnchantmentEventLog = class;
  TGlobalEnchantmentList = class;
  TChangeGlobalMagicTE = class;
  TGlobalMagicControl = class;
  TRace = class;
  TRaceList = class;
  TDiplomaticRelationList = class;
  TDiplomaticRelationHistoryItem = class;
  TDiplomaticRelationHistoryList = class;
  TPlayerDiplomaticRelations = class;
  TLeaderSetupControl = class;
  TTurnInfoItem = class;
  TTurnInfo = class;
  TPlayerStatistics = class;
  TIncomeSource = class;
  TIncomeSourceList = class;
  TPBEMPlayerSettings = class;
  TPlayer = class;
  TPlayerList = class;
  TAoWNewHSMapSettings = class;
  TAoWMapField = class;
  TAoWMapLevel = class;
  TSubMove = class;
  TSubMoveList = class;
  TMoveControlSettings = class;
  TMoveControl = class;
  TAoWTokenManager = class;
  TPlayerConnectionEventLog = class;
  TPlayerControl = class;
  TTextControlItem = class;
  TTextControl = class;
  TNewTurnEventLog = class;
  TTurnPlayerControl = class;
  TSendEmailGameEventLog = class;
  TPBEMPlayerControl = class;
  TSimultaniousPlayerControl = class;
  TMovepath = class;
  TMoveSettings = class;
  TMoveSettingsList = class;
  TMoveSelector = class;
  TSelectedArmy = class;
  TTargetSelectionControl = class;
  TAoWHSMapKeyboard = class;
  TAbstractAoWHSMapMouse = class;
  TAoWHSMapMouse = class;
  TAbstractAoWHSMap = class;
  TAbstractAoWCombatMap = class;
  TTutorialControl = class;
  TStartupSongList = class;
  TAoWHSMap = class;
  TUnitGFXResource = class;
  TUnitGFXResourceList = class;
  TAoWMapObjectEditor = class;
  TUnitShadowHS = class;
  TUnitHS = class;
  TAbilityData = class;
  TActivateAbilityInfo = class;
  TAbility = class;
  TCustomAbilityList = class;
  TAbilityList = class;
  TAbilityOwner = class;
  TAbilityTypeList = class;
  TAbilityControl = class;
  TItemGFX = class;
  TItemGFXList = class;
  TItemTE = class;
  TItem = class;
  TItemList = class;
  TItemLibrary = class;
  TItemLibraryManager = class;
  TItemControl = class;
  TItemHSList = class;
  TItemHS = class;
  TFaceResource = class;
  TFaceResourceList = class;
  TUnitControl = class;
  TAbstractUnit = class;
  TAbstractUnitResource = class;
  TUnitResource = class;
  TUnitResourceList = class;
  TUnit = class;
  TUnitList = class;
  TBattleFieldInfo = packed record
    Player, IndependentRelation: Shortint; Requests: TBattleFieldInfoRequests;
    DamageTypes: TDamageTypes; Reserved05: array[0..2] of Byte; Units: TUnitList; { $08; 5578C334 }
    FriendlyRelations, EnemyRelations: TBattleFieldRelations; { $0C, $0D }
    Reserved0E: array[0..1] of Byte;
    FriendlyStrength: Integer; { $10 }
    Strength: Integer; { $14 } Reserved18: Integer;
  end;
  TUnitUserList = class;
  TUnitIndexList = class;
  TUnitIndexListCollection = class;
  TUnitCategoryList = class;
  TUnitSelectionControl = class;
  TUnitSelector = class;
  TUnitSelectorAAI = class;
  THeroInventory = class;
  THeroItems = class;
  THeroUpgradeTE = class;
  THeroUpdateTE = class;
  THeroPowerSource = class;
  THeroUpgradeEventLog = class;
  TJoinEventLog = class;
  THeroJoinEventLog = class;
  THeroEmergeEventLog = class;
  THero = class;
  TLeader = class;
  THeroList = class;
  THeroControl = class;
  THeroLibrary = class;
  THeroLibraryManager = class;
  THeroResource = class;
  THeroResourceList = class;
  TAdjustableUnit = class;
  TWallUnit = class;
  TArmyID = class;
  TArmy = class;
  TArmyView = class;
  TArmyHS = class;
  TArmyHSList = class;
  TArmyEventLog = class;
  TArmyInfoEventLog = class;
  TRaceResource = class;
  TRaceResourceList = class;
  TStructureShadow = class;
  TStructure = class;
  TStructureControl = class;
  TStructureResource = class;
  TRazeStructureEventLog = class;
  TPlayerStructureIncomeSource = class;
  TPlayerStructurePowerSource = class;
  TPlayerStructure = class;
  TPlayerStructureResource = class;
  TStructureTE = class;
  TFrozenWaterHS = class;
  TPadControl = class;
  TFlagControl = class;
  TAoWHSSet = class;
  TEmailGame = class;
  TEmailGameList = class;
  TEmailGameControl = class;
  TRestartGameEventLog = class;
  TSMTPEventLog = class;
  TFire = class;
  TFireResource = class;
  TFireControl = class;
  TCombatPredictorUnit = class;
  TCombatPredictorUnitList = class;
  TCombatPredictorSide = class;
  TCombatPredictor = class;
  TCombatObject = class;
  TCombatUnit = class;
  TCombatWall = class;
  TCombatSide = class;
  TFastCombatCommand = class;
  TFastCombatCommandList = class;
  TCombatViewer = class;
  TCombatAction = class;
  TSingleTargetCA = class;
  TDamageCA = class;
  TDamageEffectCA = class;
  TUpdateHeaderCA = class;
  TNewCombatTurnCA = class;
  TNewCombatRoundCA = class;
  TCombatObjectTurnDoneCA = class;
  TMoveWallCA = class;
  TFleeCA = class;
  TCombatActionList = class;
  TCombatParty = class;
  TCombatPartyList = class;
  TCombatPlayer = class;
  TCombatPlayerList = class;
  TCombatData = class;
  TCombatLogbook = class;
  TCombat = class;
  TCombatEventLog = class;
  TCombatTypeRequestEventLog = class;
  TAIPlayerAction = class;
  TAIPlayerActionList = class;
  TAIPlayerActionManager = class;
  TAIGroupList = class;
  TAIPlayerControl = class;
  TAIExecuter = class;
  TAIMoveControlSettings = class;
  TAIMoveControl = class;
  TMoveTarget = class;
  TMoveTargetList = class;
  TAIMoveTargetSelector = class;
  TAIMoveExecuterUnit = class;
  TAIMoveExecuterUnitList = class;
  TAIMoveExecuterArmy = class;
  TAIMoveExecuterArmyList = class;
  TAIMoveExecuterMove = class;
  TAIMoveExecuterMoveQueue = class;
  TAIMoveExecuterControl = class;
  TDefaultMEC = class;
  TAdjacentArmy = class;
  TAdjacentArmyList = class;
  TAdjacentMEC = class;
  TTransportMEC = class;
  TAIMoveExecuter = class;
  TEndTurnAIPA = class;
  TInitializeAIPA = class;
  TGroupControlAIPA = class;
  TGroupControlLoopAIPA = class;
  TAIBudget = class;
  TAISavingsBudget = class;
  TAITransporterBudget = class;
  TAIBudgetList = class;
  TAIBudgetManager = class;
  TBudgetManagerAIPA = class;
  TAutoProduceAIPA = class;
  TProcessEventlogAIPA = class;
  TStructureAIPA = class;
  TStructurePhase1AIPA = class;
  TStructurePhase2AIPA = class;
  TAIGroupProduction = class;
  TAIGroupProductionList = class;
  TAIGroup = class;
  TAIGroupManager = class;
  TAIGroupControlTarget = class;
  TAIGroupControlTargetList = class;
  TAIRecruitmentGroup = class;
  TAIRecruitmentGroupList = class;
  TAIGroupProductionLocation = class;
  TAIGroupProductionLocationList = class;
  TAIGroupControlPlugin = class;
  TAIGroupControl = class;
  TAIGroupTargetFinder = class;
  TGroupDefenseSelector = class;
  TAIGroupDefenseControl = class;
  TAIRecruitmentGroupFinder = class;
  TAIGroupRecruitControl = class;
  TAIGroupCooperationControl = class;
  TAIProductionLocationFinder = class;
  TAIGroupUnitProduction = class;
  TAIGroupUnitProductionList = class;
  TAIGroupProductionControl = class;
  TAIGroupTargetPrioritySettings = class;
  TAIGroupTargetSelector = class;
  THuntAG = class;
  THuntAGC = class;
  TGroupControl = class;
  TGuardGC = class;
  TPassiveGC = class;
  TGuardAreaGC = class;
  TSuicidalGC = class;
  TPatrolGC = class;
  TScoutGC = class;
  TRefugeGC = class;
  TEndTurnTE = class;
  TChangePlayerSettingsTE = class;
  TMoveTE = class;
  TMultiMoveTE = class;
  TMoveArmyTE = class;
  TArmyDefaultMoveTE = class;
  TArmyNegotiateMoveTE = class;
  TArmyCombineMoveTE = class;
  TArmyCombatMoveTE = class;
  TCombatRestoreHotseatEventLog = class;
  TNegotiateTE = class;
  TNegotiateRequestEventLog = class;
  TGameOverTE = class;
  TSaveGameTE = class;
  TCheatTE = class;
  TDisbandUnitTE = class;
  TCombatFlowControlTE = class;
  TTerminatePlayerTE = class;
  TFastCombatUnit = class;
  TFastCombatParty = class;
  TCombatObjectList = class;
  TFastCombat = class;
  TAbilityPlugIn = class;
  TAdjustableAbility = class;
  TEnhancementAbility = class;
  TDurationAbilityData = class;
  TDurationAbility = class;
  TMultiLevelAbilityData = class;
  TMultiLevelAbility = class;
  TTransportAbility = class;
  TStrikeCA = class;
  TMeleeRound = class;
  TStrikeEnhancementAbility = class;
  TStrikeAbility = class;
  TRangedAttackCA = class;
  TRangedAttackAbility = class;
  TBoltsAbility = class;
  TBreathAbility = class;
  TFlameThrowingAbility = class;
  TTouchAbility = class;
  TPossessCA = class;
  TPossessAbility = class;
  TPossessedAbilityData = class;
  TPossessedAbility = class;
  TWebCA = class;
  TWebAbility = class;
  TEntangleCA = class;
  TEntangleAbility = class;
  TInvokeDeathCA = class;
  TInvokeDeathAbility = class;
  TTurnUndeadCA = class;
  TTurnUndeadAbility = class;
  TRoundAttackAbility = class;
  TCommandedAbilityData = class;
  TCommandedAbility = class;
  TCommandCA = class;
  TCommandAbilityData = class;
  TCommandAbility = class;
  TDominatedAbility = class;
  TDominateAbility = class;
  TCharmedAbility = class;
  TCharmAbility = class;
  TSeducedAbility = class;
  TSeduceAbility = class;
  TSelfDestructCA = class;
  TSelfDestructAbility = class;
  TWallCrushingAbility = class;
  THealingCA = class;
  THealingAbilityData = class;
  THealingTE = class;
  THealingUnitSelector = class;
  THealingAbility = class;
  TDispelMagicCA = class;
  TDispelMagicAbilityCA = class;
  TDispelMagicAbilityTE = class;
  TDispelMagicAbilityData = class;
  TDispelMagicAbilityUnitSelector = class;
  TDispelMagicAbility = class;
  TLeadershipAbilityData = class;
  TLeadershipAbility = class;
  TUnitEnchantment = class;
  TUnitEnchantmentAbilityData = class;
  TUnitEnchantmentAbility = class;
  TConstructionControl = class;
  TConstructionControlList = class;
  TConstructAbility = class;
  TCosmeticSurgeryEnchantment = class;
  TCosmeticSurgeryAbility = class;
  TSpellCastingAbility = class;
  TSpellCC = class;
  TSpell = class;
  TSpellControl = class;
  TSpellList = class;
  TSpellTE = class;
  TSpellCaster = class;
  TCombatSpellCaster = class;
  TSpellCastEventLog = class;
  TUnitSpellCaster = class;
  TUnitSpellTE = class;
  TUnitSpellCA = class;
  TUnitSpell = class;
  TResearchSpellAIPA = class;
  TAICastSpellAction = class;
  TAICastSpellActionList = class;
  TCastSpellAIPA = class;
  TAoWMapCampaignSettings = class;
  TAoWCampaignTransferSettings = class;
  TAoWCampaignScenario = class;
  TAoWCampaignScenarioList = class;
  TAoWCampaign = class;
  TDiplomaticAction = class;
  TDiplomaticActionList = class;
  TDiplomaticActionTE = class;
  TDiplomaticActionEventLog = class;
  TDiplomacyAIPA = class;
  TAoWDictionary = class;
  TAoWEngine = class;
  TAgeOfWondersEngine = class;
  TStructureConstructionControl = class;
  TConstructStructureTE = class;
  TExportTextStream = class;
  TTranslateTextStream = class;



































  { Construction and resource ability owner helpers are implementation-local. }
