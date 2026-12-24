{ Interface declaration run owned by P1. }

  { TUnitCategoryList (instance size 16, VMT 55711230) }
  TUnitCategoryList = class(TList)
  protected
    function GetCategory(Index: Integer): TUnitIndexList;
  public
    destructor Destroy; override;
    procedure Clear;
    procedure SortUnits;
    procedure AddUnit(Category, UnitIndex: Integer);
    property Category[Index: Integer]: TUnitIndexList read GetCategory; default;
  end;

  { TUnitSelectionControl (instance size 80, VMT 557112B4) }
  TUnitSelectionControl = class(TStringList)
  public
    FMinimumLevel: Byte;  { $2C }
    FMaximumLevel: Byte;  { $2D }
    FAlignments: TAlignments;  { $2E }
    F_UnitSelectionControl_2F: array[0..0] of Byte;
    FRacesEnabled: TBitList;  { $30 }
    FTypesEnabled: TBitList;  { $34 }
    FRaceUnits: TUnitCategoryList;  { $38 }
    FTypeUnits: TUnitCategoryList;  { $3C }
    FAllUnits: TUnitIndexList;  { $40 }
    FSelectedUnitIndex: Integer;  { $44 }
    FShowEmptyCategories: Boolean;  { $48 }
    FShowRaceCategories: Boolean;  { $49 }
    FShowTypeCategories: Boolean;  { $4A }
    FShowAllCategory: Boolean;  { $4B }
    FSelectedHero: THero;  { $4C }
    destructor Destroy; override;
    constructor Create;
    procedure SetSelectedUnitIndex(Value: Integer);
    procedure SetSelectedHero(Value: THero);
    function GetUnitCategoryList(Category: Shortint): TUnitIndexList;
    function GetUnitCategoryEnabled(Category: Shortint): Boolean;
    procedure SetUnitCategoryEnabled(Category: Shortint; Value: Boolean);
    procedure Reset;
    procedure DisableAllCategories;
    procedure UpdateSelection;
  private FHashFit_h2PLZTWJR: THashFit; public property HashFit: THashFit read FHashFit_h2PLZTWJR; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSelector (instance size 44, VMT 557113B8) }
  TUnitSelector = class(TObject)
  public
    FReferences: Integer;  { $04 }
    FPlayer: Shortint;  { $08 }
    F_UnitSelector_09: array[0..2] of Byte;
    FCaption: string; { $0C }
    FUnits: TUnitUserList;  { $10 }
    FSelection: Byte;  { $14 }
    FCanceled: Boolean;  { $15 }
    FSelectable: Byte;  { $16 }
    F_UnitSelector_17: array[0..0] of Byte;
    FSourceUnitID: Integer; { $18 }
    FOnSelect: TNotifyEvent;  { $1C }
    FOnCancel: TNotifyEvent;  { $24 }
    destructor Destroy; override;
    procedure SetSelection(Value: Byte); virtual;
    function CanSelectUnit(A1: TAbstractUnit): Boolean; virtual; { +004 }
    procedure Setup(Source: TAbstractUnit; Units: TUnitList); virtual; { 5574D804: Source+$18/$24. }
    function CanSelect(var Error: string): Boolean; virtual;
    function Select: Boolean; virtual; { +010 }
    procedure Cancel; virtual;
    constructor Create;  { draft }
    function AddRef: Integer;
    function Release: Integer;
    function GetSelectionCount: Integer;
  private FHashFit_h00ESTVMS: THashFit; public property HashFit: THashFit read FHashFit_h00ESTVMS; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TUnitSelectorAAI (instance size 32, VMT 55711454) }
  TUnitSelectorAAI = class(TActivateAbilityInfo)
  private
    FUnitSelector: TUnitSelector; { $1C }
  protected
    procedure SetUnitSelector(Value: TUnitSelector);
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    destructor Destroy; override;
    property UnitSelector: TUnitSelector read FUnitSelector write SetUnitSelector;
  end;

