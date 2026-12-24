unit RCILTer;

{ Draft declarations of RCILTer, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  TCombatILTerrainResourceEditForm $360 bytes; inherited $308 resource. }

{$R+,Q+}

interface
uses
  Classes, Controls, Forms, StdCtrls, ExtCtrls, ComCtrls, Engine,
  HSEngine, CombatILTer, CityWall, SpinEdit, RMapObj, RMultiHx, RILTer;

type
  TCombatILTerrainResourceEditForm = class;
  TCombatILTerrainResourceEditor = class;


  { TCombatILTerrainResourceEditForm (instance size 864, VMT 0040B534) }
  TCombatILTerrainResourceEditForm = class(TILTerrainResourceEditForm)
  public
    published
    CombatSettings: TTabSheet; { +033C }
    CPanel: TPanel; { +0340 }
    DefenseValue: TLabel; { +0344 }
    BurnValue: TLabel; { +0348 }
    DefenseValueEdit: TSpin; { +034C }
    BurnValueEdit: TSpin; { +0350 }
    CityWallPanel: TPanel; { +0354 }
    Label10: TLabel; { +0358 }
    CityWallDirectionEdit: TSpin; { +035C }
    public
    published procedure FormCreate(Sender: TObject); public
    published procedure CloseBtnClick(Sender: TObject); public
    published procedure CityWallDirectionEditUpdate(Sender: TObject); public
  end;

  { TCombatILTerrainResourceEditor (instance size 8, VMT 0040B780) }
  TCombatILTerrainResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterCombatILTerrainResourceEditor(AEngine: TEngine);

implementation
uses RPlayerStructure;
class function TCombatILTerrainResourceEditor.EditorClassID: Integer;
begin
  Result := $220137;
end;

class procedure TCombatILTerrainResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin
  TCombatILTerrainResourceEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done);
end;

procedure RegisterCombatILTerrainResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TCombatILTerrainResourceEditor);
end;

procedure TCombatILTerrainResourceEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  DefenseValueEdit.Value := TCombatILTerrainResource(FResource).FDefense;
  BurnValueEdit.Value := TCombatILTerrainResource(FResource).FBurnValue;
  CityWallPanel.Visible := FResource is TCityWallResource;
  if CityWallPanel.Visible then
    CityWallDirectionEdit.Value := TCityWallResource(FResource).FDirection;
end;

procedure TCombatILTerrainResourceEditForm.CloseBtnClick(Sender: TObject);
begin
  TCombatILTerrainResource(FResource).FDefense := DefenseValueEdit.Value;
  TCombatILTerrainResource(FResource).FBurnValue := BurnValueEdit.Value;
  inherited CloseBtnClick(Sender);
end;

procedure TCombatILTerrainResourceEditForm.CityWallDirectionEditUpdate(Sender: TObject);
begin
  { Original truncates the direction to a byte before its redundant range check. }
  TCityWallResource(FResource).FDirection := Integer(Byte(CityWallDirectionEdit.Value));
end;


end.
