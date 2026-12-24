{ Interface declaration run owned by P5. }
  { TEmailGame (instance size $20, VMT 55714BAC).
    $08 name; $0C unique local ID; $10 unique ID; $14 security ID;
    $18 email address; $1C last day (not serialized by the original). }
  TEmailGame = class(TEObject)
  public
    FName: string; { $08 }
    FUniqueLocalID: Integer; { $0C }
    FUniqueID: Integer; { $10 }
    FSecurityID: Integer; { $14 }
    FEmailAddress: string; { $18 }
    FLastDay: Integer; { $1C }
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    class function ClassID: Integer; override;
  private FHashFit_h4YQUUPTY: THashFit; public property HashFit: THashFit read FHashFit_h4YQUUPTY; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TEmailGameList (instance size 12, VMT 55714C84) }
  TEmailGameList = class(TENode)
  private
    function GetEmailGames(Index: Integer): TEmailGame;
  public
    function IndexOfUniqueLocalID(ID: Integer): Integer;
    property EmailGames[Index: Integer]: TEmailGame read GetEmailGames; default;
  end;

  { TEmailGameControl (instance size $0C, VMT 55714D84). $08 games. }
  TEmailGameControl = class(TEObject)
  public
    FGames: TEmailGameList; { $08 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    function CreateUniqueLocalID: Integer;
    procedure Load;
    procedure Save;
    function FindEmailGame(Game: TEmailGame): TEmailGame;
    function EmailGameRestarted(Game: TEmailGame): Boolean;
    function GenerateSecurityID: Integer;
    function UpdateGame(Game: TEmailGame): Boolean;
    function CreateEmailGame(Name, EmailAddress: string): TEmailGame;
    procedure ValidateIncommingGame(const FileName: string; var Destination: string);
  private FHashFit_h6VJQLROV: THashFit; public property HashFit: THashFit read FHashFit_h6VJQLROV; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TRestartGameEventLog (instance size 40, VMT 55714E4C) }
  TRestartGameEventLog = class(TMessageEventLog)
  protected
    function GetText: string; override;
    function Execute(Mode: Boolean; Trigger: TExecuteTrigger; Done: TExecuteDoneEvent): Boolean; override;
  public
    class function ClassID: Integer; override;
  private FHashFit_h6MLNPMQQ: THashFit; public property HashFit: THashFit read FHashFit_h6MLNPMQQ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

  { TSMTPEventLog (instance size $34, VMT 55714F58). $24 message. }
  TSMTPEventLog = class(TEventLog)
  public
    FToAddress: string; { $18 } FFileName: string; { $1C } FSubject: string; { $20 }
    FMessage: TStringList; { $24 }
    FSuccess: Boolean; { $28 } FReserved29: array[0..2] of Byte; FFromAddress: string; { $2C } FError: string; { $30; 0044DD66 }
    destructor Destroy; override;
    constructor Create(AOwner: Engine.TECustomNode); override;
  private FHashFit_h05QPNWKO: THashFit; public property HashFit: THashFit read FHashFit_h05QPNWKO; end; { Name suffix fitted to the export hash: the original declaration is not known. }

