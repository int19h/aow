unit AoWPasswordDlg;

{ AoWPasswordDlg handlers recovered from AoW.exe.
  Class layouts and field offsets follow the original executable. }

interface

uses
  Classes, Forms, IvMulti, EventLog, AoWButton, AoWEdit, AoWFrame, AoWImage, AoWLabel, AoWPanel, AoWWindow;

type
  TPasswordDlg = class;


  { TPasswordDlg (instance size 124, VMT 0044DEA4) }
  TPasswordDlg = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    TitleLbl: TAOWLabel; { +0048 }
    BCeltL: TAoWFrame; { +004C }
    TCeltL: TAoWFrame; { +0050 }
    TCeltLineL: TAOWImage; { +0054 }
    OKCancelPnl: TAOWPanel; { +0058 }
    OKBtn: TAOWButton; { +005C }
    CancelBtn: TAOWButton; { +0060 }
    PasswordLbl: TAOWLabel; { +0064 }
    PasswordEdit: TAOWEdit; { +0068 }
    Translator: TIvTranslator; { +006C }
    public
    FDone: TExecuteDoneEvent; { $70 }
    FPasswordEvent: TPasswordEventLog; { $78 }
    procedure Finish; procedure Reset;
    published procedure DlgHide; public
    published procedure OKBtnClick(Sender: TObject); public
    published procedure CancelBtnClick(Sender: TObject); public
    published procedure DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
  end;


procedure ShowPasswordEvent(Dialog: TPasswordDlg; Event: TPasswordEventLog; Done: TExecuteDoneEvent);

var
  PasswordDlg: TPasswordDlg;

implementation uses Windows, AoWWorldMap, AoWSendEmailGameDlg;
procedure TPasswordDlg.Finish;
var
  Done: TExecuteDoneEvent;
  Event: TPasswordEventLog;
begin
  Dlg.Visible := False;
  Done := FDone; Event := FPasswordEvent;
  FDone := nil; FPasswordEvent := nil;
  if Assigned(Done) then Done(Event);
  if Event <> nil then Event.Release;
end;
procedure TPasswordDlg.Reset; begin end;


procedure ShowPasswordEvent(Dialog: TPasswordDlg; Event: TPasswordEventLog; Done: TExecuteDoneEvent);
var
  Log: TPasswordEventLog;
begin
  with Dialog do
  begin
    Reset;
    FDone := Done; FPasswordEvent := Event; FPasswordEvent.AddRef;
    Log := FPasswordEvent;
    TitleLbl.Text := Log.FTitle;
    PasswordLbl.Text := Log.FPrompt;
    PasswordEdit.Text := Log.FPassword;
    PasswordEdit.FRedraw := True;
    Dlg.Visible := True;
  end;
end;

procedure TPasswordDlg.DlgHide;
begin Finish; end;

procedure TPasswordDlg.OKBtnClick(Sender: TObject);
begin
  FPasswordEvent.FPassword := PasswordEdit.Text;
  FPasswordEvent.FPressedButton := pebOk;
  Dlg.Visible := False;
end;

procedure TPasswordDlg.CancelBtnClick(Sender: TObject);
begin
  FPasswordEvent.FPassword := '';
  FPasswordEvent.FPressedButton := pebCancel;
  Dlg.Visible := False;
end;

procedure TPasswordDlg.DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState);
begin
  if Key = VK_ESCAPE then CancelBtnClick(nil);
end;

end.
