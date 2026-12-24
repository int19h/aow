unit AoWTutorialWin;

{ Draft declarations of AoWTutorialWin, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Forms, IvMulti, AoWButton, AoWMemo, AoWVScroll, AoWWindow, EventLog;

type
  TTutorialWindow = class;


  { TTutorialWindow (instance size $68, VMT 0044E1C0): $5C done callback, $64 retained event. }
  TTutorialWindow = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    MessageMemo: TAOWMemo; { +0048 }
    Close: TAOWButton; { +004C }
    HeaderMemo: TAOWMemo; { +0050 }
    AbVSB: TAOWVScrollBar; { +0054 }
    Translator: TIvTranslator; { +0058 }
    public
    FDone: TExecuteDoneEvent; { $5C } FEvent: TEventLog; { $64 }
    procedure FinishDialog;
    published procedure DlgHide; public
    published procedure CloseClick; public
  end;


procedure ShowTutorialMessage(Dialog: TTutorialWindow);

var
  TutorialWindow: TTutorialWindow;

implementation

uses Classes, AoWWorldMap, AoWPasswordDlg, AoWSMTPDlg, AoWSendEmailGameDlg, AoWItemsFoundDlg, AoWWizardsTowerDlg, AoWUnitBanner, AoWPartyJoin, AoWGamePlayDlg;

procedure ShowTutorialMessage(Dialog: TTutorialWindow);
begin
  if Dialog.MessageMemo.Items.Count > 0 then Dialog.Dlg.Visible := True;
end;


procedure TTutorialWindow.DlgHide;
begin
  FinishDialog;
end;


procedure TTutorialWindow.CloseClick;
begin
  Dlg.Visible := False;
end;



procedure TTutorialWindow.FinishDialog;
var
  Done: TExecuteDoneEvent;
  Log: TEventLog;
begin
  Done := FDone;
  Log := FEvent;
  FDone := nil;
  FEvent := nil;
  if Assigned(Done) then Done(Log);
  if Log <> nil then Log.Release;
end;

end.
