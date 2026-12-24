{ Part of the interface of AoWE. }
  { TAbilityPlugIn (instance size 16, VMT 5571D8AC) }
  TAbilityPlugIn = class(TPlugIn)
  public
    function Name: string; override;
    function Initialize(AEngine: Engine.TEngine): Boolean; override;
    function Finalize(AEngine: Engine.TEngine): Boolean; override;
  end;

  { TAdjustableAbility (instance size 40, VMT 5571D930; $24 ability type) }
  TAdjustableAbility = class(TAbility)
  public
    FAbilityType: TAbilityType; { $24 }
    FAbilityTypePadding: array[0..2] of Byte; { $25 }
    function GetAbilityType: TAbilityType; override;
  private FHashFit_h7KKVZYVU: THashFit; public property HashFit: THashFit read FHashFit_h7KKVZYVU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEnhancementAbility (instance size 40, VMT 5571DABC) }
  TEnhancementAbility = class(TAdjustableAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  TDurationMode = (dmNone, dmDay, dmCombatTurn, dmEntireCombat);  { ot=1 }
  { TDurationAbilityData (instance size 20, VMT 5571DC94;
    $0C duration, $0D player index, $0E ability ID, $10 unresolved Integer) }
  TDurationAbilityData = class(TAbilityData)
  public
    FDuration: Byte;
    FPlayerIndex: Byte;
    FAbilityID: Word;
    FSource: Integer; { $10 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
  private FHashFit_h6VPPLKMK: THashFit; public property HashFit: THashFit read FHashFit_h6VPPLKMK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDurationAbility (instance size 44, VMT 5571DD68; $28 duration mode) }
  TDurationAbility = class(TAdjustableAbility)
  public
    FDurationMode: TDurationMode;
    FDurationPadding: array[0..2] of Byte;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    procedure NewDay(Owner: TAbilityOwner); override;
    procedure NewTurn(Owner: TAbilityOwner; Player: Shortint); override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    procedure NewCombatTurn(CombatObject: TCombatObject; Player: Shortint); override;
    procedure CombatDone(CombatObject: TCombatObject); override;
    class function AbilityDataClass: TEObjectClass; override;
    function GetDuration(AbilityOwner: TAbilityOwner): Byte; virtual; { +10C }
    function GetTotalDuration: Integer; virtual;
  private FHashFit_h5WJYRLYZ: THashFit; public property HashFit: THashFit read FHashFit_h5WJYRLYZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TMultiLevelAbilityData (instance size 16, VMT 5571DEF8; $0C level, $0E ability ID) }
  TMultiLevelAbilityData = class(TAbilityData)
  public
    FLevel: Byte;
    F_MultiLevelAbilityData_0D: array[0..0] of Byte;
    FLevelAbilityID: Word;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
  private FHashFit_h4KRNPMJP: THashFit; public property HashFit: THashFit read FHashFit_h4KRNPMJP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TMultiLevelAbility (instance size 48, VMT 5571DFD0; $28 max level, $2C level costs) }
  TMultiLevelAbility = class(TAdjustableAbility)
  public
    FMaxLevel: Integer;
    FLevelCosts: TIntegerList; { $2C }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    function GetLevel(Owner: TAbilityOwner): Integer; override;
    function GetSkillPoints(Owner: TAbilityOwner): Integer; override;
    function GetInherentLevel(Owner: TAbilityOwner): Integer; override;
    function CanExpand(Owner: TAbilityOwner): Boolean; override;
    function ExpandCost(Owner: TAbilityOwner): Integer; override;
    function ExpandName(Owner: TAbilityOwner): string; override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    class function AbilityDataClass: TEObjectClass; override;
    function GetLevelName(Level: Integer): string; virtual;
  private FHashFit_h6YVNWJRK: THashFit; public property HashFit: THashFit read FHashFit_h6YVNWJRK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TTransportAbility (instance size 48, VMT 5571E160) }
  TTransportAbility = class(TMultiLevelAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetLevelName(Level: Integer): string; override;
  end;

  TStrikeMode = set of (smCausedFear, smLifeStealing, smEntangled); { ot=1 }
  { TStrikeCA (instance size 28, VMT 5571E344; $18 strike mode) }
  TStrikeCA = class(TDamageCA)
  public
    FStrikeMode: TStrikeMode;  { $18 }
    F_StrikeCA_19: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure Generate(Source, Target: TCombatObject; Attack, Damage: Shortint; DamageTypes: TDamageTypes); override;
  private FHashFit_h6ULWWLTM: THashFit; public property HashFit: THashFit read FHashFit_h6ULWWLTM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TMeleeStrikeArray = array[0..$7FFFFFF div SizeOf(TMeleeStrike)] of TMeleeStrike;
  PMeleeStrikeArray = ^TMeleeStrikeArray;

  TMeleeStrikeResult = (srMissed, srHitted, srKilled);  { ot=1 }
  { TMeleeRound (instance size 52, VMT 5571E460):
    $04 count, $08 capacity, $0C strikes, $10/$14 combat objects,
    $18/$1C cached damage values, $20/$24 units, $28/$2C strike counts,
    $30/$32 attacker/defender damage types. }
  TMeleeRound = class(TObject)
  public
    FCount: Integer; { $04 }
    FCapacity: Integer; { $08 }
    FStrikes: PMeleeStrikeArray; { $0C }
    FAttacker, FDefender: TCombatObject; { $10/$14 }
    FAttackerDV, FDefenderDV: Integer; { $18/$1C }
    FAttackerUnit, FDefenderUnit: TAbstractUnit; { $20/$24 }
    FAttackerStrikes, FDefenderStrikes: Integer; { $28/$2C }
    FAttackerDamageTypes, FDefenderDamageTypes: TDamageTypes; { $30/$32 }
    destructor Destroy; override;
    constructor Create;
    procedure SetCapacity(NewCapacity: Integer);
    procedure SetCount(NewCount: Integer);
    procedure GetMeleeStrike(Index: Integer; var Strike: TMeleeStrike);
    procedure Reset;
    procedure CalculateUnitStrikes(FirstSide: TCombatSideIndex);
    procedure CalculateFreeUnitSwing(Attacker, Defender: TAbstractUnit);
    procedure CalculateUnit(Attacker, Defender: TAbstractUnit);
    procedure CalculateStrikes(FirstSide: TCombatSideIndex);
    procedure Calculate(Attacker, Defender: TCombatObject);
    procedure CalculateSingleSide(Attacker, Defender: TCombatObject);
    function CreateStrikeCA(Index: Integer): TStrikeCA;
    procedure CalculateDV;
    function GetAttackerDV: Integer;
    function GetDefenderDV: Integer;
  private FHashFit_h8PZKZJZL: THashFit; public property HashFit: THashFit read FHashFit_h8PZKZJZL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TStrikeEnhancementAbility (instance size 40, VMT 5571E4D0) }
  TStrikeEnhancementAbility = class(TAdjustableAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CanExpand(Owner: TAbilityOwner): Boolean; override;
  end;

  { TStrikeAbility (instance size 44, VMT 5571E668; $28 melee round) }
  TStrikeAbility = class(TAdjustableAbility)
  public
    FMeleeRound: TMeleeRound;  { $28 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetCombatMode(Owner: TAbilityOwner): TCombatMode; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(AOwner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function CanExecuteMelee(Source, Target: TCombatObject): Boolean;
    function GetDamageTypes(Owner: TAbilityOwner): TDamageTypes;
  private FHashFit_h6TUJPLXN: THashFit; public property HashFit: THashFit read FHashFit_h6TUJPLXN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TRangedAttackCA (instance size 28, VMT 5571E7EC; $18 ability ID) }
  TRangedAttackCA = class(TDamageCA)
  private
    FAbilityID: Integer; { $18 }
  protected
    function GetName: string; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  public
    class function ClassID: Integer; override;
    property AbilityID: Integer read FAbilityID;
  end;

  { TRangedAttackAbility (instance size 48, VMT 5571E8D4;
    $28 range, $29 damage, $2A attack, $2B packed damage types, $2D repeats) }
  TRangedAttackAbility = class(TAdjustableAbility)
  public
    FRangeRA: TCombatRange; { $28 }
    FDamageRA: Shortint; { $29 }
    FAttackRA: Shortint; { $2A }
    FDamageTypesRA: TP3PackedDamageTypes; { $2B }
    FAttackRepeatRA: Shortint; { $2D }
    F_RangedAttackAbility_2E: array[0..1] of Byte;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetCombatMode(Owner: TAbilityOwner): TCombatMode; override;
    function GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    function fcValidRoundDistance(Source, Target: TCombatObject): Boolean; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function GetRangeRA(Owner: TAbilityOwner): TCombatRange; virtual; { +10C }
    function GetDamageRA(Owner: TAbilityOwner): Shortint; virtual; { +110 }
    function GetAttackRA(Owner: TAbilityOwner): Shortint; virtual; { +114 }
    function GetAttackRepeatRA(Owner: TAbilityOwner): Shortint; virtual; { +118 }
    function GetDamageTypesRA(Owner: TAbilityOwner): TDamageTypes; virtual; { +11C }
    function CreateRangedAttackCA(Source, Target: TCombatObject; AttackPenalty: Integer): TRangedAttackCA;
  private FHashFit_h0HRLOUYL: THashFit; public property HashFit: THashFit read FHashFit_h0HRLOUYL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TBoltsAbility (instance size 48, VMT 5571EA78) }
  TBoltsAbility = class(TRangedAttackAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TBreathAbility (instance size 48, VMT 5571EC0C) }
  TBreathAbility = class(TRangedAttackAbility)
  protected
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues); override;
  end;

  { TFlameThrowingAbility (instance size 48, VMT 5571EDA4) }
  TFlameThrowingAbility = class(TBreathAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
  end;

  { TTouchAbility (instance size 40, VMT 5571EF48) }
  TTouchAbility = class(TAdjustableAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetCombatMode(Owner: TAbilityOwner): TCombatMode; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function GetTouchAttack(Level: Integer): Shortint; virtual; { +10C }
    function CombatTouchRole(Source: TCombatUnit; Target: TCombatObject): Boolean; virtual; { +110 }
    function CombatTouchRoleProbability(Source: TCombatUnit; Target: TCombatObject): Single; virtual; { +114 }
    function TouchRoleProbability(Source, Target: TAbstractUnit): Single; virtual; { +118 }
    function CanTouch(Source, Target: TCombatObject): Boolean; virtual; { +11C }
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; virtual; { +120 }
    procedure fcValidateMoveOutsideWall(Source, Target: TCombatObject);
  private FHashFit_h2YJZXUZT: THashFit; public property HashFit: THashFit read FHashFit_h2YJZXUZT; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TPossessCA (instance size 20, VMT 5571F0E0; $10 possession succeeded) }
  TPossessCA = class(TSingleTargetCA)
  public
    FSuccessful: Boolean; { $10 }
    F_PossessCA_11: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Initialize(SourceID, TargetID: Byte; Successful: Boolean);
  private FHashFit_h7ZRNRWVR: THashFit; public property HashFit: THashFit read FHashFit_h7ZRNRWVR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TPossessAbility (instance size 40, VMT 5571F1B4) }
  TPossessAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    function GetTouchAttack(Level: Integer): Shortint; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    function CreatePossessCA(Source, Target: TCombatObject): TPossessCA;
  private FHashFit_h7JSOKNZJ: THashFit; public property HashFit: THashFit read FHashFit_h7JSOKNZJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TPossessedAbilityData (instance size 16, VMT 5571F350; $0C source experience) }
  TPossessedAbilityData = class(TAbilityData)
  public
    FSourceExperience: Integer; { $0C }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
  private FHashFit_h0VZZYPZR: THashFit; public property HashFit: THashFit read FHashFit_h0VZZYPZR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TPossessedAbility (instance size 40, VMT 5571F424) }
  TPossessedAbility = class(TPossessAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    procedure CombatObjectDestroyed(CombatObject: TCombatObject); override;
    class function AbilityDataClass: TEObjectClass; override;
  private FHashFit_h0HSXUTJL: THashFit; public property HashFit: THashFit read FHashFit_h0HSXUTJL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWebCA (instance size 20, VMT 5571F5C4; $10 successful) }
  TWebCA = class(TSingleTargetCA)
  public
    FSuccessful: Boolean; { $10 }
    F_WebCA_11: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Initialize(SourceID, TargetID: Byte; Successful: Boolean);
  private FHashFit_h7QXQTWMY: THashFit; public property HashFit: THashFit read FHashFit_h7QXQTWMY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWebAbility (instance size 40, VMT 5571F690) }
  TWebAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    function GetTouchAttack(Level: Integer): Shortint; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CreateWebCA(Source, Target: TCombatObject): TWebCA;
  private FHashFit_h3QTJYLJW: THashFit; public property HashFit: THashFit read FHashFit_h3QTJYLJW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEntangleCA (instance size 20, VMT 5571F824; $10 successful) }
  TEntangleCA = class(TSingleTargetCA)
  public
    FSuccessful: Boolean; { $10 }
    F_EntangleCA_11: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Initialize(SourceID, TargetID: Byte; Successful: Boolean);
  private FHashFit_h5WSKTXOM: THashFit; public property HashFit: THashFit read FHashFit_h5WSKTXOM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEntangleAbility (instance size 40, VMT 5571F8F8) }
  TEntangleAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    function GetTouchAttack(Level: Integer): Shortint; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CreateEntangleCA(Source, Target: TCombatObject): TEntangleCA;
  private FHashFit_h0XTNVJKS: THashFit; public property HashFit: THashFit read FHashFit_h0XTNVJKS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TInvokeDeathCA (instance size 20, VMT 5571FA98; $10 successful) }
  TInvokeDeathCA = class(TSingleTargetCA)
  public
    FSuccessful: Boolean; { $10 }
    F_InvokeDeathCA_11: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Initialize(SourceID, TargetID: Byte; Successful: Boolean);
  private FHashFit_h2WNTPYQM: THashFit; public property HashFit: THashFit read FHashFit_h2WNTPYQM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TInvokeDeathAbility (instance size 40, VMT 5571FB74) }
  TInvokeDeathAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function GetTouchAttack(Level: Integer): Shortint; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    function CreateCA(Source, Target: TCombatObject): TInvokeDeathCA;
  private FHashFit_h6MZVLLLQ: THashFit; public property HashFit: THashFit read FHashFit_h6MZVLLLQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TTurnUndeadCA (instance size 24, VMT 5571FD18) }
  TTurnUndeadCA = class(TDamageCA)
  protected
    function GetSuccessfull: Boolean;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  public
    class function ClassID: Integer; override;
    property Successfull: Boolean read GetSuccessfull;
  end;

  { TTurnUndeadAbility (instance size 40, VMT 5571FDFC) }
  TTurnUndeadAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    function GetLevel(Owner: TAbilityOwner): Integer; override;
    function GetSkillPoints(Owner: TAbilityOwner): Integer; override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function CanExpand(Owner: TAbilityOwner): Boolean; override;
    function ExpandCost(Owner: TAbilityOwner): Integer; override;
    function ExpandName(Owner: TAbilityOwner): string; override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    class function AbilityDataClass: TEObjectClass; override;
    function GetTouchAttack(Level: Integer): Shortint; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    function GetLevelName(Level: Integer): string;
    function GetTurnUndeadDamage(Level: Integer): Shortint;
    function CreateTurnUndeadCA(Source, Target: TCombatObject): TTurnUndeadCA;
  private FHashFit_h1ZVPJXKP: THashFit; public property HashFit: THashFit read FHashFit_h1ZVPJXKP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TRoundAttackAbility (instance size 40, VMT 5571FFA0) }
  TRoundAttackAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
  private FHashFit_h6YZTUKQP: THashFit; public property HashFit: THashFit read FHashFit_h6YZTUKQP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCommandedAbilityData (instance size 28, VMT 55720144;
    $0C ability ID, $10 commander ID, $14 command ability ID, $18 original combat player) }
  TCommandedAbilityData = class(TAbilityData)
  public
    FAbilityID: Integer; { $0C }
    FSourceID: Byte; { $10 }
    F_CommandedAbilityData_11: array[0..2] of Byte;
    FCommandAbilityID: Integer; { $14 }
    FOriginalCombatPlayer: Byte; { $18 }
    F_CommandedAbilityData_19: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
  private FHashFit_h00BPTLPY: THashFit; public property HashFit: THashFit read FHashFit_h00BPTLPY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCommandedAbility (instance size 40, VMT 55720218) }
  TCommandedAbility = class(TAdjustableAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    procedure CombatObjectDestroyed(CombatObject: TCombatObject); override;
    procedure CombatDone(CombatObject: TCombatObject); override;
    class function AbilityDataClass: TEObjectClass; override;
  private FHashFit_h3SZUWLZL: THashFit; public property HashFit: THashFit read FHashFit_h3SZUWLZL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCommandCA (instance size 24, VMT 557203A0; $10 ability ID, $14 success) }
  TCommandCA = class(TSingleTargetCA)
  public
    FAbilityID: Integer; { $10 }
    FSuccessful: Boolean; { $14 }
    F_CommandCA_15: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Initialize(SourceID, TargetID: Byte; Successful: Boolean);
  private FHashFit_h0JWQMRXU: THashFit; public property HashFit: THashFit read FHashFit_h0JWQMRXU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCommandAbilityData (instance size 20, VMT 55720474;
    $0C ability ID, $10 commanded combat-unit IDs) }
  TCommandAbilityData = class(TAbilityData)
  public
    FAbilityID: Integer; { $0C }
    FCommandedUnits: TByteList; { $10 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
    function CommandingTargetPriority(Combat: TCombat): Integer;
    function CommandingTargetStrength(Combat: TCombat): Integer;
  private FHashFit_h07NXYYSN: THashFit; public property HashFit: THashFit read FHashFit_h07NXYYSN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCommandAbility (instance size 44, VMT 55720544; $28 commanded ability ID) }
  TCommandAbility = class(TTouchAbility)
  public
    FCommandedAbilityID: Integer; { $28 }
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetAbilityType: TAbilityType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure CombatObjectDestroyed(CombatObject: TCombatObject); override;
    procedure CombatDone(CombatObject: TCombatObject); override;
    class function AbilityDataClass: TEObjectClass; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    procedure Command(Source, Target: TCombatUnit); virtual; { +124 }
    function CreateCommandCA(Source, Target: TCombatUnit): TCommandCA; virtual; { +128 }
    procedure ResetCommandedUnits(Source: TCombatUnit); virtual; { +12C }
    procedure Uncommand(Target: TCombatUnit); virtual; { +130 }
  private FHashFit_h08WWXZQW: THashFit; public property HashFit: THashFit read FHashFit_h08WWXZQW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDominatedAbility (instance size 40, VMT 557206F0) }
  TDominatedAbility = class(TCommandedAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TDominateAbility (instance size 44, VMT 55720878) }
  TDominateAbility = class(TCommandAbility)
  protected
    function GetTouchAttack(Level: Integer): Shortint; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TCharmedAbility (instance size 40, VMT 55720A28) }
  TCharmedAbility = class(TCommandedAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TCharmAbility (instance size 44, VMT 55720BAC) }
  TCharmAbility = class(TCommandAbility)
  protected
    function GetTouchAttack(Level: Integer): Shortint; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CanTouch(Source, ATarget: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
  end;

  { TSeducedAbility (instance size 40, VMT 55720D54) }
  TSeducedAbility = class(TCommandedAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;

  { TSeduceAbility (instance size 44, VMT 55720ED8) }
  TSeduceAbility = class(TCommandAbility)
  protected
    function GetTouchAttack(Level: Integer): Shortint; override;
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CanTouch(Source, ATarget: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
  end;

  { TSelfDestructCA (instance size 24, VMT 55721084) }
  TSelfDestructCA = class(TDamageCA)
  protected
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TSelfDestructAbility (instance size 40, VMT 5572116C) }
  TSelfDestructAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures; override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    function CreateSelfDestructCA(Source, Target: TCombatObject): TSelfDestructCA;
  private FHashFit_h3ULPVQYP: THashFit; public property HashFit: THashFit read FHashFit_h3ULPVQYP; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TWallCrushingAbility (instance size 40, VMT 55721314) }
  TWallCrushingAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures; override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
  private FHashFit_h6XKKTZNL: THashFit; public property HashFit: THashFit read FHashFit_h6XKKTZNL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { THealingCA (instance size 16, VMT 557214BC) }
  THealingCA = class(TSingleTargetCA)
  protected
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  public
    class function ClassID: Integer; override;
    procedure Initialize(SourceID, TargetID: Byte);
  end;

  { THealingAbilityData (instance size 16, VMT 55721590; $0C enabled) }
  THealingAbilityData = class(TAbilityData)
  private
    FEnabled: Boolean; { $0C }
  protected
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    function GetAbilityID: Integer; override;
  public
    class function ClassID: Integer; override;
    property Enabled: Boolean read FEnabled write FEnabled;
  end;

  { THealingTE (instance size 32, VMT 55721660; $10/$18 unit IDs, $14/$1C players) }
  THealingTE = class(TTokenEvent)
  public
    FSourceID: Integer; { $10 }
    FSourcePlayer: Byte; { $14 }
    F_HealingTE_15: array[0..2] of Byte;
    FTargetID: Integer; { $18 }
    FTargetPlayer: Byte; { $1C }
    F_HealingTE_1D: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult; override;
  private FHashFit_h7TTYPYLK: THashFit; public property HashFit: THashFit read FHashFit_h7TTYPYLK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { THealingUnitSelector (instance size 44, VMT 55721720) }
  THealingUnitSelector = class(TUnitSelector)
  public
    function CanSelectUnit(AUnit: TAbstractUnit): Boolean; override;
    function Select: Boolean; override;
  end;

  { THealingAbility (instance size 40, VMT 557217BC) }
  THealingAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    function GetEnabled(Owner: TAbilityOwner): Boolean; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    procedure NewTurn(Owner: TAbilityOwner; Player: Shortint); override;
    function Activate(Owner: TAbilityOwner; var Reason: string): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    class function AbilityDataClass: TEObjectClass; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    procedure SetEnabled(Owner: TAbilityOwner; Enabled: Boolean);
    function GetHealHitPoints(Target: TCombatObject): Integer;
    function CreateHealingCA(Source, Target: TCombatObject): THealingCA;
    function HealUnit(AUnit: TAbstractUnit): Boolean;
  private FHashFit_h8STYWTXU: THashFit; public property HashFit: THashFit read FHashFit_h8STYWTXU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDispelMagicCA (instance size 20, VMT 55721958; $10 dispelled enchantment IDs) }
  TDispelMagicCA = class(TSingleTargetCA)
  public
    FEnchantmentIDs: TIntegerList; { $10 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Generate(Source, Target: TCombatObject; DispelMana: Integer);
  private FHashFit_h2NQPSZNX: THashFit; public property HashFit: THashFit read FHashFit_h2NQPSZNX; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDispelMagicAbilityCA (instance size 20, VMT 55721A34) }
  TDispelMagicAbilityCA = class(TDispelMagicCA)
  protected
    procedure Execute(Combat: TCombat); override;
  public
    class function ClassID: Integer; override;
  end;

  { TDispelMagicAbilityTE (instance size 32, VMT 55721B1C;
    $10/$14 source unit ID/player, $18/$1C target unit ID/player) }
  TDispelMagicAbilityTE = class(TTokenEvent)
  public
    FSourceID: Integer; { $10 }
    FSourcePlayer: Byte; { $14 }
    F_DispelMagicAbilityTE_15: array[0..2] of Byte;
    FTargetID: Integer; { $18 }
    FTargetPlayer: Byte; { $1C }
    F_DispelMagicAbilityTE_1D: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult; override;
  private FHashFit_h4MQXTXPR: THashFit; public property HashFit: THashFit read FHashFit_h4MQXTXPR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDispelMagicAbilityData (instance size 16, VMT 55721BF0; $0C enabled, $0D level) }
  TDispelMagicAbilityData = class(TAbilityData)
  private
    FEnabled: Boolean; { $0C }
    FLevel: Byte; { $0D }
  protected
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    function GetAbilityID: Integer; override;
  public
    class function ClassID: Integer; override;
    property Enabled: Boolean read FEnabled write FEnabled;
    property Level: Byte read FLevel;
  end;

  { TDispelMagicAbilityUnitSelector (instance size 44, VMT 55721CC8) }
  TDispelMagicAbilityUnitSelector = class(TUnitSelector)
  public
    function CanSelectUnit(AUnit: TAbstractUnit): Boolean; override;
    function Select: Boolean; override;
  end;

  { TDispelMagicAbility (instance size 40, VMT 55721D78) }
  TDispelMagicAbility = class(TTouchAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    function GetLevel(Owner: TAbilityOwner): Integer; override;
    function GetEnabled(Owner: TAbilityOwner): Boolean; override;
    function GetSkillPoints(Owner: TAbilityOwner): Integer; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    procedure NewTurn(Owner: TAbilityOwner; Player: Shortint); override;
    function Activate(Owner: TAbilityOwner; var Reason: string): Boolean; override;
    function CanExpand(Owner: TAbilityOwner): Boolean; override;
    function ExpandCost(Owner: TAbilityOwner): Integer; override;
    function ExpandName(Owner: TAbilityOwner): string; override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; override;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); override;
    class function AbilityDataClass: TEObjectClass; override;
    function CanTouch(Source, Target: TCombatObject): Boolean; override;
    function CanTouchUnit(Source, Target: TAbstractUnit): Boolean; override;
    procedure SetEnabled(Owner: TAbilityOwner; Enabled: Boolean);
    function GetDispelMana(Owner: TAbilityOwner): Integer;
    function GetLevelName(Level: Integer): string;
    function CreateCA(ASource: TCombatUnit; Target: TCombatObject): TDispelMagicAbilityCA; { 5576D52C }
  private FHashFit_h7YYUMXVN: THashFit; public property HashFit: THashFit read FHashFit_h7YYUMXVN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TLeadershipAbilityData (instance size 24, VMT 55721F1C; $10 external level, $14 source name) }
  TLeadershipAbilityData = class(TMultiLevelAbilityData)
  public
    FExternalLevel: Byte;  { $10 }
    F_LeadershipAbilityData_11: array[0..2] of Byte;
    FExternalSource: string;  { $14 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
  private FHashFit_h8UXQMYOV: THashFit; public property HashFit: THashFit read FHashFit_h8UXQMYOV; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TLeadershipAbility (instance size 48, VMT 55722008) }
  TLeadershipAbility = class(TMultiLevelAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetAttack(Owner: TAbilityOwner): Shortint; override;
    function GetDefense(Owner: TAbilityOwner): Shortint; override;
    function GetLevel(Owner: TAbilityOwner): Integer; override;
    function GetSourceName(Owner: TAbilityOwner): string; override;
    function GetInherent(Owner: TAbilityOwner): Boolean; override;
    function CanExpand(Owner: TAbilityOwner): Boolean; override;
    class function AbilityDataClass: TEObjectClass; override;
    function GetLevelName(Level: Integer): string; override;
    procedure SetExternalSource(Owner: TAbilityOwner; Level: Byte; SourceName: string);
    procedure ResetExternalSource(Owner: TAbilityOwner);
  private FHashFit_h3ZWUVRZK: THashFit; public property HashFit: THashFit read FHashFit_h3ZWUVRZK; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitEnchantment (instance size 32, VMT 55722198; $18 unit ID, $1C ability ID) }
  TUnitEnchantment = class(TEnchantment)
  public
    FUnitID: Integer;  { $18 }
    FEnchantmentAbilityID: Integer;  { $1C }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetName: string; override;
    function GetBinding: string; override;
    function GetAIUpkeepPriority: Integer; override;
    procedure GetLocation(var X, Y, L: Shortint); override;
    function Dispel: Boolean; override;
    procedure Select; override;
  private FHashFit_h0KOPMZTU: THashFit; public property HashFit: THashFit read FHashFit_h0KOPMZTU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitEnchantmentAbilityData (instance size 20, VMT 55722284; $0C ability ID, $0E duration, $0F player, $10 enchantment) }
  TUnitEnchantmentAbilityData = class(TAbilityData)
  public
    FEnchantmentAbilityID: Word;
    FEnchantmentDuration: ShortInt; { $0E; -1 is permanent }
    FEnchantmentPlayerIndex: ShortInt; { $0F }
    FEnchantment: TUnitEnchantment; { $10 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetAbilityID: Integer; override;
    procedure SetEnchantment(Enchantment: TUnitEnchantment);
  private FHashFit_h3SJLJKJM: THashFit; public property HashFit: THashFit read FHashFit_h3SJLJKJM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitEnchantmentAbility (instance size 40, VMT 55722364) }
  TUnitEnchantmentAbility = class(TAdjustableAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetName(Owner: TAbilityOwner): string; override;
    function GetSourceName(Owner: TAbilityOwner): string; override;
    procedure NewTurn(Owner: TAbilityOwner; Player: Shortint); override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    procedure NewCombatTurn(CombatObject: TCombatObject; Player: Shortint); override;
    procedure CombatDone(CombatObject: TCombatObject); override;
    class function AbilityDataClass: TEObjectClass; override;
    function GetDurationMode: TDurationMode; virtual;
    function GetDuration(Owner: TAbilityOwner): Byte; virtual; { +110 }
    function GetAIUpkeepPriority(Owner: TAbstractUnit): Integer; virtual;
    function GetTotalDuration: Shortint; virtual;
    function CreateEnchantment: TUnitEnchantment; virtual;
  private FHashFit_h0WRSXWXW: THashFit; public property HashFit: THashFit read FHashFit_h0WRSXWXW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TConstructionControl (instance size 8, VMT 5572250C) }
  TConstructionControl = class(TEObject)
  public
    procedure GetInfo(AUnit: TAbstractUnit; var Text: string; var Gold, Days: Integer); virtual;  { +04C }
    function CanConstruct(AUnit: TAbstractUnit; var Reason: string): Boolean; virtual;
    function Construct(AUnit: TAbstractUnit): Boolean; virtual;  { +054 }
    class function ID: Integer; virtual;  { +058 }
  end;

  { TConstructionControlList (instance size 12, VMT 557225EC) }
  TConstructionControlList = class(TENode)
  private
    function GetConstructionControl(Index: Integer): TConstructionControl;
  public
    function FindID(ID: Integer): TConstructionControl;
    property ConstructionControl[Index: Integer]: TConstructionControl read GetConstructionControl; default;
  end;

  { TConstructAbility (instance size 44, VMT 55722700; $28 construction controls) }
  TConstructAbility = class(TAdjustableAbility)
  private
    FConstructionControls: TConstructionControlList; { $28 }
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    destructor Destroy; override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    function CanActivate(Owner: TAbilityOwner; var Reason: string): Boolean; override;
    procedure RegisterConstructionControl(Control: TConstructionControl);
    property ConstructionControls: TConstructionControlList read FConstructionControls;
  end;

  { TCosmeticSurgeryEnchantment (instance size 36, VMT 55722888) }
  TCosmeticSurgeryEnchantment = class(TUnitEnchantment)
  public
    FFaceIndex: Integer; { $20 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function GetName: string; override;
  private FHashFit_h0QVSWSNM: THashFit; public property HashFit: THashFit read FHashFit_h0QVSWSNM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCosmeticSurgeryAbility (instance size 40, VMT 55722988) }
  TCosmeticSurgeryAbility = class(TUnitEnchantmentAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateEnchantment: TUnitEnchantment; override;
  end;

  { TSpellCastingAbility (instance size 48, VMT 55722B30) }
  TSpellCastingAbility = class(TMultiLevelAbility)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; override;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); override;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; override;
    function CanActivate(Owner: TAbilityOwner; var Reason: string): Boolean; override;
    function Expand(Owner: TAbilityOwner): Boolean; override;
    function Remove(Owner: TAbilityOwner): Boolean; override;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); override;
    procedure tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues); override;
    function GetLevelName(Level: Integer): string; override;
    function CanCastBreachWallSpell(AUnit: TAbstractUnit): Boolean;
    function AICanCastCombatSpell(Source: TCombatUnit): Boolean;
  private FHashFit_h3JZQOSOY: THashFit; public property HashFit: THashFit read FHashFit_h3JZQOSOY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TSpellControlType = set of (sctGlobal, sctCombat); { ot=1 }
  { TSpellCC (instance size 32, VMT 55722D0C) }
  TSpellCC = class(TFastCombatCommand)
  private
    FSpellID: Integer; { $1C }
  protected
    function GetName: string; override;
  public
    property SpellID: Integer read FSpellID write FSpellID;
  end;

  TUnitSpellData_HashFit_h04NNJXPW = array[0..1] of Integer; TUnitSpellData = TUnitSpellData_HashFit_h04NNJXPW; { Name suffix fitted to the export hash: the original declaration is not known. }
  TSpellCombatInfo = packed record
    Attack, Damage: Shortint;
    DamageTypes: TDamageTypes;
    RepeatCount, Range, Radius: Shortint;
    TargetTypes: TCombatTargetType;
  end;

  { TSpell (instance size 52, VMT 55722D7C; $08 name, $0C control types,
    $10 spell ID, $14 base mana cost, $20 sphere, $21 level, $22 type,
    $24 text, $28 sounds, $2C images; $18/$1C/$30 remain unresolved Integers) }
  TSpell = class(TEObject)
  public
    FSpellName: string; { $08 }
    FSpellControlTypes: TSpellControlType; { $0C }
    F_Spell_0D: array[0..2] of Byte;
    FSpellID: Integer;
    FBaseManaCost: Integer;
    FResearchCost: Integer; { $18; 557D5EE7 }
    FManaUpkeep: Integer; { $1C }
    FMagicSphere: TMagicSphere; { $20 }
    FSpellLevel: Byte;
    FSpellType: TSpellType; { $22; stGlobal guard at 557792E8 }
    F_Spell_23: array[0..0] of Byte;
    FSpellText: TStringList; { $24 }
    FCastSounds: TSFXLibrary; { $28 }
    FCastImages: TImageSequenceList; { $2C }

    FCastDuration: Integer; { $30 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure PlayDefaultCastEffects(Player, X, Y, Layer: Shortint); virtual; { +04C }
    function ExecuteTE(Event: TSpellTE; Source: TAbstractUnit; ExecuteCount: Integer): Boolean; virtual;  { +050 }
    function CreateCastSpellAction: TAICastSpellAction; virtual;  { +054 }
    procedure SetupCastSpellAction(Source: TAbstractUnit; Action: TAICastSpellAction); virtual;  { +058 }
    procedure AIPrefetchCastSpellActions(Source: TAbstractUnit; Actions: TAICastSpellActionList); virtual;  { +05C }
    function AIExecuteCastSpellAction(Source: TAbstractUnit): Boolean; virtual;  { +060 }
    function GetEnabled: Boolean; virtual; { +064 }
    function CanActivate(Source: TAbstractUnit; var MessageText: string): Boolean; virtual;  { +068 }
    function Activate(Source: TAbstractUnit): Boolean; virtual;  { +06C }
    function CanActivateCombat(Source: TAbstractUnit; var Reason: string): Boolean; virtual; { $070 }
    function ActivateCombat(Source: TAbstractUnit): Boolean; virtual; { $074 }
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; virtual;  { +078 }
    procedure GetCombatInfo(Source: TAbstractUnit; var Info: TSpellCombatInfo); virtual; { +07C }
    function GetCombatDamageValue(Source, Target: TCombatObject): Integer; virtual;  { +080 }
    procedure GetCombatDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); virtual;  { +084 }
    procedure tcGetDamageValueEx(Source, Target: TCombatObject; var Values: TAbilityDamageValues); virtual;  { +088 }
    function tcGetDamageValue(Source, Target: TCombatObject): Integer; virtual; { +08C; 00418831 }
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); virtual;  { +090 }
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; virtual;  { +094 }
    procedure fcGetDamageValueEx(Source, Target: TCombatObject; WallSituation: TWallSituation; var Values: TAbilityDamageValues); virtual;  { +098 }
    procedure CastingDone(Source: TAbstractUnit; Mana: Integer);
    procedure CombatCastingDone(Source: TCombatObject; Mana: Integer);
    procedure CombatSpellCast(Source: TCombatUnit);
    function AIRequestCastSpellExpense(Source: TAbstractUnit; Budget, Mana, Upkeep: Integer): Boolean;
    function AICastSpellExpenseMade(Source: TAbstractUnit; Budget, Mana, Upkeep: Integer): Boolean;
  end;

  { TSpellControl (instance size 12, VMT 55722E94; $08 registered-spell list) }
  TSpellControl = class(TEObject)
  public
    FRegisteredSpells: TList; { $08 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetCount: Integer;
    function GetSpell(Index: Integer): TSpell;

    procedure RegisterSpell(Spell: TSpell);
    procedure UnregisterSpell(Spell: TSpell);
    procedure UnregisterSpellID(SpellID: Integer);
    procedure UnregisterAll;
    procedure ListSpells(SpellStrings: TStrings; Spheres: TMagicSpheres);
    function GetRandomSpell(MinLevel, MaxLevel: Integer; Spheres: TMagicSpheres): Integer;
  private FHashFit_h7MUSSVSQ: THashFit; public property HashFit: THashFit read FHashFit_h7MUSSVSQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TSpellList (instance size 8, VMT 55722F54; $04 spell list) }
  TSpellList = class(TObject)
  public
    FSpells: TList; { $04 }
    destructor Destroy; override;
    constructor Create;
    function GetSpell(Index: Integer): TSpell;
    function GetCount: Integer;
    procedure Add(Spell: TSpell);
    procedure Delete(Index: Integer);
    procedure Clear;
    procedure SortOnName;
    procedure SortOnLevel;
  end;

  { TSpellTE (instance size 32, VMT 55722FC4; $10 spell ID, $14 source ID, $18 player, $1C mana) }
  TSpellTE = class(TTokenEvent)
  public
    FEventSpellID: Integer;
    FEventSourceID: Integer;
    FEventPlayerIndex: Byte;
    F_SpellTE_19: array[0..2] of Byte;
    FEventMana: Integer;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult; override;
    function Validate(Source: TAbstractUnit): Boolean; virtual;  { +050 }
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; virtual;  { +054  }
    procedure PlayDefaultCastEffects(Unused1, Unused2: Integer); virtual;  { +058 }
    procedure Initialize(SpellID: Integer; PlayerIndex: Byte; SourceID, Mana: Integer);
    function GetSource: TAbstractUnit;
  end;

  { TSpellCaster (instance size 20, VMT 5572308C; $08 spell ID, $0C source ID, $10 refcount) }
  TSpellCaster = class(TEObject)
  public
    FCasterSpellID: Integer;
    FCasterSourceID: Integer;
    FCasterRefCount: Integer;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function AddRef: Integer; override;
    function Release: Integer; override;
    function CanCast(var Reason: string): Boolean; virtual; { +04C }
    function Cast: Boolean; virtual; { +050 }
    function GetSource: TAbstractUnit;
  private FHashFit_h7RKOKRTL: THashFit; public property HashFit: THashFit read FHashFit_h7RKOKRTL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCombatSpellCaster (instance size 20, VMT 55723154; $08 spell ID, $0C source ID, $10 refcount) }
  TCombatSpellCaster = class(TEObject)
  public
    FCombatCasterSpellID: Integer; { $08 }
    FCombatCasterSourceID: Integer; { $0C }
    FCombatCasterRefCount: Integer;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function AddRef: Integer; override;
    function Release: Integer; override;
  private FHashFit_h8QTUUZUQ: THashFit; public property HashFit: THashFit read FHashFit_h8QTUUZUQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TSpellCastEventLog (instance size 32, VMT 55723220; $18 unit ID, $1C spell ID) }
  TSpellCastEventLog = class(TEventLog)
  private
    FUnitID: Integer; { $18 }
    FSpellID: Integer; { $1C }
  protected
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    function GetText: string; override;
  public
    class function ClassID: Integer; override;
    function Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean; override;
    procedure ViewLocation; override;
  private FHashFit_h3MPYMOYV: THashFit; public property HashFit: THashFit read FHashFit_h3MPYMOYV; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSpellCaster (instance size 28, VMT 55723318; $14 target-unit users, $18 selection bits) }
  TUnitSpellCaster = class(TSpellCaster)
  public
    FTargetUnits: TUnitUserList; { $14 }
    FSelectionMask: Byte;
    FAllowMultipleTargets: Boolean; { $19 }
    FValidSelection: Byte; { $1A }
    F_UnitSpellCaster_1B: Byte;
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CanCast(var Reason: string): Boolean; override;
    function Cast: Boolean; override;
    procedure SetSelection(Selection: Byte);
    function GetSelectionCount: Integer;
    function GetRequiredMana: Integer;
    function GetRequiredDays: Integer;
    function Valid: Boolean;
  private FHashFit_h5PVMSNTR: THashFit; public property HashFit: THashFit read FHashFit_h5PVMSNTR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSpellTE (instance size 52, VMT 557233E8;
    $20 target IDs, $24 target users, $28 target player, $2C spell data) }
  TUnitSpellTE = class(TSpellTE)
  public
    FTargetUnitIDs: TIntegerList; { $20 }
    FTargetUnits: TUnitUserList; { $24 }
    FTargetPlayer: Byte; { $28 }
    F_UnitSpellTE_29: array[0..2] of Byte;
    FSpellData: TUnitSpellData; { $2C }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function Validate(Source: TAbstractUnit): Boolean; override;
    function Process(Source: TAbstractUnit; ExecuteCount: Integer): Boolean; override;
    procedure Initialize(SpellID: Integer; Source: TAbstractUnit; Targets: TUnitList; Mana: Integer);
  private FHashFit_h8UVKORKZ: THashFit; public property HashFit: THashFit read FHashFit_h8UVKORKZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSpellCA (instance size 32, VMT 557234B8;
    $0C spell ID, $10/$11 source/target IDs, $14 spell data, $1C mana) }
  TUnitSpellCA = class(TCombatAction)
  public
    FSpellID: Integer; { $0C }
    FSourceID: Byte; { $10 }
    FTargetID: Byte; { $11 }
    F_UnitSpellCA_12: array[0..1] of Byte;
    FSpellData: TUnitSpellData; { $14 }
    FMana: Integer; { $1C }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h0MTKJRSU: THashFit; public property HashFit: THashFit read FHashFit_h0MTKJRSU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSpell (instance size 68, VMT 55723590;
    $34 multiple targets, $38 range, $3C dispel resistance, $40 AI value) }
  TUnitSpell = class(TSpell)
  public
    FAllowMultipleTargets: Boolean; { $34 }
    F_UnitSpell_35: array[0..2] of Byte;
    FTargetRange: Integer; { $38 }
    FUnitDispelResistance: Byte; { $3C }
    F_UnitSpell_3D: array[0..2] of Byte;
    FAIValue: Integer; { $40 }
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure AIPrefetchCastSpellActions(Source: TAbstractUnit; Actions: TAICastSpellActionList); override;
    function AIExecuteCastSpellAction(Source: TAbstractUnit): Boolean; override;
    function Activate(Source: TAbstractUnit): Boolean; override;
    function CanActivateCombat(Source: TAbstractUnit; var Reason: string): Boolean; override;
    function CreateCA(Source, Target: TCombatObject; ChargeMana: Boolean): TCombatAction; override;
    procedure GetCombatInfo(Source: TAbstractUnit; var Info: TSpellCombatInfo); override;
    function ValidTargetUnit(Source, Target: TAbstractUnit): Boolean; virtual;  { +09C }
    procedure ValidateUnitSelection(Source: TAbstractUnit; Targets: TUnitList; var Selection: Byte); virtual; { +0A0; 5577ACB0 }
    procedure SetupUSC(Caster: TUnitSpellCaster; Source: TAbstractUnit; Targets: TUnitList); virtual; { +0A4; 5577AD34 }
    function CastSpell(Source: TAbstractUnit; Targets: TUnitList): Boolean; virtual; { +0A8 }
    function ValidTargetParty(Source: TAbstractUnit; Party: TArmyHS): Boolean; virtual; { +0AC }
    procedure TargetPartySelected(Source: TAbstractUnit; Party: TArmyHS); virtual; { +0B0; 5577B1DC }
    function ExecuteSpell(Source, Target: TAbstractUnit; Mana: Integer; var Data: TUnitSpellData): Boolean; virtual;  { +0B4 }
    function CreateCAEx(Source, Target: TCombatObject; Mana: Integer): TUnitSpellCA; virtual; { +0B8; 5577B370 }
    procedure ExecuteCA(Combat: TCombat; Action: TUnitSpellCA); virtual; { +0BC }
    function AIRetrieveOptimalTargetUnit(Source: TAbstractUnit; Targets: TUnitList; var Target: TAbstractUnit; var Priority: Integer): Boolean; virtual; { +0C0; 5577B460 }
    procedure OnValidateTarget(Control: TTargetSelectionControl; X, Y, L: Shortint; var Valid: Boolean); { 5577AE80 }
    procedure OnTargetSelectionChange(Sender: TObject); { 5577AF58 }
    procedure ResetTargetSelection; { 5577AFF0 }
    procedure SetupTargetSelection(Source: TAbstractUnit; Control: TTargetSelectionControl); { 5577B014 }
  private FHashFit_h0GPTSSVR: THashFit; public property HashFit: THashFit read FHashFit_h0GPTSSVR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TResearchSpellAIPA (instance size 20, VMT 557236C4) }
  TResearchSpellAIPA = class(TAIPlayerAction)
  public
    class function Priority: Integer; override;
    function Process: Boolean; override;
  end;
  { TAICastSpellAction (instance size 28, VMT 557237A8) }
  TAICastSpellAction = class(TEObject)
  public
    FSourceUnitID: Integer; { $08 }
    FSpellID: Integer; { $0C }
    F_AICastSpellAction_10: array[0..7] of Byte;
    FPriority: Integer; { $18 }
  private FHashFit_h1XUVSOPJ: THashFit; public property HashFit: THashFit read FHashFit_h1XUVSOPJ; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TAICastSpellActionList (instance size 12, VMT 55723874) }
  TAICastSpellActionList = class(TENode)
  protected
    function GetCastSpellActions(Index: Integer): TAICastSpellAction; { 5577B8D4 }
    procedure SortOnPriority; { 5577B8EC }
  public
    property CastSpellActions[Index: Integer]: TAICastSpellAction read GetCastSpellActions; default;
  end;
  { TCastSpellAIPA (instance size 40, VMT 55723984) }
  TCastSpellAIPA = class(TAIPlayerAction)
  public
    FState: Integer; { $14 }
    FCastingHeroes: TIntegerList; { $18 }
    FIdleHeroes: TIntegerList; { $1C }
    FPendingHeroes: TIntegerList; { $20 }
    FCastSpellActions: TAICastSpellActionList; { $24 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function Priority: Integer; override;
    function Activate: Boolean; override;
    function Process: Boolean; override;
    procedure PrefetchCastSpellActions(Hero: THero); { 5577BA54 }
    function CastingHeroesMax: Integer; { 5577BAE8 }
    procedure ProcessStates; { 5577BB00 }
  private FHashFit_h7JTOOMQQ: THashFit; public property HashFit: THashFit read FHashFit_h7JTOOMQQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }
