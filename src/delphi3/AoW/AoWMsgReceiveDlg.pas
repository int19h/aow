unit AoWMsgReceiveDlg;

{ Draft declarations of AoWMsgReceiveDlg, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Forms, IvMulti, AoWButton, AoWImage, AoWMemo, AoWVScroll, AoWWindow, EventLog, Classes;

type
  TMsgReceiveDlg = class;


  { TMsgReceiveDlg (instance size $70, VMT 00438EC4): $64 done callback, $6C retained event. }
  TMsgReceiveDlg = class(TDataModule)
  public
    published
    MsgReceiveWin: TAOWWindow; { +0044 }
    MessageMemo: TAOWMemo; { +0048 }
    Close: TAOWButton; { +004C }
    MessageSB: TAOWVScrollBar; { +0050 }
    LShield: TAOWImage; { +0054 }
    RShield: TAOWImage; { +0058 }
    HeaderMemo: TAOWMemo; { +005C }
    Translator: TIvTranslator; { +0060 }
    public
    FDone: TExecuteDoneEvent; { $64 } FEvent: TEventLog; { $6C }
    procedure FinishDialog;
    published procedure CloseClick; public
    published procedure MsgReceiveWinHide; public
  end;


procedure ShowReceivedMessage(Dialog: TMsgReceiveDlg; Event: TEventLog; Done: TExecuteDoneEvent);

var
  MsgReceiveDlg: TMsgReceiveDlg;

implementation

uses AoWE, AoWWinMan;




procedure TMsgReceiveDlg.FinishDialog;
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


procedure ShowReceivedMessage(Dialog: TMsgReceiveDlg; Event: TEventLog; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    FEvent := Event;
    FEvent.AddRef;
    FDone := Done;
    HeaderMemo.Items.Text := Event.GetText;
    MessageMemo.Items.Text := TGameOverEventLog(Event).FMessage.Text;
    LShield.CurrentImage := AoWHSMap.FPlayers.GetPlayers(Event.FPlayer).FPlayerRace + 13;
    RShield.CurrentImage := LShield.CurrentImage;
    MsgReceiveWin.Visible := True;
  end;
end;
procedure TMsgReceiveDlg.CloseClick;
begin
  General.PlayButtonSound(0);
  MsgReceiveWin.Visible := False;
end;


procedure TMsgReceiveDlg.MsgReceiveWinHide;
begin
  FinishDialog;
end;

end.
