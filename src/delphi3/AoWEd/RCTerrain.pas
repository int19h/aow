unit RCTerrain;

{ Draft declarations of RCTerrain, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

{$R+,Q+}

interface
uses
  Classes, Controls, Forms, StdCtrls, ExtCtrls, ComCtrls, Engine,
  HSEngine, AoWE, CombatTerrain, SpinEdit, RMapObj, RMultiHx, RTerrain;

type
  TCombatTerrainResourceEditForm = class;
  TCombatTerrainResourceEditor = class;


  { TCombatTerrainResourceEditForm (instance size 876, VMT 0040AD98) }
  TCombatTerrainResourceEditForm = class(TTerrainResourceEditForm)
  public
    published
    CombatSettings: TTabSheet; { +0348 }
    CPanel: TPanel; { +034C }
    DefenseValue: TLabel; { +0350 }
    BurnValue: TLabel; { +0354 }
    DefenseValueEdit: TSpin; { +0358 }
    BurnValueEdit: TSpin; { +035C }
    Label11: TLabel; { +0360 }
    HitPointsEdit: TSpin; { +0364 }
    MeleeTargetEdit: TCheckBox; { +0368 }
    public
    published procedure FormCreate(Sender: TObject); public
    published procedure CloseBtnClick(Sender: TObject); public
  end;

  { TCombatTerrainResourceEditor (instance size 8, VMT 0040AFC0) }
  TCombatTerrainResourceEditor = class(TEObjectEditor)
  public class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterCombatTerrainResourceEditor(AEngine: TEngine);

implementation
uses RPlayerStructure;
class function TCombatTerrainResourceEditor.EditorClassID: Integer;
begin Result := $220167; end;

class procedure TCombatTerrainResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TCombatTerrainResourceEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;

procedure RegisterCombatTerrainResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TCombatTerrainResourceEditor);
end;

procedure TCombatTerrainResourceEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  DefenseValueEdit.Value := TCombatTerrainResource(FResource).FDefense;
  BurnValueEdit.Value := TCombatTerrainResource(FResource).FBurnValue;
  HitPointsEdit.Value := TCombatTerrainResource(FResource).FHitPoints;
  MeleeTargetEdit.Checked := TCombatTerrainResource(FResource).FMeleeTarget;
  with DecorationComboBox.Items do
  begin
    Clear;
    Add(TranslateRStr(NoneRStr));
    Add(TranslateRStr(PineRStr));
    Add(TranslateRStr(OakRStr));
    Add(TranslateRStr(WillowRStr));
    Add(TranslateRStr(FlowerRStr));
    Add(TranslateRStr(ToadRStr));
    Add(TranslateRStr(DeadPineRStr));
    Add(TranslateRStr(DeadOakRStr));
    Add(TranslateRStr(DeadTrunkRStr));
    Add(TranslateRStr(CropRStr));
    Add('Brush');
    Add('Rock');
    Add('Bones');
    Add('Hill');
    Add('MedRockStr');
    Add('Big Bones');
    Add('Big Rock');
    Add('Earth');
    Add('Crack');
    Add('19');
    Add('20');
    Add('21');
    Add('22');
    Add('23');
    Add('24');
    Add('25');
  end;
  DecorationComboBox.ItemIndex := TCombatTerrainResource(FResource).DecorationType;
end;

procedure TCombatTerrainResourceEditForm.CloseBtnClick(Sender: TObject);
begin
  TCombatTerrainResource(FResource).FDefense := DefenseValueEdit.Value;
  TCombatTerrainResource(FResource).FBurnValue := BurnValueEdit.Value;
  TCombatTerrainResource(FResource).FHitPoints := HitPointsEdit.Value;
  TCombatTerrainResource(FResource).FMeleeTarget := MeleeTargetEdit.Checked;
  inherited CloseBtnClick(Sender);
end;

end.
