unit ValidateMapDlg;

{ Draft declarations of ValidateMapDlg, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface
uses
  Classes, Controls, Forms,
  StdCtrls, ExtCtrls, IvMulti;

type
  TMapValidationDlg = class;


  { TMapValidationDlg (instance size 492, VMT 00424424) }
  TMapValidationDlg = class(TForm)
  public
    published
    Memo: TMemo; { +01DC }
    ButtonPnl: TPanel; { +01E0 }
    OKBtn: TButton; { +01E4 }
    Translator: TIvTranslator; { +01E8 }
    public
  end;


var
  MapValidationDlg: TMapValidationDlg;

implementation
uses PasswordDialog;

end.
