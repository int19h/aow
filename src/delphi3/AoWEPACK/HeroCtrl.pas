unit HeroCtrl;

{ Draft declarations of HeroCtrl, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  List management, selection and cell rendering are recovered. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, AoWE;

type THashFit = record end;
  THeroSortMode = (hsmName, hsmLevel);
  THeroControlGrid = class;


  { THeroControlGrid (instance size 504, VMT 55808AFC); $1DC indices, $1E0 show level, $1E2 show status, $1E4 stream, $1E8 map, $1EC sort, $1F0 unselect event. }
  THeroControlGrid = class(TCustomImageDrawGrid)
  public
    FIndices: TIntegerList; { +$1DC }
    FShowLevel: Boolean; { $1E0 }
    FReservedDisplay: Boolean;
    FShowStatus: Boolean; { $1E2 }
    FUnplacedOnly: Boolean; { +$1E3 }
    FStream: TMemoryStream; { +$1E4 }
    FMap: TAoWHSMap; { +$1E8 }
    FSort: THeroSortMode; { +$1EC }
    FReserved1ED: array[0..2] of Byte;
    FOnUnselect: TNotifyEvent; { +$1F0 }
    destructor Destroy; override;
    constructor Create(AOwner: Classes.TComponent); override;
    procedure DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState); override;
    procedure MouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer); override;
    procedure SetAoWHSMap(Value: TAoWHSMap);
    procedure HeroControlChanged(Sender: TObject);
    procedure HeroChanged(Sender: TObject);
    function GetHero(Index: Integer): THero;
    function GetSelectedHero: THero;
    procedure SetSelectedHero(Value: THero);
    procedure Unselect;
    procedure UpdateHeroes;
    procedure SortOnName;
    procedure SortOnLevel;
    procedure DeleteHero;
    procedure RemoveFromMap;
  published property EditHeroEnabled: Boolean read FReservedDisplay write FReservedDisplay; property ShowStatus: Boolean read FShowStatus write FShowStatus; property OnlyFreeHeroes: Boolean read FUnplacedOnly write FUnplacedOnly; property OnUnselect: TNotifyEvent read FOnUnselect write FOnUnselect; property OnDblClick; property OnSelectCell; property DefaultRowHeight; property DefaultColWidth; property SelectionEnabled; property FocusColor; property Align; property BltMode; property OnCellUpdated; property Color; property ScrollBars; property GridLineWidth; property ColCount; property RowCount; property PopupMenu; property EditMode; property Options; property GrowDirection; property MinRowCount; property MinColCount; property MaxRowCount; property MaxColCount; property ShowGridIndex; property ShowHeroLevel: Boolean read FShowLevel write FShowLevel; property Font; private FHashFit_h3RYMUNSM: THashFit; public property HashFit: THashFit read FHashFit_h3RYMUNSM; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure Register;

implementation

type
  TGridMapView = class(TObject)
    Reserved04: array[4..$F3] of Byte;
    ItemControl: TItemControl;
    HeroControl: THeroControl;
    ReservedFC: array[$FC..$13F] of Byte;
    Players: TPlayerList;
    Reserved144: array[$144..$17B] of Byte;
    LeaderEvent: TEventList;
  end;
  TRawView = record Fields: array[0..511] of Pointer; end;
  PNodeView = ^TNodeView;
  TNodeView = record Reserved: array[0..7] of Byte; Children: TList; end;
  PEngineView = ^TEngineView;
  TEngineView = record Reserved: array[0..$2F] of Byte; Status: Byte; end;
  PHeroView = ^THeroView;
  THeroView = record
    Reserved00: array[0..$5F] of Byte;
    Name: string;
    Reserved64: array[0..3] of Byte;
    Race: Byte;
    Reserved69: array[0..$E] of Byte;
    Hidden: Boolean;
  end;
  PItemView = ^TItemView;
  TItemView = record
    Reserved00: array[0..$17] of Byte;
    Name: string;
    Reserved1C: array[0..$17] of Byte;
    Kind: Byte;
    Reserved35: array[0..$E] of Byte;
    Hidden: Boolean;
  end;


constructor THeroControlGrid.Create(AOwner: Classes.TComponent);
begin
  inherited Create(AOwner);
  DefaultColWidth := 155;
  DefaultRowHeight := 46;
  GrowDirection := ilVertical;
  ScrollBars := ssVertical;
  FIndices := TIntegerList.Create;
  FStream := TMemoryStream.Create;
  FSort := hsmName;
end;

destructor THeroControlGrid.Destroy;
begin
  { Original does not detach its map event subscriptions here. }
  FIndices.Free;
  FStream.Free;
  inherited Destroy;
end;

procedure THeroControlGrid.MouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
var
  Coord: TGridCoord;
