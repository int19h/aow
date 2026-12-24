unit EPlaySample;

{ Draft declarations of EPlaySample, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  TPlaySampleEditForm $238 bytes; inherited $20C is the sample event. }

interface
uses
  Classes, Controls, Menus, Forms, StdCtrls, Buttons, ComCtrls,
  Engine, Sound, MoveOnEvents, AoWE, EAoWMO, EMoveOnEvent, AoWMapEF;

type
  TPlaySampleEditForm = class;
  TPlaySampleEditor = class;


  { TPlaySampleEditForm (instance size 568, VMT 0041EE50) }
  TPlaySampleEditForm = class(TMoveOnEventForm)
  public
    published
    SampleSheet: TTabSheet; { +0224 }
    SampleGroupBox: TGroupBox; { +0228 }
    SongNameLabel: TLabel; { +022C }
    PlaySong: TSpeedButton; { +0230 }
    SFXManagerBox: TSFXManagerComboBox; { +0234 }
    public
    published procedure PlaySongClick(Sender: TObject); public
    published procedure FormCreate(Sender: TObject); public
    published procedure OKBtnClick(Sender: TObject); public
  end;

  { TPlaySampleEditor (instance size 8, VMT 0041F020) }
  TPlaySampleEditor = class(TAoWMapObjectEditor)
  public class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
    class procedure UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu); override;
  end;


procedure RegisterPlaySampleEditor(AEngine: TEngine);

implementation

class function TPlaySampleEditor.EditorClassID: Integer;
begin Result := $2055D; end;

class procedure TPlaySampleEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TPlaySampleEditForm.vmt90(Obj, Done); end;

class procedure TPlaySampleEditor.UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu);
begin
  Handled := Handled + [emEdit];
end;

procedure RegisterPlaySampleEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TPlaySampleEditor);
end;

procedure TPlaySampleEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  SFXManagerBox.SFXManager := AoWEngine.HSSet.SFXManager;
  SFXManagerBox.SFXName := TPlaySampleMoveOnEvent(FMapObject).FSampleFileName;
end;

procedure TPlaySampleEditForm.PlaySongClick(Sender: TObject);
begin
  if SFXManagerBox.SFXName <> '' then PlaySample(SFXManagerBox.SFXName);
end;

procedure TPlaySampleEditForm.OKBtnClick(Sender: TObject);
begin
  TPlaySampleMoveOnEvent(FMapObject).FSampleFileName := SFXManagerBox.SFXName;
  inherited OKBtnClick(Sender);
end;

end.
