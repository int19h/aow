unit PasswordDialog;

{ Draft declarations of PasswordDialog, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls,
  Forms, StdCtrls, IvMulti;

type
  TPasswordDlg = class;


  { TPasswordDlg (instance size 496, VMT 00421F34) }
  TPasswordDlg = class(TForm)
  public
    published
    EnterPasswordLbl: TLabel; { +01DC }
    PasswordEdit: TEdit; { +01E0 }
    OKBtn: TButton; { +01E4 }
    CancelBtn: TButton; { +01E8 }
    Translator: TIvTranslator; { +01EC }
    public
  end;


implementation
uses EFlagMsgEvent;

end.