begin
  if Button = mbRight then
  begin
    Coord := MouseCoord(X, Y);
    if (Selection.Left > Coord.X) or (Selection.Right < Coord.X) or
      (Selection.Top > Coord.Y) or (Selection.Bottom < Coord.Y) then
      inherited MouseDown(mbLeft, Shift, X, Y);
  end;
  inherited MouseDown(Button, Shift, X, Y);
end;

procedure THeroControlGrid.SetAoWHSMap(Value: TAoWHSMap);
begin
  if Value <> FMap then
  begin
    if FMap <> nil then
    begin
      TEventList(TRawView(Pointer(TGridMapView(FMap).HeroControl)^).Fields[$8 div 4]).Remove(HeroControlChanged);
      TEventList(TRawView(Pointer(TGridMapView(FMap).HeroControl)^).Fields[$10 div 4]).Remove(HeroChanged);
    end;
    FMap := Value;
    if FMap <> nil then
    begin
      TEventList(TRawView(Pointer(TGridMapView(FMap).HeroControl)^).Fields[$8 div 4]).Add(HeroControlChanged);
      TEventList(TRawView(Pointer(TGridMapView(FMap).HeroControl)^).Fields[$10 div 4]).Add(HeroChanged);
    end;
    UpdateHeroes;
  end;
end;

procedure THeroControlGrid.HeroControlChanged(Sender: TObject);
begin
  UpdateHeroes;
end;

procedure THeroControlGrid.HeroChanged(Sender: TObject);
begin
  if FUnplacedOnly then UpdateHeroes
  else Invalidate;
end;

function THeroControlGrid.GetHero(Index: Integer): THero;
begin
  { Original checks only the upper bound. }
  if Index < FIndices.Count then Result := THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).GetHero(FIndices[Index])
  else Result := nil;
end;

function THeroControlGrid.GetSelectedHero: THero;
var
  Index: Integer;
begin
  Index := ImageIndex(Col, Row);
  if Index < FIndices.Count then Result := THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).GetHero(FIndices[Index])
  else Result := nil;
end;

procedure THeroControlGrid.SetSelectedHero(Value: THero);
var
  I: Integer;
begin
  I := THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).IndexOf(Value);
  if I <> -1 then
  begin
    I := FIndices.IndexOf(I);
    if I <> -1 then SelectIndex(I);
  end;
end;

function HeroControlCompareName(A, B: Integer): Integer;
begin
  Result := CompareText(PHeroView(THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(A))^.Name,
    PHeroView(THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(B))^.Name);
end;

function HeroControlCompareLevel(A, B: Integer): Integer;
begin
  Result := THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(A).GetLevel -
    THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(B).GetLevel;
  if Result = 0 then
    Result := CompareText(PHeroView(THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(A))^.Name,
      PHeroView(THeroControl(TRawView(Pointer(AoWHSMap)^).Fields[$F8 div 4]).GetHero(B))^.Name);
end;

procedure THeroControlGrid.Unselect;
begin
  SelectionEnabled := False;
  if Assigned(FOnUnselect) then FOnUnselect(Self);
end;

procedure THeroControlGrid.UpdateHeroes;
var
  I: Integer;
  Hero: THero;
  Map: TAoWHSMap; MapAddress: Pointer;

begin
  FIndices.Clear;
  { Cache the guarded map; the unused address and copy preserve allocation. }
  if FMap <> nil then
    begin Map := FMap; MapAddress := @Map; I := I; for I := 0 to THeroControl(TRawView(Pointer(Map)^).Fields[$F8 div 4]).GetCount - 1 do
    begin
      Hero := THeroControl(TRawView(Pointer(Map)^).Fields[$F8 div 4]).GetHero(I);
      if ((PEngineView(AoWEngine)^.Status and 2) <> 0) or not PHeroView(Hero)^.Hidden then
        if not (Hero is TLeader) then
          if not FUnplacedOnly or (Hero.Owner = nil) then FIndices.Add(I);
    end;
    end; case Byte(FSort) of
    0: FIndices.Sort(@HeroControlCompareName);
    1: FIndices.Sort(@HeroControlCompareLevel);
  end;
  Count := FIndices.Count;
  Invalidate;
  if SelectionEnabled and Focused then SelectCell(Col, Row);
end;

procedure THeroControlGrid.SortOnName;
begin
  if FSort <> hsmName then
  begin
    FSort := hsmName;
    UpdateHeroes;
  end;
end;

procedure THeroControlGrid.SortOnLevel;
begin
  if FSort <> hsmLevel then
  begin
    FSort := hsmLevel;
    UpdateHeroes;
  end;
end;

