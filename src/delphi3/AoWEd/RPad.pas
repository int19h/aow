unit RPad;

{ Draft declarations of RPad, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls, Forms, Engine,
  HSEngine, RMapObj, RMultiHx, RTerrain, RILTer;

type
  TPadEditForm = class;
  TPadResourceEditor = class;


  { TPadEditForm (instance size 828, VMT 00407264) }
  TPadEditForm = class(TILTerrainResourceEditForm)
  published
  public
  end;

  { TPadResourceEditor (instance size 8, VMT 00407378) }
  TPadResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterPadResourceEditor(AEngine: TEngine);

implementation

class function TPadResourceEditor.EditorClassID: Integer;
begin
  Result := $20107;
end;

class procedure TPadResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin
  TPadEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done);
end;


procedure RegisterPadResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TPadResourceEditor);
end;

end.
