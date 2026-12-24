{ Part of the interface of AoWE. }
  TCombatType = (ctNone, ctFast, ctTactical);  { ot=1 }
  TCombatObjectStatus = set of (csDestroyed, csTurnDone, csActivated, csFled, csDamaged); { ot=1 }
  TCombatObjectControlMode = set of (cmConquerObject); { ot=1 }
  TCombatRange = (crTouch, crShort, crMedium, crLong);  { ot=1 }
  TCombatResult = (crIdle, crBusy, crCannotInflictDamage, crVictory, crDefeat, crBothDefeated, crNoDefenders, crUndecided, crCannotBreachWall, crFled);  { ot=1 }
  TFinalizeMode = (fmOriginal, fmOriginalRetry, fmAll);  { ot=1 }
  TCombatSFXType = (csMelee, csMeleeMiss, csHit, csDie);  { ot=1 }
  TCombatPredictorUnitStatus = set of (usUseless, usDestroyed); { ot=1 }
  { TCombatPredictorUnit: instance size $54, VMT 5571567C;
    $04 FUnit; $08 FCPUID; $0C FPredictor; $10 FInitialHitPoints;
    $14 FSide; $18 FOpponents; $1C FEnabled; $1D FBehindWall;
    $20 FTargets; $24 FCombatValue; $28 FWallTargets; $2C FWallCombatValue;
    $30/$31 cache flags; $34 FRoundTargets; $38 FCombatValueTotal;
    $3C FCombatRounds; $40 FIncomingCombatValue; $44 FIneffectiveAttackers;
    $48 FTargetPriority; $4C FHitPoints; $50 FStatus. }
  TCombatPredictorUnit = class(TObject)
  public
    FUnit: TAbstractUnit;  { $04 }
    FCPUID: Integer;  { $08 }
    FPredictor: TCombatPredictor;  { $0C }
    FInitialHitPoints: Integer;
    FSide: Byte;
    F_CombatPredictorUnit_15: array[0..2] of Byte;
    FOpponents: TCombatPredictorSide;  { $18 }
    FEnabled: Byte;
    FBehindWall: Byte;
    F_CombatPredictorUnit_1E: array[0..1] of Byte;
    FTargets: TQuadItemList;  { $20 }
    FCombatValue: Integer;
    FWallTargets: TQuadItemList;  { $28 }
    FWallCombatValue: Integer;
    FTargetsInvalid: Byte;
    FWallTargetsInvalid: Byte;
    F_CombatPredictorUnit_32: array[0..1] of Byte;
    FRoundTargets: TQuadItemList;  { $34 }
    FCombatValueTotal: Integer;
    FCombatRounds: Integer;
    FIncomingCombatValue: Integer;
    FIneffectiveAttackers: Integer;
    FTargetPriority: Integer;
    FHitPoints: Integer;
    FStatus: TCombatPredictorUnitStatus;
    F_CombatPredictorUnit_51: array[0..2] of Byte;
    destructor Destroy; override;
    constructor Create;
    procedure Setup(AUnit: TAbstractUnit; APredictor: Integer; Side: Byte);
    procedure SetEnabled(Enabled: Byte);
    procedure UpdateTargets;
    procedure UpdateWallTargets;
    procedure InvalidateTargets;
    procedure ResetCombat;
    procedure ResetRoundTargets;
    procedure SetupRoundTargets(WallStanding: Byte);
    procedure UpdateRoundTargetPriority;
    procedure SortRoundTargets;
    function ExecuteRound: Boolean;
    procedure FinishCombat;
  end;
  { TCombatPredictorUnitList (instance size 16, VMT 55715700) }
  TCombatPredictorUnitList = class(TList)
  public
    function GetUnits(Index: Integer): TCombatPredictorUnit;
    function IndexOfUnit(AUnit: TAbstractUnit): Integer; { 5572B0BC }
    function IndexOfCPUID(CPUID: Integer): Integer;
  end;
  { TCombatPredictorSide (instance size $3C, VMT 55715794):
    $10 dirty flag; $14 FStrength (ten Integers indexed by TDamageType). }
  TCombatPredictorSide = class(TCombatPredictorUnitList)
  private
    FUnitsChanged: Boolean; { $10 }
    FStrength: array[TDamageType] of Integer;
    function GetStrength(DamageType: TDamageType): Integer;
    function GetStrengthMax(DamageTypes: TDamageTypes): Integer;
  public
    procedure Reset;
    property Strength[Index: TDamageType]: Integer read GetStrength;
    property StrengthMax[Index: TDamageTypes]: Integer read GetStrengthMax;
  end;
  { TCombatPredictor (instance size $34, VMT 55715820):
    $04 FAllUnits; $08 FActiveUnits; $0C/$10 FSides; $14 FResult;
    $18 FSuperiority; $1C FEfficiency; $20 FWall; $24 FRound;
    $28 FNextCPUID; $2C FInvalid; $30 FWork. }
  TCombatPredictor = class(TObject)
  public
    FAllUnits: TCombatPredictorUnitList;  { $04 }
    FActiveUnits: TCombatPredictorUnitList;  { $08 }
    FSides: array[0..1] of TCombatPredictorSide;  { $0C }
    FResult: Byte;
    F_CombatPredictor_15: array[0..2] of Byte;
    FSuperiority: Integer;
    FEfficiency: Integer;
    FWall: TCombatPredictorUnit;  { $20 }
    FRound: Integer;
    FNextCPUID: Integer;
    FInvalid: Byte;
    F_CombatPredictor_2D: array[0..2] of Byte;
    FWork: Integer;
    destructor Destroy; override;
    constructor Create;
    procedure Reset;
    function CreateUniqueCPUID: Integer;
    procedure EnableAllUnits;
    procedure Validate;
    procedure ResetCombat;
    procedure SetupCombat(WallPhase: Byte);
    function ExecuteCombatRound: Boolean;
    function CanPassWall: Boolean;
    procedure FinishCombat;
    function Execute: TCombatResult;
    procedure DeleteUnit(AUnit: TAbstractUnit); { 5573A91D }
    function AddUnitEx(AUnit: TAbstractUnit; Side, BehindWall: Byte): TCombatPredictorUnit;
    procedure AddUnit(AUnit: TAbstractUnit);
    procedure AddUnits(Units: TUnitList);
    procedure AddOpponent(AUnit: TAbstractUnit; BehindWall: Byte);
    procedure AddOpponents(Units: Integer; BehindWall: Byte);
    procedure AddWall(WallType: TWallType);
    procedure DeleteWall;
    procedure DeleteUnits;
    procedure DeleteOpponents;
    procedure InitAdjacentArmies(OwnArmyHS: TArmyHS; X, Y, L: Shortint);
    procedure InitAdjacentOpponents(PlayerNumber, Relation: Byte; X, Y, L: Shortint);
    function GetSuperiority: Integer;
    function GetEfficiency: Integer;
    procedure ListRequiredUnitsEx(Required, Optional, Useless: TUnitList; Superiority: Integer);
    procedure ListRequiredUnits(Required: TUnitList; Superiority: Integer);
    procedure ListOptionalUnits(Optional, Superiority: Integer);
    procedure ListUselessUnits(Useless: Integer);
    function Usefullness(AUnit: TAbstractUnit): Integer;
  end;
  TFastCombatExecuteResult = (fcerExecuted, fcerWaiting, fcerDone);  { ot=1 }
  { TCombatObject: instance size $4C, VMT 557158EC.
    $08 FCombat; $0C FID; $10 FTargets; $14 FTargetedBy;
    $18/$1C outgoing CV/wall CV; $20/$24 incoming CV/wall CV;
    $28/$2C target counts; $30/$34 attacker counts;
    $38/$3C target priority/cache flag; $40/$44 strength/cache flag;
    $45 FCombatPlayer; $46 FPosition; $47 FStatus; $48 FControlMode. }
  TCombatObject = class(TEObject)
  public
    FCombat: TCombat;  { $08 }
    FID: Byte;
    { $0D: 3 alignment bytes }
    FTargets: TQuadItemList;  { $10 }
    FTargetedBy: TQuadItemList;  { $14 }
    FCombatValue: Integer;
    FWallCombatValue: Integer;
    FIncomingCombatValue: Integer;
    FIncomingWallCombatValue: Integer;
    FTargetCount: Integer;
    FWallTargetCount: Integer;
    FAttackerCount: Integer;
    FWallAttackerCount: Integer;  { $34 }
    FTargetPriority: Integer;
    FTargetPriorityInvalid: Boolean;  { $3C }
    { $3D: 3 alignment bytes }
    FTargetStrength: Integer;
    FTargetStrengthInvalid: Boolean;  { $44 }
    FCombatPlayer: Shortint;  { $45; AoWTCPCK 00407DD9, 00407F8F }
    FPosition: Byte;
    FStatus: TCombatObjectStatus;
    FControlMode: TCombatObjectControlMode;
    { $49: 3 alignment bytes }
    procedure AddTarget(Target: TCombatObject; CV, WallCV, DV: Integer);
    procedure DeleteTarget(Index: Integer);
    procedure RemoveTarget(Target: TCombatObject);
    procedure ResetTargets;
    procedure SetupTargets;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetTargetCVDV(Target: TCombatObject; var CV, DV: Integer); virtual;  { +04C }
    function GetTargetWallCV(Target: TCombatObject): Integer; virtual;  { +050 }
    procedure TargetsChanged; virtual;  { +054 }
    function GetTargetPriority: Integer; virtual;  { +058 }
    function GetTargetStrength: Integer; virtual;  { +05C }
    function GetEnabled: Boolean; virtual;  { +060 }
    function GetLocked: Boolean; virtual;  { +064 }
    procedure SetCombatPlayer(Player: Byte); virtual;  { +068 }
    function GetAttack: Shortint; virtual;  { +06C }
    function GetDefense: Shortint; virtual;  { +070 }
    function GetResistance: Shortint; virtual;  { +074 }
    function GetDamage: Shortint; virtual;  { +078 }
    function GetImmunityTypes: TDamageTypes; virtual;  { +07C }
    function GetProtectionTypes: TDamageTypes; virtual;  { +080 }
    function GetHits: Shortint; virtual;  { +084; 557F8068 }

    function GetHitPoints: Shortint; virtual;  { +088 }
    procedure SetHitPoints(HitPoints: Byte); virtual; { +08C; 557F7DEC }

    function GetAlignment: TAlignment; virtual;  { +090 }
    function GetMoves: Integer; virtual;  { +094 }
    function GetExperience: Integer; virtual;  { +098 }
    procedure SetExperience(Experience: Integer); virtual;  { +09C }
    function GetLevel: Byte; virtual;  { +0A0 }
    function GetVisibilityRange: Integer; virtual;  { +0A4 }
    function GetAbilityEnabled(AbilityID: Integer): Boolean; virtual; { +0A8; 557F89BC }
    procedure SetAbilityEnabled(AbilityID: Integer; Enabled: Boolean); virtual;  { +0AC }
    function GetAbilityLevel(AbilityID: Integer): Integer; virtual;  { +0B0 }
    function GetAbilityCount: Integer; virtual;  { +0B4 }
    function GetAbilityOwner: TAbilityOwner; virtual;  { +0B8 }
    procedure Activate(ACombat: Integer); virtual;  { +0BC }
    procedure Deactivate; virtual;  { +0C0 }
    procedure ObjectDestroyed(CombatObject: TCombatObject); virtual;  { +0C4; 55726934 }
    procedure ObjectSideChanged(CombatObject: TCombatObject); virtual;  { +0C8; 5572653C }
    procedure Initialize(Combat: Integer); virtual;  { +0CC }
    procedure Finalize(Mode: TFinalizeMode); virtual;  { +0D0 }
    function fcRoundDistance: Integer; virtual;  { +0D4 }
    function fcExecute(MoveCost: Integer): Boolean; virtual;  { +0D8 }
    function fcBehindWall: Boolean; virtual;
    function fcWallInBetween(Target: Byte): Boolean; virtual;

    function SupportCombatMode(Modes: TCombatModes): Boolean; virtual;  { +0E4 }
    function WallCombatFeatures: TWallCombatFeatures; virtual;  { +0E8 }
    procedure PlaySFX(Sound: Byte); virtual;  { +0EC }
    procedure NewTurn(CombatPlayerIndex: Byte); virtual;  { +0F0 }
    procedure NewRound; virtual;  { +0F4 }
    procedure CombatDone; virtual;  { +0F8 }
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); virtual;  { +0FC }
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; virtual;  { +100 }
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; virtual;  { +104 }
    function DoDamage(Target: TCombatObject; Damage: Integer): Integer; virtual;
    function GetOptimalDamageType(Types: TDamageTypes): TDamageType; virtual;  { +10C }
    function ExecuteDamageRole(AAttack, Damage: Integer; DamageTypes: TDamageTypes): Integer; virtual;  { +110 }
    function ExecuteDamageRoleEx(AAttack, Damage: Integer; DamageTypes: TDamageTypes; DamageMode: Byte): Integer; virtual;  { +114 }
    function ExecuteDamageEffectsRole(DamageTypes: TDamageTypes): TDamageTypes; virtual;  { +118 }
    procedure Surrender; virtual;  { +11C }
    procedure DestroyObject; virtual;  { +120 }
    function ExecuteDamage(Damage: Integer): Integer; virtual;  { +124 }
    function ExecuteDamageEffects(DamageTypes: TDamageTypes): TDamageTypes; virtual;  { +128 }
    procedure TurnDone; virtual;  { +12C }
    function IDStr: string; virtual;  { +130 }
    function GetSide: TCombatSideIndex;
    function GetOpponentSide: TCombatSideIndex;
    function GetPlayer: Shortint;
    function GetPlayerIR: Shortint;
  end;
  { TCombatUnit (instance size $5C, VMT 55715A94).
    $4C FUnit; $50 FParty; $54 FDisabled; $55 FWallCombatFeatures;
    $58 FUnitGFXResourceIndex. Inherited: $0C FID; $46 FPosition;
    $47 FStatus; $48 FControlMode. }
  TCombatUnit = class(TCombatObject)
  public
    FUnit: TAbstractUnit;
    FParty: TCombatParty;  { $50 }
    FDisabled: Boolean;
    FWallCombatFeatures: TWallCombatFeatures;
    { $56: 2 alignment bytes }
    FUnitGFXResourceIndex: Integer;


    procedure Setup(ID, Side: Byte; AUnit: TAbstractUnit; Position, CombatPlayerIndex: Byte);
    procedure UpdateWallCombatFeatures;
    procedure SetParty(Party: TCombatParty);
    procedure UpdateParty;
    procedure UpdateUnitGFXResource;
    procedure ReleaseUnitGFXResource;
    procedure SetStatus(Status: TCombatObjectStatus);
    function CommandingTargetPriority: Integer;
    function CommandingTargetStrength: Integer;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure GetTargetCVDV(Target: TCombatObject; var CV, DV: Integer); override;
    function GetTargetWallCV(Target: TCombatObject): Integer; override;
    function GetTargetPriority: Integer; override;
    function GetTargetStrength: Integer; override;
    function GetEnabled: Boolean; override;
    function GetLocked: Boolean; override;
    function GetAttack: Shortint; override;
    function GetDefense: Shortint; override;
    function GetResistance: Shortint; override;
    function GetDamage: Shortint; override;
    function GetImmunityTypes: TDamageTypes; override;
    function GetProtectionTypes: TDamageTypes; override;
    function GetHits: Shortint; override;
    function GetHitPoints: Shortint; override;
    procedure SetHitPoints(HitPoints: Byte); override;
    function GetAlignment: TAlignment; override;
    function GetMoves: Integer; override;
    function GetExperience: Integer; override;
    procedure SetExperience(Experience: Integer); override;
    function GetLevel: Byte; override;
    function GetVisibilityRange: Integer; override;
    function GetAbilityEnabled(AbilityID: Integer): Boolean; override;
    procedure SetAbilityEnabled(AbilityID: Integer; Enabled: Boolean); override;
    function GetAbilityLevel(AbilityID: Integer): Integer; override;
    function GetAbilityCount: Integer; override;
    function GetAbilityOwner: TAbilityOwner; override;
    procedure Activate(Combat: Integer); override;
    procedure Deactivate; override;
    procedure ObjectDestroyed(CombatObject: TCombatObject); override;
    procedure Initialize(Combat: Integer); override;
    procedure Finalize(Mode: TFinalizeMode); override;
    function SupportCombatMode(Modes: TCombatModes): Boolean; override;
    function WallCombatFeatures: TWallCombatFeatures; override;
    procedure PlaySFX(Sound: Byte); override;
    procedure NewTurn(CombatPlayerIndex: Byte); override;
    procedure NewRound; override;
    procedure CombatDone; override;
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); override;
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ExecuteDamageEffectsRole(DamageTypes: TDamageTypes): TDamageTypes; override;
    procedure Surrender; override;
    procedure DestroyObject; override;
    function ExecuteDamageEffects(DamageTypes: TDamageTypes): TDamageTypes; override;
    function IDStr: string; override;
    procedure SetUnit(AUnit: TAbstractUnit); virtual;  { +134 }
    procedure KillUnit; virtual;  { +138 }
  end;
  { TCombatWall (instance size $50, VMT 55715C40): $4C FWallType;
    $4D FHitPoints; $4E FLocked. }
  TCombatWall = class(TCombatObject)
  public
    FWallType: Byte;
    FHitPoints: Byte;
    FLocked: Boolean;
    F_CombatWall_4F: array[0..0] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetTargetPriority: Integer; override;
    function GetTargetStrength: Integer; override;
    function GetLocked: Boolean; override;
    function GetDefense: Shortint; override;
    function GetResistance: Shortint; override;
    function GetImmunityTypes: TDamageTypes; override;
    function GetHits: Shortint; override;

    function GetHitPoints: Shortint; override;
    procedure SetHitPoints(HitPoints: Byte); override;

    procedure Activate(Combat: Integer); override;
    procedure Deactivate; override;
    function fcRoundDistance: Integer; override;
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); override;
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    procedure DestroyObject; override;
    function IDStr: string; override;
    procedure Setup(ID, WallType, CombatPlayerIndex: Byte); { 55727CFE }
  private FHashFit_h1YQSXMXV: THashFit; public property HashFit: THashFit read FHashFit_h1YQSXMXV; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TCombatSide (instance size $1C, VMT 55715DE4):
    $0C FSideIndex; $10 FOpponent; $14 FStrength; $18 FConquerCount. }
  TCombatSide = class(TENode)
  public
    FSideIndex: Byte;
    F_CombatSide_0D: array[0..2] of Byte;
    FOpponent: TCombatSide;
    FStrength: Integer;
    FConquerCount: Integer;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetObjects(Index: Integer): TCombatObject; { 557F7E59 }
    function IndexOfID(ID: Integer): Integer;
    function GetDestroyedObjects: Integer;
    function GetUndestroyedConquerObjects: Integer;
    procedure OutputDebugInfo;
    procedure UpdateSettings;
  end;
