{ Part of the interface of AoWE. }
  { TAbilityData (instance size $0C, +$08 FNext, VMT 5570F05C) }
  TAbilityData = class(TEObject)
  public
    FNext: TAbilityData;  { $08 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    function GetAbilityID: Integer; virtual;
  private FHashFit_h2PJUSPQY: THashFit; public property HashFit: THashFit read FHashFit_h2PJUSPQY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TActivateAbilityInfo (instance size 28, VMT 5570F120) }
  TActivateAbilityInfo = class(TEObject)
  public
    FReferences: Integer;  { $08 }
    FUnitID: Integer;  { $0C }
    FAbilityID: Integer;  { $10 }
    F_ActivateAbilityInfo_14: array[0..7] of Byte;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function AddRef: Integer; override;
    function Release: Integer; override;
  private FHashFit_h7QJZWVXN: THashFit; public property HashFit: THashFit read FHashFit_h7QJZWVXN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  TAbilityInfoMode = set of (aimID, aimDescription, aimStatistics, aimStrength); { ot=1 }
  { TAbility: size $24; $08 name, $0C ID, $10 description, $14 cost,
    $18 SFX library, $1C image sequences, $20 selection types. }

  TAbility = class(TEObject)
  public
    FAbilityName: string;  { $08 }
    FAbilityID: Integer;  { $0C }
    FDescription: TStringList;  { $10 }
    FSkillPointCost: Integer;  { $14 }
    FSFXLibrary: TSFXLibrary;  { $18 }
    FImageSequences: TImageSequenceList;  { $1C }
    FSelectionTypes: TAbilitySelectionTypes;  { $20 }
    F_Ability_22: array[0..1] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Execute; virtual;  { +04C }
    function GetHidden: Boolean; virtual;  { +050 }
    function GetAbilityType: TAbilityType; virtual;
    function GetName(Owner: TAbilityOwner): string; virtual;
    function GetAttack(Owner: TAbilityOwner): Shortint; virtual;
    function GetDefense(Owner: TAbilityOwner): Shortint; virtual;
    function GetResistance(Owner: TAbilityOwner): Shortint; virtual;  { +064 }
    function GetDamage(Owner: TAbilityOwner): Shortint; virtual;  { +068 }
    function GetMoveTypes(Owner: TAbilityOwner): TMoveTypes; virtual;  { +06C }
    function GetLevel(Owner: TAbilityOwner): Integer; virtual;
    function GetEnabled(Owner: TAbilityOwner): Boolean; virtual;  { +074 }
    function GetImmunityTypes(Owner: TAbilityOwner): TDamageTypes; virtual;  { +078 }
    function GetProtectionTypes(Owner: TAbilityOwner): TDamageTypes; virtual;  { +07C }
    function GetSkillPoints(Owner: TAbilityOwner): Integer; virtual; { +080 }
    function GetCombatMode(Owner: TAbilityOwner): TCombatMode; virtual;
    function GetWallCombatFeatures(Owner: TAbilityOwner): TWallCombatFeatures; virtual;  { +088 }
    function GetSourceName(Owner: TAbilityOwner): string; virtual;
    function GetInherent(Owner: TAbilityOwner): Boolean; virtual;
    function GetInherentLevel(Owner: TAbilityOwner): Integer; virtual; { $094; AoW 0044719D }
    function GetControlType(Owner: TAbilityOwner): TAbilityControlType; virtual;
    function fcValidRoundDistance(Source, Target: TCombatObject): Boolean; virtual;
    procedure fcPrefetchCombatCommands(Commands: TFastCombatCommandList); virtual;
    function fcExecuteCombatCommand(Source: TCombatObject; Command: TFastCombatCommand): Boolean; virtual;
    procedure NewDay(Owner: TAbilityOwner); virtual;  { +0A8 }
    procedure NewTurn(Owner: TAbilityOwner; Player: Shortint); virtual;
    function CanActivate(Owner: TAbilityOwner; var Reason: string): Boolean; virtual; { +0B0 }
    function Activate(Owner: TAbilityOwner; var Reason: string): Boolean; virtual; { +0B4 }
    function CanActivateCombat(Owner: TAbilityOwner; var Reason: string): Boolean; virtual; { +0B8; 5574EFDC }
    function ActivateCombat(Owner: TAbilityOwner; var Reason: string): Boolean; virtual;
    procedure ListSpells; virtual;  { +0C0 }
    function CanExpand(Owner: TAbilityOwner): Boolean; virtual;
    function ExpandCost(Owner: TAbilityOwner): Integer; virtual; { +0C8 }
    function ExpandName(Owner: TAbilityOwner): string; virtual; { +0CC }
    function Expand(Owner: TAbilityOwner): Boolean; virtual;
    function Remove(Owner: TAbilityOwner): Boolean; virtual;
    function GetDamageValue(Attacker, Defender: TAbstractUnit): Integer; virtual;
    procedure GetDamageValueEx(Attacker, Defender: TAbstractUnit; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); virtual;
    procedure GetOffensiveStrength(Owner: TAbilityOwner; var Strength: Integer; var Types: TDamageTypes); virtual;
    procedure fcGetDamageValueEx(Attacker, Defender: TCombatObject; WallSituation: TWallSituation; var DamageValues: TAbilityDamageValues); virtual;
    function fcGetDamageValue(Source, Target: TCombatObject; Defensive: Boolean): Integer; virtual;
    procedure tcGetDamageValueEx(Attacker, Defender: TCombatObject; var DamageValues: TAbilityDamageValues); virtual; { +0EC }
    function tcGetDamageValue(Source, Target: TCombatObject): Integer; virtual;
    procedure CombatObjectDestroyed(CombatObject: TCombatObject); virtual;  { +0F4 }
    procedure NewCombatTurn(CombatObject: TCombatObject; Player: Shortint); virtual;
    procedure CombatDone(CombatObject: TCombatObject); virtual;
    procedure ListInfo(Text: TStrings; Mode: TAbilityInfoMode); virtual;  { +100 }
    procedure GetCombatInfo(Owner: TAbilityOwner; var Info: TAbilityCombatInfo); virtual;
    class function AbilityDataClass: TEObjectClass; virtual; { class receiver at 5576FE79 }
    procedure ShowInfo(Owner: TAbilityOwner; Font: TImageLibraryFont; X, Y: Integer; const Surface: TSurfaceDesc);
    procedure SetAb(Owner: TAbilityOwner; Index: Integer; Value: Byte);
  private FHashFit_h0BWJNMYU: THashFit; public property HashFit: THashFit read FHashFit_h0BWJNMYU; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TCustomAbilityList: size $10; $08 ability-bit buffer, $0C bit count. }
  TCustomAbilityList = class(TEObject)
  public
    FAbilityBits: Pointer;  { $08 }
    FAbilityCount: Integer;  { $0C }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    procedure Clear; override;
    function GetAbSet(Index: Integer): Boolean; virtual;
    procedure SetAbSet(Index: Integer; Value: Byte); virtual;
    function GetAbCount: Integer; virtual;
    procedure ListAbilitiesEx(Text: TStrings; Types: TAbilitySelectionTypes); virtual;  { +058 }
    procedure SetAbCount(Value: Integer);
    procedure AssignAb(Source: TCustomAbilityList);
    function CompareAb(Source: TCustomAbilityList): Boolean;
    function ComposeAb(Source: TCustomAbilityList): Boolean;
    function GetItemString: string;
    procedure SetItemString(S: string);
  private FHashFit_h4UKXQQYW: THashFit; public property HashFit: THashFit read FHashFit_h4UKXQQYW; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TAbilityList (instance size 16, VMT 5570F4B8) }
  TAbilityList = class(TCustomAbilityList)
  public
  private FHashFit_h5VOYSNTS: THashFit; public property HashFit: THashFit read FHashFit_h5VOYSNTS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TAbilityOwner (instance size $14, +$10 FAbilityData, VMT 5570F588) }
  TAbilityOwner = class(TCustomAbilityList)
  public
    FAbilityData: TAbilityData;  { $10 }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    procedure Clear; override;
    procedure MsgProc(var Msg: Engine.TEMsg; Sender: Engine.TEObject); override;
    procedure SetAbSet(Index: Integer; Value: Byte); override;
    procedure ListAbilitiesEx(Text: TStrings; Types: TAbilitySelectionTypes); override;
    function Execute: Integer; virtual;  { +05C }
    function GetOwnerName: string; virtual;  { +060 }
    function GetAbName(AbilityID: Integer): string; virtual;  { +064 }
    function GetAbAttack(AbilityID: Integer): Shortint; virtual;  { +068 }
    function GetAbDefense(AbilityID: Integer): Shortint; virtual;  { +06C }
    function GetAbResistance(AbilityID: Integer): Shortint; virtual;  { +070 }
    function GetAbDamage(AbilityID: Integer): Shortint; virtual;  { +074 }
    function GetAbMoveTypes(AbilityID: Integer): TMoveTypes; virtual;  { +078 }
    function GetAbProtectionTypes(AbilityID: Integer): TDamageTypes; virtual;  { +07C }
    function GetAbImmunityTypes(AbilityID: Integer): TDamageTypes; virtual;  { +080 }
    function GetAbLevel(AbilityID: Integer): Integer; virtual;  { +084 }
    function GetAbEnabled(AbilityID: Integer): Boolean; virtual;  { +088 }
    function GetAbilitySelectionTypes: TAbilitySelectionTypes; virtual;  { +08C }
    procedure Changed; virtual;  { +090 }
    function ExpandAbility(AbilityID: Integer): Boolean; virtual;
    function RemoveAbility(AbilityID: Integer): Boolean; virtual;  { +098 }
    procedure ValidateOwnerTypeAbilities;
    function GetAbilityData(AbilityID: Integer): TAbilityData;
    procedure AssignAb(Source: TAbilityOwner);
    procedure AddAbilityData(Data: TAbilityData);
    procedure RemoveAbilityData(Data: TAbilityData);
    procedure RemoveAbilityDataID(AbilityID: Integer);
    procedure UpdateDefaultAbilities(Source: TAbilityOwner);

    function GetAbAttackAll: Shortint;
    function GetAbDefenseAll: Shortint;
    function GetAbResistanceAll: Shortint;
    function GetAbDamageAll: Shortint;
    function GetAbMoveTypesAll: TMoveTypes;
    function GetAbWallCombatFeatures: TWallCombatFeatures;
    function GetAbProtectionTypesAll: TDamageTypes;
    function GetAbImmunityTypesAll: TDamageTypes;
    procedure TriggerNewDay;
    procedure TriggerNewTurn(Player: Shortint);
    procedure TriggerNewCombatTurn(Combat: TCombatObject; Player: Shortint);
    procedure TriggerCombatDone(Combat: TCombatObject);
    procedure ListAbilities(Text: TStrings);
  end;

  { TAbilityTypeList (instance size 16, VMT 5570F698) }
  TAbilityTypeList = class(TList)
  private
    function GetAbility(Index: Integer): TAbility;
  public
    property Ability[Index: Integer]: TAbility read GetAbility; default;
  end;

  { TAbilityControl (instance size $20, +$08 FAbilities, +$0C..$1C FAbilitiesByType, VMT 5570F71C) }
  TAbilityControl = class(TEObject)
  public
    FAbilities: TList;  { $08 }
    FAbilitiesByType: array[TAbilityType] of TAbilityTypeList;  { $0C..$1C }

    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function GetCount: Integer;
    function GetAbility(Index: Integer): TAbility;
    procedure RegisterAbility(Ability: TAbility);
    procedure UnregisterAbility(Ability: TAbility);
    procedure UnregisterAll;
    procedure UnregisterAbilityID(ID: Integer);
    procedure ListAbilities(Text: TStrings; Types: TAbilitySelectionTypes);
    procedure ListAbilityInfo(Text: TStrings; SortByName: Boolean; Mode: TAbilityInfoMode);
  private FHashFit_h0LKVZOQQ: THashFit; public property HashFit: THashFit read FHashFit_h0LKVZOQQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }
