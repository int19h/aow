unit ItemCtrl;

{ Draft declarations of ItemCtrl, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  List management, selection and cell rendering are recovered. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, AoWE;

type THashFit = record end;
  TItemSortMode = (ismName, ismType);
  TItemControlGrid = class;


  { TItemControlGrid (instance size 504, VMT 5580795C); $1DC indices, $1E0 stream, $1E6 show status, $1E8 map, $1EC sort, $1F0 unselect event. }
  TItemControlGrid = class(TCustomImageDrawGrid)
  public
    FIndices: TIntegerList; { +$1DC }
    FStream: TMemoryStream; { +$1E0 }
    FDisplayMode: Boolean; { +$1E4 }
    FUnplacedOnly: Boolean; { +$1E5 }
    FShowStatus: Boolean; { $1E6 }
    FReserved1E7: Byte;
    FMap: TAoWHSMap; { +$1E8 }
    FSort: TItemSortMode; { +$1EC }
    FReserved1ED: array[0..2] of Byte;
    FOnUnselect: TNotifyEvent; { +$1F0 }
    destructor Destroy; override;
    constructor Create(AOwner: Classes.TComponent); override;
    procedure DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState); override;
    procedure DelCell; override;
    procedure MouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer); override;
    procedure ItemChanged(Sender: TObject);
    procedure ItemControlChanged(Sender: TObject);
    procedure SetAoWHSMap(Value: TAoWHSMap);
    procedure SortOnName;
    procedure SortOnType;
    function GetSelectedItem: TItem;
    function GetItem(Index: Integer): TItem;
    procedure UpdateItems;
    procedure Unselect;
    procedure EditItemDone(ResultCode: TEditResult; Obj: TEObject);
    procedure DeleteItem;  { draft }
    procedure RemoveItemFromMap; { AoWEd 0042B7C6 }
  published property EditItemEnabled: Boolean read FDisplayMode write FDisplayMode; property ShowFreeItemsOnly: Boolean read FUnplacedOnly write FUnplacedOnly; property ShowStatus: Boolean read FShowStatus write FShowStatus; property OnUnselect: TNotifyEvent read FOnUnselect write FOnUnselect; property OnSelectCell; property DefaultRowHeight; property DefaultColWidth; property SelectionEnabled; property FocusColor; property Align; property BltMode; property OnCellUpdated; property OnDblClick; property Color; property ScrollBars; property GridLineWidth; property ColCount; property RowCount; property PopupMenu; property EditMode; property Options; property GrowDirection; property MinRowCount; property MinColCount; property MaxRowCount; property MaxColCount; property ShowGridIndex; property Font; private FHashFit_h6QTKJUUZ: THashFit; public property HashFit: THashFit read FHashFit_h6QTKJUUZ; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure Register;

implementation


constructor TItemControlGrid.Create(AOwner: Classes.TComponent);
begin
  inherited Create(AOwner);
  FStream := TMemoryStream.Create;
  DefaultColWidth := 155;
  DefaultRowHeight := 46;
  GrowDirection := ilVertical;
  ScrollBars := ssVertical;
  FIndices := TIntegerList.Create;
  FSort := ismName;
end;

destructor TItemControlGrid.Destroy;
begin
  { Original does not detach its map event subscriptions here. }
  FStream.Free;
  FIndices.Free;
  inherited Destroy;
end;

procedure TItemControlGrid.MouseDown(Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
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

procedure TItemControlGrid.ItemChanged(Sender: TObject);
begin
  if FUnplacedOnly then UpdateItems
  else Invalidate;
end;

procedure TItemControlGrid.ItemControlChanged(Sender: TObject);
begin
  UpdateItems;
end;

procedure TItemControlGrid.SetAoWHSMap(Value: TAoWHSMap);
begin
  if Value <> FMap then
  begin
    if FMap <> nil then
    begin
      FMap.FItemControl.FOnChanged.Remove(ItemControlChanged);
      FMap.FItemControl.FOnItemChanged.Remove(ItemChanged);
    end;
    FMap := Value;
    if FMap <> nil then
    begin
      FMap.FItemControl.FOnChanged.Add(ItemControlChanged);
      FMap.FItemControl.FOnItemChanged.Add(ItemChanged);
    end;
    UpdateItems;
  end;
end;

function ItemControlCompareName(A, B: Integer): Integer;
begin
  Result := CompareText(AoWHSMap.FItemControl.GetItem(A).FOwnerName,
    AoWHSMap.FItemControl.GetItem(B).FOwnerName);
end;
function ItemControlCompareType(A, B: Integer): Integer;
begin
  Result := Ord(AoWHSMap.FItemControl.GetItem(A).FItemType) -
    Ord(AoWHSMap.FItemControl.GetItem(B).FItemType);
end;

procedure TItemControlGrid.SortOnName;
begin
  if FSort <> ismName then
  begin
    FSort := ismName;
    FIndices.Sort(ItemControlCompareName);
    Invalidate;
  end;
end;

procedure TItemControlGrid.SortOnType;
begin
  if FSort <> ismType then
  begin
    FSort := ismType;
    FIndices.Sort(ItemControlCompareType);
    Invalidate;
  end;
end;

procedure TItemControlGrid.DelCell;
begin
  if igDel in EditMode then DeleteItem;
end;

function TItemControlGrid.GetSelectedItem: TItem;
var
  Index: Integer;
  Map: TAoWHSMap;
begin
  Index := ImageIndex(Col, Row);
  Map := FMap;
  if (Map <> nil) and (Index < FIndices.Count) then Result := Map.FItemControl.GetItem(FIndices[Index])
  else Result := nil;
end;

function TItemControlGrid.GetItem(Index: Integer): TItem;
begin
  { Original checks only the upper bound. }
  if (FMap <> nil) and (Index < FIndices.Count) then Result := FMap.FItemControl.GetItem(FIndices[Index])
  else Result := nil;
end;

procedure TItemControlGrid.UpdateItems;
var
  I, Total: Integer;
  Item: TItem;
begin
  FIndices.Clear;
  I := Integer(FMap);
  if I <> 0 then
  begin
    Total := TAoWHSMap(I).FItemControl.GetCount;
    for I := 0 to Total - 1 do
    begin
      Item := FMap.FItemControl.GetItem(I);
      if (euDesigner in AoWEngine.FUser) or not Item.FHidden then
        if (Item.Owner = nil) or not FUnplacedOnly then FIndices.Add(I);
    end;
  end;
  case Byte(FSort) of
    1: FIndices.Sort(ItemControlCompareType);
    0: FIndices.Sort(ItemControlCompareName);
  end;
  Count := FIndices.Count;
  UpdateDimensions;
  Invalidate;
end;

procedure TItemControlGrid.DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState);
var
  Index, H: Integer;
  Text: string;
  R: TRect;
  Item: TItem;
  Image: TLibraryImage;
