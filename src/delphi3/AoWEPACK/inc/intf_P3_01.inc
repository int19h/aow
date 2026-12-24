{ Interface declaration run owned by P3. }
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
    constructor Create;  { draft }
    procedure Setup(A1: TAbstractUnit; A2: Integer; A3: Byte);
    procedure SetEnabled(A1: Byte);  { draft }
    procedure UpdateTargets;  { draft }
    procedure UpdateWallTargets;  { draft }
    procedure InvalidateTargets;  { draft }
    procedure ResetCombat;  { draft }
    procedure ResetRoundTargets;  { draft }
    procedure SetupRoundTargets(A1: Byte);  { draft }
    procedure UpdateRoundTargetPriority;  { draft }
    procedure SortRoundTargets;  { draft }
    function ExecuteRound: Boolean;  { draft }
    procedure FinishCombat;  { draft }
  end;
  { TCombatPredictorUnitList (instance size 16, VMT 55715700) }
  TCombatPredictorUnitList = class(TList)
  public
    function GetUnits(A1: Integer): TCombatPredictorUnit;
    function IndexOfUnit(A1: TAbstractUnit): Integer; { 5572B0BC }
    function IndexOfCPUID(A1: Integer): Integer;  { draft }
  end;
  { TCombatPredictorSide (instance size $3C, VMT 55715794):
    $10 dirty flag; $14 FStrength (ten Integers indexed by TDamageType). }
  TCombatPredictorSide = class(TCombatPredictorUnitList)
  private
    FStrengthChanged: Boolean; { $10 }
    FStrength: array[TDamageType] of Integer;
    function GetStrength(A1: TDamageType): Integer; { draft }
    function GetStrengthMax(A1: TDamageTypes): Integer; { draft }
  public
    procedure Reset; { draft }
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
    procedure Reset;  { draft }
    function CreateUniqueCPUID: Integer;  { draft }
    procedure EnableAllUnits;  { draft }
    procedure Validate;  { draft }
    procedure ResetCombat;  { draft }
    procedure SetupCombat(A1: Byte);  { draft }
    function ExecuteCombatRound: Boolean;  { draft }
    function CanPassWall: Boolean;  { draft }
    procedure FinishCombat;  { draft }
    function Execute: TCombatResult;
    procedure DeleteUnit(A1: TAbstractUnit); { 5573A91D }
    function AddUnitEx(A1: TAbstractUnit; A2: Byte; A3: Byte): TCombatPredictorUnit;
    procedure AddUnit(A1: TAbstractUnit);
    procedure AddUnits(A1: TUnitList);
    procedure AddOpponent(A1: TAbstractUnit; A2: Byte);
    procedure AddOpponents(A1: Integer; A2: Byte);  { draft }
    procedure AddWall(A1: TWallType);
    procedure DeleteWall;  { draft }
    procedure DeleteUnits;  { draft }
    procedure DeleteOpponents;
    procedure InitAdjacentArmies(A1: TArmyHS; A2, A3, A4: Shortint);
    procedure InitAdjacentOpponents(A1, A2: Byte; A3, A4, A5: Shortint);
    function GetSuperiority: Integer;
    function GetEfficiency: Integer;
    procedure ListRequiredUnitsEx(A1, A2, A3: TUnitList; A4: Integer);
    procedure ListRequiredUnits(A1: TUnitList; A2: Integer);
    procedure ListOptionalUnits(A1: Integer; A2: Integer);  { draft }
    procedure ListUselessUnits(A1: Integer);  { draft }
    function Usefullness(A1: TAbstractUnit): Integer;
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
    procedure ResetTargets;  { draft }
    procedure SetupTargets;  { draft }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetTargetCVDV(Target: TCombatObject; var CV, DV: Integer); virtual;  { +04C }
    function GetTargetWallCV(Target: TCombatObject): Integer; virtual;  { +050 }
    procedure TargetsChanged; virtual;  { +054 draft }
    function GetTargetPriority: Integer; virtual;  { +058 }
    function GetTargetStrength: Integer; virtual;  { +05C draft }
    function GetEnabled: Boolean; virtual;  { +060 }
    function GetLocked: Boolean; virtual;  { +064 draft }
    procedure SetCombatPlayer(Player: Byte); virtual;  { +068 }
    function GetAttack: Shortint; virtual;  { +06C draft }
    function GetDefense: Shortint; virtual;  { +070 }
    function GetResistance: Shortint; virtual;  { +074 }
    function GetDamage: Shortint; virtual;  { +078 draft }
    function GetImmunityTypes: TDamageTypes; virtual;  { +07C }
    function GetProtectionTypes: TDamageTypes; virtual;  { +080 }
    function GetHits: Shortint; virtual;  { +084; 557F8068 }
    { conflict: function GetHits: Shortint; virtual; }
    function GetHitPoints: Shortint; virtual;  { +088 }
    procedure SetHitPoints(A1: Byte); virtual; { +08C; 557F7DEC }
    { conflict: procedure SetHitPoints(A1: Shortint); virtual; }
    function GetAlignment: TAlignment; virtual;  { +090 draft }
    function GetMoves: Integer; virtual;  { +094 draft }
    function GetExperience: Integer; virtual;  { +098 draft }
    procedure SetExperience(A1: Integer); virtual;  { +09C draft }
    function GetLevel: Byte; virtual;  { +0A0 draft }
    function GetVisibilityRange: Integer; virtual;  { +0A4 draft }
    function GetAbilityEnabled(A1: Integer): Boolean; virtual; { +0A8; 557F89BC }
    procedure SetAbilityEnabled(A1: Integer; A2: Boolean); virtual;  { +0AC draft }
    function GetAbilityLevel(A1: Integer): Integer; virtual;  { +0B0 draft }
    function GetAbilityCount: Integer; virtual;  { +0B4 draft }
    function GetAbilityOwner: TAbilityOwner; virtual;  { +0B8 }
    procedure Activate(A1: Integer); virtual;  { +0BC draft }
    procedure Deactivate; virtual;  { +0C0 draft }
    procedure ObjectDestroyed(A1: TCombatObject); virtual;  { +0C4; 55726934 }
    procedure ObjectSideChanged(A1: TCombatObject); virtual;  { +0C8; 5572653C }
    procedure Initialize(A1: Integer); virtual;  { +0CC draft }
    procedure Finalize(A1: TFinalizeMode); virtual;  { +0D0 draft }
    function fcRoundDistance: Integer; virtual;  { +0D4 }
    function fcExecute(A1: Integer): Boolean; virtual;  { +0D8 }
    function fcBehindWall: Boolean; virtual;
    function fcWallInBetween(A1: Byte): Boolean; virtual;
    { conflict: function fcWallInBetween(A1: Integer): Boolean; virtual; }
    function SupportCombatMode(Modes: TCombatModes): Boolean; virtual;  { +0E4 }
    function WallCombatFeatures: TWallCombatFeatures; virtual;  { +0E8 draft }
    procedure PlaySFX(A1: Byte); virtual;  { +0EC draft }
    procedure NewTurn(A1: Byte); virtual;  { +0F0 draft }
    procedure NewRound; virtual;  { +0F4 draft }
    procedure CombatDone; virtual;  { +0F8 draft }
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); virtual;  { +0FC draft }
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; virtual;  { +100 draft }
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; virtual;  { +104 draft }
    function DoDamage(A1: TCombatObject; A2: Integer): Integer; virtual;
    function GetOptimalDamageType(Types: TDamageTypes): TDamageType; virtual;  { +10C }
    function ExecuteDamageRole(A1: Integer; A2: Integer; A3: TDamageTypes): Integer; virtual;  { +110 }
    function ExecuteDamageRoleEx(A1: Integer; A2: Integer; A3: TDamageTypes; A4: Byte): Integer; virtual;  { +114 draft }
    function ExecuteDamageEffectsRole(A1: TDamageTypes): TDamageTypes; virtual;  { +118 draft }
    procedure Surrender; virtual;  { +11C draft }
    procedure DestroyObject; virtual;  { +120 }
    function ExecuteDamage(A1: Integer): Integer; virtual;  { +124 draft }
    function ExecuteDamageEffects(A1: TDamageTypes): TDamageTypes; virtual;  { +128 draft }
    procedure TurnDone; virtual;  { +12C draft }
    function IDStr: string; virtual;  { +130 draft }
    function GetSide: TCombatSideIndex;  { draft }
    function GetOpponentSide: TCombatSideIndex;  { draft }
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
    { conflict: function GetHits: Shortint; override; }
    { conflict: procedure SetHitPoints(A1: Shortint); override; }
    procedure Setup(A1: Byte; A2: Byte; A3: TAbstractUnit; A4: Byte; A5: Byte);
    procedure UpdateWallCombatFeatures;  { draft }
    procedure SetParty(Party: TCombatParty);
    procedure UpdateParty;  { draft }
    procedure UpdateUnitGFXResource;  { draft }
    procedure ReleaseUnitGFXResource;  { draft }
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
    procedure SetHitPoints(A1: Byte); override;
    function GetAlignment: TAlignment; override;
    function GetMoves: Integer; override;
    function GetExperience: Integer; override;
    procedure SetExperience(A1: Integer); override;
    function GetLevel: Byte; override;
    function GetVisibilityRange: Integer; override;
    function GetAbilityEnabled(A1: Integer): Boolean; override;
    procedure SetAbilityEnabled(A1: Integer; A2: Boolean); override;
    function GetAbilityLevel(A1: Integer): Integer; override;
    function GetAbilityCount: Integer; override;
    function GetAbilityOwner: TAbilityOwner; override;
    procedure Activate(A1: Integer); override;
    procedure Deactivate; override;
    procedure ObjectDestroyed(A1: TCombatObject); override;
    procedure Initialize(A1: Integer); override;
    procedure Finalize(A1: TFinalizeMode); override;
    function SupportCombatMode(Modes: TCombatModes): Boolean; override;
    function WallCombatFeatures: TWallCombatFeatures; override;
    procedure PlaySFX(A1: Byte); override;
    procedure NewTurn(A1: Byte); override;
    procedure NewRound; override;
    procedure CombatDone; override;
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); override;
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ExecuteDamageEffectsRole(A1: TDamageTypes): TDamageTypes; override;
    procedure Surrender; override;
    procedure DestroyObject; override;
    function ExecuteDamageEffects(A1: TDamageTypes): TDamageTypes; override;
    function IDStr: string; override;
    procedure SetUnit(AUnit: TAbstractUnit); virtual;  { +134 }
    procedure KillUnit; virtual;  { +138 draft }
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
    { conflict: function GetHits: Shortint; override; }
    function GetHitPoints: Shortint; override;
    procedure SetHitPoints(A1: Byte); override;
    { conflict: procedure SetHitPoints(A1: Shortint); override; }
    procedure Activate(A1: Integer); override;
    procedure Deactivate; override;
    function fcRoundDistance: Integer; override;
    procedure Show(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc); override;
    function ShowAttackAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    function ShowHitAnimation(Frame: Integer; Direction: Integer; X, Y: Integer; const Surface: TSurfaceDesc): Integer; override;
    procedure DestroyObject; override;
    function IDStr: string; override;
    procedure Setup(A1: Byte; A2: Byte; A3: Byte); { 55727CFE }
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
    function GetObjects(A1: Integer): TCombatObject; { 557F7E59 }
    function IndexOfID(A1: Integer): Integer;  { draft }
    function GetDestroyedObjects: Integer;  { draft }
    function GetUndestroyedConquerObjects: Integer;  { draft }
    procedure OutputDebugInfo;  { draft }
    procedure UpdateSettings;  { draft }
  end;
