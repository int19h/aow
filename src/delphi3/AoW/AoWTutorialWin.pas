unit AoWTutorialWin;

{ Draft declarations of AoWTutorialWin, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Forms, IvMulti, AoWButton, AoWMemo, AoWVScroll, AoWWindow, EventLog, FlagEvents, Classes;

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

procedure ShowTutorialEvent(Dialog: TTutorialWindow; Event: TTutorialMessageEventLog; Unused: Boolean; Done: TExecuteDoneEvent);
procedure ShowFlagMessage(Dialog: TTutorialWindow; Event: TFlagMessageEventLog; Unused: Boolean; Done: TExecuteDoneEvent);

var
  TutorialWindow: TTutorialWindow;

implementation

uses AoWRealm, AoWPasswordDlg;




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


procedure ShowTutorialEvent(Dialog: TTutorialWindow; Event: TTutorialMessageEventLog; Unused: Boolean; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    AbVSB.Position := 0;
    FinishDialog;
    FEvent := Event;
    FEvent.AddRef;
    FDone := Done;
    HeaderMemo.Items.Clear;
    if Event.FMessage.Count > 0 then HeaderMemo.Items.Add(TTutorialMessageEventLog(Pointer(Event)).FMessage[0]);
    MessageMemo.Items.Clear;
    MessageMemo.Items.AddStrings(TTutorialMessageEventLog(Pointer(Event)).FMessage);
    if MessageMemo.Items.Count > 0 then MessageMemo.Items.Delete(0);
    if (MessageMemo.Items.Count > 0) and (MessageMemo.Items[0] = '') then MessageMemo.Items.Delete(0);
    Dlg.Visible := True;
  end;
end;

procedure ShowFlagMessage(Dialog: TTutorialWindow; Event: TFlagMessageEventLog; Unused: Boolean; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    AbVSB.Position := 0;
    FinishDialog;
    FEvent := Event;
    FEvent.AddRef;
    FDone := Done;
    HeaderMemo.Items.Clear;
    HeaderMemo.Items.Add(Event.FHelpFileName);
    MessageMemo.Items.Clear;
    MessageMemo.Items.AddStrings(Event.FMessage);
    Dlg.Visible := True;
  end;
end;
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

end.
