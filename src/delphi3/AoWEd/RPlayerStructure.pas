unit RPlayerStructure;

{ Draft declarations of RPlayerStructure, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls, Forms, Engine,
  HSEngine, RMapObj, RConstr, RMultiHx;

type
  TPlayerStructureResourceEditForm = class;
  TPlayerStructureResourceEditor = class;


  { TPlayerStructureResourceEditForm (instance size 888, VMT 0040982C) }
  TPlayerStructureResourceEditForm = class(TConstructionResourceEditForm)
  published
  public
  end;

  { TPlayerStructureResourceEditor (instance size 8, VMT 00409974) }
  TPlayerStructureResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterPlayerStructureResourceEditor(AEngine: TEngine);

implementation
uses UnitFlt;
class function TPlayerStructureResourceEditor.EditorClassID: Integer;
begin Result := $2034D; end;

class procedure TPlayerStructureResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TPlayerStructureResourceEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;


procedure RegisterPlayerStructureResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TPlayerStructureResourceEditor);
end;

end.
