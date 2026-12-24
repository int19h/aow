unit LeadrGrd;

{ Draft declarations of LeadrGrd, from AoWEPACK.dpl.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  List management, selection and cell rendering are recovered. }

interface

uses
  Windows, Messages, SysUtils, Classes, Graphics, Controls, Forms, Dialogs, Menus, StdCtrls, ExtCtrls, ComCtrls, Grids, Registry, Engine, GFXE, ImageLib, Sound, NetworkE, HSEngine, IsoHex, ILTer, Terrain, Hexagon, Road, BorderHx, AoWE;

type THashFit = record end;
  TLeaderGrid = class;


  { TLeaderGrid (instance size 488, VMT 55803A10); $1DC show level, $1DE show status, $1E0 stream, $1E4 map. }
  TLeaderGrid = class(TCustomImageDrawGrid)
  public
    FShowLevel: Boolean; { $1DC }
    FReserved1DD: Boolean;
    FShowStatus: Boolean; { $1DE }
    FReserved1DF: Byte;
    FStream: TMemoryStream; { +$1E0 }
    FMap: TAoWHSMap; { +$1E4 }
    destructor Destroy; override;
    constructor Create(AOwner: Classes.TComponent); override;
    procedure DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState); override;
    procedure LeadersUpdated(Sender: TObject);
    procedure SetAoWHSMap(Value: TAoWHSMap);
    function GetLeader(Player: Shortint): TLeader;
    function GetSelectedLeader: TLeader;
    procedure SetSelectedLeader(Value: TLeader);
    procedure RemoveFromMap; { AoWEd 0042D0F8 }
  published property EditLeaderEnabled: Boolean read FReserved1DD write FReserved1DD; property ShowStatus: Boolean read FShowStatus write FShowStatus; property OnSelectCell; property OnDblClick; property DefaultRowHeight; property DefaultColWidth; property SelectionEnabled; property FocusColor; property Align; property BltMode; property OnCellUpdated; property Color; property ScrollBars; property GridLineWidth; property ColCount; property RowCount; property PopupMenu; property EditMode; property Options; property GrowDirection; property MinRowCount; property MinColCount; property MaxRowCount; property MaxColCount; property ShowGridIndex; property ShowLevel: Boolean read FShowLevel write FShowLevel; property Font; private FHashFit_h0AZJWJUN: THashFit; public property HashFit: THashFit read FHashFit_h0AZJWJUN; end; { Name suffix fitted to the export hash: the original declaration is not known. }

procedure Register;

implementation


constructor TLeaderGrid.Create(AOwner: Classes.TComponent);
begin
  inherited Create(AOwner);
  DefaultColWidth := 155;
  DefaultRowHeight := 56;
  GrowDirection := ilVertical;
  ScrollBars := ssVertical;
  FStream := TMemoryStream.Create;
end;

destructor TLeaderGrid.Destroy;
begin
  { Original does not detach its map event subscription here. }
  FStream.Free;
  inherited Destroy;
end;

procedure TLeaderGrid.LeadersUpdated(Sender: TObject);
begin
  Invalidate;
end;

procedure TLeaderGrid.SetAoWHSMap(Value: TAoWHSMap);
begin
  if Value <> FMap then
  begin
    if FMap <> nil then TEventList(FMap.FOnLeaderChanged).Remove(LeadersUpdated);
    FMap := Value;
    if FMap <> nil then TEventList(FMap.FOnLeaderChanged).Add(LeadersUpdated);
    Invalidate;
  end;
end;

function TLeaderGrid.GetLeader(Player: Shortint): TLeader;
var
  Map: TAoWHSMap;
begin
  Map := FMap;
  if (Map <> nil) and (Player > 0) and (Map.FPlayers.Count > Player) then
    Result := FMap.FPlayers.GetPlayers(Player).FLeader
  else Result := nil;
end;

function TLeaderGrid.GetSelectedLeader: TLeader;
var
  Player: Integer;