procedure THeroControlGrid.DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState);
var
  Index, H: Integer;
  Text: string;
  ClipR, R, SourceR: TRect;
  Hero: THero;
  Image: TLibraryImage;
  Region: HRGN;
begin
  if not (csDesigning in ComponentState) and (FMap <> nil) then
  begin
    H := ARect.Bottom - ARect.Top;
    Index := ImageIndex(ACol, ARow);
    if Index < FIndices.Count then
    begin
      Hero := FMap.FHeroControl.GetHero(FIndices[Index]);
      R := ARect;
      R.Left := R.Left; R.Top := R.Top;
      R.Right := R.Left + H - 6; R.Bottom := R.Bottom;
      if Hero.GetFace <> nil then
        BltLibraryImage(Canvas, Hero.GetFace, R, bmStretch, 100, 100, 0, Color, False);
      R := ARect;
      R.Left := R.Left + H - 6;
      Canvas.Brush.Color := clBtnFace;
      Canvas.FillRect(R);
      Image := Hero.GetPreviewImage;
      if Image <> nil then
      begin
        R := ARect;
        R.Left := R.Right - H - 5;
        Dec(R.Top, 5);
        R.Right := Image.Width + R.Left;
        Inc(R.Bottom, 5);
        ClipR := Canvas.ClipRect;
        IntersectClipRect(Canvas.Handle, ARect.Left, ARect.Top, ARect.Right, ARect.Bottom);
        SourceR.Left := 0;
        SourceR.Top := 0;
        SourceR.Bottom := Image.Height;
        SourceR.Right := Image.Width;
        BltLibraryImage(Canvas, Image, R, bmCenter, 100, 100, clBtnFace, clBtnFace, False);
        Region := CreateRectRgnIndirect(ClipR);
        SelectObject(Canvas.Handle, Region);
        if not DeleteObject(Region) then raise Exception.Create('Ooohps');
      end;
      if not Hero.GetLibraryHero then
      begin
        Canvas.Font.Color := clRed;
        Canvas.Brush.Style := bsClear;
        R := ARect;
        R.Left := ARect.Left + 6;
        Inc(R.Top, 30);
        Text := UserStr;
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
        Canvas.Font.Color := Font.Color;
      end;
      if FShowLevel then
      begin
        Canvas.Brush.Style := bsClear;
        Canvas.Font.Color := clRed;
        R := ARect;
        R.Left := R.Right - 15;
        Inc(R.Top, 2);
        Text := IntToStr(Hero.GetLevel);
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      end;
      Text := Hero.FHeroName;
      Canvas.Brush.Style := bsClear;
      Canvas.Font.Color := Font.Color;
      R := ARect;
      R.Left := R.Left + H - 2;
      Inc(R.Top);
      DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      Text := Hero.GetNickname;
      Inc(R.Top, 13);
      DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      if FShowStatus then
      begin
        Inc(R.Top, 13);
        if Hero.Owner = nil then
          Text := AoWE.TranslateRStr(StatusRStr) + ': ' + AoWE.TranslateRStr(FreeRStr)
        else Text := AoWE.TranslateRStr(StatusRStr) + ': ' + AoWE.TranslateRStr(AoWE.UsedRStr);
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      end;
    end
    else
    begin
      Canvas.Brush.Color := clBtnFace;
      Canvas.FillRect(ARect);
    end;
  end;
  inherited DrawCell(ACol, ARow, ARect, AState);
end;

procedure THeroControlGrid.DeleteHero;
var List: TList; X, Y, I: Integer; Hero: THero;
begin
  List := TList.Create;
  THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).BeginUpdate;
  for Y := Selection.Bottom downto Selection.Top do
    for X := Selection.Right downto Selection.Left do
    begin
      Hero := GetHero(ImageIndex(X, Y));
      if Hero <> nil then List.Add(Hero);
    end;
  for I := List.Count - 1 downto 0 do
  begin
    Hero := THero(List[I]);
    Hero.SetOwner(nil);
    Hero.Free;
    FMap.SetModified;
  end;
  THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).EndUpdate;
  List.Free;
  Unselect;
end;

procedure THeroControlGrid.RemoveFromMap;
var X, Y: Integer; Hero: TAbstractUnit;
begin
  THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).BeginUpdate;
  for Y := Selection.Top to Selection.Bottom do
    for X := Selection.Left to Selection.Right do
    begin
      Hero := GetHero(ImageIndex(X, Y));
      if Hero <> nil then
      begin
        Hero.SetOwner(nil);
        FMap.SetModified;
      end;
    end;
  THeroControl(TRawView(Pointer(FMap)^).Fields[$F8 div 4]).EndUpdate;
  Unselect;
end;

procedure Register;
begin RegisterComponents('AoWEngine', [THeroControlGrid]); end;


initialization
finalization

end.
