unit RILTer;

{ RILTer, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json.
  The $308 inherited resource supplies terrain and overlay markers. }

{$R+,Q+}

interface
uses
  Classes, Controls, Forms, StdCtrls,
  GFXE, Engine, HSEngine, RMapObj, RMultiHx;

type
  TILTerrainResourceEditForm = class;
  TILTerrainResourceEditor = class;


  { TILTerrainResourceEditForm (instance size 828, VMT 00406D84) }
  TILTerrainResourceEditForm = class(TMultiHexResourceEditForm)
  published
  public
    procedure EnableComplex; override;
    constructor CreateForm(AEngine: THSEngine; Resource: TMapObjectResource; Done: TEditDoneEvent); override;
    procedure ShowTerrainNames(const SD: TSurfaceDesc); override;
    function ToggleHexagon(Hexagon: Integer): Boolean; override;
  end;

  { TILTerrainResourceEditor (instance size 8, VMT 00406EB4) }
  TILTerrainResourceEditor = class(TEObjectEditor)
  public class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterILTerrainResourceEditor(AEngine: TEngine);

implementation

class function TILTerrainResourceEditor.EditorClassID: Integer;
begin Result := $20187; end;

class procedure TILTerrainResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TILTerrainResourceEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;

procedure RegisterILTerrainResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TILTerrainResourceEditor);
end;

constructor TILTerrainResourceEditForm.CreateForm(AEngine: THSEngine; Resource: TMapObjectResource; Done: TEditDoneEvent);
begin
  inherited CreateForm(AEngine, Resource, Done);
  TerrainComboBox.Items.Clear;
  TerrainComboBox.Items.AddObject('Transparent', TObject(0));
  TerrainComboBox.Items.AddObject('Used', TObject(1));
  TerrainComboBox.ItemIndex := 1;
end;


procedure TILTerrainResourceEditForm.EnableComplex;
begin
  inherited EnableComplex;
end;


procedure TILTerrainResourceEditForm.ShowTerrainNames(const SD: TSurfaceDesc);
var
  I: Integer;
  Overlay: Shortint;
  Text: string;
begin
  for I := TMultiHexMOR(FResource).TerrainList.Count - 1 downto 0 do
    if TMultiHexMOR(FResource).TerrainList.Terrain[I] >= -1 then
    begin
      if TMultiHexMOR(FResource).TerrainList.Terrain[I] >= 0 then
        ShowHexagonText(I, 0, -3, 'Used', 1, SD);
      Overlay := TMultiHexMOR(FResource).TerrainList.Overlay[I];
      if Overlay >= 0 then
      begin
        Text := FEngine.HSSet.OverlayTypes[Overlay];
        ShowHexagonText(I, 0, 5, Text, 1, SD);
      end;
    end;
end;


function TILTerrainResourceEditForm.ToggleHexagon(Hexagon: Integer): Boolean;
var R: TMultiHexMOR;
begin
  R := TMultiHexMOR(FResource);
  if (R.TerrainList.Terrain[Hexagon] = -2) or
     (R.TerrainList.Terrain[Hexagon] <> TerrainComboBox.ItemIndex - 1) or
     (R.TerrainList.Overlay[Hexagon] <> OverlayComboBox.TerrainType) then
  begin
    R.TerrainList.Terrain[Hexagon] := TerrainComboBox.ItemIndex - 1;
    R.TerrainList.Overlay[Hexagon] := OverlayComboBox.TerrainType;
  end
  else
  begin
    R.TerrainList.Terrain[Hexagon] := -2;
    R.TerrainList.Overlay[Hexagon] := -2;
  end;
  Result := True;
end;


end.
