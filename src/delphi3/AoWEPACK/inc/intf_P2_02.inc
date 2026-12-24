{ Part of the interface of AoWE. }
  TSelectedArmyMode = (samDefault, samBuildRoads);  { ot=1 }
  { TSelectedArmy (instance size $28): $18 mode, $1C road builder ID,
    $20 selected graphics references, $24 ignore next mouse-down. }
  TSelectedArmy = class(TMoveSelector)
  public
    FMode: TSelectedArmyMode; { $18 }
    F_SelectedArmy_19: array[0..2] of Byte;
    FRoadBuilderID: Integer; { $1C }
    FSelectedUnitGFX: TIntegerList; { $20 }
    FIgnoreMouseDown: Boolean; { $24; 557632E7 }
    F_SelectedArmy_25: array[0..2] of Byte;
    destructor Destroy; override;
    procedure MouseDownEvent(Sender: TObject); override;
    procedure CalculateMovePath(Index: Integer; X, Y, L: Shortint); override;
    procedure UpdateMoveCursor; override;
    procedure SetCurrentMove(MoveIndex: Integer); override;
    procedure SelectPath(X, Y, L: Shortint); override;
    procedure Unselect; override;
    function ValidateSelection(Field: TAoWMapField): Boolean; override;
    procedure ExecuteMove; override;
    procedure Deactivate; override;
    procedure ShowMovePaths(const Surface: TSurfaceDesc); override;
    constructor Create;
    function AddMoveArmy(ArmyHS: TArmyHS; Selection: Byte): Integer;
    function GetArmyHS: TArmyHS;
    function GetSelection: Byte;
    procedure SetSelection(Selection: Byte);
    function GetMoveTypes: TMoveTypes;
    procedure ResetSelectedUnitGFX;
    procedure UpdateSelectedUnitGFX;
    procedure OnDestroyArmy(Sender: TObject);

    procedure RectangleSelectEvent(Sender: TObject);

    function ValidMultiMoveSelection(Field: TAoWMapField): Boolean;
    procedure ActivateMoveSelection;
    procedure DeactivateMoveSelection;
    procedure Update;
    procedure OutputGroupInfo;
    procedure SetArmyHS(ArmyHS: TArmyHS);
    procedure Select(ArmyHS: TArmyHS);
    procedure SelectBuildRoad(AUnit: TAbstractUnit);
    procedure Center;
    procedure TurnDone;
    procedure ToggleGuard;
  private FHashFit_h4QYULOMV: THashFit; public property HashFit: THashFit read FHashFit_h4QYULOMV; end; { Name suffix fitted to the export hash: the original declaration is not known. }
