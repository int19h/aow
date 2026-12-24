{ Interface declaration run owned by P1. }
  { TStructureAIPA (instance size 28, VMT 5571999C) }
  TStructureAIPA = class(TAIPlayerAction)
  public
    FPhase: Integer; { $14; 557626E3 }
    FStructureIDs: TIntegerList; { $18 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function Activate: Boolean; override;
    function Process: Boolean; override;
  end;
  { TStructurePhase1AIPA (instance size 28, VMT 55719A78) }
  TStructurePhase1AIPA = class(TStructureAIPA)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function Priority: Integer; override;
  end;
  { TStructurePhase2AIPA (instance size 28, VMT 55719B60) }
  TStructurePhase2AIPA = class(TStructureAIPA)
  public
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function Priority: Integer; override;
  end;
  TRecruitmentGroupFinderMode = set of (rcmRecruit, rcmProduce); { ot=1 } TAIGroupControlStatus = set of (gcsActivated, gcsLoop); { ot=1 }
  TAIGroupStatus = set of (agsActivated, agsDone, agsChanged, agsEmpty, agsSplit); { ot=1 }
  TAIGroupTargetStatus = (gtsNone, gtsSetup, gtsExecute, gtsIdle);  { ot=1 }
  TAIGroupTargetType = (attNone, attWander, attDefend);  { ot=1 }
  { TAIGroupProduction (instance size 16, VMT 55719DDC) }
  TAIGroupProduction = class(TEObject)
  public
    FUnit: TAbstractUnit; { $08 } FControl: TProductionControl; { $0C }
  end;
