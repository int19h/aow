unit RIsoHex;

{ Draft declarations of RIsoHex, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls, Forms,
  Engine, HSEngine, RMapObj;

type
  TIsometricHexagonEditForm = class;
  TIsometricHexagonResourceEditor = class;


  { TIsometricHexagonEditForm (instance size 804, VMT 00407FB0) }
  TIsometricHexagonEditForm = class(TMapObjectResourceEditForm)
  published
    procedure FormCreate(Sender: TObject);
  public
  end;

  { TIsometricHexagonResourceEditor (instance size 8, VMT 004080EC) }
  TIsometricHexagonResourceEditor = class(TEObjectEditor)
  public
    class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
  end;


procedure RegisterIsometricHexagonResourceEditor(AEngine: TEngine);

implementation
uses TerTSFrm;
class function TIsometricHexagonResourceEditor.EditorClassID: Integer;
begin Result := $2016E; end;

class procedure TIsometricHexagonResourceEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TIsometricHexagonEditForm.CreateForm(THSEngine(AEngine), TMapObjectResource(Obj), Done); end;

procedure RegisterIsometricHexagonResourceEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TIsometricHexagonResourceEditor);
end;

procedure TIsometricHexagonEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  vmt84;
end;

end.