begin
  if not (csDesigning in ComponentState) and (FMap <> nil) then
  begin
    H := ARect.Bottom - ARect.Top;
    Index := ImageIndex(ACol, ARow);
    if Index < FIndices.Count then
    begin
      Item := FMap.FItemControl.GetItem(FIndices[Index]);
      R := ARect;
      R.Left := R.Left; R.Top := R.Top; { Original retains these rectangle assignments. }
      R.Right := R.Left + H - 6; R.Bottom := R.Bottom;
      if AoWHSSet.FItemGFXResources.ItemGFX[Item.FItemGFXIndex] <> nil then
        Image := AoWHSSet.FItemGFXResources.ItemGFX[Item.FItemGFXIndex].GetCellImage
      else Image := nil;
      BltLibraryImage(Canvas, Image, R, BltMode, 100, 100, clBtnFace, Color, False);
      if not Item.GetLibraryItem then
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
      R := ARect;
      R.Left := R.Left + H - 6;
      Canvas.Brush.Color := clBtnFace;
      Canvas.FillRect(R);
      Text := Item.FOwnerName;
      Canvas.Brush.Style := bsClear;
      Canvas.Font.Color := Font.Color;
      R := ARect;
      R.Left := R.Left + H - 2;
      Inc(R.Top);
      if not FShowStatus then
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS)
      else DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_EXPANDTABS);
      if FShowStatus then
      begin
        if Item.Owner = nil then
          Text := AoWE.TranslateRStr(StatusRStr) + ': ' + AoWE.TranslateRStr(FreeRStr)
        else Text := AoWE.TranslateRStr(StatusRStr) + ': ' + AoWE.TranslateRStr(AoWE.UsedRStr);
        R := ARect;
        Inc(R.Top, 28);
        R.Left := R.Left + H - 2;
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_EXPANDTABS);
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

procedure TItemControlGrid.Unselect;
begin
  SelectionEnabled := False;
  if Assigned(FOnUnselect) then FOnUnselect(Self);
end;

procedure TItemControlGrid.EditItemDone(ResultCode: TEditResult; Obj: TEObject);
var
  Item: TItem;
begin
  if ResultCode = erCancel then
  begin
    if FStream.Size <> 0 then
    begin
      FStream.Position := 0;
      AoWEngine.ReadEObject(FStream, TItem(Obj), nil);
      FStream.Clear;
    end
    else Obj.Free;
  end
  else
  begin
    FStream.Clear;
    if ((Byte(TItem(Obj).FStatus) and 2) = 0) and (FMap <> nil) then
      FMap.FItemControl.RegisterItem(TItem(Obj));
  end;
  UpdateItems;
  Unselect;
  Invalidate; { Original refreshes the grid after editing. }
end;

procedure TItemControlGrid.DeleteItem;
var
  List: TList;
  Item: TItem;
  X, Y, I, Index: Integer;
begin
  List := TList.Create;
  FMap.FItemControl.BeginUpdate;
  for Y := Selection.Bottom downto Selection.Top do
    for X := Selection.Right downto Selection.Left do
    begin
      Index := ImageIndex(X, Y);
      if (Index >= 0) and (Index < FIndices.Count) then
      begin
        Index := FIndices[ImageIndex(X, Y)];
        if Index < FMap.FItemControl.GetCount then
        begin
          Item := FMap.FItemControl.GetItem(Index);
          if Item <> nil then List.Add(Item);
        end;
      end;
    end;
  for I := List.Count - 1 downto 0 do
  begin
    Item := TItem(List[I]);
    Item.SetOwner(nil);
    FMap.FItemControl.UnRegisterItem(Item);
    FMap.SetModified;
  end;
  FMap.FItemControl.EndUpdate;
  List.Free;
  Unselect;
end;

procedure TItemControlGrid.RemoveItemFromMap;
var
  X, Y, I: Integer;
begin
  FMap.FItemControl.BeginUpdate;
  for Y := Selection.Bottom downto Selection.Top do
    for X := Selection.Right downto Selection.Left do
    begin
      I := ImageIndex(X, Y);
      if (I >= 0) and (I < FIndices.Count) then
      begin
        I := FIndices[I];
        if I < FMap.FItemControl.GetCount then FMap.FItemControl.GetItem(I).SetOwner(nil);
      end;
    end;
  FMap.FItemControl.EndUpdate;
  Unselect;
end;

procedure Register;
begin RegisterComponents('AoWEngine', [TItemControlGrid]); end;


initialization
finalization

end.
