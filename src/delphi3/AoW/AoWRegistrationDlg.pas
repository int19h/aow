unit AoWRegistrationDlg;

{ Registration dialog form unit of AoW.exe, matching data/forms/AoW/RegistrationDlg.txt. }

interface

uses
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

implementation uses Classes, Controls;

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
