{ Interface declaration run owned by P2. }

function TranslateRStr(const S: string): string;
function HitRole(AttackDefense: Integer): Boolean;
function HitRoleProbability(AttackDefense: Integer): Single;
function DMmaxDCtoDV(Damage, AttackDefense, Maximum: Integer): Integer;
function DMDCtoDV(Damage, AttackDefense: Integer): Integer;
function ExecuteDamageRole(Damage, AttackDefense: Integer): Integer;
function DVtoDEV(SourceDV, TargetDV: Integer; Source, Target: TCombatObject): Integer;
function StatisticsToMaxDamage(Damage: Integer; DamageTypes, ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
function StatisticsToDV(Attack, Damage: Integer; DamageTypes: TDamageTypes; Defense, Resistance: Integer; ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
function StatisticsToLimitedDV(Attack, Damage: Integer; DamageTypes: TDamageTypes; Maximum, Defense, Resistance: Integer; ImmunityTypes, ProtectionTypes: TDamageTypes): Integer;
procedure DistributeCombatEvent(Logbook: TCombatLogbook; Execute: Boolean);
function CreateDamageCA(Source, Target: TCombatObject; Attack, Damage: Integer; DamageTypes: TDamageTypes): TDamageCA;

procedure RetrieveDefaultDiplomaticActionMessage(Source, Target, Other: Shortint; Action: TDiplomaticActionType; Reaction: TDiplomaticActionReaction; Text: TStrings);
procedure MaximizeMovePointTable(var Table: TMovePointTable; const Other: TMovePointTable);
{ Road construction and multi-army helpers are implementation-only. }

function CreateArmyMoveTE(Army: TArmyHS; Selection: Byte; Path: TMovepath; Action: TMoveAction; Mode: TArmyMoveMode): TMoveArmyTE;
function CreateArmyMoveXYLTE(Army: TArmyHS; Selection: Byte; X, Y, L: Shortint; Action: TMoveAction; Mode: TArmyMoveMode): TMoveArmyTE;
function MoveArmyEx(Army: TArmyHS; Selection: Byte; Path: TMovepath; Mode: TArmyMoveMode; Force: Boolean): Boolean;
function MoveArmy(Army: TArmyHS; Selection: Byte; Path: TMovepath): Boolean;
function MoveArmyXYL(Army: TArmyHS; Selection: Byte; X, Y, L: Shortint; Force: Boolean): Boolean;
function MoveArmyXYLEx(Player: Shortint; Army: TArmyHS; Selection: Byte; X, Y, L: Shortint; Action: TMoveAction; Force: Boolean): TMoveArmyTE;
function Format(const S: string; const Args: array of const): string;
{ conflict: function Format(const Fmt: string; const Args: array of const): string; }
function FmtTurnsStr(Turns: Integer): string;
function FmtTurnsLeftStr(Turns: Integer): string;
function FmtDaysStr(Days: Integer): string;
function FmtDaysLeftStr(Days: Integer): string;
function HitPointsToHitPcnt(A1, A2: Shortint): Integer;
procedure ShowHitPcnt(X, Y: Integer; const Surface: TSurfaceDesc; Percent: Integer);
procedure ShowDamageIcon(X, Y: Integer; const Surface: TSurfaceDesc; Damage: Integer; DamageType: TDamageType);
function ShowDamageEffects(DamageTypes: TDamageTypes; X, Y, Frame: Integer; const Surface: TSurfaceDesc): Boolean;
function DamageEffectsAnimationFrames(A1: TDamageTypes): Integer;
function StatusToStatusValue(Status: TStatus): Integer;
function StatusValueToStatus(Value: Integer): TStatus;
function MoraleToMoraleValue(Value: TMorale): Integer;
function MoraleValueToMorale(Value: Integer): TMorale; { AL result; 5575AD73. }
function dAlignmentsToStatus(A, B: TAlignments): TStatus;
function DamageTypesToDamageType(A1: TDamageTypes): TDamageType;
function dAlignmentToStatus(A, B: TAlignment): TStatus;
function AlsToInt(Alignments: TAlignments): Integer;
function IntToAls(Value: Integer): TAlignments;
function Land(Terrain: Shortint): Boolean;
function MoveTypesToInt(Types: TMoveTypes): Integer;
{ conflict: function MoveTypesToInt(MoveTypes: TMoveTypes): Integer; }
function IntToMoveTypes(Value: Integer): TMoveTypes;
function CombatRangeToCombatMode(A1: TCombatRange): TCombatMode;
function PlaceRandomUnits(X, Y, L: Integer; Player: Shortint; Units: TUnitIndexList; Level, Value: Integer; Types: TUnitTypes): Integer;
function FillWithRandomUnits(Indexes: TUnitIndexList; Units: TUnitList; Level, Value: Integer; Types: TUnitTypes): Integer;
function FillWithRandomUnitIndexes(Indexes, Units: TUnitIndexList; Level, Value: Integer; Types: TUnitTypes): Integer;
procedure TriggerStormDamage(Storm: TStormType; X, Y, L, InnerRadius, OuterRadius, Player: Shortint);
procedure RetrieveStormDamageInfo(Player: Shortint; Storm: TStormType; X, Y, L, InnerRadius, OuterRadius: Shortint; var Info: TStormDamageInfo);
function dAlignmentToDiplomaticRelation(A, B: TAlignment): TDiplomaticRelation;
function StatusToDiplomaticRelation(Status: TStatus): TDiplomaticRelation;
function GetCombatSide(Attacker, AttackerRelation, Defender, DefenderRelation, Player, Relation: Shortint): TCombatSideIndex;
function AlignmentToIR(Alignment: TAlignment): Shortint;
function IRtoAlignment(Relation: Shortint): TAlignment;
function DiplomaticRelation(Player, IndependentRelation, OtherPlayer, OtherIndependentRelation: Shortint): TDiplomaticRelation;
function ValidAttackRelation(Player, IndependentRelation, TargetPlayer, TargetRace: Shortint): Boolean;
{ conflict: function ValidAttackRelation(Player, IndependentRelation, TargetPlayer: Shortint; Mode: Boolean): Boolean; }
function GetUnitIndexAIPriority(UnitIndex: Integer; Player: Shortint; Relation: Shortint): Integer;
function UnitsToIndependentRelation(Units: TUnitList; DefaultRelation: Shortint): Shortint;
procedure DegreesRadToCo(A1: Integer; A2: Integer; var A3: Integer; var A4: Integer);
function Encode(Text: string; Mode: Byte): string;
procedure SetupBattleFieldInfo(var Info: TBattleFieldInfo; Player, Relation: Shortint; Requests: TBattleFieldInfoRequests; DamageTypes: TDamageTypes);
type TStrengthInfo_HashFit_h0KJSPZQP = array[TDamageType] of Integer; TStrengthInfo = TStrengthInfo_HashFit_h0KJSPZQP; { Name suffix fitted to the export hash: the original declaration is not known. } function StrengthInfoMax(const Strengths: TStrengthInfo): Integer;
function InvertDamageTypes(Types: TDamageTypes): TDamageTypes;
function ListMovementGaps(Map: THSMap; Path: TMovepath; const Table: TMovePointTable; Starts, Ends: TIntegerList): Integer;
function GetMovepathBattleFieldStrength(Player, IndependentRelation: Shortint; Movepath: TMovepath; TargetRange, Range, Step: Integer): Integer; { 5573A1E9..5573A209; 5575C224 }
function GetBattleFieldStrengthAdvantage(Location: TXYL; Player, Relation: Shortint; Units: TUnitList; FriendlyRadius, EnemyRadius: Integer; DamageTypes: TDamageTypes): Integer;
function IgnitionChance(MapField: TAoWMapField): Integer; { 55762E4D }
function CreateEnhancementAbility(ID: Integer; const Name: string; SelectionTypes: TAbilitySelectionTypes): TEnhancementAbility;
function MeleeDamageTypes(A1: TCombatObject): TDamageTypes;
function StrikeDV(A1, A2: TCombatObject): Integer;
function CreateStrikeCA(A1, A2: TCombatObject; A3: Boolean): TStrikeCA;
procedure Register;
function ValidateAoWEngine: Boolean;

