{ Part of the interface of AoWE. }
  TP3PackedDamageTypes = packed record
    Value: TDamageTypes;
  end;
  TCombatViewerStatus = set of (vsInitialized, vsPlaying, vsPaused); { ot=1 }
  { TCombatViewer (instance size $1C, VMT 55716040):
    $04 FStatus; $08 FCombat; $0C FDelay; $0D FSpeed; $10 FPosition; $14 FTime; $18 FLogbook. }
  TCombatViewer = class(TObject)
  public
    FStatus: TCombatViewerStatus;
    F_CombatViewer_05: array[0..2] of Byte;
    FCombat: TCombat;  { $08 }
    FDelay: Byte;
    FSpeed: Byte;
    F_CombatViewer_0E: array[0..1] of Byte;
    FPosition: Integer;
    FTime: Integer;
    FLogbook: TCombatLogbook;  { $18 }
    destructor Destroy; override;
    constructor Create;
    procedure Initialize(Logbook: TCombatLogbook);
    procedure Finalize;
    function GetEndPosition: Integer;
    procedure SetSpeed(Speed: Byte);
    procedure SetPosition(Position: Integer);
    procedure Play;
    procedure Pause;
    procedure Update;
    procedure ShowObject(CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
    procedure ShowFieldObject(CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc);
    procedure ShowFightingObjects(Frame, X, Y: Integer; const Surface: TSurfaceDesc);
    procedure DefaultShowFightingObjects(Source, Target: TCombatObject; Frame, X, Y: Integer; const Surface: TSurfaceDesc);
  end;

  { TCombatAction: instance size $0C, VMT 557160B4; $08 FRefCount. }
  TCombatAction = class(TEObject)
  public
    FRefCount: Integer;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function AddRef: Integer; override;
    function Release: Integer; override;
    function GetName: string; virtual;  { +04C }
    procedure Execute(Combat: TCombat); virtual; abstract;  { +050 }
    function Play(Viewer: TCombatViewer): Boolean; virtual; abstract;  { +054 }
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); virtual;  { +058 }
    procedure ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); virtual;  { +05C }
    procedure ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc); virtual;  { +060 }
  end;

  TSingleTargetMode = set of (smDefensive); { ot=1 }
  { TSingleTargetCA: instance size $10, VMT 557161CC;
    $0C FMode; $0D FSourceID; $0E FTargetID. }
  TSingleTargetCA = class(TCombatAction)
  public
    FMode: TSingleTargetMode;
    FSourceID: Byte;
    FTargetID: Byte;
    F_SingleTargetCA_0F: array[0..0] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure ShowFieldObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure ShowFightingObjects(Viewer: TCombatViewer; Frame, X, Y: Integer; const Surface: TSurfaceDesc); override;
    function GetDefensive: Boolean;
    procedure SetDefensive(Defensive: Boolean); { 557299E4; 557666F6 }
  private FHashFit_h1SPJXWLY: THashFit; public property HashFit: THashFit read FHashFit_h1SPJXWLY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TDamageCombatActionMode = set of (dmShowInverted); { ot=1 }
  { TDamageCA (instance size $18, VMT 557162F4):
    $10 FDamage; $11 FDamageTypes; $13 FEffects; $15 FDamageTaken.
    The two damage sets are deliberately unaligned packed fields. }
  TDamageCA = class(TSingleTargetCA)
  public
    FDamage: Byte;  { $10 }
    FDamageTypes: TP3PackedDamageTypes;
    FEffects: TP3PackedDamageTypes;
    FDamageDone: Byte;  { $15 }

    F_DamageCA_16: array[0..1] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
    procedure Setup(SourceID, TargetID, Damage: Byte; Effects, DamageTypes: TDamageTypes; Defensive: Boolean); virtual;  { +064 }
    procedure Generate(Source, Target: TCombatObject; Attack, Damage: Shortint; ADamageTypes: TDamageTypes); virtual;
    procedure GenerateEx(Source, Target: TCombatObject; Attack, Damage: Shortint; ADamageTypes: TDamageTypes; DamageMode: Byte); virtual; { +06C }
  private FHashFit_h5NMTLWZN: THashFit; public property HashFit: THashFit read FHashFit_h5NMTLWZN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TDamageEffectCA: instance size $14, VMT 557163D0; $10 FDamageType. }
  TDamageEffectCA = class(TSingleTargetCA)
  private
    FDamageType: TDamageType; { $10 }
  protected
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure Execute(ACombat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
    procedure ShowObject(Viewer: TCombatViewer; CombatObject: TCombatObject; Frame, Direction, X, Y: Integer; const Surface: TSurfaceDesc); override;
  public
    class function ClassID: Integer; override;
    procedure Initialize(SourceID, TargetID: Byte; DamageType: TDamageType; Defensive: Boolean);
    property DamageType: TDamageType read FDamageType;
  end;

  { TUpdateHeaderCA (instance size 16, VMT 557164AC) }
  TUpdateHeaderCA = class(TCombatAction)
  public
    FHeader: string;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h2SMYRYQZ: THashFit; public property HashFit: THashFit read FHashFit_h2SMYRYQZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TNewCombatTurnCA (instance size 16, VMT 5571659C) }
  TNewCombatTurnCA = class(TCombatAction)
  public
    FCombatPlayer: Byte;
    F_NewCombatTurnCA_0D: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h6JQURJRN: THashFit; public property HashFit: THashFit read FHashFit_h6JQURJRN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TNewCombatRoundCA (instance size 12, VMT 5571667C) }
  TNewCombatRoundCA = class(TCombatAction)
  protected
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  public
    class function ClassID: Integer; override;
  end;

  { TCombatObjectTurnDoneCA (instance size 16, VMT 5571675C) }
  TCombatObjectTurnDoneCA = class(TCombatAction)
  public
    FCombatObjectID: Byte;
    F_CombatObjectTurnDoneCA_0D: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h1SOZKNOT: THashFit; public property HashFit: THashFit read FHashFit_h1SOZKNOT; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TMoveWallMode = (mwmOutside, mwmInside);  { ot=1 }
  { TMoveWallCA (instance size 16, VMT 55716880) }
  TMoveWallCA = class(TCombatAction)
  public
    FCombatObjectID: Byte;
    FInsideWall: Byte;
    F_MoveWallCA_0E: array[0..1] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h8KZQKJTY: THashFit; public property HashFit: THashFit read FHashFit_h8KZQKJTY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TFleeCA (instance size 16, VMT 55716954) }
  TFleeCA = class(TCombatAction)
  public
    FObjectID: Byte; { $0C }
    F_FleeCA_0D: array[0..2] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    procedure Execute(Combat: TCombat); override;
    function Play(Viewer: TCombatViewer): Boolean; override;
  private FHashFit_h5OKORJUS: THashFit; public property HashFit: THashFit read FHashFit_h5OKORJUS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCombatActionList (instance size 12, VMT 55716A20) }
  TCombatActionList = class(TEReferenceNode)
  public
    function GetCombatActions(Index: Integer): TCombatAction;
  end;

  { TCombatParty (instance size 28, VMT 55716B24) }
  TCombatParty = class(TEObject)
  public
    FArmy: TArmy; { $08; 00435D7C }
    FX: Integer;
    FY: Integer;
    FL: Integer;
    FWall: Byte; { $18 }
    FPosition: Byte;
    FPlayerIndex: Byte; { $1A; 00435472 }
    F_CombatParty_1B: array[0..0] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure Activate(Combat: Integer);
    procedure Deactivate(Combat: Integer);  { signature guessed }
  end;

  { TCombatPartyList (instance size 12, VMT 55716BE4) }
  TCombatPartyList = class(TENode)
  public
    function GetControlStyle: Engine.TEControlStyles; override;
    function CreateParty(Combat: Integer; Position, CombatPlayerIndex: Byte; X, Y, L, Army: Integer): TCombatParty;
    function GetParty(Position: Byte): TCombatParty;
    procedure Activate(Combat: Integer);
    procedure Deactivate(Combat: Integer);
  end;

  { TCombatPlayer (instance size 12, VMT 55716CE8) }
  TCombatPlayer = class(TEObject)
  public
    FPlayer: Shortint; { $08 }

    FIndependentRelation: Byte; { $09 }
    FSideIndex: Byte; { $0A }
    F_CombatPlayer_0B: array[0..0] of Byte;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
  private FHashFit_h3PUNYRMZ: THashFit; public property HashFit: THashFit read FHashFit_h3PUNYRMZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TCombatPlayerList (instance size 12, VMT 55716DA8) }
  TCombatPlayerList = class(TENode)
  public
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetPlayers(Index: Shortint): TCombatPlayer;
    function IndexOfPlayer(PlayerNumber: Byte): Integer;
    function IndexOf(PlayerNumber, Relation: Byte): Integer;
    procedure Delete(Index: Integer);
  private FHashFit_h7QNNKNVV: THashFit; public property HashFit: THashFit read FHashFit_h7QNNKNVV; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TCombatData (instance size $54, VMT 55716EAC):
    $22 damage set; $28/$2C/$40 byte lists; $34 objects; $38 players;
    $3C parties; $44 round; $48 header string; $4D Boolean; $50 combat wall. }
  TCombatData = class(TEObject)
  public
    FX: Integer; { $08 }
    FY: Integer; { $0C }
    FL: Integer; { $10 }
    FAttackerX: Integer; { $14; 557496FD }
    FAttackerY: Integer; { $18; 557496FD }
    FAttackerL: Integer; { $1C; 557496FD }
    FTerrainAndOverlayTypes: array[0..1] of Byte;
    FImmunityTypes: TDamageTypes;
    FAttackerPlayer: Shortint; { $24 }
    FDefenderPlayer: Shortint; { $25 }
    F_CombatData_26: array[0..1] of Byte;
    FInvolvedLeaders: Integer;
    FDefeatedLeaders: Integer;
    FCombatResult: Byte;
    FCurrentPlayer: Byte; { $31; 5574491F }
    F_CombatData_32: array[0..1] of Byte;
    FCombatObjects: TENode; { $34 }
    FPlayers: TCombatPlayerList; { $38 }
    FParties: TCombatPartyList; { $3C }
    FTurnOrder: TByteList; { $40; 557448C1 }
    FRound: Integer; { $44; 55744564 }
    FHeader: string; { $48 }
    FWallType: Byte; { $4C }
    FWallBreached: Boolean; { $4D }
    F_CombatData_4E: array[0..1] of Byte;
    FWall: TCombatWall; { $50 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure Clear; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    function GetSideLeaderInvolved(Side: Byte): Boolean;
    function GetCount: Integer;
    function GetObjects(Index: Integer): TCombatObject;
    function IndexOfID(ID: Integer): Integer;
    function FindID(ID: Integer): TCombatObject;
    function FindPosition(Position: Byte): TCombatObject;
    procedure AddObject(CombatObject: TCombatObject);
  end;
  { TCombatLogbook: instance size $1C, VMT 55716F7C; $08 FRefCount;
    $0C FInitialData; $10 FFinalData; $14 FActions; $19 result flag. }
  TCombatLogbook = class(TEObject)
  public
    FRefCount: Integer;
    FInitialData: TCombatData;  { $0C }
    FFinalData: TCombatData;  { $10 }
    FActions: TCombatActionList;  { $14 }
    FCombatResult: TCombatResult;  { $18 }
    FPlayerEliminated: Boolean;
    F_CombatLogbook_1A: array[0..1] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function AddRef: Integer; override;
    function Release: Integer; override;
    procedure Clear; override;
    procedure SetInitialData(Data: TCombatData);
    procedure SetFinalData(Data: TCombatData);
  end;
  TCombatStatus = set of (cExecuting, cActivated, cLogCombatActions); { ot=1 }
  TCombatExecutedEvent = procedure(pCombat: TCombat) of object;
  TCombatPlaceID = (cpiNone, cpiExplorationSite, cpiNoneAdjacent);  { ot=1 }
  { TCombat (instance size $4C, VMT 55717114):
    $08 FCombatStatus; $0C FCombatData; $10 FNextCOID; $14 FResult;
    $18 FLogbook; $1C/$20 FSides; $24 FExecutedEvents; $28 FExecutedLock;
    $2C FOnExecuted; $34 FTerminated; $38 FOnTerminated; $40 FVisibilityMode. }
  TCombat = class(TEObject)
  public
    FStatus: TCombatStatus; { $08 }

    F_Combat_09: array[0..2] of Byte;
    FCombatData: TCombatData;  { $0C }

    FNextCOID: Integer;
    FCombatResult: TCombatResult; { $14 }


    F_Combat_15: array[0..2] of Byte;
    FLogbook: TCombatLogbook; { $18 }
    FSides: array[csAttacker..csDefender] of TCombatSide;  { $1C..$20 }
    FExecutedEvents: TEventList;  { $24 }
    FExecutedLock: Integer;
    FOnExecuted: TCombatExecutedEvent;
    FTerminated: Boolean;
    F_Combat_35: array[0..2] of Byte;
    FOnTerminated: TNotifyEvent; { 00451897: EndCombat also receives a form sender. }
    FExplorationSite: Byte; { $40 }

    F_Combat_41: array[0..2] of Byte;
    FItems: TEObject; { $44; item list or prisoners army }
    F_Combat_48: array[0..3] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Clear; override;
    procedure UpdateStatus; virtual;  { +04C }
    procedure ObjectDestroyed(CombatObject: TCombatObject); virtual;  { +050; 55727554 }
    procedure ObjectSideChanged(CombatObject: TCombatObject); virtual;  { +054; 55727510 }
    function CreateCombatUnit: TCombatUnit; virtual; { +058; 557445F0 }
    function CreateCombatPlayer: TCombatPlayer; virtual; { +05C; AoWTCPCK 004295C4 }
    function Setup(AttackerPlayerNumber, AttackerRelation: Byte; AttackerX, AttackerY, AttackerL: Integer; DefenderPlayerNumber, DefenderRelation: Byte; X, Y, L: Integer; LogActions: Boolean): Boolean; virtual;  { +060 }
    function Execute: TCombatResult; virtual;  { +064 }
    procedure Initialize; virtual;  { +068 }
    procedure Finalize; virtual;  { +06C }
    procedure Activate; virtual;  { +070 }
    procedure Deactivate; virtual;  { +074 }
    procedure NewTurn(CombatPlayerIndex: Byte); virtual;  { +078 }
    procedure NewRound; virtual;  { +07C }
    function GetLogCombatActions: Boolean;  { }
    procedure SetLogCombatActions(LogCombatActions: Byte);  { }
    function GetRound: Integer;  { }
    procedure ExecuteCombatAction(Action: TCombatAction);
    function PlayerTypeInvolved(Types: TPlayerTypes): Boolean;
    function CreateUniqueCOID: Byte;  { }
    procedure UpdateSidesSettings;  { }
    procedure NextTurn;  { }
    procedure Terminate;  { }
    procedure CheckTerminate;  { }
    procedure SetLogbookHeader(Header: string);  { }
    procedure AddAdjacentArmies;  { }
    function GetPartyPosition(X, Y, Layer: Integer): Byte;
    function AddCombatPlayer(PlayerNumber, IndependentRelation: Byte; Side: TCombatSideIndex): Byte;
    function AddArmy(Army: TArmy; Side: TCombatSideIndex; X, Y, L: Integer): TCombatParty;
    function AddArmyEx(Army: TArmy; Side: TCombatSideIndex; X, Y, L: Integer; Position: Byte): TCombatParty;
    procedure AddEmptyArmy(PlayerNumber, IndependentRelation: Byte; X, Y, L: Integer);  { }
    procedure InitDefaultArmies(Army: TArmy; X, Y, L: Integer);
    procedure LockExecuted;  { }
    procedure UnlockExecuted;  { }
    function GetCombatResultText: string;
    function DefendersAvailable: Boolean;  { }
  end;
  { TCombatEventLog: instance size $1C, VMT 557171FC; $18 FLogbook. }
  TCombatEventLog = class(TEventLog)
  public
    FLogbook: TCombatLogbook;  { $18 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
    function GetText: string; override;
    function GetTextColor: TColor; override;
    function GetLeftIcon: Integer; override;
    function GetMiddleIcon: Integer; override;
    function GetRightIcon: Integer; override;
    procedure PlayLoggedSFX(Logbook: TEventLogbook); override;
    function Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean; override;
    procedure ViewLocation; override;
    procedure SetCombatLogbook(Logbook: TCombatLogbook);
  private FHashFit_h6JKQUSPU: THashFit; public property HashFit: THashFit read FHashFit_h6JKQUSPU; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TCombatTypeRequestEventLog (instance size $2C, VMT 557172EC):
    $18 selection; $1B/$1C/$1D location; $20 FTokenEvent; $28 owned object. }
  TCombatTypeRequestEventLog = class(TEventLog)
  public
    FCombatType: TCombatType; { $18 }
    FPlayer: Shortint; { $19 }
    FDefenderPlayer: Shortint; { $1A }
    FX: Shortint; { $1B }
    FY: Shortint; { $1C }
    FL: Shortint; { $1D }
    F_CombatTypeRequestEventLog_1E: array[0..1] of Byte;
    FTokenEvent: TEObject;
    FCreateNewMove: Boolean; { $24 }
    F_CombatTypeRequestEventLog_25: array[0..2] of Byte;
    FArmyID: TArmyID; { $28 }
    destructor Destroy; override;
    function Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean; override;
    procedure SetTokenEvent(Event: TTokenEvent);
    procedure Select(CombatType: TCombatType);
    procedure SetCenterLocation(X, Y, L: Byte);
  private FHashFit_h7TUNKLLV: THashFit; public property HashFit: THashFit read FHashFit_h7TUNKLLV; end; { Name suffix fitted to the export hash: the original declaration is not known. }
