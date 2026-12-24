unit EFarm;

{ Draft declarations of EFarm, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  TFarmEditForm $238 bytes; inherited $20C is the farm. }

interface
uses
  SysUtils, Classes, Controls, Menus, Forms, StdCtrls,
  ExtCtrls, Engine, Farm, AoWE, EAoWMO, EConstr, AoWMapEF;

type
  TFarmEditForm = class;
  TFarmEditor = class;


  { TFarmEditForm (instance size 568, VMT 0041D410) }
  TFarmEditForm = class(TPlayerConstructionEditForm)
  public
    published
    Label2: TLabel; { +0230 }
    IncomeLabel: TPanel; { +0234 }
    public
    published procedure FormCreate(Sender: TObject); public
  end;

  { TFarmEditor (instance size 8, VMT 0041D55C) }
  TFarmEditor = class(TAoWMapObjectEditor)
  public class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
    class procedure UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu); override;
  end;


procedure RegisterFarmEditor(AEngine: TEngine);

implementation

class function TFarmEditor.EditorClassID: Integer;
begin Result := $2036E; end;

class procedure TFarmEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TFarmEditForm.vmt90(Obj, Done); end;

class procedure TFarmEditor.UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu);
begin Handled := Handled + [emEdit]; end;

procedure RegisterFarmEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TFarmEditor);
end;

procedure TFarmEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  IncomeLabel.Caption := IntToStr(TFarm(FMapObject).FIncome);
end;

end.
