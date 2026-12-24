unit ROverlay;

{ Draft declarations of ROverlay, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls, Forms, StdCtrls, ExtCtrls,
  Engine, HSEngine, SpinEdit, RMapObj, RMultiHx, RILTer;

type
  TOverlayObjectResourceEditForm = class;
  TOverlayObjectResourceEditor = class;


  { TOverlayObjectResourceEditForm (instance size 840, VMT 004094DC) }
  TOverlayObjectResourceEditForm = class(TILTerrainResourceEditForm)
  public
    published
    CombatTerrainTagPanel: TPanel; { +033C }
    CTTLabel: TLabel; { +0340 }
    CombatTerrainTagEdit: TSpin; { +0344 }
    public
    constructor CreateForm(AEngine: THSEngine; Resource: TMapObjectResource; Done: TEditDoneEvent); override;
    published procedure CombatTerrainTagEditChange; public  { draft }
  end;

  { TOverlayObjectResourceEditor (instance size 8, VMT 00409694) }
  TOverlayObjectResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterOverlayObjectResourceEditor(AEngine: TEngine);

implementation
uses
  OverlayObject, RConstr;

class function TOverlayObjectResourceEditor.EditorClassID: Integer;
begin Result := $2009D; end;

class procedure TOverlayObjectResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TOverlayObjectResourceEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;

procedure RegisterOverlayObjectResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TOverlayObjectResourceEditor);
end;

constructor TOverlayObjectResourceEditForm.CreateForm(AEngine: THSEngine; Resource: TMapObjectResource; Done: TEditDoneEvent);
begin
  inherited CreateForm(AEngine, Resource, Done);
  CombatTerrainTagEdit.Value := TOverlayObjectResource(FResource).FOverlayType;
end;

procedure TOverlayObjectResourceEditForm.CombatTerrainTagEditChange;
begin
  TOverlayObjectResource(FResource).FOverlayType := CombatTerrainTagEdit.Value;
end;


end.
