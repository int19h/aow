unit AoWMapEF;

{ AoWMapEF, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json.
  Position $1F0, completion event $1F4, object $1FC, rollback stream $200. }

{$R+,Q+}

interface
uses
  Windows, SysUtils, Classes, Controls, Forms,
  StdCtrls, ExtCtrls, Engine, HSEngine, IvMulti, DisplayC;

type
  TAoWMapEditForm = class;


  { TAoWMapEditForm (instance size 516, VMT 00417174; $1F0 FPositionInfo, $1FC FEditObject) }
  TAoWMapEditForm = class(TForm)
  published
    ClientPnl: TPanel; { +01DC }
    ButtonPnl: TPanel; { +01E0 }
    OKBtn: TButton; { +01E4 }
    CancelBtn: TButton; { +01E8 }
    Translator: TIvTranslator; { +01EC }
    procedure FormClose(Sender: TObject; var Action: TCloseAction);
    procedure FormShow;
    procedure OKBtnClick(Sender: TObject);
  public
    FPositionInfo: PPoint; { $1F0 }
    FOnEditDone: TEditDoneEvent; { $1F4 }
    FEditObject: TEObject; { $1FC }
    FEditStream: TMemoryStream; { $200 }
    destructor Destroy; override;
    constructor Create(AOwner: Classes.TComponent); override;
    procedure SetPositionInfo(Info: PPoint);
    procedure SaveObject; virtual;  { +080 }
    procedure RestoreObject; virtual;  { +084 }
    procedure PrepareForm; virtual;  { +088 }
    procedure EditDone; virtual;  { +08C }
    constructor CreateForm(Obj: TEObject; Done: TEditDoneEvent); virtual; { +090 }
  end;


implementation
uses
  AoWE, Spin, MDIForm;

var EditFormPosition: TPoint;

constructor TAoWMapEditForm.Create(AOwner: Classes.TComponent);
begin
  raise Exception.Create('Use CreateForm instead of Create (TAoWMapObjEditForm)');
end;

procedure TAoWMapEditForm.SaveObject;
begin
  AoWEngine.WriteEObject(FEditStream, FEditObject, nil);
end;


procedure TAoWMapEditForm.RestoreObject;
begin
  FEditStream.Position := 0;
  AoWEngine.ReadEObject(FEditStream, FEditObject, nil);
end;


constructor TAoWMapEditForm.CreateForm(Obj: TEObject; Done: TEditDoneEvent);
begin
  FEditStream := TMemoryStream.Create;
  FPositionInfo := @EditFormPosition;
  FOnEditDone := Done;
  FEditObject := Obj;
  SaveObject;
  PrepareForm;
  inherited Create(MainForm);
  MainForm.HSMEdit.PauseFrameUpdateLoop;
  ShowModal;
end;


destructor TAoWMapEditForm.Destroy;
var Position: PPoint;
begin
  Position := FPositionInfo;
  if Position <> nil then
  begin
    Position^.X := Left;
    Position^.Y := Top;
  end;
  MainForm.HSMEdit.ResumeFrameUpdateLoop;
  if ModalResult = mrCancel then RestoreObject;
  FEditStream.Free;
  EditDone;
  inherited Destroy;
end;


procedure TAoWMapEditForm.PrepareForm;
begin end;

procedure TAoWMapEditForm.EditDone;
begin
  if Assigned(FOnEditDone) then
    if ModalResult = mrCancel then FOnEditDone(erCancel, FEditObject)
    else FOnEditDone(erOK, FEditObject);
end;


procedure TAoWMapEditForm.SetPositionInfo(Info: PPoint);
begin
  FPositionInfo := Info;
end;

procedure TAoWMapEditForm.FormClose(Sender: TObject; var Action: TCloseAction);
begin
  Action := caFree;
end;


procedure TAoWMapEditForm.FormShow;
begin
  if (FPositionInfo <> nil) and (FPositionInfo^.X <> 0) and (FPositionInfo^.Y <> 0) then
  begin
    Left := FPositionInfo^.X;
    Top := FPositionInfo^.Y;
  end
  else
  begin
    Left := (Screen.Width - Width) shr 1;
    Top := (Screen.Height - Height) shr 1;
  end;
end;


procedure TAoWMapEditForm.OKBtnClick(Sender: TObject);
begin
  if AoWHSMap <> nil then AoWHSMap.SetModified;
end;



end.
