{ Interface declaration run owned by P1. }
  { TStructureConstructionControl (instance size 8, VMT 557246C8) }
  TStructureConstructionControl = class(TConstructionControl)
  protected
    function ValidateLocation(AUnit: TAbstractUnit; var Reason: string): Boolean; virtual; { +05C }
    function StructureResource(AUnit: TAbstractUnit): TStructureResource; virtual; { +060 }
  public
    function CanConstruct(A1: TAbstractUnit; var A2: string): Boolean; override;
    function Construct(AUnit: TAbstractUnit): Boolean; override;
    { conflict: function StructureResource: TStructureResource; virtual; }
  end;

  { TConstructStructureTE (instance size 28, VMT 557247C0) }
  TConstructStructureTE = class(TTokenEvent)
  private
    FUnitID: Integer; { $10 }
    FPlayer: Shortint; { $14 }
    FControlID: Integer; { $18 }
  protected
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
  public
    class function ClassID: Integer; override;
    function Execute(TE: NetworkE.TTokenExecuter): NetworkE.TExecuteResult; override;
  end;