begin
  Player := ImageIndex(Col, Row) + 1;
  { Original dereferences FMap without a nil check. }
  if Player < FMap.FPlayers.Count then
    Result := FMap.FPlayers.GetPlayers(Player).FLeader
  else Result := nil;
end;

procedure TLeaderGrid.SetSelectedLeader(Value: TLeader);
var
  I: Integer;
begin
  if FMap <> nil then
  begin
    I := FMap.FPlayers.RaceToPlayer(Value.FRace);
    if I <> -1 then SelectIndex(I - 1);
  end;
end;

procedure TLeaderGrid.DrawCell(ACol, ARow: Longint; ARect: Windows.TRect; AState: Grids.TGridDrawState);
var
  Player: Integer;
  Image: TLibraryImage; H, Race: Integer;
  Region: HRGN;
  Text: string;
  ClipR, R, SourceR: TRect;
  Leader: TLeader;
begin
  if not (csDesigning in ComponentState) and (FMap <> nil) then
  begin
    H := ARect.Bottom - ARect.Top;
    Player := ImageIndex(ACol, ARow) + 1;
    if (Player < FMap.FPlayers.GetCount) and (FMap.FPlayers.GetPlayers(Player).FLeader <> nil) then
    begin
      Leader := FMap.FPlayers.GetPlayers(Player).FLeader;
      Race := FMap.FPlayers.GetPlayers(Player).FPlayerRace;
      R := ARect;
      R.Left := R.Left; R.Top := R.Top;
      R.Right := R.Left + H - 6; R.Bottom := R.Bottom;
      if Leader.GetFace <> nil then
        BltLibraryImage(Canvas, Leader.GetFace, R, bmStretch, 100, 100, 0, Color, False);
      R := ARect;
      R.Left := R.Left + H - 6;
      Canvas.Brush.Color := clBtnFace;
      Canvas.FillRect(R);
      Image := Leader.GetPreviewImage;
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
      if FShowLevel then
      begin
        Canvas.Brush.Style := bsClear;
        Canvas.Font.Color := clRed;
        R := ARect;
        R.Left := R.Right - 15;
        Inc(R.Top, 2);
        Text := IntToStr(Leader.GetLevel);
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      end;
      Text := '- ' + AoWE.TranslateRStr(AoWE.PlayerRStr) + ' ' + IntToStr(Player) + ' / ' +
        AoWHSSet.FRaceResources.RaceResource[Race].FRaceName + ' -';
      Canvas.Brush.Style := bsClear;
      Canvas.Font.Color := AoWHSSet.FRaceResources.RaceResource[Race].FHeroUnitIndex;
      Canvas.Font.Style := [fsBold];
      Canvas.Font.Size := 11;
      R := ARect;
      Inc(R.Top);
      DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_CENTER or DT_WORDBREAK or DT_EXPANDTABS);
      Text := AoWE.TranslateRStr(NameRStr) + ': ' + Leader.FHeroName;
      Canvas.Brush.Style := bsClear;
      Canvas.Font.Color := Font.Color;
      Canvas.Font.Size := 8;
      Canvas.Font.Style := [];
      R := ARect;
      Inc(R.Left, H);
      Inc(R.Top, 20);
      DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      if Leader.GetNickname <> '' then
      begin
        Inc(R.Top, 14);
        Text := AoWE.TranslateRStr(TitleRStr) + ': ' + Leader.GetNickname;
        DrawText(Canvas.Handle, PChar(Text), Length(Text), R, DT_WORDBREAK or DT_EXPANDTABS);
      end;
      if FShowStatus then
      begin
        Inc(R.Top, 14);
        if Leader.Owner = nil then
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

procedure TLeaderGrid.RemoveFromMap;
var
  Leader: TLeader;
begin
  Leader := GetSelectedLeader;
  if Leader <> nil then Leader.SetOwner(nil);
end;

procedure Register;
begin RegisterComponents('AoWEngine', [TLeaderGrid]); end;


initialization
finalization

end.
