unit AoWRegistrationDlg;

{ Registration dialog form unit of AoWEd.exe, matching data/forms/AoWEd/RegistrationDlg.txt. }

interface
uses
  Classes, Controls,
  Forms, StdCtrls;

type
  TRegistrationDlg = class(TForm)
    EnterPasswordLbl: TLabel;
    RegisteredVersionLbl: TLabel;
    PasswordEdit: TEdit;
    OKBtn: TButton;
    CancelBtn: TButton;
    RegisteredName: TEdit;
    procedure FormCreate(Sender: TObject);
    procedure OKBtnClick(Sender: TObject);
    procedure CancelBtnClick(Sender: TObject);
  end;

var
  RegistrationDlg: TRegistrationDlg;

implementation

procedure TRegistrationDlg.FormCreate(Sender: TObject);
begin
end;

procedure TRegistrationDlg.OKBtnClick(Sender: TObject);
begin
end;

procedure TRegistrationDlg.CancelBtnClick(Sender: TObject);
begin
end;

end.
