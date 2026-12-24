unit ScannerFlt;

{ Draft declarations of ScannerFlt, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Scanner input and invalidation follow the original viewport calculations. }

interface
uses
  Forms, Controls, Menus, Classes, AoWE, HSEngine, IvMulti,
  DisplayC, AoWControl, Scanner, MapCtrl, AoWWindow, AOWInterfaceImgLib, AOWWinManager;

type
  TScannerFloater = class;


  { TScannerFloater: instance size $210, VMT 00420E84; published controls
    $1DC..$208, $20C FMap is the editor map observed by the scanner. }
  TScannerFloater = class(TForm)
  published
    Display: TDisplay; { +01DC }
    WindowsDC: TWindows16DC; { +01E0 }
    Manager: TAOWWinManager; { +01E4 }
    Dlg: TAOWWindow; { +01E8 }
    Scanner: TScanner; { +01EC }
    TheMap: TAoWMapControl; { +01F0 }
    ScanTiles: TInterfaceIL; { +01F4 }
    ScanFog: TInterfaceIL; { +01F8 }
    ScanHiLites: TInterfaceIL; { +01FC }
    ScanObj: TInterfaceIL; { +0200 }
    ScanWin: TInterfaceIL; { +0204 }
    Translator: TIvTranslator; { +0208 }
    procedure DisplayResize(Sender: TObject);
    procedure DisplayMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
    procedure DisplayMouseMove(Sender: TObject; Shift: TShiftState; X, Y: Integer);
    procedure DisplayMouseUp(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
    procedure TheMapMapChanged(const Info: TMapChangedInfo);
    procedure DisplayBltSurface(Sender: TObject);
    procedure FormClose(Sender: TObject; var Action: TCloseAction);
    procedure TheMapViewPortChange(Sender: TObject);
    procedure ScannerChangeTileBox(Sender: TObject);
    procedure TheMapScannerIconsChanged(Sender: TObject);
  public
    FMap: TAoWHSMap; { $20C }
    procedure SetMap(Map: TAoWHSMap);
    procedure UpdateLevel;
    procedure ShowScanner;
    destructor Destroy; override;
    constructor Create(AOwner: Classes.TComponent); override;
  end;


var
  ScannerFloater: TScannerFloater;

implementation
uses
  HSMEdit, AoWEMod, MDIForm;

{$R+,Q+}

constructor TScannerFloater.Create(AOwner: Classes.TComponent);
begin
  inherited Create(AOwner);
  Left := 0;
  Top := 90;
  Width := 170;
  Height := 200;
end;


destructor TScannerFloater.Destroy;
begin
  inherited Destroy;
end;


procedure TScannerFloater.SetMap(Map: TAoWHSMap);
begin
  FMap := Map;
  if FMap <> nil then
  begin
    FMap.SetExplorationEnabled(False);
    FMap.SetFogEnabled(False);
    FMap.SetSeatedPlayer(0);
    Scanner.SetMap(AoWHSMap);
    with Manager do
    begin
      WinWidth := Display.BackSurfaceWidth;
      WinHeight := Display.BackSurfaceHeight;
      ReAlign;
    end;
    UpdateLevel;
    TheMapViewPortChange(Self);
  end
  else Hide;
  Display.Invalidate;
end;

procedure TScannerFloater.UpdateLevel;

begin
  if AoWHSMap <> nil then
  begin
    Scanner.SetLevel(AoWHSMap.MapContainer.MapLevels[AoWHSMap.ViewL]);
    with Scanner do
    begin
      FPreviousWidth := 0;
      FIncremental := False;
      FDrawn := False;
      SetSize;
    end;
    Scanner.FUpdateStep := -1;
    Scanner.DrawMap(0, 0, 999, 999);
    Display.Invalidate;
  end;
end;

procedure TScannerFloater.ShowScanner;
begin
  if FMap <> nil then Show;
end;

procedure TScannerFloater.DisplayResize(Sender: TObject);
begin
  with Manager do
  begin
    WinWidth := Display.BackSurfaceWidth;
    WinHeight := Display.BackSurfaceHeight;
    ReAlign;
  end;
  UpdateLevel;
end;


procedure TScannerFloater.DisplayMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin repeat Sender:=Sender; until True; { Runs once; it only sets the register use. }
  Manager.CheckMouseDown(Button, Shift, X, Y);
end;


procedure TScannerFloater.DisplayMouseMove(Sender: TObject; Shift: TShiftState; X, Y: Integer);
begin
  Manager.CheckMouseMove(Shift, X, Y);
end;


procedure TScannerFloater.DisplayMouseUp(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin repeat Sender:=Sender; until True; { Runs once; it only sets the register use. }
  Manager.CheckMouseUp(Button, Shift, X, Y);
end;


procedure TScannerFloater.TheMapMapChanged(const Info: TMapChangedInfo);
begin
  if Info.MapLevel = Scanner.FLevel then
    Scanner.DrawMap(Info.Bounds.Left - 6,
      Info.Bounds.Top - 6,
      Info.Bounds.Right - Info.Bounds.Left,
      Info.Bounds.Bottom - Info.Bounds.Top);
  Display.Invalidate;
end;


procedure TScannerFloater.DisplayBltSurface(Sender: TObject);
var DC: TAbstractDC;
begin
  DC := Display.ActiveDC;
  if DC <> nil then with DC do Manager.DrawSurface(TAbstractDC(Integer(DC) shl 0).GetSurface(1));
end;


procedure TScannerFloater.FormClose(Sender: TObject; var Action: TCloseAction);
begin
  if FMap <> nil then MainForm.ScannerItem.Checked := False;
end;


procedure TScannerFloater.TheMapViewPortChange(Sender: TObject);
begin
  if FMap <> nil then
  begin
    Scanner.SetTLeft(FMap.ViewXhx - 6);
    Scanner.SetTTop(FMap.ViewYhx - 6);
    Scanner.SetTWidth(FMap.ViewWidthHX);
    Scanner.SetTHeight(FMap.ViewHeightHX);
    if FMap.MapContainer.MapLevels[FMap.ViewL] <> Scanner.FLevel then UpdateLevel;
  end;
  Display.Invalidate;
end;

procedure TScannerFloater.ScannerChangeTileBox(Sender: TObject);
begin
  if FMap <> nil then
  with FMap do
  begin
    MainForm.HSMEdit.CenterView(Scanner.FTLeft + Scanner.FTWidth div 2 + 6,
      Scanner.FTTop + Scanner.FTHeight div 2 + 6, ViewL);
    Display.ExecuteBltSurfaceEvent;
  end;
end;


procedure TScannerFloater.TheMapScannerIconsChanged(Sender: TObject);
begin
  Scanner.SetObDrawn(False);
  Display.Invalidate;
end;


end.
