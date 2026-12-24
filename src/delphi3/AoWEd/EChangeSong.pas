unit EChangeSong;

{ Draft declarations of EChangeSong, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  $238 song list; the song filename is in inherited $20C FMapObject. }

{$R+,Q+}

interface
uses
  Classes, Controls, Menus, Forms, StdCtrls, Buttons,
  ComCtrls, Engine, Sound, AoWE, EAoWMO, EMoveOnEvent, AoWMapEF;

type
  TChangeSongEditForm = class;
  TChangeSongEditor = class;


  { TChangeSongEditForm (instance size 572, VMT 0041E698) }
  TChangeSongEditForm = class(TMoveOnEventForm)
  public
    published
    Song: TTabSheet; { +0224 }
    GroupBox1: TGroupBox; { +0228 }
    SongCB: TComboBox; { +022C }
    SongNameLabel: TLabel; { +0230 }
    PlaySong: TSpeedButton; { +0234 }
    public
    FSongList: TSongList; { $238 }
    published procedure FormCreate(Sender: TObject); public
    published procedure FormDestroy(Sender: TObject); public
    published procedure SongCBChange(Sender: TObject); public
    published procedure PlaySongClick(Sender: TObject); public
  end;

  { TChangeSongEditor (instance size 8, VMT 0041E868) }
  TChangeSongEditor = class(TAoWMapObjectEditor)
  public class function EditorClassID: Integer; override;
    class procedure Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent); override;
    class procedure UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu); override;
  end;


procedure RegisterChangeSongEditor(AEngine: TEngine);

implementation
uses
  MoveOnEvents;

class function TChangeSongEditor.EditorClassID: Integer;
begin Result := $2054B; end;

class procedure TChangeSongEditor.Edit(Obj: Engine.TEObject; AEngine: Engine.TEngine; Done: Engine.TEditDoneEvent);
begin TChangeSongEditForm.vmt90(Obj, Done); end;

class procedure TChangeSongEditor.UpdatePopupMenu(Obj: Engine.TEObject; AEngine: Engine.TEngine; var Handled: Engine.TEditMode; Menu: Menus.TPopupMenu);
begin Handled := Handled + [emEdit]; end;
const SongPath = 'SONGS\'; { One untyped constant for both Search paths gives the original argument load order. }
procedure RegisterChangeSongEditor(AEngine: TEngine);
begin
  AEngine.Editors.RegisterClass(TChangeSongEditor);
end;

procedure TChangeSongEditForm.FormCreate(Sender: TObject);
begin
  inherited FormCreate(Sender);
  FSongList := TSongList.Create(nil);
  FSongList.Search(SongPath, 'S3M');
  FSongList.Search(SongPath, 'IT');
  SongCB.Items.Assign(FSongList.SongNames);
  SongCB.ItemIndex := FSongList.Songs.IndexOf(TChangeSongMoveOnEvent(FMapObject).FSongFileName);
end;

procedure TChangeSongEditForm.FormDestroy(Sender: TObject);
begin
  FSongList.Free;
  StopSong;
end;

procedure TChangeSongEditForm.SongCBChange(Sender: TObject);
begin
  TChangeSongMoveOnEvent(FMapObject).FSongFileName := FSongList.Songs[SongCB.ItemIndex];
end;

procedure TChangeSongEditForm.PlaySongClick(Sender: TObject);
begin
  Sound.PlaySong(TChangeSongMoveOnEvent(FMapObject).FSongFileName);
end;
end.
