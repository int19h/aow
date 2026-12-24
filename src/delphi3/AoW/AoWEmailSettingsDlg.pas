unit AoWEmailSettingsDlg;

{ AoWEmailSettingsDlg handlers recovered from AoW.exe.
  Class layouts and field offsets follow the original executable. }

interface

uses
  Classes, Forms, IvMulti, AoWButton, AoWEdit, AoWFrame, AoWImage, AoWLabel, AoWPanel, AoWWindow;

type
  TEmailSettingsDlg = class;


  { TEmailSettingsDlg (instance size 144, VMT 0040EBE8) }
  TEmailSettingsDlg = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    TitleLbl: TAOWLabel; { +0048 }
    BCeltL: TAoWFrame; { +004C }
    TCeltL: TAoWFrame; { +0050 }
    TCeltLineL: TAOWImage; { +0054 }
    AOWImage1: TAOWImage; { +0058 }
    AOWImage2: TAOWImage; { +005C }
    OKCancelPnl: TAOWPanel; { +0060 }
    OKBtn: TAOWButton; { +0064 }
    CancelBtn: TAOWButton; { +0068 }
    LocalEmailAddressLbl: TAOWLabel; { +006C }
    LocalEmailAddressEdit: TAOWEdit; { +0070 }
    SMTPServerLbl: TAOWLabel; { +0074 }
    SMTPServerEdit: TAOWEdit; { +0078 }
    AttachmentDirectoryLbl: TAOWLabel; { +007C }
    AttachmentDirectoryEdit: TAOWEdit; { +0080 }
    Close: TAOWButton; { +0084 }
    TitleIcon: TAOWImage; { +0088 }
    Translator: TIvTranslator; { +008C }
    public
    published procedure OKBtnClick(Sender: TObject); public
    published procedure CancelBtnClick(Sender: TObject); public
    published procedure DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
  end;


procedure ShowEmailSettings(Dialog: TEmailSettingsDlg);

var
  EmailSettingsDlg: TEmailSettingsDlg;

implementation

uses Windows, AoWE, AoWReg;

procedure ShowEmailSettings(Dialog: TEmailSettingsDlg);
begin
  Dialog.LocalEmailAddressEdit.Text := AoWEngine.FRegistry.GetLocalEmailAddress;
  Dialog.SMTPServerEdit.Text := AoWEngine.FRegistry.GetSMTPServer;
  Dialog.AttachmentDirectoryEdit.Text := AoWEngine.FRegistry.GetAttachmentDirectory;
  Dialog.Dlg.Visible := True;
end;


procedure TEmailSettingsDlg.OKBtnClick(Sender: TObject);
begin
  AoWEngine.FRegistry.SetLocalEmailAddress(LocalEmailAddressEdit.Text);
  AoWEngine.FRegistry.SetSMTPServer(SMTPServerEdit.Text);
  AoWEngine.FRegistry.SetAttachmentDirectory(AttachmentDirectoryEdit.Text);
  Dlg.Visible := False;
end;

procedure TEmailSettingsDlg.CancelBtnClick(Sender: TObject);
begin Dlg.Visible := False; end;

procedure TEmailSettingsDlg.DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState);
begin
  if Key = VK_ESCAPE then Dlg.Visible := False;
end;

end.
