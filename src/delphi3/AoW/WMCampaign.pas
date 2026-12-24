unit WMCampaign;

{ World-map campaign classes, page/scenario helpers, and registration from AoW.exe. }

interface

uses
  Classes, Engine, AoWE;

type
  TWMCampaignScenarioPage = class;
  TWMCampaignScenarioPageList = class;
  TWMCampaignScenario = class;
  TWMCampaign = class;

  { TWMCampaignScenarioPage: size $18; $08 image library, $0C image index, $10 heading, $14 text. VMT 0040B804. }
  TWMCampaignScenarioPage = class(TEObject)
  public
    FImageLibrary: string; { $08 }
    { Managed string at $08. }
    FImageIndex: Integer; { $0C }
    { Integer at $0C. }
    FHeading: string; { $10 }
    { Managed string at $10. }
    FText: TStringList; { $14 }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
  end;

  { TWMCampaignScenarioPageList (instance size 12, VMT 0040B8C4) }
  TWMCampaignScenarioPageList = class(TENode)
  public
  end;

  { TWMCampaignScenario: size $3C; $14 image library, $18 path text, $1C description, $20 flag, $24/$28 position, $2C paths, $30/$34 pages, $38 map kind. VMT 0040B9A8. }
  TWMCampaignScenario = class(TAoWCampaignScenario)
  public
    FImageLibrary: string; { $14 }
    { Managed string at $14. }
    FPathDescription: string; { $18 }
    { Managed string at $18. }
    FDescription: string; { $1C }
    { Managed string at $1C. }
    F_WMCampaignScenario_20: Boolean; { $20; 0040BCE7 rwBool }
    F_WMCampaignScenario_21: array[0..2] of Byte;
    FMapX: Integer; { $24 }
    { Integer at $24. }
    FMapY: Integer; { $28 }
    { Integer at $28. }
    FPaths: TIntegerList; { $2C }
    FIntroPages: TWMCampaignScenarioPageList; { $30 }
    FOutroPages: TWMCampaignScenarioPageList; { $34 }
    FMapKind: Byte; { $38 }
    F_WMCampaignScenario_39: array[0..2] of Byte;
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
  end;

  { TWMCampaign: size $40; $34 faction, $38 state, $3C page. VMT 0040BA6C. }
  TWMCampaign = class(TAoWCampaign)
  public
    FFaction: Integer; { $34; 0041D90E }
    FState: Integer; { $38; 0041D968 } FPage: Integer; { $3C; 0041E43C }
    destructor Destroy; override;
    procedure ReadWrite(Stream: Engine.TEStorageStream); override;
    constructor Create(AOwner: Engine.TECustomNode); override;
    class function ClassID: Integer; override;
    procedure Clear; override;
    function CreateScenario: AoWE.TAoWCampaignScenario; override;
    function GetAutoSaveFileName(Auto: AoWE.TCampaignAutoSaveType): string; override;
  end;

function GetCampaignPage(Pages: TWMCampaignScenarioPageList; Index: Integer): TWMCampaignScenarioPage;
function GetCampaignScenario(Campaign: TWMCampaign; Index: Integer): TWMCampaignScenario;
procedure SelectCampaignPath(Campaign: TWMCampaign; Index: Integer);
procedure RegisterWorldMapCampaign(AEngine: TEngine);

var
  AllHeroTypes: THeroTypes = [htHero, htLeader, htHeroLeader, htMerchant]; { AoWE.htAll }

implementation

constructor TWMCampaignScenarioPage.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
  FText := TStringList.Create;
end;

destructor TWMCampaignScenarioPage.Destroy;
begin
  FText.Free;
  inherited Destroy;
end;

class function TWMCampaignScenarioPage.ClassID: Integer;
begin Result := $225002; end;

procedure TWMCampaignScenarioPage.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwStrings(FText, 10);
  Stream.rwString(FHeading, 11);
  if not (smTextOnly in Stream.StorageMode) then Stream.rwString(FImageLibrary, 12);
  Stream.rwInteger(FImageIndex, 13);
end;

