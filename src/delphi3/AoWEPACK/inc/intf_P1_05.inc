{ Interface declaration run owned by P1. }
  TTargetSelectionStatus = set of (tsActivated, tsVisible); { ot=1 }
  TTargetSelectionMode = set of (tmOwnerDraw, tmFixedLevel, tmValidateDistance, tmExternalFloater); { ot=1 }
  TShowTargetSelectionEvent = procedure(TargetSelection: TTargetSelectionControl; HN: Integer; Xs: Integer; Ys: Integer; const SurfaceDesc: TSurfaceDesc) of object;
  TValidateTargetEvent = procedure(TargetSelection: TTargetSelectionControl; Xt: Shortint; Yt: Shortint; Lt: Shortint; var Valid: Boolean) of object;
  TTargetSelectionChange = (tscNone, tscActivated, tscSelected, tscDeactivated);  { ot=1 }
  { TTargetSelectionControl (instance size 92, VMT 5570E03C) }
  TTargetSelectionControl = class(TObject)
  public
    FImageLibrary: TCustomImageLibrary; { $04 }
    FHNs: TShortIntList; { $08 }
    FStatus: TTargetSelectionStatus; { $0C }
    FTargetMode: TTargetSelectionMode; { $0D }
    F_TargetSelectionControl_0E: array[0..1] of Byte;
    FOnShow: TShowTargetSelectionEvent; { $10 }
    FOnValidateTarget: TValidateTargetEvent; { $18 }
    FRange: Integer; { $20 }
    FSourceX: Integer; { $24 }
    FSourceY: Integer; { $28 }
    FSourceL: Integer; { $2C }
    FSource: TObject; { $30 }
    FOnChange: TEventList; { $34 }
    FChange: TTargetSelectionChange; { $38 }
    FTargetX: Shortint; { $39 }
    FTargetY: Shortint; { $3A }
    FTargetL: Shortint; { $3B }
    FText: TStrings; { $3C }
    FTitle: string; { $40 }
    FCancelText: string; { $44 }
    FSourceUnitID: Integer; { $48; 5577AE93 }
    F_TargetSelectionControl_4C: array[0..3] of Byte;
    FSourceImage: TLibraryImage; { $50 }
    FValidTargetImage: TLibraryImage; { $54 }
    FInvalidTargetImage: TLibraryImage; { $58 }
    destructor Destroy; override;
    constructor Create;
    procedure TriggerOnChangeEvent(Change: TTargetSelectionChange);
    procedure DeselectHS(Sender: TObject);
    procedure MouseDownEvent(Sender: TObject);
    function ValidTarget(X, Y, L: Shortint): Boolean;
    procedure NewFrameEvent(Sender: TObject);
    procedure MouseMoveEvent(Sender: TObject);
    procedure ShowSelection(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc);
    procedure Initialize(A1: TObject);
    procedure Activate;
    procedure Deactivate;
    procedure UnitChanged(AUnit: TObject);
    { TNotifyEvent target passed directly at 55774D17. }
  private FHashFit_h5JTSOTKL: THashFit; public property HashFit: THashFit read FHashFit_h5JTSOTKL; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TAoWHSMapKeyboardMode = (kmDefault, kmCheat);  { ot=1 }
  { TAoWHSMapKeyboard: size $14; $08 cheat text, $0C mode, $10 lock count. VMT 5570E11C. }
  TAoWHSMapKeyboard = class(TEObject)
  private
    FCheatText: string; { $08 }
    FMode: TAoWHSMapKeyboardMode; { $0C }
    FLockCount: Integer; { $10 }
  public
    procedure Lock;
    procedure KeyDown(var Key: Word; Shift: TShiftState); virtual; { $4C }
    procedure Unlock;
    procedure RunDefaultTest;
  end;

  TRectangleSelectEvent = procedure(const SelectionRect: TRect) of object;
  { TAbstractAoWHSMapMouse: size $50; $3C selection rectangle, $4C events. VMT 5570E22C. }
  TAbstractAoWHSMapMouse = class(THSMapMouse)
  public
    FSelectionRectangle: TRect; { $3C..$48; 55792672 }
    FRectangleSelectEvents: TEventList; { $4C; 55774A94 }
    destructor Destroy; override;
    procedure Down(Button: Controls.TMouseButton; Shift: Classes.TShiftState; X, Y: Integer); override;
    procedure Up(Button: Controls.TMouseButton; Shift: Classes.TShiftState; X, Y: Integer); override;
    procedure Move(Shift: Classes.TShiftState; X, Y: Integer); override;
    constructor Create;
    procedure ResetRectangleSelection;
    function GetSelectingRectangle: Boolean;
    procedure StartRectangleSelection(A1: Integer; A2: Integer);
    procedure UpdateRectangleSelection(A1: Integer; A2: Integer);
    procedure StopRectangleSelection(A1: Integer; A2: Integer);
  private FHashFit_h6TNSNOKR: THashFit; public property HashFit: THashFit read FHashFit_h6TNSNOKR; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TAoWHSMapMouse: size $50; no additional fields. VMT 5570E2DC. }
  TAoWHSMapMouse = class(TAbstractAoWHSMapMouse)
  public
  protected function GetCursor: Integer; override;
  public procedure Down(Button: Controls.TMouseButton; Shift: Classes.TShiftState; X, Y: Integer); override;
    procedure Up(Button: Controls.TMouseButton; Shift: Classes.TShiftState; X, Y: Integer); override;
    procedure Move(Shift: Classes.TShiftState; X, Y: Integer); override;
    procedure DblClick; override;
  end;
  { TAbstractAoWHSMap (instance size 216, VMT 5570E37C) }
  { TAbstractAoWHSMap: size $D8; $A4/$A5 current/seated player, $A8 message events,
    $AC message text, $B0 message frame, $B4 FPS, $B8 map-event lock, $BC map events,
    $C0 scanner events, $C4 scanner lock, $C8/$C9 fog/exploration, $CC/$D0 selectors,
    $D6 selector visibility. }
  TAbstractAoWHSMap = class(THSMap)
  public
    FCurrentPlayer: Shortint;  { $A4 }
    FSeatedPlayer: Shortint;  { $A5 }
    FReservedA6: array[0..1] of Byte;
    FShowMessageEvents: TEventList; { $A8 }
    FMessageText: string; { $AC }
    FMessageFrame: Byte; { $B0 }
    { $B1: 3 alignment bytes }
    FFPS: Integer; { $B4 }
    FMapChangedLockCount: Integer; { $B8 }
    FMapChangedEvents: TEventList; { $BC }
    FScannerIconsChangedEvents: TEventList; { $C0 }
    FScannerIconsChangedLockCount: Integer; { $C4 }
    FFogEnabled: Boolean; { $C8 }
    FExplorationEnabled: Boolean; { $C9 }
    FShowGrid: Boolean; { $CA; 55778A78 }
    { $CB: 1 alignment byte }
    FBackHexagonSelector: TCustomFixedVisibleHS; { $CC }
    FFrontHexagonSelector: TCustomFixedVisibleHS; { $D0 }
    FSelectorX: Shortint; { $D4 }
    FSelectorY: Shortint; { $D5 }
    FHexagonSelectorVisible: Boolean; { $D6 }
    { $D7: 1 alignment byte }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateMouse: HSEngine.THSMapMouse; override;
    procedure TriggerTerrainChangedEvent(const R: Windows.TRect; L: Shortint); override;
    procedure ShowBackHexagonSelector(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc); virtual; { $EC }
    procedure ShowFrontHexagonSelector(XhpSurf, YhpSurf: Integer; const SurfaceDesc: TSurfaceDesc); virtual; { $F0 }
    procedure UpdateHexagonSelector; virtual; { $F4 }
    procedure SetSeatedPlayer(A1: Shortint); virtual; { $F8 }
    procedure SetCurrentPlayer(A1: Shortint); virtual; { $FC }
    procedure SetFogEnabled(Value: Boolean); virtual; { $100 }
    procedure SetExplorationEnabled(Value: Boolean); virtual; { $104 }
    procedure DropHeroItem(Hero: THero; Item: TItem); virtual; { $108 }
    function GetHeroItemsOnGround(Hero: THero): TItemList; virtual; { $10C }
    procedure ShowMessage(const Text: string); virtual;
    procedure ShowWarning(const Text: string); virtual;
    procedure UpdateStaticScene; override;
    procedure UpdateDynamicScene; override;
    procedure NewFrame; override;
    procedure PlayCenterAnimation(X, Y, L: Shortint);
    procedure LockMapChangedEvent;
    procedure UnlockMapChangedEvent;
    procedure MapChanged(const R: TRect; L: Integer);
    procedure MapChangedRad(X, Y, L, Radius: Integer);
    procedure InvalidateMap;
    procedure TriggerMapChangedEvent(const R: TRect; L: Integer);
    procedure LockScannerIconsChangedEvent;
    procedure UnlockScannerIconsChangedEvent;
    procedure ScannerIconsChanged(const R: TRect; L: Integer);
    procedure ScannerIconsChangedRad(Xhx, Yhx, Lhx, Radius: Integer);
    procedure InvalidateScannerIcons;
    procedure TriggerScannerIconsChangedEvent(const R: TRect; L: Integer);
    procedure UpdateShowMessage;
    function FogArea(X, Y, Level: Integer; Range: Integer): Boolean;
    function UnFogArea(X, Y, Level: Integer; Range: Integer): Boolean;
    function ExploreArea(X, Y, Level: Integer; Player: Shortint; Range: Integer): Boolean;
    function UnFogExploreArea(X, Y, Level: Integer; Player: Shortint; Range: Integer): TFogExplorationChanged;
    procedure DrawGrid(const SurfaceDesc: TSurfaceDesc);
    { conflict: procedure DrawGrid(const SD: TSurfaceDesc); }
    procedure DrawFog(const SurfaceDesc: TSurfaceDesc);
    { conflict: procedure DrawFog(const SD: TSurfaceDesc); }
    procedure ShowHexagonSelector;
    procedure HideHexagonSelector;
    procedure UpdateFPS(A1: Integer);
    procedure DrawSelectionRect(XhpSurf, YhpSurf: Integer; const R: TRect; const SurfaceDesc: TSurfaceDesc);
    { conflict: procedure DrawSelectionRect(X, Y: Integer; const R: TRect; const SD: TSurfaceDesc); }
  end;
  TMapAreaInfo = record
    Bounds: TRect;
    Level: Integer;
    MapLevel: TMapLevel;
  end; TMapChangedInfo = TMapAreaInfo;
  TShowMessageInfo = record
    Text: string;
    Color: TColor;
  end;
  { TAbstractAoWCombatMap: size $E0; $D8/$DC combat event lists. VMT 5570E548. }
  TAbstractAoWCombatMap = class(TAbstractAoWHSMap)
  public
    FCombatStartedEvents: TEventList; { $D8 }
    FAbilityActivatedEvents: TEventList; { $DC; 5574F004 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  private FHashFit_h5YPTYOYS: THashFit; public property HashFit: THashFit read FHashFit_h5YPTYOYS; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TTutorialControl (instance size 12, VMT 5570E6E4) }
  { TTutorialControl: size $0C; +$08 list of shown message IDs. }
  TTutorialControl = class(TEObject)
  public
    FShownMessages: TIntegerList; { $08 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure ShowMessage(ID: Integer; Immediate, OnceOnly: Boolean);
  private FHashFit_h1WSKPOYT: THashFit; public property HashFit: THashFit read FHashFit_h1WSKPOYT; end; { Name suffix fitted to the export hash: the original declaration is not known. }
  { TStartupSongList: instance size $10; inherited $08 Songs, $0C SongNames. VMT 5570E7AC. }
  TStartupSongList = class(TSonglist)
  protected
    procedure OriginalSongsChanged(Sender: TObject);
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
  end;
  { TAoWHSMap: size $41C; $E4 map name, $F8 heroes, $139 game mode, $13A stream mode,
    $148 fixed leaders, $14B allied victory, $158 day limit, $16C turn order,
    $19C/$1A0 day/turn events, $1D8 event-log locks, $1E8 diplomacy events,
    $22C initial seed, $230 random seed, $238 debug save, $240 communicator,
    $24C..$417 token log Text, $418 logging enabled. VMT 5570E874. }
  TAoWHSMap = class(TAbstractAoWHSMap)
  public
    FSelectedArmy: TSelectedArmy; { $D8 }
    FIgnoreStreamErrors: Boolean; { $DC }
    F_AoWHSMap_DD: array[0..2] of Byte;
    FTargetSelection: TTargetSelectionControl; { $E0 }
    FMapName: string; { $E4 }
    FAuthor: string; { $E8 }
    FSphereCount: Integer; { $EC }
    FDescription: TStringList; { $F0 }
    FItemControl: TItemControl; { $F4 }
    FHeroControl: THeroControl; { $F8 }
    FUnitControl: TUnitControl; { $FC }
    FStructureControl: TStructureControl; { $100; 5575F6CF }
    FIndependentAIMode: TIndependentAIMode; { $104 }
    F_AoWHSMap_105: array[0..2] of Byte;
    FObjectives: TStringList; { $108 }
    FHeroCountMax: Shortint; { $10C }
    F_AoWHSMap_10D: array[0..2] of Byte;
    FStartupSongs: TStartupSongList; { $110 }
    FGameSongs: TSonglist; { $114 }
    FGameStatus: TGameStatus; { $118 }
    FGameResult: TGameResult; { $119 }
    FGameType: TGameType; { $11A }
    F_AoWHSMap_11B: array[0..0] of Byte;
    FCombatMap: TAbstractAoWCombatMap; { $11C }
    FCombat: TCombat; { $120 }
    FTutorialControl: TTutorialControl; { $124 }
    FAIExecuter: TAIExecuter; { $128 }
    FAIPlayerActionManager: TAIPlayerActionManager; { $12C }
    FAIGroupManager: TAIGroupManager; { $130 }
    FKeyboard: TAoWHSMapKeyboard; { $134; 5576374C }
    FUnlimitedMoves: Boolean; { $138 }
    FRequestCombatType: Boolean; { $139 }
    FConnectionType: TPlayerConnectionType; { $13A }
    F_AoWHSMap_13B: array[0..0] of Byte;
    FTextControl: TTextControl; { $13C }
    FPlayers: TPlayerList;  { $140 }
    FRaces: TRaceList;  { $144 }
    FFixedLeaders: Boolean; { $148 }
    FLeadersFixed: Boolean;  { $149; 55786C99 }
    FStartingGame: Boolean; { $14A }
    FAlliedVictory: Boolean; { $14B }
    FVictoryMode: Byte; { $14C }
    FVictoryCondition: TVictoryCondition; { $14D }
    F_AoWHSMap_14E: array[0..1] of Byte;
    FVictoryMana: Integer; { $150 }
    FVictoryGold: Integer; { $154 }
    FDayLimit: Integer; { $158 }
    FTurnTime: Integer; { $15C }
    FTurnTimeElapsed: Integer; { $160 }
    FTurnTimeBeep: Integer; { $164 }
    FTurnTimerStart: Integer; { $168 }
    FTurnOrderMode: TTurnOrderMode; { $16C }
    F_AoWHSMap_16D: array[0..2] of Byte;
    FTurnOrder: TByteList; { $170 }
    FDay: Integer;  { $174 }
    FSessionName: string; { $178 }
    FOnLeaderChanged: TEventList; { $17C; 5578B0B7 }
    FShowIndependentMoves: Boolean; { $180 }
    F_AoWHSMap_181: array[0..2] of Byte;
    FMoveControl: TMoveControl;  { $184 }
    FGlobalMagicControl: TGlobalMagicControl; { $188 }
    FCampaignSettings: TAoWMapCampaignSettings; { $18C }
    FEditorPlayer: Shortint;  { $190, read at $55784FB4 }
    FShowAllPlayers: Boolean; { $191 }
    F_AoWHSMap_192: array[0..1] of Byte;
    FRelationsChangedLockCount: Integer; { $194 }
    FPlayerChangedEvents: TEventList; { $198 }
    FNewDayEvents: TEventList; { $19C }
    FNewTurnEvents: TEventList; { $1A0 }
    FEndTurnEvents: TEventList; { $1A4 }
    FCurrentPlayerChangedEvents: TEventList; { $1A8 }
    FSeatedPlayerChangedEvents: TEventList; { $1AC }
    FCombatEvents: TEventList; { $1B0 }
    FPlayerTerminatedEvents: TEventList; { $1B4 }
    FGameOverEvents: TEventList; { $1B8 }
    FGameTerminatedEvents: TEventList; { $1BC }
    FExitPending: Boolean; { $1C0 }
    F_AoWHSMap_1C1: array[0..2] of Byte;
    FExitEvents: TEventList; { $1C4 }
    FGameOverLockCount: Integer; { $1C8 }
    FExecuteEventLogBuffer: TEventLogList; { $1CC }
    FExecuteEventLogEvents: TEventList; { $1D0 }
    FExecuteEventLogCallBacks: TExecuteEventLogCallBackList; { $1D4 }
    FAILockCount: Integer; { $1D8 }
    FExecuteEventLogDelay: Integer; { $1DC }
    FCosmeticSurgeryEvents: TEventList; { $1E0 }
    FOnActivateAbility: TEventList; { $1E4 }
    FDiplomaticRelationsChangedEvents: TEventList; { $1E8 }
    FUpdateVisibilityEvents: TEventList; { $1EC }
    FEffects: TList; { $1F0 }
    FUpdateVisibilityLockCount: Integer; { $1F4 }
    FVisibilityChanged: Boolean; { $1F8 }
    F_AoWHSMap_1F9: array[0..2] of Byte;
    FArmyUpdateCount: Integer; { $1FC }
    FStructureUpdateCount: Integer; { $200 }
    FUnitUpdateCount: Integer; { $204 }
    FUnitChangedEvents: TEventList; { $208 }
    FArmyChangedEvents: TEventList; { $20C }
    FStructureChangedEvents: TEventList; { $210 }
    FUnitDestroyedEvents: TEventList; { $214 }
    FArmyDestroyedEvents: TEventList; { $218 }
    FStructureDestroyedEvents: TEventList; { $21C }
    FTokenControlActivatedEvents: TEventList; { $220 }
    FCombatMapCreatedEvents: TEventList; { $224 }
    FCombatMapDestroyedEvents: TEventList; { $228 }
    FInitialRandomSeed: Integer; { $22C }
    FDefendersSeed: Integer; { $230 }
    FSynchroniseCount: Integer; { $234 }
    FDebugSave: Boolean; { $238 }
    FPlayMode: TPlayMode; { $239 }
    F_AoWHSMap_23A: array[0..1] of Byte;
    FTokenManager: TTokenManager; { $23C }
    FPlayerCommunicator: TPlayerCommunicator; { $240 }
    FPlayerControl: TPlayerControl; { $244 }
    FUseTurnTimer: Boolean; { $248 }
    FShowUnitShadows: Boolean;  { $249, tested at $55783E36 }
    F_AoWHSMap_24A: array[0..1] of Byte;
    FTokenEventLog: Text; { $24C..$417 }
    FTokenEventLogging: Boolean; { $418 }
    F_AoWHSMap_419: array[0..2] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure MainReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    function CreateMouse: HSEngine.THSMapMouse; override;
    procedure NotifyProgress(const Progress: HSEngine.TMapProgress); override;
    procedure TriggerCombatEvent(Combat: TCombat); virtual;
    procedure TriggerGameTerminatedEvent; virtual;  { +11C draft }
    procedure TriggerPlayerTerminatedEvent(Player: Integer); virtual; { $120 }
    procedure StartNewMap; virtual;  { +124 draft }
    procedure StartLoadedMap; virtual;  { +128 draft }
    procedure TriggerExecuteEventLog(Log: TEventLog; Immediate: Boolean; Done: TExecuteDoneEvent); virtual;
    procedure InitializeNewMap; override;
    function AddMapLevel: Boolean; override;
    function CreateNewMap(Settings: HSEngine.TNewHSMapSettings): Boolean; override;
    procedure NewFrame; override;
    procedure Activate; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure SendMsg(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure DrawDynamicScene(var SD: GFXE.TSurfaceDesc); override;
    function ChangeTerrain(MO: Engine.TEObject; X, Y, L, Radius, TerrainType: Integer): Integer; override;
    function ChangeTerrainEx(MO: Engine.TEObject; X, Y, L, Radius: Integer; ChangeTerrainProc: HSEngine.TChangeTerrainProc; TerrainChangedProc: HSEngine.TTerrainChangedProc): Integer; override;
    procedure StartTokenEventLogging;
    procedure StopTokenEventLogging;
    procedure SynchroniseBegin;
    procedure SynchroniseEnd;
    function GetSynchronised: Boolean;
    procedure OnExecuteTokenEvent(Event: TTokenEvent);
    procedure PlayerDisconnected(Player: Shortint);
    procedure PlayerConnectionLost;
    procedure OnTokenManagerMessage(Manager: TTokenManager; const Msg: string);
    function GetIndependentAIMode: TIndependentAIMode;
    function SaveGame(FileName: string): Boolean;
    procedure SetSeatedPlayer(A1: Shortint); override;
    function TerrainVisible(X, Y, L: Shortint; Radius: Integer): Boolean;
    function Visible(X, Y, L: Shortint; Radius: Integer): Boolean;
    function WatchingTerrain(X, Y, L: Shortint; Radius: Integer): Boolean;
    function Watching(X, Y, L: Shortint; Radius: Integer): Boolean;
    function ValidateTerrainObservation(Player, X, Y, L: Shortint; Radius: Integer): Boolean;
    function ValidateObservation(Player, X, Y, L: Shortint; Radius: Integer): Boolean;
    procedure UnlockGameOverEventCallBack;
    function SelectNextHero: Boolean;
    function SelectNextArmy: Boolean;
    function SelectPrevArmy: Boolean;
    procedure SeatedPlayerChanged;
    procedure BeginUnitUpdate;
    procedure EndUnitUpdate;
    procedure UnitChanged(AUnit: TAbstractUnit);
    procedure UnitDestroyed(AUnit: TAbstractUnit);
    procedure BeginArmyUpdate;
    procedure EndArmyUpdate;
    procedure ArmyChanged(Army: TArmy);
    procedure ArmyDestroyed(Army: TArmy);
    procedure BeginStructureUpdate;
    procedure EndStructureUpdate;
    procedure StructureChanged(Structure: TStructure);
    procedure StructureDestroyed(Structure: TStructure);
    procedure ExecuteExitGame;
    procedure ExitGame(Mode: TExitGameMode; Done: TExitGameCallBack);
    procedure TriggerEndTurnEvent(Player: Shortint);
    procedure ClearExecuteEventLogBuffer;
    procedure ExecuteNextEventLog;
    procedure SetExecuteEventLogDelay(Value: Integer);
    procedure UpdateExecuteEventLogDelay;
    procedure ExecuteEventLogDone(Log: TEventLog);
    procedure LockExecuteEventLog;
    procedure UnlockExecuteEventLog;
    procedure GameOverEventHandled(Player: Shortint);
    procedure ExecuteGameOverEvent(Event: TGameOverEventLog);
    procedure UnlockGameOverEvent;
    procedure LockGameOverEvent;
    procedure GameOver(Player: Shortint; Status: TGameOverStatus);
    procedure VerifyAddOnPacks;  { draft }
    function ValidateMap(Messages: TStrings): Boolean;
    procedure OnStreamError(Stream: TEStorageStream; const Message: string; var Handled: Boolean);
    procedure InitializeMapLevel(Level: Shortint);
    procedure NotifyPlayerChangedEx(X, Y, L, Radius: Integer);
    procedure UpdatePlayerSeen(Player, X, Y, L, SightRadius, Radius: Integer);
    procedure NotifyPlayerChanged(X, Y, L: Integer);
    function VisibleForPlayer(X, Y, Level: Integer; Player: Shortint): Boolean;
    function FoggedForPlayer(X, Y, L: Integer; Player: Shortint): Boolean;
    procedure MouseMoved(Sender: TObject);
    procedure UpdateCursor;  { draft }
    procedure ResetSeatedPlayerView;
    procedure Select(Sprite: THexagonSprite; Center: Boolean);
    procedure PlayerChanged;  { draft }
    procedure TokenControlActivatedEvent(Sender: TObject);
    procedure SetupPlayerControl(Mode: TPlayMode; Connection: TPlayerConnectionType);
    procedure ActivateMsg;  { draft }
    function Random(Range: Integer): Integer;
    procedure GenerateNewTurnOrder;  { draft }
    function EndTurn: Boolean;
    function CancelEndTurn: Boolean;
    procedure LockUpdateVisibility;  { draft }
    procedure UnLockUpdateVisibility;  { draft }
    procedure UpdateVisibility;  { draft }
    procedure ResetMapLevels;  { draft }
    procedure ExecuteNegotiateMove(A1: Integer; A2: Integer; A3: Integer; A4: Integer; A5: Integer);  { draft }
    procedure InitializeCombatMap(A1: TCombat; const FileName: string);
    procedure ReleaseCombatMap;  { draft }
    function CreateCombat(AClassID: Integer): TCombat;
    procedure ShowSeatedPlayerCallBack(Log: TEventLog);
    procedure DestroyCombat;  { draft }
    procedure RetrieveBattleFieldInfo(X, Y, L, Radius: Integer; var Info: TBattleFieldInfo);
    procedure TriggerRelationsChanged;  { draft }
    procedure LockRelationsChanged;  { draft }
    procedure UnlockRelationsChanged;  { draft }
    procedure UpdateTurnTimeBeep;  { draft }
    procedure ResetTurnTimer;  { draft }
    function GetTurnTimeLeft: Integer;
    function GetTurnTimerEnabled: Boolean;
    procedure EnableTurnTimer;  { draft }
    procedure DisableTurnTimer;  { draft }
    procedure ZeroTurnTimer;  { draft }
    procedure CenterOnLeader(Player: Shortint; Select: Boolean; Animate: Boolean);
    procedure PlaceTerrain(X, Y, L, TerrainType, OverlayType: Shortint);
    procedure UpdateEffects;  { draft }
    function AddEffect(EffectType: TworldFXType): TWorldFXHS; { 557ED3A5 }
    { conflict: FGameMode: Byte; }
    { conflict: FTacticalCombatEnabled: Boolean; }
    { conflict: FStreamMode: Byte; }
    { conflict: FTacticalCombatAvailability: TTacticalCombatAvailability; }
    { conflict: FPlayerControl: TPlayerControl; }
    { conflict: FRandomSeed: Integer; }
    { conflict: FTokenManager: TAoWTokenManager; }
    { TArmy.Destroy passes TArmy at 5578C1C9. }
    { conflict: procedure GameOver(A1: Byte; A2: TGameOverStatus); }
  private FHashFit_h2NSPXYNX: THashFit; public property HashFit: THashFit read FHashFit_h2NSPXYNX; end; { Name suffix fitted to the export hash: the original declaration is not known. }
