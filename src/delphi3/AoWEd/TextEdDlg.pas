unit TextEdDlg;

{ TextEdDlg, from AoWEd.exe.
  Layouts and VMT order follow data/classes.json. }


interface
uses
  Classes, Controls,
  Forms, StdCtrls;

type
  TTextEditDlg = class;


  { TTextEditDlg (instance size 488, VMT 00421634) }
  TTextEditDlg = class(TForm)
  published
    OKBtn: TButton; { +01DC }
    CancelBtn: TButton; { +01E0 }
    Memo: TMemo; { +01E4 }
  public
  end;


implementation
uses EFlagMsgEvent;

end.