function GetCampaignPage(Pages: TWMCampaignScenarioPageList; Index: Integer): TWMCampaignScenarioPage;
begin
  Result := TWMCampaignScenarioPage(Pages.FChildren.List^[Index]);
end;

constructor TWMCampaignScenario.Create(AOwner: Engine.TECustomNode);
var
  I: Integer;
begin
  inherited Create(AOwner);
  FIntroPages := TWMCampaignScenarioPageList.Create(nil);
  FOutroPages := TWMCampaignScenarioPageList.Create(nil);
  for I := 0 to 9 do
  begin
    TWMCampaignScenarioPage.Create(FIntroPages);
    TWMCampaignScenarioPage.Create(FOutroPages);
  end;
  FPaths := TIntegerList.Create;
  FPaths.Default := -1;
end;

destructor TWMCampaignScenario.Destroy;
begin
  FIntroPages.Free;
  FOutroPages.Free;
  FPaths.Free;
  inherited Destroy;
end;

class function TWMCampaignScenario.ClassID: Integer;
begin Result := $225001; end;

procedure TWMCampaignScenario.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  if not (smTextOnly in Stream.StorageMode) then Stream.rwString(FImageLibrary, 12);
  Stream.rwString(FPathDescription, 13);
  Stream.rwString(FDescription, 14);
  Stream.rwBool(F_WMCampaignScenario_20, 15);
  Stream.rwInteger(FMapX, 16);
  Stream.rwInteger(FMapY, 17);
  Stream.rwEObject(FIntroPages, 19);
  Stream.rwEObject(FOutroPages, 20);
  Stream.rwStreamProc(21, FPaths.LoadFromStream, FPaths.SaveToStream);
  Stream.rwData(FMapKind, 1, 22);
end;

constructor TWMCampaign.Create(AOwner: Engine.TECustomNode);
begin
  inherited Create(AOwner);
end;

destructor TWMCampaign.Destroy;
begin
  inherited Destroy;
end;

class function TWMCampaign.ClassID: Integer;
begin Result := $225000; end;

procedure TWMCampaign.ReadWrite(Stream: Engine.TEStorageStream);
begin
  inherited ReadWrite(Stream);
  Stream.rwInteger(FFaction, 30);
end;

function TWMCampaign.CreateScenario: AoWE.TAoWCampaignScenario;
begin
  Result := TWMCampaignScenario.Create(nil);
end;

procedure TWMCampaign.Clear;
begin
  inherited Clear;
end;

function TWMCampaign.GetAutoSaveFileName(Auto: AoWE.TCampaignAutoSaveType): string;
begin
  if Auto = casScenarioFinished then
  begin
    Result := AoWHSMap.FMapName;
    if FFaction = 0 then Result := Result + '_' + TranslateRStr(WonRStr)
    else Result := Result + '-' + TranslateRStr(WonRStr); { Original uses Won for both factions. }
    Result := Result + '.acg';
  end
  else Result := inherited GetAutoSaveFileName(Auto);
end;

function GetCampaignScenario(Campaign: TWMCampaign; Index: Integer): TWMCampaignScenario;
begin
  Result := TWMCampaignScenario(Campaign.FScenarios.GetScenario(Index));
end;

procedure SelectCampaignPath(Campaign: TWMCampaign; Index: Integer);
begin
  if (Index >= 0) and (Index < 3) then
  begin
    Campaign.FState := 2;
    Campaign.FPage := 0;
    Campaign.SelectNextScenario(Campaign.FScenarios.IndexOfID(
      GetCampaignScenario(Campaign, Campaign.FCurrentScenarioID).FPaths[Index]));
    if GetCampaignScenario(Campaign, Campaign.FNextScenarioID).FPaths[3] = -1 then
      GetCampaignScenario(Campaign, Campaign.FNextScenarioID).FPaths[3] :=
        GetCampaignScenario(Campaign, Campaign.FCurrentScenarioID).FPaths[3];
  end;
end;

procedure RegisterWorldMapCampaign(AEngine: TEngine);
begin
  AEngine.RegisterEClasses([TWMCampaignScenarioPage, TWMCampaignScenario, TWMCampaign]);
end;

end.
