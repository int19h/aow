unit AoWMessageDlg;

{ Draft declarations of AoWMessageDlg, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  Forms, IvMulti, EventLog, AoWButton, AoWFrame, AoWImage, AoWLabel, AoWMemo, AoWPanel, AoWVScroll, AoWWindow, Classes;

type
  TMessageDlg = class;


  { TMessageDlg (size $BC, VMT 0040E4E8): $B0 completion event, $B8 retained message event. }
  TMessageDlg = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    TitleLbl: TAOWLabel; { +0048 }
    YesNoPnl: TAOWPanel; { +004C }
    YesBtn: TAOWButton; { +0050 }
    NoBtn: TAOWButton; { +0054 }
    BCeltL: TAoWFrame; { +0058 }
    TCeltL: TAoWFrame; { +005C }
    TCeltLineL: TAOWImage; { +0060 }
    AOWImage1: TAOWImage; { +0064 }
    AOWImage2: TAOWImage; { +0068 }
    OKBtn: TAOWButton; { +006C }
    OKPnl: TAOWPanel; { +0070 }
    OKCancelPnl: TAOWPanel; { +0074 }
    OKBtn2: TAOWButton; { +0078 }
    CancelBtn: TAOWButton; { +007C }
    MessageMemo: TAOWMemo; { +0080 }
    MessageMemoSB: TAOWVScrollBar; { +0084 }
    YesNoCancelPnl: TAOWPanel; { +0088 }
    YesBtn2: TAOWButton; { +008C }
    NoBtn2: TAOWButton; { +0090 }
    CancelBtn2: TAOWButton; { +0094 }
    MemoPnl: TAOWPanel; { +0098 }
    HeaderMemoPnl: TAOWPanel; { +009C }
    HeaderMemo: TAOWMemo; { +00A0 }
    HeaderMemoSB: TAOWVScrollBar; { +00A4 }
    HeaderLbl: TAOWLabel; { +00A8 }
    Translator: TIvTranslator; { +00AC }
    public
    FDone: TExecuteDoneEvent; { $B0 }
    FEvent: TMessageEventLog; { $B8 }
    procedure FinishDialog; { 0040E780 }
    published procedure DlgHide; public  { draft }
    published procedure YesBtnClick; public  { draft }
    published procedure NoBtnClick; public  { draft }
    published procedure OKBtnClick; public  { draft }
    published procedure OKBtn2Click; public  { draft }
    published procedure CancelBtnClick; public  { draft }
  end;


procedure ShowDemoMessage;

var MessageDlg: TMessageDlg;

{ Shared unnamed routines called by the leader setup window. }
procedure ResetMessageDialog(Dialog: TMessageDlg);
procedure ShowMessageEvent(Dialog: TMessageDlg; Event: TMessageEventLog; Done: TExecuteDoneEvent);

implementation

uses AoWE;


procedure TMessageDlg.FinishDialog;
var
  Done: TExecuteDoneEvent;
  Log: TMessageEventLog;
begin
  Dlg.Visible := False;
  Done := FDone;
  Log := FEvent;
  FDone := nil;
  FEvent := nil;
  if Assigned(Done) then Done(Log);
  if Log <> nil then Log.Release;
end;

procedure ResetMessageDialog(Dialog: TMessageDlg);
begin
  Dialog.YesNoPnl.Visible := False;
  Dialog.YesNoCancelPnl.Visible := False;
  Dialog.OKPnl.Visible := False;
  Dialog.OKCancelPnl.Visible := False;
  Dialog.MessageMemo.Items.Clear;
  Dialog.MemoPnl.Visible := True;
  Dialog.HeaderMemoPnl.Visible := False;
  Dialog.TitleLbl.Text := TranslateRStr(MessageRStr);
end;


procedure ShowMessageEvent(Dialog: TMessageDlg; Event: TMessageEventLog; Done: TExecuteDoneEvent);
var
  Log: TMessageEventLog;
begin
  ResetMessageDialog(Dialog);
  with Dialog do
  begin
    FDone := Done; FEvent := Event; FEvent.AddRef;
    Log := FEvent;
    TitleLbl.Text := Log.FTitle;
    case Log.FLayout of
      melNormal:
      begin
      MessageMemo.Items.Text := Log.FMessage.Text;
      if Length(MessageMemo.Items.Text) < 80 then MessageMemo.Items.Insert(0, '');
      end;
      melHeader:
      begin
      MemoPnl.Visible := False; HeaderMemoPnl.Visible := True;
      HeaderLbl.Text := Log.FHeader;
      HeaderMemo.Items.Text := Log.FMessage.Text;
      end;
    end;
    case Log.FButtons of
      mebOK: OKPnl.Visible := True;
      mebOKCancel: OKCancelPnl.Visible := True;
      mebYesNo: YesNoPnl.Visible := True;
      mebYesNoCancel: YesNoCancelPnl.Visible := True;
    end;
    Dlg.Visible := True;
  end;
end;


procedure TMessageDlg.DlgHide;
begin
  FinishDialog;
end;

procedure TMessageDlg.YesBtnClick;
begin
  if FEvent.Yes then Dlg.Visible := False;
end;

procedure TMessageDlg.NoBtnClick;
begin
  if FEvent.No then Dlg.Visible := False;
end;

procedure TMessageDlg.OKBtnClick;
begin
  if FEvent <> nil then
    if not FEvent.OK then Exit;
  Dlg.Visible := False;
end;

procedure TMessageDlg.OKBtn2Click;
begin
  if FEvent.OK then Dlg.Visible := False;
end;

procedure TMessageDlg.CancelBtnClick;
begin
  if FEvent.Cancel then Dlg.Visible := False;
end;


procedure ShowDemoMessage;
begin
  ResetMessageDialog(MessageDlg);
  MessageDlg.MessageMemo.Items.Add('');
  MessageDlg.MessageMemo.Items.Add(TranslateRStr(DemoVersionMessageRStr));
  MessageDlg.OKPnl.Visible := True;
  MessageDlg.Dlg.Visible := True;
end;

end.
